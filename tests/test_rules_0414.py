"""Rules 0.4.14: the user's review of batch 11 (2026-11-29), 17 of 100 items wrong.

    python -m pytest tests/test_rules_0414.py

One rule per kind, each with a control that must not move. [40] (`RF antenna signal
propagation behavior, best practice design and assessments`) has no rule: the object is
spread over the whole sentence, which is the open-weight model's test, not a regex.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import atomise as atom, config, normalise_req, pos  # noqa: E402
from karimi_normalise import translate  # noqa: E402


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
    # [15] a shared tail after a preposition, as `hardware and software problems`
    ("Hands-on experience in functional and regression testing, defect follow-up, and UAT.",
     ["functional testing", "regression testing", "defect follow-up", "UAT"]),
    ("Experience in frontend and backend development", ["Frontend development", "Backend development"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    # [27] `level of` is the frame, `High` its level
    ("High level of ambition and initiative", ["ambition", "Proactive"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("High level of English", ["language: English"]),
    # [82] an academic background is a degree
    ("Academic background in Cheminformatics, Chemistry, Computational Chemistry, Biochemistry or a related scientific discipline",
     ["education: Degree in Cheminformatics", "education: Degree in Chemistry",
      "education: Degree in Computational Chemistry", "education: Degree in Biochemistry"]),
    # [94] two traits under one kind-word
    ("Strong analytical and data driven mindset", ["analytical skills", "Data driven"]),
    # [3] dashboards are data visualization; a named tool stays the tool
    ("Ability to build custom reporting dashboards", ["Data visualization"]),
    ("Dashboard design", ["Data visualization"]),
    ("Experience with Power BI dashboards", ["Power BI"]),
    # [50] the language named is the ask; `is a strong plus` still makes it optional
    ("German or another European language is a strong plus", ["language: German"]),
    # [61] the skills, then one per ability; the verbs keep their own objects
    ("Strong communication and operational support skills, with the ability to explain statistical concepts, "
     "respond to user queries, and deliver dedicated studies.",
     ["communication", "operational support", "explain statistical concepts", "respond to user queries",
      "deliver dedicated studies"]),
    # [70] where the experience was gained is no ask; two kinds of data are the data; one per verb
    ("School and/or work experience analyzing text and/or numerical data and building models",
     ["analyzing text/numerical data", "building models"]),
    # [16] the attitude goes when what follows stands on its own; `Motivation to learn` stays
    ("Motivation to develop innovative architectures from legacy code", ["develop innovative architectures"]),
    ("Motivation to learn", ["Willingness to learn"]),
    # controls from earlier rounds
    ("Ability to recruit, grow, and retain top talent", ["recruit, grow, and retain top talent"]),
    ("Ability to document defects and communicate with project teams",
     ["document defects", "communicate with project teams"]),
    ("Experience with Terraform, Ansible and Jenkins", ["Terraform", "Ansible", "Jenkins"]),
])
def test_keys_of_batch_11(item, keys):
    assert _keys(item) == keys


@pytest.mark.parametrize("item,rows", [
    # [53] [87] after an object of its own, common nouns behind `with` say how: one requirement
    ("Experience delivering solutions with high availability, resilience, security and performance requirements",
     [("delivering solutions", "with high availability, resilience, security and performance requirements")]),
    ("Deep expertise in analysis of big data sets with quantitative, qualitative or mixed methodologies",
     [("analysis of big data sets", "with quantitative, qualitative or mixed methodologies")]),
    # names behind `with` are the asks, the object their context
    ("Experience building APIs with Flask, Django or FastAPI",
     [("Flask", "building APIs"), ("Django", "building APIs"), ("FastAPI", "building APIs")]),
    # [46] `these fields` says nothing here; the ways in are one requirement
    ("Experience in one of these fields through an internship, student job, or first job",
     [("work experience", "internship, student job, or first job")]),   # 0.4.16: no brackets in extra
    # [25] the translator's `Dimixing`, and a two-word name with its tail
    ("Dimixing in Salesforce and Azure Databricks reporting",
     [("Salesforce", ""), ("Azure Databricks", "reporting")]),
    # [68] hyphenated modifiers in a row describe the one noun after them
    ("High agency and comfort operating in high-ambiguity, high-velocity environments",
     [("agency", ""), ("comfort operating", "in high-ambiguity high-velocity environments")]),
])
def test_rows_of_batch_11(item, rows):
    assert _rows(item) == rows


def test_experience_with_a_plain_list_still_splits():
    assert _keys("Experience with Python, Java and Go") == ["Python", "Java", "Go"]


@pytest.mark.parametrize("item,code", [
    # [34] Dutch read as English by `in` and `of`
    ("Vermogen om technische onderwerpen te begrijpen en deze om te zetten in duidelijke vereisten of documentatie", "nl"),
    # [69] Polish, by its words, has its own model now
    ("znasz rozwiązanie Azure DevOps", "pl"),
    ("Work on site in Łódź", None),
    ("Strong knowledge of SQL", None),
])
def test_language_of_the_item(item, code):
    assert translate.item_code(item) == code


def test_polish_from_the_posting():
    posting = ["Nastawienie na klienta", "Znajomość języka angielskiego", "Doświadczenie w pracy z SQL"]
    assert translate.item_code("Nastawienie na klienta", posting) == "pl"
    assert translate.model_for("pl") == "opus-mt-pl-en"
