"""Rules 0.4.20: the user's review of batches 14-17 (2026-12-05 and 06).

    python -m pytest tests/test_rules_0420.py

75 of 400 items were marked wrong (batch 14 17, batch 15 25, batch 16 12, batch 17 21), and three
marked right carried a correction in the note. The user's call: turn the errors into rules, retest
until they are split right, and set aside for a language model the sentences no rule reads. One rule
per kind, each with a control. Items as the splitter sees them: the English the run used, after
`atomise.repair_translation`. The six set aside and the four left for the user's answer are in
`New project/output/llm_set_aside/review_14_17_rules_0420.json` (local: advert text), not here.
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
    return [k for k, _ in _rows(item, translated) if k]


@pytest.mark.parametrize("item,keys", [
    # b14 [2] the translator glued `profession` to the language
    ("Fluent professionEnglish", ["language: English"]),
    # b14 [3] what the projects are about
    ("Experience delivering projects focused on AI risk management", ["AI risk management"]),
    # b14 [6] two editions of one product are the product (the note: `Power BI`)
    ("Strong hands-on experience with Power BI Desktop and Power BI Service", ["Power BI"]),
    # b14 [18], b16 [59] `working` before a preposition is the work, not the level `good`
    ("Experience working under tight deadlines while maintaining quality", ["working under tight deadlines"]),
    ("Working according to established processes and standards",
     ["Working according to established processes", "Working according to standards"]),
    # b14 [19] the best practices of each, and the practice itself (`prompt engineering`)
    ("Demonstrated experience implementing LLM guardrails and prompt engineering best practices.",
     ["LLM guardrails", "prompt engineering"]),
    # b14 [20], b15 [16], b16 [17], b16 [53], b17 [48] a frame over one word that names nothing alone stays
    ("Understanding of users and industry", ["understanding of users", "understanding of industry"]),
    ("Excellent documentation skills - comfortable producing clear operational guides and handover documentation.",
     ["documentation skills"]),
    ("Good technical understanding and interest", ["technical understanding"]),
    ("Extensive understanding of the process", ["understanding of the process"]),
    ("Strong admin skills", ["admin skills"]),
    # b14 [31] [33], b15 [13], b17 [18] [97] teamwork, however it is written
    ("Ability to work collaboratively in a team setting", ["teamwork"]),
    ("Ability to thrive in a collaborative and multicultural environment", ["teamwork"]),
    ("Ability to take initiative, manage priorities, and work towards solutions collaboratively",
     ["Proactive", "Prioritization", "teamwork"]),
    ("Strong product sense and ability to collaborate with Product Managers and Designers", ["product sense", "teamwork"]),
    ("Collaborative mindset with a passion for solving problems", ["teamwork", "problem solving"]),
    # b14 [38] the qualities of a person, the last one with the person
    ("A proactive, detail-oriented problem solver who is eager to push boundaries with innovative ideas",
     ["Proactive", "detail-oriented problem solver"]),
    # b14 [40], b15 [43] [44] [66], b16 [1], b17 [82] degrees and their fields
    ("A university degree in a relevant field of study (e.g. computer science, engineering, sciences, ...) or a "
     "comparable qualification.",
     ["education: Degree in computer science", "education: Degree in engineering", "education: Degree in sciences"]),
    ("Degree in Law or legal disciplines, or in engineering or technical-scientific disciplines",
     ["education: Degree in Law", "education: Degree in legal disciplines", "education: Degree in engineering",
      "education: Degree in technical-scientific disciplines"]),
    ("Successful completion of studies (informatics, business informatics, engineering) or comparable qualification "
     "with sound practical experience",
     ["education: Degree in Computer Science", "education: Degree in business informatics",
      "education: Degree in engineering", "qualification with sound practical experience"]),
    ("Completed training as a specialist computer scientist or comparable qualification",
     ["education: Degree in computer science"]),
    ("Graduates of an undergraduate or master ' s degree in the relevant field",
     ["education: Bachelor (any field)", "education: Master (any field)"]),
    ("Higher education with minimum 5 years in commercial development in the energy sector",
     ["education: Degree (any field)", "commercial development"]),
    # b14 [60] one per skill
    ("Strong facilitation and negotiation skills, including the ability to challenge demanding stakeholders "
     "constructively", ["facilitation", "negotiation"]),
    # b14 [65] how many and how modern, aside
    ("Hands-on mastery of any 2 modern testing frameworks", ["testing frameworks"]),
    # b14 [80] what characterises the person (the note: `energetic / reliability / easygoing`)
    ("you are characterized by energy, reliability and very good contact with people",
     ["energetic", "reliability", "Easygoing"]),
    # b14 [82] the marker in front says optional; `domain` says what kind
    ("Preferred domain experience in capital markets", ["capital markets"]),
    # b14 [91] the right to work somewhere
    ("Currently based in Poland with the legal right to work in Poland", ["Eligible to work in Poland"]),
    # b14 [98] the life cycle of what came before
    ("Demonstrated interest in AI agents and their life cycle (experimentation, evaluation, deployment and "
     "monitoring)", ["AI agents"]),
    # b14 [89], b15 [74] after `, with experience` comes the context (the notes: `NET 8`, `C`)
    ("Proficient in .NET 8, with working knowledge of .NET Framework for legacy systems", [".NET 8"]),
    ("Strong proficiency in C, with experience writing firmware for microcontrollers", ["C"]),
    # b14 [92] `Professional` names the card
    ("Professional Card (Tarjeta Profesional)", ["Professional Card"]),
    # b15 [0] the feel for something is that thing; `clean` says how
    ("Excellent feel for clean software design", ["software design"]),
    # b15 [2] two traits
    ("You are communicative and customer-friendly", ["communication", "Customer-friendly"]),
    # b15 [4] the job itself, as `similar positions` (rules 0.4.12)
    ("5 years of experience or more in the functions described", ["prior experience"]),
    # b15 [6], b17 [47] adaptability, to what aside
    ("Flexibility and adaptability to evolving tools and shifting requirements", ["adaptability"]),
    ("Ability to adapt to a wide variety of people", ["adaptability"]),
    # b15 [9] `Microsoft-minded` is Microsoft
    ("Clear Microsoft-minded background and affinity with Microsoft environments", ["Microsoft"]),
    # b15 [23] explaining to non-technical people is communication
    ("Ability to explain technical concepts in a clear and compelling way to non-technical audiences.",
     ["communication"]),
    # b15 [25], b17 [60] an open alternative of the same kind adds nothing (the note: `solo fintech`)
    ("Experience in fintech or another regulated domain", ["fintech"]),
    ("Experience from the defence industry or other highly regulated and security-sensitive industries",
     ["defence industry experience"]),
    # b15 [27] kinds of shift
    ("Willingness to work 12-hour day, day or night shifts", ["12-hour day shifts", "day shifts", "night shifts"]),
    # b15 [28] the head repeated over the kinds in its bracket
    ("Experience with migrations (mail, endpoints, tenant-to-tenant or cloud)",
     ["mail migrations", "endpoint migrations", "tenant-to-tenant migrations", "cloud migrations"]),
    # b15 [35] `Extremely strong` is the level
    ("Extremely strong software engineering skills", ["Software engineering"]),
    # b15 [47], b16 [23], b17 [28] what for, under which conditions, through what: aside
    ("Experience deploying models for low-latency, high-throughput inference", ["deploying models"]),
    ("A track record of making algorithms work under messy, real-world capture conditions", ["making algorithms work"]),
    ("Experience managing a team through at least one full performance cycle", ["managing a team"]),
    # b15 [73] enrolment is no name
    ("Enrolled in an EU university/school for the entire duration of the internship",
     ["Enrolled in an EU university/school"]),
    # b15 [82] when to use AI
    ("Judgment about when to use AI and when to override it", ["AI"]),
    # b15 [92] two processes of freight
    ("Good understanding of freight settlement/payment processes",
     ["freight settlement processes", "freight payment processes"]),
    # b15 [65] `particularly` names the parts, as `including`
    ("Strong software engineering experience, particularly designing, building, and operating backend services, APIs, "
     "and data processing pipelines.", ["Software engineering"]),
    # b16 [26] the reporting, how aside
    ("Ability to produce clear and decision-oriented reporting", ["reporting"]),
    # b16 [31] the French order of `administration ou ingénierie système`
    ("5 years of experience in administration or system engineering in Linux environments",
     ["system administration", "system engineering"]),
    # b16 [32] `Java 8 or higher` is Java; `Java-based applications` too
    ("Experience with the development of Java-based applications and Java 8 or higher", ["Java"]),
    # b16 [90] the Dutch `Uitgesproken trackrecord`
    ("Spoken track record in international sourcing, production and project management",
     ["international sourcing", "production", "project management"]),
    # b16 [96] a language and a skill
    ("Fluent in English with exceptional verbal and written communication skills.",
     ["language: English", "communication"]),
    # b17 [0] a sentence about the candidate
    ("Utilizes generative AI responsibly, maintaining human oversight", ["generative AI"]),
    # b17 [7] one object, two activities
    ("Experience in requirements management and prioritization of complex stakeholder landscapes",
     ["requirements management", "requirements prioritization"]),
    # b17 [12] the named example
    ("Acquainted with modern cloud-based infrastructure, for example, Kubernetes", ["Kubernetes"]),
    # b17 [15] a heading over names
    ("Data Engineering: ETL/ELT, Big Data frameworks (Spark, Hadoop ecosystem)", ["ETL/ELT", "Spark", "Hadoop"]),
    # b17 [26] `Conducting` stays before transformations (the note)
    ("Conducting large-scale transformations", ["Conducting large-scale transformations"]),
    # b17 [57] the Turkish `güçlü` and `Having`
    ("Having powerful problem solving and analytical thoughts", ["problem solving", "analytical skills"]),
    # b17 [65] clean code
    ("Passion for clean, maintainable code", ["clean code"]),
    # b17 [69] one practice written two ways
    ("Demonstrated experience in program or project scheduling within large, complex or regulated environments",
     ["project scheduling"]),
    # b17 [89] the names, what is done with them aside
    ("Experience building dashboards and visualizations using Power BI, Tableau, or similar tools", ["Power BI", "Tableau"]),
    # b17 [94] the field, its parts aside
    ("Understanding of network security principles and technologies", ["network security"]),
])
def test_review_of_batches_14_to_17(item, keys):
    assert _keys(item) == keys


@pytest.mark.parametrize("item,keys", [
    # b15 [64] `Oracle PL/SQL` is two (the user's answer of 2026-12-06: `due`); a role stays one
    ("Solid database development expertise using Oracle PL/SQL", ["Oracle", "PL/SQL"]),
    ("Experience as Oracle PL/SQL developer", ["Oracle PL/SQL developer"]),
    # b17 [5] two verbs that say one thing: one of them, said again before each object (`tieni un verbo
    # solo dei due e ripetilo per i tre elementi`); `BOM` is a common noun, not a name
    ("Ability to understand and interpret drawings, BOMs and procedures",
     ["interpret drawings", "interpret BOMs", "interpret procedures"]),
    ("Ability to read and understand technical drawings", ["understand technical drawings"]),
    # b17 [6] what the structure is for names the ask (`fai solo production-grade AI`); a level still a level
    ("Experience in designing deployment architectures for production-grade AI", ["production-grade AI"]),
    ("Production-grade experience with Kubernetes", ["Kubernetes"]),
    ("Experience building data pipelines for Snowflake", ["Snowflake"]),
    # b17 [99] the whole phrase (`usa tutta la frase`): what follows the passion is generic
    ("Passion for New Business", ["Passion for New Business"]),
    ("Passion for new technologies", ["Passion for new technologies"]),
    ("Passion for building scalable systems", ["building systems"]),
    # read on the rule_diff of the answers: `Must have` opening an item was the key of all its parts, and
    # parts with the same key were dropped
    ("Must have the ability to read and comprehend game descriptions, help screens, and pay glasses.",
     ["comprehend game descriptions", "comprehend help screens", "comprehend pay glasses"]),
    ("Must have experience in Python", ["Python"]),
    ("Must have: Python, SQL", ["Python", "SQL"]),
    ("Must be fluent in German", ["language: German"]),
    ("Must have a clear criminal record and a clean driving record", ["clear criminal record", "clean driving record"]),
    ("Must be pursuing a degree in Computer Science", ["education: Student in Computer Science"]),
])
def test_the_users_answers(item, keys):
    assert _keys(item, translated=False) == keys


def test_the_translators_words():
    # b16 [57] the Lithuanian `tarpfunkcinius` (cross-functional) came out `telephonic`
    item = "Gebėjimo savarankiškai organizuoti darbą ir koordinuoti tarpfunkcinius procesus"
    en = atom.repair_translation(item, "The ability to organize work independently and to coordinate telephonic processes")
    assert "cross-functional" in en
    assert _keys(en) == ["autonomy", "coordinate cross-functional processes"]
    # b16 [86] the French `Rigueur et sens de l'organisation` came back half translated
    item = "Rigueur et sens de l'organisation"
    en = atom.repair_translation(item, "Rigueur et sense de l'organisation")
    assert _keys(en) == ["Rigor", "Organizational skills"]
    # control: an English item is left as it is
    assert atom.repair_translation("Telephonic customer support", "Telephonic customer support") == \
        "Telephonic customer support"


@pytest.mark.parametrize("item,keys", [
    # found while reading batch 14: `work in` was cut before the soft skill was read
    ("Ability to work in a team", ["teamwork"]),
    ("Ability to collaborate with cross-functional teams", ["teamwork"]),
    # `Clean` opened the bullet and was read as a name
    ("Clean code", ["Clean code"]),
    ("Passion for clean code", ["clean code"]),
    # a version with `or higher` is the product
    ("Experience with Java 8 or higher", ["Java"]),
    ("Python 3.8 or higher", ["Python"]),
    # the right to work
    ("Right to work in the EU", ["Eligible to work in the EU"]),
    # the kinds of testing
    ("Experience with testing (unit, integration, e2e)", ["unit testing", "integration testing", "e2e testing"]),
    # the frame stays over a quality alone, not over a soft skill, a name or an activity
    ("Strong technical skills", ["technical skills"]),
    ("Technical understanding", ["Technical understanding"]),
    ("Knowledge of the market", ["knowledge of the market"]),
    ("Excellent communication skills", ["communication"]),
    ("Strong analytical skills", ["analytical skills"]),
    ("Strong IT skills", ["IT"]),
    ("Strong presentation skills", ["presentation"]),
    ("Understanding of customer needs", ["customer needs"]),
    # `working` before what is known is the level; with a name the name wins
    ("Working knowledge of SQL", ["SQL"]),
    ("Experience working with Python", ["Python"]),
    # the French order rule does not touch what is already in order
    ("Experience in system administration or system engineering", ["system administration", "system engineering"]),
    ("Experience in network administration or network engineering", ["network administration", "network engineering"]),
    ("Experience in data engineering or data science", ["Data engineering", "Data science"]),
    # one object behind `with`: each name keeps it (rules 0.4.14)
    ("Experience building APIs with Flask, Django or FastAPI", ["Flask", "Django", "FastAPI"]),
    # a sector after a practice goes aside; the sector alone is the ask
    ("Experience in the banking industry", ["banking industry experience"]),
    # shifts with no kind stay as written
    ("Willingness to work shifts", ["Willingness to work shifts"]),
    ("Willingness to work night shifts", ["night shifts"]),
    # names in a list stay a list
    ("Strong proficiency in Python, Java and Go", ["Python", "Java", "Go"]),
    ("Experience with Power BI and Tableau", ["Power BI", "Tableau"]),
    ("Experience with Azure DevOps Server and Azure DevOps Services", ["Azure DevOps"]),
    ("Knowledge of PL/SQL", ["PL/SQL"]),
    ("Familiar with Spring Boot/Cloud", ["Spring Boot", "Spring Cloud"]),
    ("Experience with HTML/CSS", ["HTML/CSS"]),
    ("Experience with client/server architecture", ["client/server architecture"]),
    # an open alternative of another kind is still asked
    ("Experience in banking, insurance or other financial services", ["banking", "insurance", "financial services"]),
    ("Experience in banking or another regulated industry", ["banking"]),
    ("Experience in fintech or banking", ["fintech", "banking"]),
    ("Experience in project or programme management", ["project management"]),
    # the similar role is prior experience, as before
    ("5 years of experience in a similar role", ["prior experience"]),
    # a heading over names
    ("Data Science: Python, R, SQL", ["Python", "R", "SQL"]),
    # `data` keeps the reading of the explorer's merges
    ("data analysis and reporting skills", ["Data analytics", "reporting"]),
    ("Degree in Computer Science or a comparable qualification", ["education: Degree in Computer Science"]),
    # read on the rule_diff of batches 1-17 (7,000 items), each a reading an early draft of these rules broke:
    # examples after `like` (not `concepts and tools` as a context)
    ("Basic Test Automation Concepts and Tools like Selenium, Karate DSL, Playwright",
     ["Selenium", "Karate DSL", "Playwright"]),
    # a version already in a bracket
    ("Strong knowledge of Java (Java 8 or higher)", ["Java"]),
    # `especially` before a setting or a name keeps its reading; before activities it is `including`
    ("Hands-on mentality and craftsmanship, especially in wiring work", ["mentality", "craftsmanship"]),
    ("Strong understanding of database platforms, particularly NoSQL", ["database platforms", "NoSQL"]),
    # a word in -al is no quality of a skill by its ending
    ("Understanding of secure disposal", ["disposal"]),
    # `-minded` after a word that is no name is a trait
    ("Craft-minded", ["Craft-minded"]),
    # the French order rule only right after its preposition
    ("4+ years' experience in IT support, IT Operations or system administration",
     ["IT support", "IT Operations", "system administration"]),
    # a heading that asks through a frame gives its level to each name; a plain heading goes
    ("Basic understanding of key protocols: BACnet, MODBUS, SNMP", ["BACnet", "MODBUS", "SNMP"]),
    ("Languages: Spanish, English and German (desirable)", ["language: Spanish", "language: English", "language: German"]),
    # what is produced stays with its verb; only qualities of reporting go aside
    ("Ability to create reports", ["create reports"]),
    ("Experience producing technical documentation", ["producing technical documentation"]),
    # two soft skills with a context: the rules of 0.4.14
    ("Excellent collaboration and communication skills across technical and non-technical stakeholders",
     ["teamwork", "communication"]),
    # best practices after two verbs, or after one thing, keep their reading
    ("Experience recommending and evangelising engineering best practices", ["engineering best practices"]),
    ("Strong understanding of BI architecture and reporting best practices", ["BI architecture", "reporting best practices"]),
    # alone or together
    ("Ability to work independently or collaboratively", ["autonomy", "teamwork"]),
    # `Preferred` before a heading, `Desirable` before two asks: as before
    ("Preferred industry: Automotive, with consideration also given to the consumer electronics sector.",
     ["Automotive", "consideration also given to the consumer electronics sector"]),
    # a list after `, with experience` is still split
    ("Proficiency in Python, with experience developing, testing, and documenting code.",
     ["Python", "developing code", "testing code", "documenting code"]),
    # the order as written
    ("Good process understanding", ["process understanding"]),
    ("Strong C/C++ programming skills, system understanding, and debugging abilities",
     ["C", "C++", "system understanding", "debugging"]),
    ("A collaborative mindset with a passion for solving problems as part of a team", ["teamwork", "problem solving"]),
])
def test_controls_of_0420(item, keys):
    assert _keys(item, translated=False) == keys


def test_with_experience_is_context():
    # what the user's notes set aside stays readable in `extra`
    rows = _rows("Strong proficiency in C, with experience writing firmware for microcontrollers", translated=False)
    assert rows[0][0] == "C" and "firmware" in rows[0][1]
