"""Rules 0.4.15: the user's review of batch 12 (2026-11-30), 6 of 100 items wrong.

    python -m pytest tests/test_rules_0415.py

One rule per kind, each with a control that must not move.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import atomise as atom, config, normalise_req, pos  # noqa: E402


def _rows(item: str) -> list[tuple[str, str]]:
    config.SPLIT_REPAIRS, config.SPLIT_POS = True, True
    pos.prime([item])
    atoms, _ = atom.route(item)
    norms = [normalise_req.normalise_requirement(a, True) for a in atoms]
    keep = normalise_req.keep_once(norms)
    out = []
    for n, k in zip(norms, keep):
        if k:
            d = normalise_req.decompose(n)
            out.append((d["key"], d.get("extra") or ""))
    return out


def _keys(item: str) -> list[str]:
    return [k for k, _ in _rows(item)]


@pytest.mark.parametrize("item,keys", [
    # [27] two traits under one kind-word, as `Independent and analytical approach to work`
    ("solution-oriented and determined approach", ["Solution oriented", "Determination"]),
    ("Independent and analytical approach to work", ["autonomy", "analytical skills"]),
    ("Structured and project-based work", ["Structured and project-based work"]),
    # [33] team spirit is teamwork, also when a list of areas follows
    ("Excellent team spirit and ease in working with IT and trade partners", ["teamwork", "IT", "trade partners"]),
    ("Strong team spirit and communication skills", ["teamwork", "communication"]),
    ("Interpersonal skills and ease working with Business, IT, Security", ["interpersonal", "Business", "IT", "Security"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    # [78] praise in a row is one run; the field said again in the object adds nothing; one per verb
    ("Strong, proven frontend expertise in architecting and building complex frontend applications",
     ["architecting complex frontend applications", "building complex frontend applications"]),
    # [85] current studies are a student in each field
    ("Current studies at a university/university of applied sciences in mathematics, physics, computer science "
     "or business administration",
     ["education: Student in mathematics", "education: Student in physics", "education: Student in computer science",
      "education: Student in business administration"]),
    # [91] what the language is for says nothing a count can use
    ("English business written and spoken to exchange with suppliers", ["language: English"]),
    ("Fluent German to communicate with customers in DACH", ["language: German"]),
    # controls
    ("Experience with Jira and Confluence", ["Jira", "Confluence"]),
    ("Experience working with IT and business stakeholders", ["IT", "business stakeholders"]),
])
def test_keys_of_batch_12(item, keys):
    assert _keys(item) == keys


def test_kinds_of_a_practice_in_a_named_tool_are_the_tool():
    # [54] the user: all related to ServiceNow, so one requirement
    assert _rows("Experience in incident, problem, change, request, and knowledge management using ServiceNow") == [
        ("ServiceNow", "incident, problem, change, request, and knowledge management")]


def test_team_spirit_keeps_its_spirit():
    assert normalise_req.trait_group("Excellent team spirit") == "teamwork"
    assert normalise_req.trait_group("Proactive attitude") == "Proactive"
