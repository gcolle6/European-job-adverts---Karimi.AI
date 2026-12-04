"""The explorer's review, parts B and C, and D29 (the user, 2026-12-04).

    python -m pytest tests/test_explore_review_bc.py

`New project/REVISIONE_EXPLORE_2026-12-02.md`: B, an entry whose name or category is wrong; C, an entry
that is no requirement; D29, Cloudera and Cloudflare inside the topic `cloud`. Explorer-only: no
rule changes. Names are matched as the explorer shows them, so a new dictionary still finds them.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise import categories, explore  # noqa: E402


def _index(entries: dict[str, str]) -> list[str]:
    """Names shown for adverts that each ask for one entry: {topic: core}, 40 adverts each."""
    rows, i = [], 0
    for topic, core in entries.items():
        for _ in range(40):
            rows.append({"k": f"k{i}", "c": f"c{i % 10}", "country": "Germany", "sen": "Senior",
                         "role": "Data Engineer", "src": "export", "rv": "0.4.18",
                         "r": [[topic, topic, "", "", core, "", ""]]})
            i += 1
    index, _ = explore.aggregate(rows, lambda names, spaces: ["Other"] * len(names), {})
    return sorted(r["name"] for r in index["requirements"])


def test_part_b_renames_and_keeps_what_the_items_contradict():
    shown = _index({"messaging systems": "messaging", "share": "share", "sharing": "sharing", "dbt": "Dbt", "ios": "IOS",
                    "dynamics": "dynamics", "licensing": "licensing", "a/b": "A/B"})
    assert shown == ["A/B testing", "Dynamics", "Knowledge sharing", "Licensing", "Messaging systems", "dbt", "iOS"]


def test_part_c_drops_what_names_nothing():
    shown = _index({"by": "by", "b2": "B2", "subject": "subject", "support": "support", "science": "Science",
                    "in": "in", "python": "Python"})
    assert shown == ["Python"]


def test_two_names_for_the_technical_training_are_one_entry():
    # B6 and B7 (and D22 in rules 0.4.19): one name, so the explorer joins them
    shown = _index({"completed technical training": "Technical training in telecommunications",
                    "technical training": "Engineering training"})
    assert shown == ["Technical training"]


@pytest.mark.parametrize("core,entry", [("Cloudera", "cloudera"), ("Cloudflare", "cloudflare")])
def test_d29_cloudera_and_cloudflare_leave_the_topic_cloud(core, entry):
    r = {"counted": True, "route": "rules", "req_topic": "cloud", "match": "known", "core": core, "space": ""}
    assert explore._merge_q(explore._req(r))[0] == entry


@pytest.mark.parametrize("core,topic,entry", [
    # where dictionary 0.4.7 placed four names the rules write (2026-12-04)
    ("Cloud-native architectures", "cloud platforms", "cloud-native architectures"),
    ("Customer-facing role", "customer-centric mindset", "customer-facing role"),
    ("Engineering school", "engineering", "engineering school"),
    ("Frontend development", "backend development", "frontend development"),
])
def test_names_dictionary_047_placed_elsewhere_are_their_own_entry(core, topic, entry):
    r = {"counted": True, "route": "rules", "req_topic": topic, "match": "known", "core": core, "space": ""}
    assert explore.keep(r) is None                      # `engineering` is generic: kept all the same
    assert explore._merge_q(explore._req(r))[0] == entry
    # control: Backend development itself stays where it is
    assert explore._merge_q(explore._req({**r, "core": "Backend development"}))[0] == "backend development"


def test_the_categories_the_review_set():
    names = ["Messaging systems", "Knowledge sharing", "Technical training", "Vocational training", "SRE", "SPI",
             "R&D", "Linux/Unix", "Student in Computer Science"]
    got = categories.categorise(names, [""] * len(names), {}, prototypes=False)
    assert got == ["Software engineering", "Soft skills", categories.EDUCATION, categories.EDUCATION,
                   "Cloud & DevOps", "Security & networks", "Business & industry", "Cloud & DevOps",
                   categories.EDUCATION]
