"""Rules 0.4.19: part D of the explorer's review (the user, 2026-12-04).

    python -m pytest tests/test_rules_0419.py

`New project/REVISIONE_EXPLORE_2026-12-02.md`, part D: an entry of the explorer named by a word that
names nothing, because a rule or the translator lost the requirement inside it. The user's call:
find the rule, change it, get the right result. One rule per kind, each with a control. The kinds
the rules of 0.4.16-0.4.18 already read right (D2 `Approximately`, D3 `Detailed knowledge of AWS`,
D4 `deep learning`, D11, D15, D17, D18, D23, D25) leave the explorer when the export is read again
with today's rules: nothing to add for them.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import atomise as atom, config, normalise_req, pos  # noqa: E402


def _rows(item: str, translated: bool = True) -> list[tuple[str, str]]:
    config.SPLIT_REPAIRS, config.SPLIT_POS = True, True
    pos.prime([item])
    atoms, _ = atom.route(item)
    norms = [normalise_req.normalise_requirement(a, translated) for a in atoms]
    out = []
    for n, k in zip(norms, normalise_req.keep_once(norms)):
        if k:
            d = normalise_req.decompose(n)
            out.append((d["key"], d.get("extra") or ""))
    return out


def _keys(item: str, translated: bool = True) -> list[str]:
    return [k for k, _ in _rows(item, translated)]


@pytest.mark.parametrize("item,keys", [
    # D1 an item written to the reader: what follows the address is the ask (`You` was the key)
    ("You're comfortable with Python", ["Python"]),
    ("You are familiar with Linux and Docker", ["Linux", "Docker"]),
    ("You have 5+ years of experience in Java", ["Java"]),
    # D10 what one is available for (`Availability` was the key)
    ("Availability for travel", ["Willingness to travel"]),
    ("Availability for on-call rotations", ["On-call duty"]),
    # D12 two frames over one object, as alternatives (`Affinity` was the key)
    ("Affinity with or knowledge of security systems", ["security systems"]),
    ("Interest and experience in cloud computing", ["cloud computing"]),
    # D14 working alone and in a team are two asks
    ("Work both autonomously and as part of a team", ["autonomy", "teamwork"]),
    ("Comfortable working both independently and as part of a team", ["autonomy", "teamwork"]),
    ("Ability to work both in a team and independently", ["teamwork", "autonomy"]),
    ("Team-player who works well in a global team and independently", ["teamwork", "autonomy"]),
    # D16 the kind of work on a named thing goes aside (`Support` was the key)
    ("Support for Dynamics 365", ["Dynamics 365"]),
    ("Implementation of SAP S/4HANA", ["SAP S/4HANA"]),
    # D19 two prepositions as alternatives are one (`in` was an ask)
    ("Experience working in or with GSI companies", ["GSI companies"]),
    # D21, D22 a sector and a qualification are not the trait or the skill they shared a topic with
    ("Energy sector experience", ["Energy sector"]),
    ("Completed technical training", ["Technical training"]),
    ("Technical training/background", ["Technical training"]),
    # D26, D34 degrees the reading of degrees did not know
    ("Tertiary degree in computer science", ["education: Degree in computer science"]),
    ("Graduated in computer science", ["education: Degree in computer science"]),
    ("Graduated from an engineering school", ["Engineering school"]),
    # D30 the engineering of communications is telecommunications
    ("Degree in communications technology", ["education: Degree in Telecommunications"]),
    # D32 a first word in -ing or -driven opens a phrase, it is not a name
    ("Test-driven development", ["Test-driven development (TDD)"]),
    ("Leading engineering teams", ["Leading engineering teams"]),
    ("Managing engineering teams", ["Leading engineering teams"]),
    ("Trust services", ["Trust services"]),
    # D33 the affinity with data (A9), not `data`
    ("Comfortable working with data", ["Affinity with data"]),
    # B12 the role and its field are one entry, under the role (the user's call)
    ("Experience as Business Analyst", ["Business Analyst"]),
    ("Business analysis", ["Business Analyst"]),
])
def test_part_d_of_the_review(item, keys):
    assert _keys(item) == keys


@pytest.mark.parametrize("item,keys", [
    # the controls: what each rule must leave as it was
    ("Ability to work independently", ["autonomy"]),
    ("Support of the business teams", ["Support of the business teams"]),
    ("Solid knowledge and use of SQL", ["SQL"]),
    ("Knowledge and experience in SQL", ["SQL"]),
    ("Interest in AI", ["AI"]),
    ("Experience with Spring", ["Spring Framework"]),
    ("Spring Boot development", ["Spring Boot"]),
    ("Excellent consulting and training capabilities", ["consulting", "training"]),
    ("Completed commercial training", ["Completed commercial training"]),
    ("Degree in communication sciences", ["education: Degree in communication sciences"]),
    ("Currently enrolled in a Master's program at an engineering school", ["education: Master in Engineering"]),
    ("Minimum of two years on PCS", ["PCS"]),
    ("Affinity with data", ["Affinity with data"]),
])
def test_controls_of_part_d(item, keys):
    assert _keys(item) == keys


@pytest.mark.parametrize("item,keys", [
    # the translator's words (`MT_FIXES`), on translated items only
    ("Trusted with Agile/Scrum", ["Agile methodologies", "Scrum"]),          # D31 `Vertraut mit`
    ("Standby for business trips", ["Willingness to travel"]),              # D5 `Bereitschaft`
    ("Standby for further development", ["Willingness to learn"]),
    ("Self-employment and resilience", ["autonomy", "resilience"]),         # D6 `Selbstständigkeit`
    ("Mind. 5 years of experience in software development", ["software development"]),   # D7
    ("Relationship databases", ["Relational databases"]),                   # D8 `relationnelles`
    ("Convincing power", ["Persuasiveness"]),                                # D20 `Überzeugungskraft`
    ("Sens du détail", ["Detail oriented"]),                                 # D24
    ("Experience with powerquery", ["Power Query"]),                         # D20
])
def test_the_translators_words(item, keys):
    assert _keys(item) == keys


def test_mind_is_at_least_only_before_a_number():
    # D7: `Mind.` (mindestens) in front of a number; the trait words with `mind` stay
    assert normalise_req.fix_translation("Mind. 5 years") == "At least 5 years"
    assert normalise_req.fix_translation("Open mind") == "Open mind"
    assert normalise_req.fix_translation("Standby duty") == "Standby duty"     # on-call, kept


@pytest.mark.parametrize("item,keys", [
    # read on the rule_diff of part D (4,000 items of batches 1-15)
    ("Ability to work independently and within a team environment", ["autonomy", "teamwork"]),
    ("Ability to work independently and as part of a team, managing multiple priorities and deadlines",
     ["autonomy", "teamwork", "Prioritization", "time management"]),
    ("Knowledge or experience in KYC", ["KYC"]),
    ("Completed vocational training", ["Completed vocational training"]),        # B14 its own entry
    # names nothing: an empty key, which the dictionary matches `empty` and the explorer drops
    ("You are looking for an internship that starts in February 2027", [""]),
])
def test_read_on_the_rule_diff(item, keys):
    assert _keys(item) == keys


def test_the_dutch_hbo_or_wo_degree_is_a_degree():
    english = atom.repair_translation("Een afgeronde hbo- of wo-opleiding richting informatica heeft de voorkeur",
                                      "Completed vocational training in the field of computer science is preferable")
    assert "HBO or WO degree" in english and "vocational" not in english
    # control: a vocational training written in German stays as written
    assert atom.repair_translation("Abgeschlossene Berufsausbildung", "Completed vocational training") == \
        "Completed vocational training"


def test_pcs_are_not_the_fund_accounting_system():
    # D27: case-sensitive; `PCS` (the fund accounting system, the PCS layer) stays
    assert _keys("Experience in managing PCs and printers")[0] == "managing personal computers"
    assert _keys("Experience developing reports in PCS") == ["PCS"]
