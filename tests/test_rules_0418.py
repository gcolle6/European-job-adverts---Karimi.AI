"""Rules 0.4.18: the review of the explorer (the user, 2026-12-04).

    python -m pytest tests/test_rules_0418.py

`New project/REVISIONE_EXPLORE_2026-12-02.md`, parts A and E: the same requirement under two or
more names in the explorer is one, under the name that says it best, decided on what each entry
holds (its items), not on its name. Approved as proposed, the recommendations included, with one
change by the user: `Trustworthiness` is a trait, so the trust services, TrustZone and Trust &
Safety it held go to an entry of their own, `Trust services`.

Fixed rules, not a one-off: the wordings are merged in `normalise_req._MERGES`, so a new batch
writes the agreed name, and the topics of rows already stored are joined when the explorer is
built (`explore._merged`), so old and new rows meet under one entry.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import atomise as atom, config, normalise_req, pos  # noqa: E402
from karimi_normalise import categories, explore  # noqa: E402


def _keys(item: str) -> list[str]:
    config.SPLIT_REPAIRS, config.SPLIT_POS = True, True
    pos.prime([item])
    atoms, _ = atom.route(item)
    norms = [normalise_req.normalise_requirement(a, True) for a in atoms]
    keep = normalise_req.keep_once(norms)
    return [normalise_req.decompose(n)["key"] for n, k in zip(norms, keep) if k]


# --- the explorer: every approved topic joins its requirement ---------------------------------

# (number in the review, target topic, source topics), topics as the explorer stores them
JOINS = [
    ("A1", "python", ["practice of python"]),
    ("A2", ".net", ["net core"]),
    ("A3", "graphql", ["graphql apis"]),
    ("A4", "data analytics", ["data analysis", "data & analytics"]),
    ("A5", "data warehousing", ["data warehouse", "data warehousing concepts"]),
    ("A6", "ai", ["artificial intelligence concepts", "ai-driven"]),
    ("A7", "ai agents", ["agents", "agentic systems"]),
    ("A9", "affinity with data", ["comfortable working with data"]),
    ("E14", "big data", ["large datasets"]),
    ("A10", "ci/cd", ["ic/cd"]),
    ("A11", "gitlab ci", ["gitlab ci/cd"]),
    ("A12", "cloud-native architectures", ["cloud infrastructure"]),
    ("A14", "disaster recovery", ["recovery"]),
    ("A15", "oauth", ["oauth2"]),
    ("A16", "owasp", ["owasp top 10"]),
    ("A17", "identity and access management", ["iam", "identity & access management", "identity",
                                                     "access management", "access control"]),
    ("A18", "nist", ["nist csf"]),
    ("E4", "cybersecurity", ["it security"]),
    ("E14", "linux", ["linux system administration"]),
    ("A19", "software testing", ["testing practices"]),
    ("A20", "version control", ["version control systems", "standard tools for source control"]),
    ("A21", "object-oriented programming", ["oop"]),
    ("A22", "test-driven development (tdd)", ["test-driven development", "tdd"]),
    ("A23", "software development lifecycle", ["sdlc", "full software development lifecycle"]),
    ("A24", "backend development", ["backend", "backend engineering"]),
    ("A25", "operating systems", ["os"]),
    ("A26", "quality assurance", ["qa"]),
    ("A27", "concurrency and multithreading", ["multithreading", "concurrency"]),
    ("A28", "leading engineering teams", ["leading development teams", "engineering teams", "leading technical teams"]),
    ("A29", "documentation", ["technical documentation", "structured approach to documentation"]),
    ("A31", "product lifecycle management", ["product lifecycle management", "plm"]),
    ("A32", "mobile development", ["mobile applications"]),
    ("A33", "system integration", ["application integration"]),
    ("E14", "embedded systems", ["embedded software"]),
    ("E14", "web development", ["web"]),
    ("A34", "microsoft office", ["office tools", "ms office programs"]),
    ("A35", "microsoft 365", ["office 365", "m365"]),
    ("A36", "sharepoint", ["sharepoint online"]),
    ("A37", "sap", ["sap erp"]),
    ("A38", "business intelligence", ["bi tools", "business intelligence"]),
    ("A39", "it service management", ["itsm", "it service management"]),
    ("A40", "project management", ["it project management", "leading projects"]),
    ("A41", "continuous improvement", ["process analysis"]),
    ("A42", "structured working methods", ["structured way of working"]),
    ("A43", "work experience", ["prior experience"]),
    ("A44", "scrum", ["scrum master"]),
    ("A45", "prioritization", ["manage multiple tasks", "manage multiple priorities", "prioritize tasks",
                               "manage multiple projects simultaneously"]),
    ("E14", "time management", ["meet deadlines"]),
    ("A46", "willingness to travel", ["travel availability"]),
    ("A47", "driving licence", ["permit b valid"]),
    ("E14", "electrical engineering", ["electrical"]),
    ("E14", "sales", ["sales cycles"]),
    ("A48", "communication", ["written and verbal communication skills", "high level of communication",
                              "communicate technical concepts clearly", "communicate complex technical concepts clearly",
                              "explain technical concepts to non-technical audiences",
                              "communication across non-technical stakeholders", "stakeholder communication",
                              "communication with technical teams", "customer-facing communication"]),
    ("A49", "teamwork", ["joy in teamwork", "team-player who works well in a global team"]),
    ("E14", "cross-functional teams", ["work cross-functionally", "multidisciplinary teams",
                                       "collaborating across multiple teams"]),
    ("A50", "problem solving", ["solve complex technical problems", "problem solver with creative solutions"]),
    ("A51", "autonomy", ["self-employment"]),
    ("A52", "rigor", ["rigorous"]),
    ("A53", "detail oriented", ["detailed", "accuracy"]),
    ("A54", "organizational", ["organized"]),
    ("A55", "willingness to learn", ["eager to learn", "learn quickly"]),
    ("A57", "passion", ["passionate about technology"]),
    ("A58", "results oriented", ["focus on results", "goal oriented"]),
    ("A59", "customer-centric mindset", ["customer orientation", "service orientation", "meaning of service"]),
    ("A61", "interpersonal", ["relationship", "interact with various interlocutors"]),
    ("A62", "stakeholder management", ["stakeholders"]),
    ("A63", "influence senior stakeholders", ["c-level"]),
    ("A64", "leadership", ["team leadership", "lead", "leading teams"]),
    ("A66", "innovation", ["propose innovative solutions"]),
    ("A67", "work under pressure", ["stress-resistant"]),
    ("E5", "proactive", ["initiative", "self-starter"]),
    ("E6", "adaptability", ["flexibility"]),
    ("E14", "customer-facing role", ["customer-facing technical role", "client-facing"]),
    ("E14", "international environment", ["multicultural environment"]),
    ("E8", "product ownership", ["product owner"]),
    ("E9", "engineering school", ["graduated from an engineering school"]),
    ("A68", "english", ["the english", "ease with english"]),
    ("A68", "dutch", ["the dutch"]),
    ("A69", "education: degree in information technology", ["education: degree in it"]),
    ("A69", "education: bachelor in information technology", ["education: bachelor in it", "education: bachelor in ict"]),
    ("A69", "education: master in information technology", ["education: master in it"]),
    ("A70", "education: master in artificial intelligence", ["education: master in ai"]),
    ("A71", "education: degree in electronic engineering", ["education: degree in electronics"]),
    ("A71", "education: master in electronic engineering", ["education: master in electronics"]),
    ("A73", "education: master (any field)", ["master's", "bac+5"]),
    ("A73", "education: bachelor (any field)", ["bachelor's", "hbo"]),
    ("A73", "education: degree (any field)", ["degree programme",
                                               "successful completion of technical or business studies"]),
    ("A74", "education: master in science", ["education: master in scientific"]),
    ("E10", "education: degree in business administration", ["education: degree in business"]),
    ("E10", "education: master in business administration", ["education: master in business"]),
    ("E11", "education: bachelor in cybersecurity", ["education: bachelor in information security"]),
    ("E12", "education: degree in computer science", ["education: degree in informatics"]),
]


@pytest.mark.parametrize("num,target,sources", JOINS, ids=[f"{j[0]}-{j[1]}" for j in JOINS])
def test_each_approved_topic_joins_its_requirement(num, target, sources):
    for s in sources:
        assert explore._merged(s) == explore._merged(target), (num, s)


@pytest.mark.parametrize("topic", [
    # A13 and A60 not merged: `cloud` holds Cloudera and Cloudflare, `trustworthiness` is a trait
    "cloud", "trustworthiness", "reliability",
    # E13 and E14 not merged: data management is not data science; metrics are also monitoring
    "education: degree in data", "education: master in data", "metrics", "kpis",
    # A72 not merged: a third are degrees in communication and media
    "education: degree in communications engineering",
    # the two that stay apart by the convention of 2026-11-26 and the review
    "security", "coaching", "test automation frameworks", "automated testing", "customer service",
])
def test_the_topics_not_approved_stay_their_own(topic):
    assert explore._merged(topic) == topic


@pytest.mark.parametrize("core,topic,entry", [
    # each name the rules write, sent through the frozen dictionary 0.4.6 (2026-12-04): the topic
    # it got, and the entry the explorer counts it under. The rule decides, not the clustering.
    ("Backend development", "frontend development", "backend development"),
    ("Embedded systems", "systems", "embedded systems"),
    ("Operating systems", "linux systems", "operating systems"),
    ("Product ownership", "ownership", "product ownership"),
    ("AI agents", "ai", "ai agents"),
    ("Managing senior stakeholders", "stakeholders", "managing senior stakeholders"),
    # names of earlier reviews, moved on the user's call the same day
    ("Data science", "data engineering", "data science"),
    ("Solution architecture", "solution oriented", "solution architecture"),
    ("AI tools", "ai", "ai tools"), ("AI engineering", "ai", "ai engineering"),
])
def test_a_name_the_rules_fixed_is_its_own_entry_whatever_its_topic(core, topic, entry):
    r = {"counted": True, "route": "rules", "req_topic": topic, "match": "known", "core": core, "space": ""}
    assert explore.keep(r) is None                       # `systems` is generic: kept all the same
    assert explore._merge_q(explore._req(r))[0] == entry
    # control: a core the rules did not fix keeps its topic
    other = {**r, "core": "React"}
    assert explore._merge_q(explore._req(other))[0] == explore._merged(topic)


def test_a_new_name_the_dictionary_cannot_place_is_written_in_its_known_spelling():
    # an acronym in brackets counts as a name no known core carries: `Identity and access management
    # (IAM)` came out `nuovo`, and the explorer drops a row with no topic. The rules write the known
    # spelling; a reader sees the acronym.
    for core in ("Identity and access management", "Software development lifecycle", "Business Intelligence",
                 "IT service management", "Product lifecycle management"):
        assert normalise_req.soft_group(core) == core
        assert explore.SHOWN_AS[core.lower()].startswith(core)
    # the trait `Structured` is the structured working methods (it was dropped as generic)
    assert normalise_req.soft_group("Structured") == "Structured working methods"
    assert normalise_req.soft_group("structured approach to work") == "structured approach to work"


def test_the_topic_of_debris_is_not_an_entry():
    # `leergier` showed as `And` (and, combine, winform, prompt, vault) once the floor went to 0.4
    r = {"counted": True, "route": "rules", "req_topic": "leergier", "match": "known", "core": "and", "space": ""}
    assert explore.keep(r) == "generic"
    # and the rows stored before the word joined the list leave too, when the explorer is built
    rows = [{"k": f"k{i}", "c": f"c{i % 10}", "country": "Germany", "sen": "Senior", "role": "Data Engineer",
             "src": "export", "rv": "0.4.17",
             "r": [["leergier", "and", "", "", "and", "", ""], ["python", "python", "", "", "Python", "", ""]]}
            for i in range(40)]
    index, _ = explore.aggregate(rows, lambda names, spaces: ["Other"] * len(names), {})
    assert [r["name"] for r in index["requirements"]] == ["Python"]


def test_trust_services_and_webhooks_leave_the_topic_the_dictionary_gave_them():
    q = ["trustworthiness", "g", "", "", "trust services", "", ""]
    assert explore._merge_q(q)[:1] == ["trust services"] and explore._merge_q(q)[4] == "Trust services"
    for core in ("Trust & Safety", "TrustZone", "Trust zone applets"):
        assert explore._merge_q(["trustworthiness", "g", "", "", core, "", ""])[0] == "trust services"
    assert explore._merge_q(["web", "g", "", "", "webhooks", "", ""])[0] == "webhooks"
    # controls: the trait stays the trait, a web application is web development
    assert explore._merge_q(["trustworthiness", "g", "", "", "Trustworthy", "", ""])[0] == "trustworthiness"
    assert explore._merge_q(["trustworthiness", "g", "", "", "build trust", "", ""])[0] == "trustworthiness"
    assert explore._merge_q(["web", "g", "", "", "web applications", "", ""])[0] == "web development"


def test_a_degree_takes_its_field_full_name_on_old_rows_too():
    assert normalise_req.edu_field("Bachelor in IT") == "Bachelor in Information Technology"
    assert normalise_req.edu_field("Degree in Informatics") == "Degree in Computer Science"
    assert normalise_req.edu_field("Master in Information Security") == "Master in Cybersecurity"
    assert normalise_req.edu_field("Master in scientific") == "Master in Science"
    assert normalise_req.edu_field("Bachelor in Business") == "Bachelor in Business Administration"
    assert normalise_req.edu_field("education: master in ai") == "education: master in artificial intelligence"
    q = ["education: bachelor in electronics", "g", "education", "education", "Bachelor in Electronics", "", "bachelor"]
    assert explore._merge_q(q)[0] == "education: bachelor in electronic engineering"
    assert explore._merge_q(q)[4] == "Bachelor in Electronic Engineering"
    # controls: whole fields only
    for label in ("Degree in Business Informatics", "Master in Business Administration", "Degree in Bioinformatics",
                  "Degree in Information Technology", "Master (any field)", "Degree in IT sector"):
        assert normalise_req.edu_field(label) == label


# --- a new batch: the agreed names are written by the rules ------------------------------------

@pytest.mark.parametrize("core,name", [
    ("OOP", "Object-oriented programming"), ("IC/CD practices", "CI/CD"), ("GitLab CI/CD", "GitLab CI"),
    ("Data Warehouse", "Data warehousing"), ("data warehousing concepts", "Data warehousing"),
    ("agentic systems", "AI agents"), ("Agents", "AI agents"), ("AI-driven", "AI"),
    ("Artificial Intelligence Tools", "AI"), ("NET Core", ".NET"), (".NET Core", ".NET"), ("OAuth2", "OAuth"),
    ("OWASP Top 10", "OWASP"), ("NIST CSF", "NIST"), ("IAM", "Identity and access management"),
    ("Identity & Access Management", "Identity and access management"), ("IT security", "Cybersecurity"),
    ("Linux system administration", "Linux"), ("TDD", "Test-driven development (TDD)"),
    ("Test-driven", "Test-driven development (TDD)"),
    ("SDLC", "Software development lifecycle"), ("QA", "Quality assurance"), ("OS", "Operating systems"),
    ("Multithreading", "Concurrency and multithreading"), ("PLM", "Product lifecycle management"),
    ("Office 365", "Microsoft 365"), ("M365", "Microsoft 365"), ("SharePoint Online", "SharePoint"),
    ("SAP ERP", "SAP"), ("BI tools", "Business Intelligence"), ("ITSM", "IT service management"),
    ("IT project management", "Project management"), ("Scrum Master", "Scrum"), ("Permit B", "Driving licence"),
    ("Permit B valid compulsory", "Driving licence"), ("Meet deadlines", "time management"),
    ("Manage multiple priorities", "Prioritization"), ("Self-starter", "Proactive"), ("Initiative", "Proactive"),
    ("Flexibility", "adaptability"), ("Goal oriented", "Results oriented"), ("Learn quickly", "Willingness to learn"),
    ("fast learner", "Willingness to learn"), ("Eager to learn", "Willingness to learn"),
    ("Precision", "Detail oriented"), ("Sense of detail", "Detail oriented"), ("Stress-resistant", "Work under pressure"),
    ("C-level", "Managing senior stakeholders"), ("Product Owner", "Product ownership"),
    ("Client-facing", "Customer-facing role"), ("Multicultural environment", "International environment"),
    ("Self-employment", "autonomy"), ("Written and verbal communication skills", "communication"),
    ("relationship-building", "interpersonal"), ("Relationship", "interpersonal"),
    ("webhooks", "Webhooks"), ("trust services", "Trust services"), ("Trust & Safety", "Trust services"),
    ("Leading technical teams", "Leading engineering teams"), ("Leading teams", "Leadership"),
    ("Embedded software", "Embedded systems"), ("Large datasets", "Big Data"), ("Electricity", "Electrical Engineering"),
])
def test_a_new_batch_writes_the_agreed_name(core, name):
    assert normalise_req.soft_group(core) == name


@pytest.mark.parametrize("core", [
    # a role, sales, and what is not leading people; `lead` alone as a trait took its context
    "Lead developer", "lead generation", "Technical lead", "lead", "Leads",
    # customer accounts and the database are not the trait (rules 0.4.17)
    "customer relationship management", "relationship management", "Relational SQL", "relational",
    # a topic's name that is not how its requirement is written: joined in the explorer only;
    # `access control` kept as written since rules 0.3.0
    "cloud infrastructure", "engineering teams", "process analysis", "Detailed", "access control",
    # near, and different
    "cloud-native development", "Agentforce", "identity resolution", "access control systems", "metrics", "KPIs",
    "Security", "Information security", "data management", "mobile devices", "Coaching", "Mentoring",
    "structured approach to work", "test automation", "automated testing frameworks", "Trustworthy", "build trust",
    "Trusted advisor", "Customer service", "Business Informatics", "Electronics",
    # read on the diff of every topic: a trait, and organising oneself
    "Intercultural", "Self-organized",
])
def test_controls_keep_their_name(core):
    assert normalise_req.soft_group(core) == core


def test_every_agreed_name_is_already_itself():
    # a name the rules write must not be renamed again on the next pass
    names = {name for _, name in normalise_req._MERGES}
    for name in names:
        assert normalise_req.soft_group(name).lower() == name.lower(), name


@pytest.mark.parametrize("item,keys", [
    # `practice` and `smooth` are ways of speaking a language (the explorer's `Practice in English`)
    ("Practice of English", ["language: English"]),
    ("Smooth English", ["language: English"]),
    # with an audience, the audience goes aside, as on 2026-11-26
    ("Explain technical concepts to non-technical audiences", ["communication"]),
    # read on the rule_diff: `lead` as a trait took the context and lost the requirement
    ("Leads with strong agile project management skills", ["Leads with strong agile project management skills"]),
    # and two traits under one kind-word split, as `analytical and creative problem-solving` (0.4.16)
    ("Strong analytical and complex problem-solving skills", ["analytical skills", "problem solving"]),
    # degrees: the field's full name (E10, E11, E12)
    ("Bachelor in Business", ["education: Bachelor in Business Administration"]),
    ("Master in Information Security", ["education: Master in Cybersecurity"]),
    ("Degree in Informatics", ["education: Degree in Computer Science"]),
    # controls: a degree's other fields stay as written
    ("Degree in Business Informatics", ["education: Degree in Business Informatics"]),
    ("Degree in Computer Science", ["education: Degree in Computer Science"]),
])
def test_a_new_batch_reads_the_items(item, keys):
    assert _keys(item) == keys


def test_the_new_names_have_their_category():
    names = ["Engineering school", "Identity and access management (IAM)", "Trust services", "Product ownership"]
    got = categories.categorise(names, ["", "", "", ""], {}, prototypes=False)
    assert got == [categories.EDUCATION, "Security & networks", "Security & networks", "Methods & management"]
