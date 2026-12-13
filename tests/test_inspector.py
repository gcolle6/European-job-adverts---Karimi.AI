"""The inspector agent: its detectors (added 2026-11-16 and after) and its catalogue,
one agent since 2026-12-13 (it was two: the inspector and the archivist).

    python -m pytest tests/test_inspector.py

Detector cases are batch 1 as the API returned it under rules 0.4.1, the
development batch; each has its control.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise import errors, inspector  # noqa: E402


def _r(**kw):
    return {"item": kw.get("atom", ""), "translated": False, "space": "", "core": "", **kw}


@pytest.mark.parametrize("r, flag", [
    (_r(atom="Desirable experience in design", core="Desirable"), "optional_head"),
    (_r(atom="Advantageous knowledge of English", core="Advantageous"), "optional_head"),
    (_r(atom="A plus: experience with Go", core="plus: experience with Go"), "optional_head"),
    (_r(atom="Experience with Go is a plus", core="Go is a plus"), "optional_tail"),
    (_r(atom="English in B2 preferred", core="English in B2 preferred"), "optional_tail"),
    # controls: the marker gone, or a word that only looks like one
    (_r(atom="Preferably Python", core="Python"), None),
    (_r(atom="Experience with Go is a plus", core="Go"), None),
    (_r(atom="Preferred Shares accounting", core="Preferred Shares accounting"), None),
    (_r(atom="Plus500 trading platform", core="Plus500 trading platform"), None),
])
def test_how_much_it_is_wanted_left_in_the_requirement(r, flag):
    assert errors.optional_flag(r) == flag


@pytest.mark.parametrize("r, flag", [
    (_r(atom="深入理解大模型原理"), "untranslated"),
    (_r(atom="sklandi lietuvių ir gera anglų kalba"), "untranslated"),
    (_r(atom="Título en Ingeniería Civil"), "untranslated"),             # not the translator's letters
    (_r(atom="Wykształcenie wyższe w zakresie takim jak Informatyka", translated=True), "translation_failed"),
    # controls: English, a name with an accent, a translated item that came out English
    (_r(atom="Strong knowledge of SQL"), None),
    (_r(atom="Work on site in Łódź"), None),
    (_r(atom="Fluent English", item="Biegły angielski", translated=True), None),
])
def test_a_requirement_left_in_another_language(r, flag):
    assert errors.translation_flag(r) == flag


# the kinds the explorer found on batch 1 (Gemini, 2026-11-16), with controls
@pytest.mark.parametrize("r, flag", [
    # a marker the rules know is not `unknown` (since 0.4.3 they know every one batches 1 and 2 showed)
    (_r(atom="Kafka is considered an asset", core="Kafka is considered an asset"), None),
    (_r(atom="CISSP or CISM certification required", core="CISSP or CISM certification required"), "required_left"),
    (_r(atom="CV in English is a must", core="CV in English is a must"), "required_left"),
    (_r(atom="3+ years as a Data Engineer or similar role", core="Data Engineer or similar role"), "or_similar_left"),
    (_r(atom="LangChain Intermediate", core="LangChain Intermediate"), "level_left"),
    (_r(atom="Python Advanced", core="Python Advanced"), "level_left"),
    # controls
    (_r(atom="Willingness to travel up to 50% when required", core="travel up to 50% when required"), None),
    (_r(atom="Familiarity with C Sharp and Visual Basic", core="C Sharp and Visual Basic"), None),
    (_r(atom="Customer Journey Expert", core="Customer Journey Expert"), None),
    (_r(atom="Advanced analytics", core="Advanced analytics"), None),
    (_r(atom="Experience with Go is a plus", core="Go is a plus"), None),          # optional_tail's, not this
])
def test_a_word_that_adds_nothing_left_in_the_requirement(r, flag):
    assert errors.word_kept_flag(r) == flag


def test_markers_the_rules_learnt_are_a_known_kind_now():
    # batch 1's `also welcome` and `is an added advantage` were unknown to the
    # rules; since 0.4.3 they are taken off, so left in a core they are `optional_tail`
    for core in ("building web services in Go also welcome", "Additional training in safety is an added advantage",
                 "SAP Advantage", "Green Belt appreciated"):
        r = _r(atom=core, core=core)
        assert errors.word_kept_flag(r) is None and errors.optional_flag(r) == "optional_tail", core


def test_higher_education_is_a_degree_the_rules_miss():
    r = _r(atom="Higher Education (Electric Engineering, Automation Engineering)", core="Higher Education")
    assert errors.inspector_flag(r) == "degree_higher_education"
    assert errors.inspector_flag({**r, "space": "education"}) is None


def test_every_detector_has_its_catalogue_entry():
    known = inspector.by_detector()
    assert set(errors.INSPECTOR_DETECTORS) <= set(known)
    for e in inspector.catalogue():
        assert e["status"] in ("open", "resolved") and e["title"] and e["cause"]
        assert e["status"] == "open" or e["resolved_in"], e["id"]
        if e.get("guard"):
            assert (ROOT / e["guard"].split("::")[0]).exists(), e["guard"]


ENTRIES = [
    {"id": "fixed", "title": "t", "cause": "c", "status": "resolved", "resolved_in": "0.4.2",
     "detector": "fixed", "residual": {"rate": 0.001}},
    {"id": "open", "title": "t", "cause": "c", "status": "open", "resolved_in": None, "detector": "open",
     "rule_files": ["karimi/atomise.py"], "fix_hint": "do this"},
]


def _inspected(rows):
    return {"of": {"requirements": 1000},
            "rows": [{"stage": "s", "object": "requirement", "error": "e", "cause": c, "count": n} for c, n in rows],
            "examples": [{"cause": c, "cases": [{"item": "QQZ", "atom": "QQZ", "core": "QQZ", "key": "QQZ"}]}
                         for c, _ in rows]}


def test_a_known_kind_is_read_by_the_rules_that_made_the_run():
    rv = inspector.review(_inspected([("fixed", 4)]), "0.4.1", entries=ENTRIES)
    assert rv["found"][0]["verdict"] == "fixed_later" and not rv["findings"]
    rv = inspector.review(_inspected([("fixed", 2)]), "0.4.2", entries=ENTRIES)
    assert rv["found"][0]["verdict"] == "residual"
    rv = inspector.review(_inspected([("fixed", 9)]), "0.4.2", entries=ENTRIES)    # 0.9% > 3 x 0.1%
    assert rv["found"][0]["verdict"] == "recurs" and rv["findings"][0]["light"] == "yellow"
    assert rv["proposals"][0]["id"] == "fixed"


def test_the_inspector_proposes_and_never_publishes_text():
    rv = inspector.review(_inspected([("open", 3), ("nobody_named_it", 1)]), "0.4.2", "job1", entries=ENTRIES)
    assert [f["verdict"] for f in rv["found"]] == ["open", "unknown"]
    draft = rv["proposals"][0]["draft"]
    assert "karimi/atomise.py" in draft and "do this" in draft and "('QQZ', [...])" in draft
    pub = inspector.public(rv)
    assert pub["proposals"] == ["open"] and "QQZ" not in str(pub["found"])


def test_each_kind_is_written_once_in_the_catalogue():
    # the detectors' stage, error and phrase come from the catalogue; nothing in
    # errors.py restates them, and every detector has its own entry
    raw = json.loads(inspector.CATALOGUE.read_text(encoding="utf-8"))
    assert list(errors.INSPECTOR_DETECTORS) == list(raw["detectors"])
    ids = {e["id"] for e in raw["entries"]}
    for k, d in raw["detectors"].items():
        assert errors.INSPECTOR_DETECTORS[k] == (d["stage"], d["error"])
        assert errors.CAUSES[k] == d["phrase"] and k in ids, k
        assert d["error"] in errors.ERRORS[(d["stage"], "requirement")], k


def test_a_detector_reads_its_own_entry_not_the_last_one():
    entries = [{"id": "tail", "detector": "tail", "status": "open", "resolved_in": None},
               {"id": "tail_later", "detector": "tail", "status": "resolved", "resolved_in": "0.4.11"},
               {"id": "other_later", "detector": "other", "status": "resolved", "resolved_in": "0.4.9"},
               {"id": "other_last", "detector": "other", "status": "resolved", "resolved_in": "0.4.17"}]
    known = inspector.by_detector(entries)
    assert known["tail"]["id"] == "tail"                 # open, as written for it
    assert known["other"]["id"] == "other_later"         # no own entry: the first


def test_a_run_and_the_lines_from_before_the_merge_read_the_same():
    postings = [{"requirements": [
        {"item_idx": 0, "item": "BA/BS Degree in STEM", "atom": "BA/BS Degree in STEM", "space": "",
         "core": "BA/BS Degree in STEM", "key": "BA/BS Degree in STEM"},
        {"item_idx": 1, "item": "Python", "atom": "Python", "space": "", "core": "Python", "key": "Python"}]}]
    ins = inspector.run(postings, "0.4.20", "job1")
    assert ins["of"]["requirements"] == 2 and ins["rows"][0]["cause"] == "degree_not_read"
    assert ins["found"][0]["id"] == "degree_not_read" and ins["examples"]
    pub = inspector.public(ins)
    assert "BA/BS" not in str(pub) and inspector.public(pub) == pub
    assert inspector.stored({"inspector": pub}) == pub
    # a line of 2026-12-12: the counts under `degree_suspects`, the verdicts under `archivist`
    old = {"degree_suspects": {"agent": "inspector", "of": ins["of"], "rows": ins["rows"]},
           "archivist": {"agent": "archivist", "of": ins["of"], "proposals": [],
                         "found": [{k: f[k] for k in ("id", "count", "verdict")} for f in ins["found"]]}}
    assert inspector.stored(old) == pub
    assert inspector.stored({"degree_suspects": old["degree_suspects"]})["rows"] == pub["rows"]
    assert inspector.stored({}) is None
    s = inspector.summary([{"job": "a", **old}, {"job": "b", "inspector": pub}])
    assert s["runs"] == 2 and s["totals"]["degree_not_read"] == 2
    entry = next(e for e in s["catalogue"] if e["id"] == "degree_not_read")
    assert entry["seen"]["runs"] == 2 and entry["seen"]["last_job"] == "b"
    card = next(d for d in s["detectors"] if d["key"] == "degree_not_read")
    assert card["resolved_in"] == "0.4.4" and card["kinds"] >= 2 and card["last_fixed_in"]


def test_each_detector_is_measured_against_a_review():
    reqs = [{"item_idx": 0, "item": "BA/BS Degree in STEM", "atom": "BA/BS Degree in STEM", "space": "",
             "core": "BA/BS Degree in STEM", "key": "k1"},
            {"item_idx": 1, "item": "Python", "atom": "Python", "space": "", "core": "Python", "key": "k2"}]
    postings = [{"id": 7, "requirements": reqs}, {"id": 7, "requirements": reqs}]   # sent twice: counted once
    sample = [{"n": 1, "posting": 7, "item_idx": 0}, {"n": 2, "posting": 7, "item_idx": 1},
              {"n": 3, "posting": 7, "item_idx": 1}]
    m = inspector.measure(postings, sample, {1: "incorrect", 2: "incorrect", 3: "correct"})
    assert (m["labelled"], m["wrong"], m["requirements"], m["found_any"]) == (3, 2, 2, 1)
    row = m["detectors"][0]
    assert row == {"detector": "degree_not_read", "fired": 1, "right": 1, "precision": 1.0, "recall": 0.5,
                   "volume": 1}
