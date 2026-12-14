"""Rules 0.4.21: the curator agent's joins a person kept, written as rules (the user, 2026-12-14).

    python -m pytest tests/test_rules_0421.py

The curator agent joined, after each run, a spelling the run left unplaced to a requirement
the dictionary knew; the judge confirmed nearly every join, wrong ones too. The agent was
removed and its 33 standing joins read by a person (`New project/curator_aliases_review.py`):
27 kept, 2 dropped, 4 left out unconfirmed. Of the 27, the rules of 0.4.20 already made 11;
the other 16 are `normalise_req.CURATOR_JOINS`. What a join takes off goes to `extra`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import normalise_req  # noqa: E402


@pytest.mark.parametrize("text, core, extra", [
    ("Java 11+", "Java", "11+"),
    ("Java 24+", "Java", "24+"),
    ("Python 3+", "Python", "3+"),
    ("Experience with React 18", "React", "18"),
    ("React 19", "React", "19"),
    ("MySQL 8", "MySQL", "8"),
    ("OpenShift 4", "OpenShift", "4"),
    ("Oracle 12.1", "Oracle", "12.1"),
    ("Spring 6.x", "Spring Framework", "6.x"),        # `Spring` is written `Spring Framework` by the rules
    ("SuiteScript 2.x", "SuiteScript", "2.x"),
    ("TypeScript 5", "TypeScript", "5"),
    ("Wi-Fi 5", "Wi-Fi", "5"),
    ("data/AI services", "data/AI", "services"),
    ("eCommerce environment", "eCommerce", "environment"),
    ("gRPC services", "gRPC", "services"),
    ("LLM platforms", "LLMs", "platforms"),           # `LLM` is then `LLMs`, as every LLM is
])
def test_the_kept_joins_are_rules(text, core, extra):
    d = normalise_req.decompose(text)
    assert d["core"] == core and extra in d["extra"].split()


@pytest.mark.parametrize("text, core", [
    # a closed list: a version not read by a person stays as written
    ("Java 17", "Java 17"),
    ("ISO 27001", "ISO 27001"),
    ("Microsoft 365", "Microsoft 365"),
    ("SOC 2", "SOC 2"),
    # the joins the person did not keep are not made
    ("Communicative English (B2+)", None),
    ("directory services", "directory services"),
])
def test_what_was_not_kept_is_not_joined(text, core):
    d = normalise_req.decompose(text)
    if core is None:
        assert d["core"] != "B2+"
    else:
        assert d["core"] == core


def test_the_joins_the_rules_already_made_still_hold():
    for text, core in [("Continuous Integration / Deployment (CI/CD)", "CI/CD"), ("Scaled Agile Framework (SAFe)", "SAFe"),
                       ("EDA tools", "EDA"), ("Java services", "Java"), ("Kubernetes platforms", "Kubernetes"),
                       ("OpenAI tools", "OpenAI"), ("M365 platforms", "Microsoft 365")]:
        assert normalise_req.decompose(text)["core"] == core, text
