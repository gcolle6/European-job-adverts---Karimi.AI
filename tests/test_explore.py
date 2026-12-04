"""The explorer grows with the runs that pass, and only with what was read right.

    python -m pytest tests/test_explore.py

No model and no GCP: the store is a temporary folder, the judge is not asked
(categories come from the fixed rules or `Other`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise import check, explore  # noqa: E402
from karimi_normalise.store import LocalStore, jf, read_json, write_json  # noqa: E402

GOOD = {"canaries": {"trusted": True}, "findings": [],
        "novelty": [{"code": "novelty:share_nuovo", "side": "high", "what": "share_nuovo = 0.17"}],
        "error_estimate": {"share": 0.021, "light": "green"}}


def test_the_gate_lets_new_adverts_in_and_keeps_bad_reads_out():
    assert explore.gate(GOOD)[0]                                   # new requirements are not an error
    assert not explore.gate(None)[0]
    assert not explore.gate({**GOOD, "canaries": {"trusted": False}})[0]
    assert not explore.gate({"canaries": None, "findings": []})[0]   # no judge ran: nothing verified
    # an unusual split shape is a yellow to look at, not an error: it does not block (2026-11-16)
    shape = {"level": "signals", "light": "yellow", "code": "signal:requirements_per_item", "what": "x"}
    assert explore.gate({**GOOD, "findings": [shape]})[0]
    wrong = {"level": "errors", "light": "red", "code": "errors:estimated", "what": "about 7%"}
    assert not explore.gate({**GOOD, "findings": [wrong], "error_estimate": {"share": 0.07, "light": "red"}})[0]
    # a run checked before the estimate existed keeps the rule it was checked under
    old = {"canaries": {"trusted": True}, "findings": [
        {"level": "signals", "light": "red", "code": "signal:share_items_damaged", "what": "x"}]}
    assert not explore.gate(old)[0]
    assert not explore.gate({**old, "findings": [{"level": "judge", "light": "red", "code": "judge:group"}]})[0]


def _r(topic: str, **kw) -> dict:
    return {"req_topic": topic, "req_group": topic, "core": topic, "atom": topic, "route": "rules",
            "counted": True, "match": "known", "space": "", "head_group": "experience", **kw}


def test_only_requirements_read_right_are_kept():
    assert explore.keep(_r("python")) is None
    assert explore.keep(_r("python", route="single")) is None
    assert explore.keep(_r("written and verbal communication", route="llm")) is None   # kept whole, still one
    assert explore.keep(_r("python", route="damaged")) == "damaged"
    assert explore.keep(_r("python", counted=False)) == "not_counted"
    assert explore.keep(_r("", match="empty")) == "no_topic"
    assert explore.keep(_r("technologies")) == "generic"
    # a degree the inspector flags is not counted as a degree it is not
    assert explore.keep(_r("bachelor's degree preferred", atom="Bachelor's degree preferred")) == "degree_suspect"


def test_one_advert_counts_once_whatever_the_run():
    assert explore.advert_key("a1") == explore.advert_key("a1")
    assert explore.advert_key("a1") != explore.advert_key("a2")
    assert explore.advert_key(None, "T", ["x"]) == explore.advert_key("", "T", ["x"])
    rows = [{"k": "1", "src": "export"}, {"k": "1", "src": "job"}, {"k": "2", "src": "job"}]
    assert [r["src"] for r in explore.unique(rows)] == ["export", "job"]


def _row(i: int, topics: list[str], src: str, company: int | None = None) -> dict:
    return {"k": explore.advert_key(f"{src}-{i}"), "c": f"c{company if company is not None else i % 10}",
            "country": "Germany", "sen": "Senior", "role": "Data Engineer", "src": src, "rv": "0.4.1",
            "r": [[t, t, "", "experience", t.title(), "", ""] for t in topics]}


def _run(store, job: str, n: int, topic: str, check_out: dict, ids: str | None = None) -> None:
    ids = ids or job
    inputs = [{"id": f"{ids}-{i}", "title": "Data Engineer", "must_have": [f"Experience with {topic}"],
               "company": f"Co{i % 10}", "country": "DE", "seniority": "Senior"} for i in range(n)]
    results = [{"id": f"{ids}-{i}", "title": {"title_name": "Data Engineer", "rules_version": "0.4.1"},
                "requirements": [_r(topic, core=topic.title()), _r("x and y", route="damaged")]} for i in range(n)]
    store.write_text(jf(job, "input.jsonl"), "".join(json.dumps(p) + "\n" for p in inputs))
    store.write_text(jf(job, "results.jsonl"), "".join(json.dumps(r) + "\n" for r in results))
    write_json(store, jf(job, "check.json"), check_out)


def test_a_passing_run_adds_to_the_explorer_and_a_failing_one_does_not(tmp_path):
    store = LocalStore(tmp_path)
    base = [_row(i, ["python"], "export") for i in range(40)] + [_row(i, ["dbt"], "export2") for i in range(20)]
    store.write_text(explore.BASE, "".join(json.dumps(r) + "\n" for r in base))
    explore.rebuild(store)
    names = {r["name"] for r in read_json(store, explore.INDEX)["requirements"]}
    assert "Python" in names and "dbt" not in names          # dbt: 20 adverts, under the floor of 30 (B11: `dbt`)

    _run(store, "aaaaaaaaaaaaaaaa", 15, "dbt", GOOD, ids="dbt")
    d = explore.contribute(store, "aaaaaaaaaaaaaaaa")
    assert d["contributed"] and d["postings"] == 15 and d["dropped"]["damaged"] == 15
    explore.rebuild(store)
    ix = read_json(store, explore.INDEX)
    by = {r["name"]: r for r in ix["requirements"]}
    assert by["dbt"]["ads"] == 35                              # a new requirement, once enough adverts ask
    assert ix["source"]["from"] == {"export": 60, "runs": 15, "run_jobs": 1}
    assert "x and y" not in {r["name"].lower() for r in ix["requirements"]}

    # the same adverts sent again count once; a run the check failed adds nothing
    _run(store, "bbbbbbbbbbbbbbbb", 15, "dbt", GOOD, ids="dbt")
    explore.contribute(store, "bbbbbbbbbbbbbbbb")
    _run(store, "cccccccccccccccc", 40, "rust", {**GOOD, "canaries": {"trusted": False}})
    refused = explore.contribute(store, "cccccccccccccccc")
    assert not refused["contributed"] and "judge" in refused["why"]
    explore.rebuild(store)
    by = {r["name"]: r for r in read_json(store, explore.INDEX)["requirements"]}
    assert by["dbt"]["ads"] == 35 and "Rust" not in by
    built = read_json(store, explore.BUILT)
    assert [d["contributed"] for d in built["decisions"]] == [True, True, False]
    assert read_json(store, explore.REQUIREMENTS)[by["dbt"]["id"]]["roles"][0]["role"] == "Data Engineer"
    assert explore.summary(store)["requirements"] == len(by)


def test_nothing_of_the_advert_text_is_stored(tmp_path):
    store = LocalStore(tmp_path)
    _run(store, "dddddddddddddddd", 3, "kotlin", GOOD)
    explore.contribute(store, "dddddddddddddddd")
    text = store.read_text(f"{explore.RUNS}dddddddddddddddd.jsonl")
    assert "Experience with" not in text and "Co1" not in text and "dddddddddddddddd-1" not in text


def test_the_sweep_decides_runs_checked_before_the_explorer(tmp_path, monkeypatch):
    store = LocalStore(tmp_path)
    store.write_text(explore.BASE, "".join(json.dumps(_row(i, ["python"], "export")) + "\n" for i in range(40)))
    _run(store, "eeeeeeeeeeeeeeee", 5, "go", GOOD)
    write_json(store, jf("eeeeeeeeeeeeeeee", "status.json"), {"job": "eeeeeeeeeeeeeeee", "state": "done"})
    assert explore.pending(store) == ["eeeeeeeeeeeeeeee"]
    check.sweep(store)
    assert explore.pending(store) == []
    assert read_json(store, explore.BUILT)["from"]["runs"] == 5


def test_each_category_has_its_own_floor_and_its_tail_is_listed():
    # the floor is 0.4 of the category's median (half until 2026-12-04, the user's call after
    # the explorer's merges): a tall head with a long tail loses its tail
    tall = [27, 28, 29, 30, 31] + [80] * 10 + [900] * 5
    ads = {f"s{i}": ("Soft skills", n) for i, n in enumerate(tall)}
    # a flat category loses nothing (the user, 2026-12-01: all between 30 and 35 are not rare)
    ads |= {f"d{i}": ("Data & AI", 30 + i % 6) for i in range(20)}
    # a small category, Languages and Education have no floor at all
    ads |= {f"c{i}": ("Databases", n) for i, n in enumerate([31, 80, 900, 2000])}
    ads |= {f"l{i}": ("Languages", n) for i, n in enumerate([32] * 5 + [6000] * 20)}
    ads |= {f"e{i}": ("Education", n) for i, n in enumerate([31] * 5 + [900] * 20)}
    floors = explore.category_floors(ads)
    assert floors == {"Soft skills": 32, "Data & AI": 13}
    assert sum(n < floors["Soft skills"] for n in tall) == 5
    assert explore.contained("Practice of Python", [("Python", "Programming languages", 2800),
                                                    ("Practice", "Other", 10)]) == ("Python", "Programming languages")
    assert explore.contained("Linux OS", [("Linux", "Cloud & DevOps", 900)]) == ("Linux", "Cloud & DevOps")
    assert explore.contained("Python", [("Python", "Programming languages", 2800)]) is None   # itself is not inside
    assert explore.contained("C-level", [("C", "Programming languages", 400)]) is None    # too short to mean it


def test_the_index_hides_the_tail_and_lists_it(tmp_path):
    store = LocalStore(tmp_path)
    # twenty requirements of one category (`Other`, no judge): one under 0.4 of the median
    # (`practice of python`, the example until 2026-12-04, is now merged into Python)
    sizes = {"python": 80, **{f"tool{k}": 80 for k in range(18)}, "python tools": 31}
    base, i = [], 0
    for topic, n in sizes.items():
        base += [_row(i + k, [topic], "export") for k in range(n)]
        i += n
    store.write_text(explore.BASE, "".join(json.dumps(r) + "\n" for r in base))
    explore.rebuild(store)
    ix = read_json(store, explore.INDEX)
    shown = {r["name"] for r in ix["requirements"]}
    assert "Python Tools" not in shown and len(shown) == 19
    (t,) = ix["tail"]
    assert t["name"] == "Python Tools" and t["ads"] == 31 and t["floor"] == 32
    assert t["contains"]["name"] == "Python"
    assert ix["source"]["rules"]["tail_ratio"] == explore.TAIL_RATIO
    assert all(w["name"] != "Python Tools" for r in read_json(store, explore.REQUIREMENTS).values()
               for w in r["with"])


def test_the_sweep_can_rebuild_with_nothing_new(tmp_path):
    store = LocalStore(tmp_path)
    store.write_text(explore.BASE, "".join(json.dumps(_row(i, ["python"], "export")) + "\n" for i in range(40)))
    check.sweep(store)
    assert read_json(store, explore.BUILT) is None                 # nothing added: nothing rebuilt
    check.sweep(store, rebuild=True)
    assert read_json(store, explore.BUILT)["requirements"] == 1
