"""Rules 0.4.16: the user's review of batch 13 (2026-12-01), 17 of 100 items wrong.

    python -m pytest tests/test_rules_0416.py

One rule per kind, each with a control that must not move. Not handled: [7]
`a master's degree in the above`, whose field is in another item of the posting.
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
    # traits in a list under one kind-word, each its own: [5], [77], [83]
    ("Structured, analytical and solution-oriented working methods", ["Structured working methods", "analytical skills", "Solution oriented"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("Technical and analytical thinking ability", ["Technical thinking", "analytical skills"]),
    ("Excellent analytical and creative problem-solving skills.", ["analytical skills", "problem solving"]),
    ("Analytical and problem-solving skills", ["analytical skills", "problem solving"]),
    ("Structured and project-based work", ["Structured and project-based work"]),
    # a soft skill and where it is applied: [21]; not when the context names something
    ("Strong attention to detail with incident records and documentation", ["Detail oriented"]),
    # names in a slash chain, and asks of several words between slashes: [91], [93]
    ("Familiar with Spring Boot/Cloud, MQTT/HTTPS/TLS, and MySQL/MongoDB/Redis",
     ["Spring Boot", "Spring Cloud", "MQTT", "HTTPS", "TLS", "MySQL", "MongoDB", "Redis"]),
    ("Proficiency in at least one programming language/test case management/issue tracking software",
     ["programming language", "test case management", "issue tracking software"]),
    ("CI/CD pipelines", ["CI/CD"]),
    ("PL/SQL", ["PL/SQL"]),
    ("TCP/IP networking", ["TCP/IP networking"]),
    ("Experience with HTML/CSS", ["HTML/CSS"]),
    # qualities in front of one noun are that noun: [94]
    ("Experience in large, heterogeneous and distributed ICT infrastructures as well as strong engineering skills",
     ["ICT infrastructures", "engineering"]),
    ("Experience with Python, Java and Go", ["Python", "Java", "Go"]),
    ("Experience in large-scale distributed systems", ["distributed systems"]),
    # the aspects of one named product are that product: [96]
    ("Strong understanding of SharePoint Online architecture, governance, permissions, security, sharing, "
     "storage, search, and lifecycle management", ["SharePoint"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("Knowledge of SAP modules (FI, CO, MM)", ["SAP", "FI", "CO", "MM"]),
    # a generic part after a named one is its setting: [9]
    ("Knowledge in the Windows client environment and in the common client operating systems",
     ["Windows client environment"]),
    # a fixed term is one: [12]
    ("Object-oriented programming", ["Object-oriented programming"]),
    ("Object-oriented design", ["Object-oriented design"]),
    # `track record` is a frame, and `their` points back: [13]
    ("Consistent track record of successful data projects delivered and managing their lifecycle.",
     ["data projects", "managing data projects lifecycle"]),
    ("Track record of delivering projects on time", ["delivering projects on time"]),
    # verbs with a generic object, one each: [19]
    ("Ability to identify and address build friction", ["identify build friction", "address build friction"]),
    ("Ability to design and implement data pipelines", ["design data pipelines", "implement data pipelines"]),
    # a role word written once belongs to every item: [40]
    ("5+ years of work experience as software, ML or AI engineer",
     ["Software engineering", "ML engineering", "AI engineering"]),
    ("5+ years of experience as a data engineer or data scientist", ["Data engineering", "Data science"]),
    # where the job is going, and AI tools: [62], [80]
    ("High curiosity about the evolution of the profession and the tools IA", ["Career ambition", "AI tools"]),
    ("An AI-first mindset: you use AI tools daily and active in your work", ["AI tools"]),
    # `Well-versed in` is a frame: [64]
    ("Well-versed in SQL and relational database design", ["SQL", "relational database design"]),
])
def test_review_of_batch_13(item, keys):
    assert _keys(item) == keys


def test_where_a_soft_skill_is_applied_goes_aside():
    assert _rows("Strong attention to detail with incident records and documentation") == [
        ("Detail oriented", "with incident records and documentation")]


def test_a_generic_setting_goes_aside():
    assert _rows("Knowledge in the Windows client environment and in the common client operating systems") == [
        ("Windows client environment", "common client operating systems")]


def test_and_or_is_never_a_list_of_slashes():
    keys = _keys("Experience in data engineering and/or data science")
    assert not any(k.lower().startswith("or ") for k in keys)
