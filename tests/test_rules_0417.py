"""Rules 0.4.17: our own reading of batch 14 (2026-12-02), every error the agents and we found.

    python -m pytest tests/test_rules_0417.py

One rule per kind, each with a control that must not move. Kinds found by reading the run,
not by the user's review: the review of batch 14 is still to come. Not handled, on purpose:
`&` between names (`PowerMax & Data Domain`, `ETL & Informatica`) is a convention the user has
not given; a purpose that is the ask itself (`Willingness to improve`) stays.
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


def _route(item: str) -> str:
    config.SPLIT_REPAIRS, config.SPLIT_POS = True, True
    pos.prime([item])
    return atom.route(item)[1]


# --- degrees ------------------------------------------------------------------------------

@pytest.mark.parametrize("item,keys", [
    # `with a strong focus on` is `in`: the adjective stopped the field being read
    ("Bachelor’s degree with a strong focus on Economics, Business",
     ["education: Bachelor in Economics", "education: Bachelor in Business Administration"]),  # rules 0.4.18: the explorer's merges (2026-12-04)
    ("Bachelor's degree with a focus on Economics", ["education: Bachelor in Economics"]),
    # `or equivalent relevant experience in X` is a second route, the field after it is the degree's
    ("Bachelor’s degree or equivalent relevant experience in marketing, education",
     ["education: Bachelor in marketing", "education: Bachelor in education"]),
    ("Bachelor's degree or equivalent experience in marketing", ["education: Bachelor in marketing"]),
    # `or foreign equivalent degree` says nothing of a field
    ("Bachelor’s or foreign equivalent degree in Computer Science", ["education: Bachelor in Computer Science"]),
    ("Bachelor’s degree or foreign equivalent degree in computer science, computer engineering",
     ["education: Bachelor in computer science", "education: Bachelor in computer engineering"]),
    # `Qualified to` is a frame
    ("Qualified to Master’s Degree level", ["education: Master (any field)"]),
    # the translator wrote one degree twice
    ("Degree in Computer Science or Degree in Computer Science or Engineering",
     ["education: Degree in Computer Science", "education: Degree in Engineering"]),
    # a dash before the fields says `in`; a mark between two alternatives is not part of the field
    ("Undergraduate degree — Computer Science, Cyber Security",
     ["education: Bachelor in Computer Science", "education: Bachelor in Cyber Security"]),
    ("PhD (preferred) or MSc in Computational Chemistry, Chemistry",
     ["education: PhD in Computational Chemistry", "education: PhD in Chemistry",
      "education: Master in Computational Chemistry", "education: Master in Chemistry"]),
    # `such as an M.Sc.` names the degree, the generic one before it goes
    ("A relevant academic degree, such as an M.Sc. in business administration, engineering or similar.",
     ["education: Master in business administration", "education: Master in engineering"]),
    # `B.E` and `M.E` without the last dot
    ("B.E/B.Tech, M.E/M.Tech in Electronics", ["education: Bachelor in Electronic Engineering",
                                               "education: Master in Electronic Engineering"]),
    # without experience is not a field
    ("an advanced degree without experience", ["education: Degree (any field)"]),
    # the translator's `Bachelor's training +5` is Bac+5, a master; the field before the word too
    ("Bachelor's training +5 in computer science", ["education: Master in computer science"]),
    ("Advanced Computer Science Training Bac+5", ["education: Master in Computer Science"]),
    # controls: the plain readings do not move
    ("Bachelor's or Master's degree in Computer Science",
     ["education: Bachelor in Computer Science", "education: Master in Computer Science"]),
    ("Master's degree in Engineering", ["education: Master in Engineering"]),
    ("Bac+5 in Computer Science", ["education: Master in Computer Science"]),
    ("Degree in Computer Science or Engineering",
     ["education: Degree in Computer Science", "education: Degree in Engineering"]),
])
def test_degrees_of_batch_14(item, keys):
    assert _keys(item) == keys


def test_a_student_of_two_degrees_is_one_student():
    # `Enrolled in a Bachelor's or Master's degree in X`: a student of X, once; it was `Enrolled in a
    # Bachelor's` (a student of no field) and a master's degree
    assert _keys("Enrolled in a Bachelor's or Master's degree in Computer Science") == [
        "education: Student in Computer Science"]
    assert _keys("Active enrollment in a Bachelor’s or Master’s degree in Computer Science, Data Science") == [
        "education: Student in Computer Science", "education: Student in Data Science"]


def test_a_student_control_is_not_a_degree_holder():
    assert _keys("Master's degree in Computer Science") == ["education: Master in Computer Science"]


# --- names --------------------------------------------------------------------------------

def test_the_dot_of_a_name_stays():
    assert _keys("Knowledge of .NET and WPF") == [".NET", "WPF"]
    assert not any(k.startswith("NET") for k in _keys("Several years of hands-on development experience with C# / .NET and WPF"))
    assert _keys("Proficiency in .NET Core") == [".NET"]   # the dot stays; the version is the product (0.4.18)


def test_a_product_called_domain_keeps_its_word():
    assert _keys("Experience with Data Domain") == ["Data Domain"]
    assert _rows("Dell PowerStore, PowerMax & Data Domain")[-1][0] == "PowerMax & Data Domain"
    # control: `domain` after a field is still the setting, not the name
    assert _rows("Experience with SQL Domain") == [("SQL", "Domain")]


def test_two_chains_of_names_are_not_crossed():
    # four asks none of which was written: now left for the language model
    item = "Strong hands-on experience with Java/Kotlin and Spring Boot or Node.js/TypeScript, and with React and TypeScript."
    keys = _keys(item)
    assert not any(k.startswith(("Java and", "Kotlin and")) for k in keys)
    assert len(keys) <= 2
    # control: one chain is still a list
    assert _keys("Experience with Java/Kotlin") == ["Java", "Kotlin"]


# --- language level -----------------------------------------------------------------------

@pytest.mark.parametrize("item", [
    "English B2, C1 is a plus",
    "Fluent English skills, with a minimum B2 level",
    "Professional proficiency in English, min. B2",
    "High level of English; a minimum C1 level is preferred.",
    "Excellent written and verbal communication skills in English language (B2 or C1 level)",
])
def test_a_level_stays_with_its_language(item):
    assert _keys(item) == ["language: English"]


def test_the_level_is_read_from_the_language_atom():
    row = normalise_req.decompose(normalise_req.normalise_requirement("Fluent English C1", True))
    assert row["key"] == "language: English" and row["level"] == "strong"


def test_two_languages_each_keep_their_own_level():
    keys = _keys("Fluent English (C1) and German B2")
    assert "language: English" in keys and "language: German" in keys


def test_a_level_merged_is_not_a_compound_for_the_model():
    assert _route("English B2, C1 is a plus") != "llm"


# --- what is not an ask -------------------------------------------------------------------

def test_or_in_similar_roles_does_not_cut_the_role():
    assert _keys("3+ years of experience as a Data Engineer or in similar data-focused roles") == ["Data engineering"]
    assert _keys("5 years of experience as a Software Engineer or in a similar role") == ["Software engineering"]
    assert _route("1–3 years of experience as Data Analyst or in similar roles") != "llm"


def test_or_other_languages_names_nothing():
    assert _keys("Very good Programming skills in Python, Java, or other languages") == ["Python", "Java"]
    assert _keys("Experience with Python, Java, or other modern languages") == ["Python", "Java"]
    assert _keys("Experience with Python or other languages") == ["Python"]
    # control: nothing in front of it, nothing is taken off
    assert atom.route("Other languages")[0] == ["Other languages"]


def test_a_plural_interest_is_an_interest():
    assert _keys("Interests for Industry 4.0 and digitization of production") == [
        "Industry 4.0", "digitization of production"]
    assert _keys("Interest in Industry 4.0") == ["Industry 4.0"]


@pytest.mark.parametrize("item,key,extra", [
    ("Experience using AI tools to enhance the development process", "AI tools", "to enhance the development process"),
    ("Experience with CI/CD to reduce release time", "CI/CD", "to reduce release time"),
])
def test_what_it_is_for_goes_aside(item, key, extra):
    assert _rows(item) == [(key, extra)]


@pytest.mark.parametrize("item,key", [
    # controls: when the purpose is the ask, or little would be left, nothing is moved out of the key
    ("Motivation to improve", "Motivation to improve"),
    ("Strong commitment to ensure quality", "commitment to ensure quality"),
    ("Ability to maintain systems", "maintain systems"),
    ("Experience with Kubernetes", "Kubernetes"),
])
def test_a_purpose_that_is_the_ask_stays(item, key):
    assert _keys(item) == [key]


def test_requiring_is_not_a_frame_left_in_front():
    assert _keys("requiring height of view") == ["Height of view"]


# --- the agents ---------------------------------------------------------------------------

def test_the_inspector_sees_the_two_kinds_no_detector_saw():
    from karimi_normalise import errors

    base = {"space": "", "counted": True, "route": "rules"}
    lost = {**base, "atom": "Proficient in .NET 8", "core": "NET 8", "key": "NET 8"}
    other = {**base, "atom": "Experience with other languages", "core": "", "key": ""}
    assert errors.inspector_flag(lost) == "dot_lost"
    assert errors.inspector_flag(other) == "or_other_left"
    # controls: the dot kept, a name that is only `other` by chance
    kept = {**base, "atom": "Proficient in .NET 8", "core": ".NET 8", "key": ".NET 8"}
    assert errors.inspector_flag(kept) is None
    named = {**base, "atom": "Experience with Python", "core": "Python", "key": "Python"}
    assert errors.inspector_flag(named) is None


# --- found reading a random 45 of the batch -----------------------------------------------

def test_languages_beyond_the_old_list_are_languages():
    assert _keys("Native-level or fully bilingual Bengali, written and spoken") == ["language: Bengali"]
    assert _keys("Fluent in Hindi and Urdu") == ["language: Hindi", "language: Urdu"]
    # control: a word that is a name in another place is not a language there
    assert _keys("Experience with Irish tax law") == ["Irish tax law"]


def test_a_department_does_not_take_the_key():
    # `R&D` took the key from the thing asked, as a product would
    assert _keys("Experience with planning site-scale IT infrastructure in an R&D environment") != ["R&D"]
    # control: asked on its own it is the key
    assert _keys("Experience in R&D") == ["R&D"]


def test_the_translators_retrievability_is_being_on_call():
    assert atom.repair_translation("Disponibilità alla reperibilità", "Availability at retrievability") == \
        "Availability for on-call duty"
    # control: the English word is left alone when the item is not the Italian one
    assert atom.repair_translation("Verfügbarkeit", "Availability at retrievability") == \
        "Availability at retrievability"


def test_one_or_more_is_a_number_not_two_alternatives():
    assert _keys("Strong proficiency in one or more databases.") == ["databases"]
    assert _keys("Experience with one or more of Python, Java and Go") == ["Python", "Java", "Go"]
    # control: years are not touched (`one or more years` is the years rule's)
    assert _keys("Experience with one or more years of Python") == ["Python"]


def test_how_far_it_reaches_goes_aside():
    assert _rows("Experience in piloting complex missions, from vision to results") == [
        ("piloting complex missions", "from vision to results")]
    assert _rows("Experience with Python, from scripting to production") == [("Python", "from scripting to production")]
    # control: a phrase that is not `from X to Y` is not set aside, the list is read as before
    assert _keys("Experience with Python, Java, from banks")[:2] == ["Python", "Java"]
    assert _rows("Experience with Python, Java, from banks")[0] == ("Python", "")


# --- the explorer's cases -----------------------------------------------------------------

@pytest.mark.parametrize("item,keys", [
    # `Knowledge and experience on X` was `Knowledge` alone and `experience on X`
    ("Knowledge and experience on Microsoft SQL Server database", ["SQL Server"]),
    ("Knowledge and experience in SQL", ["SQL"]),
    # the article is not part of the language, `easy` is a way of speaking it
    ("Excellent knowledge of the English language (B1)", ["language: English"]),
    ("Easy to communicate in English", ["language: English"]),
    # a name and the projects it was used in
    ("Experience with Azure cloud projects", ["Azure"]),
    # controls: projects of a kind stay what they are
    ("Experience with data migration projects", ["data migration projects"]),
])
def test_the_explorers_cases_of_batch_14(item, keys):
    assert _keys(item) == keys


def test_the_italian_diploma_stays_a_diploma_and_is_not_a_degree():
    # the user's call of 2026-12-02: `Diploma` in Italian is the school-leaving certificate
    item = "Diploma in Informatica o Laurea in informatica o ingegneria"
    english = atom.repair_translation(item, "Degree in Computer Science or Degree in Computer Science or Engineering")
    assert english == "Italian Diploma in Computer Science or Degree in Computer Science or Engineering"
    assert _keys(english) == ["education: Diploma in Computer Science", "education: Degree in Computer Science",
                              "education: Degree in Engineering"]
    # controls: a laurea alone is a degree, and the other languages' `Diploma` is still a degree
    # (the French `Diplôme` with Bac+3, the Finnish `Diplomi-insinööri`, the Dutch `Diploma`)
    assert atom.repair_translation("Laurea in ingegneria", "Degree in engineering") == "Degree in engineering"
    assert atom.repair_translation("Diplôme en informatique", "Diploma in Computer Science") ==         "Diploma in Computer Science"
    assert _keys("Diploma in Computer Science (Bac+3 minimum)") == ["education: Degree in Computer Science"]
    assert _keys("Diploma of Engineer") == ["education: Degree in Engineer"]
    assert _keys("Degree in Computer Science") == ["education: Degree in Computer Science"]


def test_relational_sql_is_not_the_soft_skill_relational():
    # the user's call of 2026-12-02: `relational SQL` and `Relational database` are their own
    # requirement, different from `relational skills` (a person who gets on with people)
    assert _keys("Knowledge Relational database") == ["Relational database"]
    assert _keys("Knowledge of relational SQL") == ["relational SQL"]
    assert _keys("Experience with Relational SQL") == ["Relational SQL"]
    # controls: the soft skill stays what it was, and a plain name beside the word still wins
    # (rules 0.4.20: a quality alone names nothing, the frame stays, `admin skills`, `technical understanding`)
    assert _keys("Excellent relational skills") == ["relational skills"]
    assert _keys("Experience with relational databases such as PostgreSQL") == ["PostgreSQL"]


def test_a_degree_or_an_italian_diploma_each_get_the_fields():
    # `Laurea o diploma in X, Y`: two asks, each with its fields (the degree was left with none)
    assert _keys("Degree or Italian diploma in Computer Science, Engineering") == [
        "education: Degree in Computer Science", "education: Degree in Engineering",
        "education: Diploma in Computer Science", "education: Diploma in Engineering"]
    assert _keys("Degree or Italian diploma in Computer Science") == [
        "education: Degree in Computer Science", "education: Diploma in Computer Science"]
    # control: the English `Degree or diploma` is unchanged, one degree
    assert _keys("Degree or diploma in Computer Science, Engineering")[:2] == [
        "education: Degree in Computer Science", "education: Degree in Engineering"]
