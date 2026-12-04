"""Rules 0.4.13: general rules for soft skills and degrees (2026-11-29).

    python -m pytest tests/test_rules_0413.py

One rule per kind instead of one per review row; measured out of sample on batch 11.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import atomise as atom, config, normalise_req, pos  # noqa: E402


def _keys(item: str) -> list[str]:
    config.SPLIT_REPAIRS, config.SPLIT_POS = True, True
    pos.prime([item])
    atoms, _ = atom.route(item)
    norms = [normalise_req.normalise_requirement(a, True) for a in atoms]
    keep = normalise_req.keep_once(norms)
    return [normalise_req.decompose(n)["key"] for n, k in zip(norms, keep) if k]


@pytest.mark.parametrize("core,group", [
    ("Exemplary communication skills", "communication"),
    ("communicative", "communication"),
    ("effective communicator", "communication"),
    ("Ownership mindset", "ownership"),
    ("Take ownership", "ownership"),
    ("Proactivity", "Proactive"),
    ("Proactive attitude", "Proactive"),
    ("Flexible", "adaptability"),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("Natural curiosity", "Curiosity"),
    ("High problem-solving competence", "problem solving"),
    ("strong team player attitude", "teamwork"),
    ("time management skills", "time management"),
    # controls: the trait word inside another thing
    ("inter-process communication", "inter-process communication"),
    ("communication protocols", "communication protocols"),
    ("ownership of tasks", "ownership of tasks"),
    ("Telecommunications", "Telecommunications"),
    ("Customer-centric mindset", "Customer-centric mindset"),
])
def test_trait_word_is_the_group(core, group):
    assert normalise_req.soft_group(core) == group


@pytest.mark.parametrize("item,keys", [
    ("Strong analytical and problem-solving skills", ["analytical skills", "problem solving"]),
    ("Analytical and problem-solving mindset", ["analytical skills", "problem solving"]),
    ("Reliable and flexible", ["reliability", "adaptability"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("Proactive attitude and ownership mindset", ["Proactive", "ownership"]),
    # controls: not every part is a soft skill
    ("data analysis and reporting skills", ["Data analytics", "reporting"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("Python and SQL skills", ["Python", "SQL"]),
])
def test_soft_skills_in_one_atom(item, keys):
    assert _keys(item) == keys


@pytest.mark.parametrize("item,keys", [
    ("MSc level education in Computer Science, Applied Mathematics or related field of study",
     ["education: Master in Computer Science", "education: Master in Applied Mathematics"]),
    ("Bachelor's work and thinking level, preferably agribusiness or commerce",
     ["education: Bachelor in agribusiness", "education: Bachelor in commerce"]),
    ("Hbo/wo level of work and thinking", ["education: Degree (any field)"]),
    ("HBO work and thinking level, preferably a completed IT training",
     ["education: Bachelor in Information Technology"]),
    # controls from earlier rounds
    ("HBO work and thinking level towards Electrical engineering, Mechatronics, or similar",
     ["education: Bachelor in Electrical engineering", "education: Bachelor in Mechatronics"]),
    ("Bachelor's degree in Computer Science", ["education: Bachelor in Computer Science"]),
])
def test_degree_written_as_a_level(item, keys):
    assert _keys(item) == keys
