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


def _fam_row(i: int, topics: list[str], fam: str, company: str = "", items: list[str] | None = None) -> dict:
    """A stored advert of a family: a company hash, or none and a list of requirements as its source."""
    return {"k": explore.advert_key(f"{fam}-{i}"), "c": f"c-{company}" if company else "",
            "t": explore.template_key(items if items is not None else [f"item {i}"]), "fam": fam,
            "country": "France", "sen": "Senior", "role": "Consultant", "src": "export", "rv": "0.4.20",
            "r": [[t, t, "", "experience", t.title(), "", ""] for t in topics]}


def test_a_family_is_a_key_or_a_name_and_none_is_software():
    assert explore.family_key(None) == explore.family_key("") == "software-and-data"
    assert explore.family_key("Strategy and consulting") == "strategy-and-consulting"
    assert explore.family_key(" strategy-AND-consulting ") == "strategy-and-consulting"
    assert explore.family_key("Sales") is None                    # unknown: never counted as another
    # the same list in another order, case or spacing is the same source; another list is not
    assert explore.template_key(["Excel", "fluent  English"]) == explore.template_key(["fluent english", "EXCEL"])
    assert explore.template_key("Excel\nFluent English") == explore.template_key(["Fluent English", "Excel"])
    assert explore.template_key(["Excel"]) != explore.template_key(["Excel", "PowerPoint"])
    assert explore.template_key([]) == explore.template_key(None) == ""


def test_european_countries_written_as_iso_codes_are_counted():
    rows = [{"k": "1", "country": "UA", "src": "job"}, {"k": "2", "country": "MK", "src": "job"},
            {"k": "3", "country": "TR", "src": "job"}, {"k": "4", "country": "Ukraine", "src": "job"}]
    assert [r["country"] for r in explore.in_europe(rows)] == ["Ukraine", "North Macedonia", "Ukraine"]


def test_where_no_company_is_named_the_list_of_requirements_is_the_source(tmp_path):
    store = LocalStore(tmp_path)
    # 40 strategy adverts asking `excel`, no company: as ONE list posted 40 times they are one
    # source and stay out; `powerpoint`, asked in 40 different lists, has 40 sources and is shown
    base = [_fam_row(i, ["excel"], "strategy-and-consulting", items=["Excel", "Same list"]) for i in range(40)]
    base += [_fam_row(100 + i, ["powerpoint"], "strategy-and-consulting") for i in range(40)]
    store.write_text(explore.BASE, "".join(json.dumps(r) + "\n" for r in base))
    explore.rebuild(store)
    ix = read_json(store, explore.INDEX)
    by = {r["name"]: r for r in ix["requirements"]}
    assert "Powerpoint" in by and "Excel" not in by
    rec = read_json(store, explore.REQUIREMENTS)[by["Powerpoint"]["id"]]
    assert (rec["companies"], rec["sources"]) == (0, 40)
    assert ix["source"]["companies_named"] == 0.0
    # one family alone: it is the default view, and the menu holds it only
    assert ix["family"] == "strategy-and-consulting"
    assert [f["key"] for f in ix["families"]] == ["strategy-and-consulting"]


def test_each_family_has_its_view_and_all_of_them_together(tmp_path):
    store = LocalStore(tmp_path)
    # `english`: 20 software adverts and 20 strategy ones, each under the floor of 30 alone,
    # over it together; `python` software only, `excel` strategy only
    base = [_fam_row(i, ["english", "python"], "software-and-data", company=str(i % 10)) for i in range(20)]
    base += [_fam_row(20 + i, ["python"], "software-and-data", company=str(i % 10)) for i in range(20)]
    base += [_fam_row(i, ["english", "excel"], "strategy-and-consulting") for i in range(20)]
    base += [_fam_row(20 + i, ["excel"], "strategy-and-consulting") for i in range(20)]
    # a row stored before families existed is software and data
    old = _fam_row(99, ["python"], "software-and-data", company="1")
    del old["fam"], old["t"]
    store.write_text(explore.BASE, "".join(json.dumps(r) + "\n" for r in base + [old]))
    built = explore.rebuild(store)
    ix = read_json(store, explore.INDEX)
    assert ix["family"] == "all"
    assert [(f["key"], f["ads"]) for f in ix["families"]] == [
        ("all", 81), ("software-and-data", 41), ("strategy-and-consulting", 40)]
    shown = {r["name"]: r["ads"] for r in ix["requirements"]}
    assert shown == {"English": 40, "Python": 41, "Excel": 40}
    views = {}
    for key in ("software-and-data", "strategy-and-consulting"):
        f_index, f_reqs = explore.family_files(key)
        views[key] = read_json(store, f_index)
        assert views[key]["family"] == key and views[key]["families"] == ix["families"]
        assert {r["family"] for r in read_json(store, f_reqs).values()} == {explore.FAMILIES[key]}
    assert {r["name"] for r in views["software-and-data"]["requirements"]} == {"Python"}
    assert {r["name"] for r in views["strategy-and-consulting"]["requirements"]} == {"Excel"}
    assert views["strategy-and-consulting"]["source"]["what"].startswith("Strategy and consulting job adverts")
    assert ix["source"]["what"].startswith("Software and data, and Strategy and consulting job adverts")
    assert [v["family"] for v in built["families"]] == ["all", "software-and-data", "strategy-and-consulting"]


def test_a_run_carries_its_family_and_an_unknown_one_stays_out(tmp_path):
    inputs = [{"id": "s1", "must_have": ["Excel"], "family": "Strategy and consulting", "country": "FR"},
              {"id": "s2", "must_have": ["Excel"], "family": "Sales", "country": "FR"},
              {"id": "s3", "must_have": ["Excel"], "country": "FR"}]
    results = [{"id": p["id"], "title": {"title_name": "Consultant"}, "requirements": [_r("excel")]}
               for p in inputs]
    rows, dropped = explore.run_rows(inputs, results, "job1")
    assert [(r["fam"], r["country"]) for r in rows] == [("strategy-and-consulting", "France"),
                                                        ("software-and-data", "France")]
    assert rows[0]["t"] == explore.template_key(["Excel"]) and rows[0]["c"] == ""
    assert dropped["unknown_family"] == 1


def test_the_sweep_can_rebuild_with_nothing_new(tmp_path):
    store = LocalStore(tmp_path)
    store.write_text(explore.BASE, "".join(json.dumps(_row(i, ["python"], "export")) + "\n" for i in range(40)))
    check.sweep(store)
    assert read_json(store, explore.BUILT) is None                 # nothing added: nothing rebuilt
    check.sweep(store, rebuild=True)
    assert read_json(store, explore.BUILT)["requirements"] == 1
