"""The check finds what it is built to find, and stays quiet otherwise.

    python -m pytest tests/test_check.py

No model and no GCP: the judge's reply is replaced (`tester._chat`), the
store is a temporary folder. What only the real judge can show is its
calibration (`tester.py`); what only GCP can show is the execution query.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise import check, errors, tester  # noqa: E402
from karimi_normalise.store import LocalStore, jf, write_json  # noqa: E402


def _ago(minutes: float) -> str:
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)).isoformat(timespec="seconds")


def test_health_finds_dead_runs_only():
    assert check.health({"state": "running", "updated": _ago(check.STALE_MINUTES + 5)})["state"] == "failed"
    assert check.health({"state": "running", "updated": _ago(5)}) is None
    assert check.health({"state": "running", "updated": _ago(5)},
                        execution={"finished": True, "failed": True})["state"] == "failed"
    assert check.health({"state": "running", "updated": _ago(5)}, alive=False)["state"] == "failed"
    assert check.health({"state": "done", "updated": _ago(500)}) is None


def test_judge_light_reads_against_the_reference():
    ref = {"answered": 150, "share": 0.10}
    assert check.judge_light({"answered": 40, "flagged": 4}, ref)[0] == "green"
    assert check.judge_light({"answered": 40, "flagged": 14}, ref)[0] == "red"
    assert check.judge_light({"answered": 5, "flagged": 5}, ref)[0] == "grey"       # too few
    assert check.judge_light({"answered": 40, "flagged": 14}, None)[0] == "grey"    # no reference
    # a reference with no flag at all does not make one flag a certainty
    assert check.judge_light({"answered": 40, "flagged": 1}, {"answered": 150, "share": 0.0})[0] == "green"


def _job(store, job: str, light: str = "green") -> None:
    # Pairs the model is asked about: no digit (a name) and no mere plural (spelling),
    # both of which the code answers without it.
    words = [f"area{chr(97 + i)}" for i in range(30)]
    reqs = [{"core": f"data {w}", "match_via": f"data {w} management", "match": "group" if i % 2 else "topic",
             "head_group": "experience", "atom": f"Experience with data {w}"} for i, w in enumerate(words)]
    write_json(store, jf(job, "status.json"), {"job": job, "state": "done", "postings_total": 30,
                                               "updated": _ago(1)})
    store.write_text(jf(job, "results.jsonl"),
                     "\n".join(json.dumps({"id": i, "requirements": [r], "title": None})
                               for i, r in enumerate(reqs)) + "\n")
    write_json(store, jf(job, "report.json"), {
        "signals": {"share_nuovo": {"value": 0.3, "light": light, "normal_range": [0.1, 0.25]}},
        "to_check": {"requirements_nuovo": [{"requirement": "QQZTEXT", "n": 1}]}})


def _judge(reply: str):
    """A judge that answers the planted pairs right and everything else with ``reply``."""
    known = {(a, b): same for _, a, b, same in check.CANARIES}

    def chat(url, messages, n, stop=None):
        text = messages[-1]["content"]
        out = reply
        for (a, b), same in known.items():
            if f"a: {a}\n" in text and f"b: {b}\n" in text:
                out = "SAME\nplanted" if same else "DIFFERENT\nplanted"
        return _cut(out, stop)
    return chat


def _cut(text: str, stop: list[str] | None) -> str:
    """What the server returns with a stop sequence: the text up to it."""
    for s in stop or []:
        text = text.split(s, 1)[0]
    return text


def test_judge_that_disagrees_makes_the_run_red(tmp_path, monkeypatch):
    store = LocalStore(tmp_path)
    monkeypatch.setattr(tester, "OUT", tmp_path / "tester")
    monkeypatch.setattr(tester, "CACHE", tmp_path / "tester" / "answers.jsonl")
    monkeypatch.setattr(tester, "_chat", _judge("DIFFERENT\nnot the same thing"))
    _job(store, "aaaaaaaaaaaaaaaa")
    ref = {"rates": {"group": {"answered": 150, "share": 0.1}, "topic": {"answered": 100, "share": 0.1}}}
    out = check.check("aaaaaaaaaaaaaaaa", store, judge_url="http://judge", reference=ref)
    # every decision by similarity wrong: the error estimate, not the judge alone, makes it red
    assert out["overall"] == "red"
    assert {f["code"] for f in out["findings"]} == {"errors:estimated"}
    assert out["error_estimate"]["share"] > 0.06 and out["error_estimate"]["complete"]
    assert out["judge"]["group"]["light"] == "red"                  # the test against the reference, kept
    assert out["judge"]["group"]["flagged"] == out["judge"]["group"]["answered"] == 15
    assert json.loads(store.read_text(jf("aaaaaaaaaaaaaaaa", "check.json")))["overall"] == "red"
    # the judge also read the review's own items (2026-12-13): 30 items, one pair each, all rejected
    rj = json.loads(store.read_text("reviews/aaaaaaaaaaaaaaaa/judge.json"))
    assert len(rj["items"]) == 30 and all(s == {"pairs": 1, "different": 1} for s in rj["items"].values())
    assert rj["model"] == check.JUDGE_NAME and "data" not in json.dumps(rj["items"])


def test_the_reason_is_asked_only_where_the_verdict_is_different(tmp_path, monkeypatch):
    monkeypatch.setattr(tester, "OUT", tmp_path / "tester")
    monkeypatch.setattr(tester, "CACHE", tmp_path / "tester" / "answers.jsonl")
    calls = []

    def chat(url, messages, n, stop=None):
        calls.append(stop)
        a = messages[-1]["content"].split("a: ", 1)[1].split("\n", 1)[0]
        return _cut("SAME\nsame thing" if a == "Python" else "DIFFERENT\nnot the same", stop)
    monkeypatch.setattr(tester, "_chat", chat)
    pairs = pd.DataFrame([{"sample": "group", "kind": "requirement", "a": a, "b": b, "context": "experience",
                           "a_example": ""} for a, b in [("Python", "Python 3 language"),
                                                          ("Risk analysis", "Data analysis")]])
    j = check.judge(pairs, "http://judge")
    assert list(j.judge_same) == [True, False]
    assert calls == [["\n"], ["\n"], None]                # the verdict line twice, one whole answer
    assert list(j.text) == ["SAME", "DIFFERENT\nnot the same"]
    # asked again: nothing new; a caller who wants every reason asks the cut one again, whole
    check.judge(pairs, "http://judge")
    assert len(calls) == 3
    d = check.questions(pairs)
    tester.ask("http://judge", check.JUDGE_NAME, check.JUDGE_PROMPT, d, reasons="all")
    assert calls[3:] == [None]


def test_the_judge_shared_among_tasks_asks_each_question_once(tmp_path, monkeypatch):
    store = LocalStore(tmp_path / "store")
    _job(store, "cccccccccccccccc")
    calls = []

    def ask_as(task):
        # every task has its own machine, so its own cache
        monkeypatch.setattr(tester, "OUT", tmp_path / f"tester{task}")
        monkeypatch.setattr(tester, "CACHE", tmp_path / f"tester{task}" / "answers.jsonl")
        judge = _judge("SAME\nsame requirement")
        monkeypatch.setattr(tester, "_chat", lambda url, m, n, stop=None: (
            calls.append((task, m[-1]["content"])), judge(url, m, n, stop))[1])

    for task in (1, 2):
        ask_as(task)
        check.share("cccccccccccccccc", task, 3, "http://judge", store)
    ask_as(0)
    check.share("cccccccccccccccc", 0, 3, "http://judge", store)
    # each question asked by one task only, and every task asked some
    by_question: dict[str, set] = {}
    for task, q in calls:
        by_question.setdefault(q, set()).add(task)
    assert all(len(t) == 1 for t in by_question.values()) and {t for t, _ in calls} == {0, 1, 2}
    assert check.gather("cccccccccccccccc", 3, 0.0, store) == 2
    before = len(calls)
    ref = {"rates": {"group": {"answered": 150, "share": 0.1}, "topic": {"answered": 100, "share": 0.1}}}
    out = check.check("cccccccccccccccc", store, judge_url="http://judge", reference=ref)
    assert len(calls) == before                           # every question already answered by a task
    assert out["overall"] == "green" and out["canaries"]["missed"] == 0


def test_a_base_job_is_processed_and_nothing_else(tmp_path, monkeypatch):
    # the postings a dictionary is built from (2026-12-09): no check, no run on the site
    from karimi_normalise import dashboard
    from karimi_normalise import job as jobmod

    store = LocalStore(tmp_path)
    monkeypatch.delenv("KARIMI_RUN_CHECK", raising=False)
    for job, base in (("aaaaaaaaaaaaaaab", True), ("aaaaaaaaaaaaaaac", False)):
        write_json(store, jf(job, "status.json"), {"job": job, "state": "done", "base": base,
                                                   "finished": _ago(1), "postings_total": 3})
        jobmod.after(job, store)
    assert not store.exists(jf("aaaaaaaaaaaaaaab", "check.json"))      # the base: no check
    assert store.exists(jf("aaaaaaaaaaaaaaac", "check.json"))          # a run: checked as always
    assert [r["job"] for r in dashboard._pending(store, set())] == ["aaaaaaaaaaaaaaac"]


def test_judge_that_agrees_keeps_it_green(tmp_path, monkeypatch):
    store = LocalStore(tmp_path)
    monkeypatch.setattr(tester, "OUT", tmp_path / "tester")
    monkeypatch.setattr(tester, "CACHE", tmp_path / "tester" / "answers.jsonl")
    monkeypatch.setattr(tester, "_chat", _judge("SAME\nsame requirement"))
    _job(store, "bbbbbbbbbbbbbbbb")
    ref = {"rates": {"group": {"answered": 150, "share": 0.1}, "topic": {"answered": 100, "share": 0.1}}}
    out = check.check("bbbbbbbbbbbbbbbb", store, judge_url="http://judge", reference=ref)
    assert out["overall"] == "green" and out["findings"] == []
    assert out["canaries"]["missed"] == 0 and out["canaries"]["pairs"] == len(check.CANARIES)


@pytest.mark.parametrize("reply", ["SAME\nsame", "DIFFERENT\nnot the same", "I cannot answer that"])
def test_judge_that_misses_the_planted_pairs_is_not_read(tmp_path, monkeypatch, capsys, reply):
    # A judge saying one word to everything, or nothing usable, would keep a run
    # green (all SAME) or make it red (all DIFFERENT) on its own say-so.
    store = LocalStore(tmp_path)
    monkeypatch.setattr(tester, "OUT", tmp_path / "tester")
    monkeypatch.setattr(tester, "CACHE", tmp_path / "tester" / "answers.jsonl")
    monkeypatch.setattr(tester, "_chat", lambda url, m, n, stop=None: _cut(reply, stop))
    _job(store, "ffffffffffffffff")
    ref = {"rates": {"group": {"answered": 150, "share": 0.1}, "topic": {"answered": 100, "share": 0.1}}}
    out = check.check("ffffffffffffffff", store, judge_url="http://judge", reference=ref)
    assert out["overall"] == "yellow"
    assert {f["code"] for f in out["findings"]} == {"judge:canaries"}
    assert not store.exists("reviews/ffffffffffffffff/judge.json")     # an untrusted judge is not measured
    assert {v["light"] for v in out["judge"].values()} == {"grey"}
    assert out["canaries"]["missed"] > check.CANARY_MAX_MISSES
    logged = [json.loads(x) for x in capsys.readouterr().out.splitlines() if x.startswith("{")]
    assert {"severity": "ERROR", "event": "karimi_judge_untrusted"}.items() <= logged[-1].items()
    last = json.loads(store.read_text(check.HISTORY).splitlines()[-1])
    assert last["canaries_missed"] == out["canaries"]["missed"]


def test_each_run_carries_its_detail_and_no_text(tmp_path, monkeypatch):
    from karimi_normalise import dashboard

    store = LocalStore(tmp_path)
    monkeypatch.setattr(tester, "OUT", tmp_path / "tester")
    monkeypatch.setattr(tester, "CACHE", tmp_path / "tester" / "answers.jsonl")
    monkeypatch.setattr(tester, "_chat", _judge("DIFFERENT\nnot the same thing"))
    _job(store, "aaaaaaaaaaaaaaaa", light="yellow")
    ref = {"rates": {"group": {"answered": 150, "share": 0.1}, "topic": {"answered": 100, "share": 0.1}}}
    check.check("aaaaaaaaaaaaaaaa", store, judge_url="http://judge", reference=ref)
    run = dashboard.aggregate(store, None, "0.1.0")["runs"][0]
    assert run["signals"]["share_nuovo"] == {"value": 0.3, "normal_range": [0.1, 0.25], "light": "yellow",
                                             "family": "novelty", "unusual": True, "side": None}
    assert run["error_estimate"]["light"] == "red" and run["novelty"][0]["code"] == "novelty:share_nuovo"
    assert run["judge_detail"]["group"]["flagged"] == 15 and run["canaries"]["missed"] == 0
    assert run["to_check"] == {"requirements_nuovo": 1}
    assert {r["error"] for r in run["errors"]["rows"]} <= {"wrong_group", "wrong_topic"}
    assert all(r["error_text"] and r["cause_text"] for r in run["errors"]["rows"])
    assert "area" not in json.dumps(run)                      # no requirement reaches the site

    # A run checked before the detail reached the history: rebuilt from its files.
    line = json.loads(store.read_text(check.HISTORY))
    store.write_text(check.HISTORY, json.dumps({k: v for k, v in line.items() if k not in dashboard._DETAIL}) + "\n")
    old = dashboard.aggregate(store, None, "0.1.0")["runs"][0]
    assert {k: old[k] for k in dashboard._DETAIL} == {k: run[k] for k in dashboard._DETAIL}


def test_a_run_too_small_to_read_is_not_red_for_its_signals(tmp_path):
    # 2026-11-13: the one-posting test of 11/11 went red on one one-word requirement in nine.
    from karimi_normalise import dashboard

    store = LocalStore(tmp_path)
    sig = {"value": 0.11, "normal_range": [0.0, 0.07], "light": "red"}
    line = {"job": "41a172c6ea052afc", "state": "done", "overall": "red", "postings": 1,
            "lights": {"share_one_word": "red"}, "signals": {"share_one_word": sig},
            "findings": [{"level": "signals", "light": "red", "code": "signal:share_one_word", "what": None}]}
    judged = {**line, "job": "b" * 16,
              "findings": line["findings"] + [{"level": "judge", "light": "yellow", "code": "judge:group"}]}
    big = {**line, "job": "c" * 16, "postings": 30}
    store.write_text(check.HISTORY, "".join(json.dumps(x) + "\n" for x in (line, judged, big)))
    out = dashboard.aggregate(store, None, "0.1.0")
    small, judged, big = out["runs"][::-1]
    assert small["overall"] == "green" and small["signals"]["share_one_word"]["light"] == "grey"
    assert judged["overall"] == "yellow"                       # the judge still counts
    # a run of size keeps its light, read by the colour rule of 2026-11-16: a shape is at most yellow
    assert big["overall"] == "yellow" and big["colour_reread"]
    assert out["signals"]["share_one_word"] == {"green": 0, "yellow": 1, "red": 0}


def test_an_old_run_red_for_new_adverts_alone_is_read_again(tmp_path):
    # batch 2 of 2026-11-16: red on dictionary coverage while its judge was green
    from karimi_normalise import dashboard

    store = LocalStore(tmp_path)
    sig = {"value": 0.18, "normal_range": [0.12, 0.14], "light": "red"}
    line = {"job": "d" * 16, "state": "done", "overall": "red", "postings": 1000,
            "lights": {"share_nuovo": "red", "share_one_word": "green"},
            "signals": {"share_nuovo": sig, "share_one_word": {**sig, "light": "green"}},
            "findings": [{"level": "signals", "light": "red", "code": "signal:share_nuovo", "what": None}]}
    store.write_text(check.HISTORY, json.dumps(line) + "\n")
    out = dashboard.aggregate(store, None, "0.1.0")
    run = out["runs"][0]
    assert run["overall"] == "green" and run["findings"] == [] and run["lights"]["share_nuovo"] == "info"
    assert out["novelty"]["share_nuovo"] == {"usual": 0, "high": 1, "low": 0}
    assert "share_nuovo" not in out["signals"]


@pytest.mark.parametrize("r, flag", [
    ({"atom": "A Bachelor’s Computer Science", "space": "", "core": "Bachelor’s Computer Science"},
     "degree_not_read"),
    ({"atom": "Bac+5 Diploma in Data", "space": "", "core": "Bac+5 Diploma in Data"}, "degree_not_read"),
    ({"atom": "Master's degree in Kafka", "space": "education", "core": "Master in English"}, "degree_field_odd"),
    ({"atom": "x", "space": "education", "core": "Bachelor in Master in Informatica"}, "degree_field_odd"),
    ({"atom": "x", "space": "education", "core": "Degree in IT with experience"}, "degree_field_odd"),
    ({"atom": "Master data management", "space": "", "core": "Master data management"}, None),
    ({"atom": "Master’s degree in Physics", "space": "education", "core": "Master in Physics"}, None),
    ({"atom": "Degree in Education", "space": "education", "core": "Degree in Education"}, None),
    # what rules 0.4.1 did with the first batch of new postings (2026-11-15)
    ({"atom": "BA/BS Degree in STEM", "space": "", "core": "BA/BS Degree in STEM"}, "degree_not_read"),
    ({"atom": "B.E. in Mechatronics", "space": "", "core": "B.E. in Mechatronics"}, "degree_not_read"),
    ({"atom": "HBO", "space": "", "core": "HBO"}, "degree_not_read"),
    ({"atom": "Relevant bachelor's Machine Learning", "space": "", "core": "bachelor's Machine Learning"},
     "degree_not_read"),
    ({"atom": "x", "space": "education", "core": "Bachelor in or relevant experience"}, "degree_field_odd"),
    ({"atom": "MS Office", "space": "", "core": "Microsoft Office"}, None),
    ({"atom": "Experience with BS 7799", "space": "", "core": "BS 7799"}, None),
])
def test_the_inspector_finds_degrees_read_wrong(r, flag):
    assert errors.degree_flag(r) == flag


def test_the_inspector_reaches_the_run_and_the_log(tmp_path):
    from karimi_normalise import dashboard

    store = LocalStore(tmp_path)
    _job(store, "dddddddddddddddd")
    check.check("dddddddddddddddd", store)
    out = dashboard.aggregate(store, None, "0.1.0")
    run = out["runs"][0]
    assert run["inspector"]["of"]["requirements"] >= 1 and "degree_suspects" not in run
    log = out["agents"]["inspector"]
    assert log["runs"] == 1 and log["entries"][0]["job"] == "dddddddddddddddd"
    assert {d["key"] for d in log["detectors"]} == set(errors.INSPECTOR_DETECTORS)
    assert log["catalogue"] and "archivist" not in out["agents"]


def test_a_run_shows_before_its_check(tmp_path):
    from karimi_normalise import dashboard

    store = LocalStore(tmp_path)
    _job(store, "9999999999999999")
    write_json(store, jf("8888888888888888", "status.json"),          # never finished, a week ago
               {"job": "8", "state": "running", "updated": _ago(7 * 24 * 60)})
    runs = dashboard.aggregate(store, None, "0.1.0")["runs"]
    assert [(r["job"], r["pending"], r["postings"]) for r in runs] == [("9999999999999999", True, 30)]
    check.check("9999999999999999", store)
    runs = dashboard.aggregate(store, None, "0.1.0")["runs"]
    assert [r["job"] for r in runs] == ["9999999999999999"] and not runs[0].get("pending")


def test_canaries_reach_the_model():
    # A planted pair the code answers (`tester.by_code`) tests nothing about the model.
    d = check.canary_pairs()
    groups = {tester.group(k, a, b) for k, a, b in zip(d.kind, d.a, d.b)}
    assert not groups & {"spelling", "different_names", "developer_engineer"}
    assert d.answer.any() and (~d.answer).any()


def test_failed_run_is_red_and_drift_needs_three_in_a_row(tmp_path):
    store = LocalStore(tmp_path)
    write_json(store, jf("cccccccccccccccc", "status.json"), {"job": "c", "state": "failed", "error": "boom"})
    assert check.check("cccccccccccccccc", store)["overall"] == "red"
    codes = []
    for i, job in enumerate(["1111111111111111", "2222222222222222", "3333333333333333"]):
        _job(store, job, light="yellow")
        codes.append({f["code"] for f in check.check(job, store)["findings"]})
    assert "drift:share_nuovo" not in codes[1] and "drift:share_nuovo" in codes[2]
    # the history holds no requirement text (a sentinel: `x` matched the key `explorer`)
    assert all("QQZTEXT" not in line and "areaa" not in line for line in store.read_text(check.HISTORY).splitlines())


def test_sweep_marks_the_silent_run_dead(tmp_path):
    store = LocalStore(tmp_path)
    write_json(store, jf("dddddddddddddddd", "status.json"),
               {"job": "d", "state": "running", "updated": _ago(check.STALE_MINUTES + 1)})
    _job(store, "eeeeeeeeeeeeeeee")
    assert check.sweep(store) == ["dddddddddddddddd"]
    s = json.loads(store.read_text(jf("dddddddddddddddd", "status.json")))
    assert s["state"] == "failed" and "no progress" in s["error"]
    assert store.exists(jf("dddddddddddddddd", "check.json"))


def test_shipped_guide_is_the_labellers_guide():
    v = ROOT / "New project" / "validation" / "PAIRS_GUIDE.md"
    if not v.exists():
        pytest.skip("no validation folder on this machine")
    assert tester.GUIDE.read_text(encoding="utf-8") == v.read_text(encoding="utf-8")
