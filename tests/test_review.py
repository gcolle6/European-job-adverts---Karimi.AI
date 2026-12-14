"""A person's review of a run: the sample, the labels, and the agents measured against them.

    python -m pytest tests/test_review.py
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise import dashboard, review  # noqa: E402
from karimi_normalise.store import LocalStore, jf, write_json  # noqa: E402

JOB = "0123456789abcdef"


def _run(store, n_items: int = 120) -> None:
    # every 4th item opens on 'Desirable' and keeps only that word: the inspector flags it
    posts = []
    for i in range(n_items):
        bad = i % 4 == 0
        atom = f"Desirable experience in topic{i}" if bad else f"Experience with Tool{i}"
        core = "Desirable" if bad else f"Tool{i}"
        posts.append({"id": f"p{i}", "requirements": [
            {"item_idx": 0, "item": atom, "atom": atom, "core": core, "key": core, "space": "",
             "translated": False, "counted": True}]})
    store.write_text(jf(JOB, "results.jsonl"), "".join(json.dumps(p) + "\n" for p in posts))
    write_json(store, jf(JOB, "check.json"), {"error_estimate": {"share": 0.031, "light": "yellow"}})


def test_the_sample_is_random_kept_and_blind(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    a = review.sample(store, JOB)
    assert len(a) == review.SIZE and review.sample(store, JOB) == a           # drawn once, kept
    assert [it["n"] for it in a] == list(range(review.SIZE))
    seen = review.for_reviewer(a)
    assert all(set(it) == {"n", "item", "english", "made"} for it in seen)    # no agent's verdict
    assert any(it["inspector"] for it in a)


def _labels(items, k, wrong_if_flagged=True):
    return [{"n": it["n"], "verdict": "incorrect" if (it["inspector"] and wrong_if_flagged) else "correct",
             "note": "sentence QQZNOTE"} for it in items[:k]]


def test_at_least_fifty_and_the_latest_counts(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    items = review.sample(store, JOB)
    with pytest.raises(ValueError):
        review.submit(store, JOB, _labels(items, 49), "lead")
    with pytest.raises(ValueError):
        review.submit(store, JOB, [{"n": 999, "verdict": "correct"}] * 60, "lead")
    s = review.submit(store, JOB, _labels(items, 50), "lead")
    assert s["labelled"] == 50 and s["in_order"]
    s = review.submit(store, JOB, _labels(items, 100), "lead")
    assert s["labelled"] == 100 and s["submissions"] == 2


def test_the_agents_are_measured_against_the_person(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    items = review.sample(store, JOB)
    labels = _labels(items, 100)
    # one wrong item the inspector did not flag, and one of its flags the person calls right
    plain = next(lab for lab, it in zip(labels, items) if not it["inspector"])
    plain["verdict"] = "incorrect"
    flagged = next(lab for lab, it in zip(labels, items) if it["inspector"])
    flagged["verdict"] = "correct"
    s = review.submit(store, JOB, labels, "lead")
    f = s["inspector"]["flagged"]
    assert s["incorrect"] == f and s["inspector"]["flagged_incorrect"] == f - 1
    assert s["inspector"]["precision"] == round((f - 1) / f, 4)
    assert s["inspector"]["recall"] == round((f - 1) / f, 4)
    lo, hi = s["ci95"]
    assert lo < s["share_incorrect"] < hi and s["check_estimate"] == 0.031


def test_acceptable_is_a_third_vote_not_an_error(tmp_path):
    # three votes since 2026-12-09: acceptable is counted apart and is not wrong
    store = LocalStore(tmp_path)
    _run(store)
    items = review.sample(store, JOB)
    labels = _labels(items, 100)
    for lab in labels[:3]:
        lab["verdict"] = "acceptable"
    labels[3]["verdict"] = "incorrect"
    s = review.submit(store, JOB, labels, "lead")
    wrong = sum(lab["verdict"] == "incorrect" for lab in labels)
    assert s["acceptable"] == 3 and s["share_acceptable"] == 0.03
    assert s["incorrect"] == wrong and s["share_incorrect"] == round(wrong / 100, 4)
    with pytest.raises(ValueError):
        review.submit(store, JOB, [{**lab, "verdict": "so-so"} for lab in labels], "lead")
    pooled = review.summary(store, [JOB])["pooled"]
    assert pooled["acceptable"] == 3 and review.summary(store, [JOB])["verdicts"] == list(review.VERDICTS)


def test_the_judge_is_measured_on_the_items_it_could_see(tmp_path):
    # 2026-12-13: the judge reads the decisions by similarity inside the review's own items
    store = LocalStore(tmp_path)
    _run(store)
    with store.open_read(jf(JOB, "results.jsonl")) as f:
        posts = [json.loads(x) for x in f if x.strip()]
    for i, p in enumerate(posts):                       # every 3rd item placed by similarity
        if i % 3 == 0:
            p["requirements"][0].update(match="group" if i % 2 else "topic", match_via=f"Near{i}")
    store.write_text(jf(JOB, "results.jsonl"), "".join(json.dumps(p) + "\n" for p in posts))
    items = review.sample(store, JOB)
    pairs = review.placed_pairs(posts, items)
    placed = {x["n"] for x in pairs}
    assert placed and all(x["b"].startswith("Near") for x in pairs)
    assert review.draw(posts, JOB)[0]["posting"] == items[0]["posting"]   # the check draws the same items
    # the judge rejects the pairs of the first two placed items, and one answer is missing
    first = sorted(placed)
    judged = [{**x, "judge_same": x["n"] not in first[:2]} for x in pairs]
    judged[-1]["judge_same"] = float("nan")
    review.write_judge(store, JOB, judged, "qwen3_4b", "v5")
    labels = _labels(items, 100, wrong_if_flagged=False)
    for lab in labels:
        if lab["n"] in (first[0], first[2]):
            lab["verdict"] = "incorrect"
    s = review.submit(store, JOB, labels, "lead")
    j = s["judge"]
    assert j["flagged"] == 2 and j["flagged_incorrect"] == 1 and j["precision"] == 0.5
    assert j["seen_incorrect"] == 2 and j["recall"] == 0.5 and j["model"] == "qwen3_4b"
    assert j["seen"] == len(placed) - 1                 # the unanswered item is not seen
    pooled = review.summary(store, [JOB])["pooled"]
    assert pooled["judge_precision"] == 0.5 and pooled["judge_reviews"] == 1
    assert "Near" not in store.read_text(f"reviews/{JOB}/judge.json")    # counts, no text


def test_a_review_without_the_judge_says_none(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    s = review.submit(store, JOB, _labels(review.sample(store, JOB), 60), "lead")
    assert s["judge"] is None
    assert review.summary(store, [JOB])["pooled"]["judge_precision"] is None


def test_the_judge_is_not_read_where_the_person_did_not_see_the_placement(tmp_path):
    # samples drawn before 2026-12-13 showed `atom -> key` only: `Temenos` placed with
    # `Meraki` looked right, so those labels cannot measure the judge
    store = LocalStore(tmp_path)
    _run(store)
    items = review.sample(store, JOB)
    old = [{**it, "made": [{k: v for k, v in m.items() if k not in ("placed", "placed_with")}
                           for m in it["made"]]} for it in items]
    write_json(store, f"reviews/{JOB}/sample.json", {"job": JOB, "size": len(old), "items": old})
    review.write_judge(store, JOB, [{"n": 0, "judge_same": False}], "qwen3_4b", "v5")
    assert review.submit(store, JOB, _labels(old, 60), "lead")["judge"] is None
    assert review.shows_placement(items) and not review.shows_placement(old)


def test_the_lens_is_measured_and_what_it_adds_to_the_detectors(tmp_path):
    # 2026-12-14: the lens reads every item of the review's sample (`inspector.lens`)
    store = LocalStore(tmp_path)
    _run(store)
    items = review.sample(store, JOB)
    rules = [it["n"] for it in items if it["inspector"]]
    clean = [it["n"] for it in items if not it["inspector"]]
    # the lens calls two clean items wrong (one really is) and one flagged item wrong
    read = {str(it["n"]): {"ok": True, "kinds": []} for it in items}
    for n in (clean[0], clean[1], rules[0]):
        read[str(n)] = {"ok": False, "kinds": ["frame_left"]}
    read[str(clean[5])] = None                              # unreadable: not counted
    review.write_lens(store, JOB, read, "gemini", "x3", "abc")
    labels = _labels(items, 100, wrong_if_flagged=True)     # every detector flag is wrong
    for lab in labels:
        if lab["n"] == clean[0]:
            lab["verdict"] = "incorrect"
    s = review.submit(store, JOB, labels, "lead")
    ln = s["lens"]
    wrong = len(rules) + 1
    assert ln["read"] == 99 and ln["read_incorrect"] == wrong
    assert ln["flagged"] == 3 and ln["flagged_incorrect"] == 2 and ln["precision"] == round(2 / 3, 4)
    assert ln["recall"] == round(2 / wrong, 4)
    assert ln["rules_recall"] == round(len(rules) / wrong, 4) and ln["with_rules_recall"] == 1.0
    pooled = review.summary(store, [JOB])["pooled"]
    assert pooled["lens_reviews"] == 1 and pooled["with_rules_recall"] == 1.0
    assert "frame_left" in store.read_text(f"reviews/{JOB}/lens.json")
    assert "Tool" not in store.read_text(f"reviews/{JOB}/lens.json")      # ids, no text


def test_a_review_without_the_lens_says_none(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    s = review.submit(store, JOB, _labels(review.sample(store, JOB), 60), "lead")
    assert s["lens"] is None and review.summary(store, [JOB])["pooled"]["lens_precision"] is None


def test_skipping_items_is_said(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    items = review.sample(store, JOB)
    s = review.submit(store, JOB, _labels(items[10:], 60), "lead")
    assert not s["in_order"]


def test_the_site_gets_numbers_never_items_or_notes(tmp_path):
    store = LocalStore(tmp_path)
    _run(store)
    store.write_text("history/runs.jsonl", json.dumps({"job": JOB, "state": "done", "requirements": 120}) + "\n")
    review.submit(store, JOB, _labels(review.sample(store, JOB), 60), "lead@example.com")
    m = dashboard.aggregate(store, None, "")
    text = json.dumps(m["review"])
    assert m["review"]["reviews"][0]["labelled"] == 60 and m["review"]["pooled"]["labelled"] == 60
    assert "QQZNOTE" not in text and "Tool" not in text and "lead@" not in text


@pytest.fixture()
def api(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("google.oauth2")
    from fastapi.testclient import TestClient
    from google.oauth2 import id_token

    monkeypatch.delenv("KARIMI_DICT", raising=False)
    monkeypatch.setenv("KARIMI_STORE", str(tmp_path / "jobs"))
    monkeypatch.setenv("KARIMI_OAUTH_CLIENT_ID", "client-1")
    monkeypatch.setenv("KARIMI_ADMIN_EMAILS", "lead@example.com")
    monkeypatch.setattr(id_token, "verify_oauth2_token",
                        lambda t, r, a: {"email": "lead@example.com" if t == "good" else "x@example.com",
                                         "email_verified": True})
    from karimi_normalise import api as mod
    mod = importlib.reload(mod)
    _run(mod._store)
    mod._store.write_text("history/runs.jsonl", json.dumps(
        {"job": JOB, "state": "done", "requirements": 120, "checked": "2026-11-17T09:00:00+00:00"}) + "\n")
    return mod, TestClient(mod.app)


def test_only_the_lead_reviews(api):
    mod, c = api
    good, other = {"Authorization": "Bearer good"}, {"Authorization": "Bearer other"}
    assert c.get(f"/v1/admin/review/{JOB}", headers=other).status_code == 403
    runs = c.get("/v1/admin/review", headers=good).json()
    assert runs["runs"][0]["job"] == JOB and runs["runs"][0]["labelled"] == 0 and runs["min_labels"] == 50
    s = c.get(f"/v1/admin/review/{JOB}", headers=good).json()
    assert len(s["items"]) == 100 and "inspector" not in s["items"][0]
    labels = [{"n": it["n"], "verdict": "correct", "note": ""} for it in s["items"][:40]]
    assert c.post(f"/v1/admin/review/{JOB}", headers=good, json={"labels": labels}).status_code == 400
    labels = [{"n": it["n"], "verdict": "correct", "note": ""} for it in s["items"][:55]]
    assert c.post(f"/v1/admin/review/{JOB}", headers=other, json={"labels": labels}).status_code == 403
    r = c.post(f"/v1/admin/review/{JOB}", headers=good, json={"labels": labels})
    assert r.status_code == 200 and r.json()["labelled"] == 55
    assert len(c.get(f"/v1/admin/review/{JOB}", headers=good).json()["labels"]) == 55   # to go on from
