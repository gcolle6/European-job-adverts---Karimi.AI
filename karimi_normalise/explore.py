"""The site's explorer, kept up to date by the runs: counts of adverts per requirement.

    python -m karimi_normalise.explore --base <out.jsonl>     # the export's adverts, from the batch (local)
    python -m karimi_normalise.explore --base <out.jsonl> --source strategy-and-consulting <batch> <export>
    python -m karimi_normalise.explore --rebuild              # rebuild from the store (KARIMI_STORE)
    python -m karimi_normalise.explore --contribute <job>     # one checked run, then rebuild

**Role families** (the user, 2026-12-09). From that day only strategy and
consulting adverts are processed; the software and data adverts are the ones
of before. Every advert carries its family (`fam`, a key of FAMILIES; a row
stored before the field existed is software and data, there was nothing
else), and the explorer is built once per family and once for all of them
together, when there is more than one. One dictionary serves both, so
`English` is one requirement in either and the joint counts add up. Each
view applies the floors to its own adverts: a requirement can be shown for
all families together and not for one alone.

**Sources** (same day). The floor of MIN_COMPANIES companies keeps one
employer's advert, posted many times, from passing for a trend. The strategy
export names no company, so where an advert has none its SOURCE is its list
of requirements (`t`, a hash of the `must_have` items): 633 lists repeat in
that export, one 33 times, the same advert posted again. The floor counts
sources: a company where the export names it, the list where it does not.
Weaker than companies (one employer with eight different adverts passes), so
the index says how many adverts name their company (`companies_named`).

Decided 2026-11-15 with Karimi's agreement: every run that passes its check
adds its adverts to the explorer, so a requirement already listed gains
counts and a new one appears once enough adverts and companies ask for it.
Before, the explorer was built once from the August export and committed to
the site by hand.

Two gates, both written down so a reader can see why a count is or is not there:

* **the run** (`gate`): the check's judge passed its planted pairs and the
  check's error estimate is not red (under 6% of requirements estimated
  wrong). Until 2026-11-16 a splitting signal out of range blocked too; it
  kept batch 2 out at 2.0264 requirements per item against a normal 2.0253,
  an unusual shape and no measured error, and since the colour follows
  errors (the user's call) a shape is at most a yellow that does not block.
  The dictionary-coverage signals (`share_known`, `share_nuovo`, ...) never
  blocked: they measure how new the adverts are, and new adverts are what
  should come in;
* **each requirement** (`keep`): counted (not optional), not from an item
  whose split came out broken, placed in the dictionary's space with a topic,
  not a degree the inspector flags (`errors.degree_flag`), not a generic word.
  An item kept whole because it looked compound IS counted: dropping them
  was tried on 2026-11-15 and took `Written and verbal communication skills`
  (359 adverts), `Linux system administration` and 61 more off the list, one
  requirement each by the count convention. A compound that is not one
  rarely reaches the floors, and too many of them in a run block the run
  (`share_items_llm`).

The same `keep` runs on the export's adverts (`base_rows`), so the August
adverts and the runs' adverts are counted by one rule. An advert counts once:
its key is a hash of the id it was sent with, so the same advert sent twice,
or an advert of the export sent again, is one advert. What is stored is
counts' raw material only: the advert's key and its company as hashes, its
country, seniority and role, and per requirement the normalised fields. No
text of an advert. The floors (`MIN_ADS` adverts from `MIN_COMPANIES`
companies) still decide what is shown, and above them a floor per category
(`TAIL_RATIO` of its median, 2026-12-01) whose tail the index lists for reading.

In the store, outside `jobs/` so the 30-day deletion leaves it:

* `explore/base.jsonl`           the export's adverts, uploaded with the dictionary;
* `explore/runs/<job>.jsonl`     one checked run's adverts, if it passed;
* `explore/decisions/<job>.json` every run's decision, passed or not, and why;
* `explore/index.json`, `explore/requirements.json`, `explore/built.json`,
  `explore/categories.json`      what the API serves, and the category cache.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import statistics
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pandas as pd

from . import categories, errors
from .store import jf, now, open_store, read_json, write_json

FAMILY = "Software and data"
# The role families, key -> name, in the order the site lists them (the user, 2026-12-09).
FAMILIES = {"software-and-data": FAMILY, "strategy-and-consulting": "Strategy and consulting"}
DEFAULT_FAMILY = "software-and-data"         # a row with no `fam`: stored before families existed
ALL, ALL_NAME = "all", "All families"        # the joint view, made when there is more than one family
# Where each family's base adverts come from, for the index's one-line description.
EXPORT_OF = {"software-and-data": "European export of August 2026",
             "strategy-and-consulting": "European export of December 2026"}
MIN_ADS = 30
MIN_COMPANIES = 8
MIN_ROLE_ADS = 40
MIN_GROUP_ADS = 100          # a seniority level or a country, to be shown at all
MIN_JOINT = 20
# Above the floors, a floor per category (the user, 2026-12-01): a requirement is not
# shown when it has fewer than TAIL_RATIO times the adverts of its category's typical
# requirement (the median), so the floor follows the shape of the category. A flat one
# (all between 30 and 35) hides nothing; a tall head with a long tail hides the tail.
# Not the mean: counts are skewed (English alone puts Languages' mean at 1,119 against a
# median of 154). Not mean minus a deviation either: a narrow category has a tiny one,
# and 30 against 32 would look far. The first version (the rarest 20% of every
# category, same day) hid a fifth of a flat category too; the user's objection.
# Hides nothing in a category of fewer than TAIL_MIN_REQUIREMENTS, nor in Languages
# and Education, where each requirement is a different thing (the user, 2026-12-01).
# What it hides is listed in the index (`tail`) for reading: rare names are where a
# variant of a frequent requirement (`Practice of Python`, `The English`) or one in the
# wrong category ends up. Measured on the person's reviews of batches 1-12: the hidden
# tail is NOT wrong more often than what stays. First version: 5.6% of 36 reviewed
# requirements against 14.8% of 963 (inspector 2.2% against 6.1%); this one, on the
# export alone: 16.7% of 6 against 14.8% of 957 (inspector 3.1% against 6.2%), too
# few hidden requirements reviewed to tell a difference. Errors rise
# below the floor of 30 adverts (20% of items, 50% when the requirement is not in the
# export at all), which was never shown. So it is a cleaner list and a reading list,
# not an error filter.
# 0.4 since 2026-12-04 (the user's call, rules 0.4.18): the review's merges took the small
# variants out, so every category's median rose and at 0.5 the floor hid 26 real
# requirements that were shown (Scala, NLP, Datadog, Storytelling); at 0.4 none that was
# shown is hidden, and 17 rare but real ones come back (Swift, Penetration testing).
# Measured on the export's adverts, 2026-12-04.
TAIL_RATIO = 0.4
TAIL_MIN_REQUIREMENTS = 20
TAIL_EXEMPT = (categories.LANGUAGES, categories.EDUCATION)
TOP_ROLES, TOP_WITH = 12, 30
SENIORITY = ["Internship", "Junior", "Mid-level", "Senior"]   # C-Level: 53 adverts, too few
LEVELS = ["basic", "good", "strong", "advanced", "expert"]    # the five level words, by intensity
ASKED = {"experience": "As experience", "competence": "As a skill", "ability": "As an ability",
         "language": "As a language", "education": "As a degree", "": "Named alone"}
# The degree an education requirement asks for (`normalise_req.DEGREES`), lowest first.
# `school` (the school-leaving diploma) since rules 0.4.7
DEGREES = ["school", "student", "bachelor", "master", "phd", "mba", "degree"]
DEGREE_NAME = {"school": "High school diploma", "student": "Student", "bachelor": "Bachelor", "master": "Master", "phd": "PhD", "mba": "MBA",
               "degree": "Any degree"}
# The export writes countries in their own language, the runs sometimes as ISO codes.
COUNTRY_EN = {
    "Deutschland": "Germany", "Nederland": "Netherlands", "España": "Spain", "België": "Belgium",
    "Italia": "Italy", "Sverige": "Sweden", "Polska": "Poland", "Schweiz": "Switzerland", "România": "Romania",
    "Österreich": "Austria", "Česko": "Czechia", "Danmark": "Denmark", "Ελλάδα": "Greece",
    "Magyarország": "Hungary", "България": "Bulgaria", "Slovensko": "Slovakia", "Suomi": "Finland",
    "Éire": "Ireland", "Norge": "Norway", "Brasil": "Brazil",
    "DE": "Germany", "NL": "Netherlands", "ES": "Spain", "BE": "Belgium", "IT": "Italy", "SE": "Sweden",
    "PL": "Poland", "CH": "Switzerland", "RO": "Romania", "AT": "Austria", "CZ": "Czechia", "DK": "Denmark",
    "GR": "Greece", "HU": "Hungary", "BG": "Bulgaria", "SK": "Slovakia", "FI": "Finland", "IE": "Ireland",
    "NO": "Norway", "FR": "France", "GB": "United Kingdom", "UK": "United Kingdom", "PT": "Portugal",
    "LU": "Luxembourg", "LT": "Lithuania", "US": "United States", "USA": "United States", "IN": "India",
    "CA": "Canada", "BR": "Brazil", "JP": "Japan", "KE": "Kenya", "NG": "Nigeria", "MX": "Mexico",
    "CN": "China", "SG": "Singapore", "AU": "Australia",
    "HR": "Croatia", "EE": "Estonia", "LV": "Latvia", "SI": "Slovenia", "MT": "Malta", "CY": "Cyprus",
    "RS": "Serbia", "IS": "Iceland", "AE": "United Arab Emirates", "Hrvatska": "Croatia", "Suisse": "Switzerland",
    "Svizzera": "Switzerland", "Belgique": "Belgium", "Österreich ": "Austria", "Lietuva": "Lithuania",
    # European countries the strategy export writes as ISO codes, missing until 2026-12-09: 82 of its
    # adverts would have left the counts as non-European (Ukraine 47, North Macedonia 13, Monaco 11 ...)
    "UA": "Ukraine", "MK": "North Macedonia", "MC": "Monaco", "LI": "Liechtenstein", "BA": "Bosnia and Herzegovina",
    "ME": "Montenegro", "MD": "Moldova", "AL": "Albania", "XK": "Kosovo", "AD": "Andorra", "SM": "San Marino",
    "VA": "Vatican City",
    # named, but not in EUROPE (the user's Europe, 2026-11-26)
    "TR": "Turkey", "GE": "Georgia", "RU": "Russia", "BY": "Belarus",
}

# The explorer counts European adverts only (the user, 2026-11-26): the new postings sent
# through the API come from everywhere (the United States, India, China ...). Geographic
# Europe: the EU, the EEA, the United Kingdom, Switzerland, the Western Balkans, Moldova,
# Ukraine and the microstates; not Turkey, the Caucasus or Russia. An advert with no
# country counts only when it comes from the European export.
EUROPE = {
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France",
    "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands",
    "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden",
    "Iceland", "Liechtenstein", "Norway", "Switzerland", "United Kingdom",
    "Albania", "Bosnia and Herzegovina", "Kosovo", "Montenegro", "North Macedonia", "Serbia", "Moldova", "Ukraine",
    "Andorra", "Monaco", "San Marino", "Vatican City",
}


def in_europe(rows: list[dict]) -> list[dict]:
    """The adverts the explorer counts: a European country, or no country from the export.

    The country is named again here, so a row stored before its code was known
    (`UA` until 2026-12-09) is read as the country it is."""
    rows = [{**r, "country": COUNTRY_EN.get(r.get("country") or "", r.get("country") or "")} for r in rows]
    return [r for r in rows if r["country"] in EUROPE or (not r["country"] and r.get("src") == "export")]


def family_key(value) -> str | None:
    """The family key of a posting's `family` field: a key or a name, any case; none is software
    and data (every advert before 2026-12-09). An unknown family is None: never counted as another."""
    v = " ".join(str(value or "").split()).casefold()
    if not v:
        return DEFAULT_FAMILY
    for k, name in FAMILIES.items():
        if v in (k, name.casefold()):
            return k
    return None


def fam(row: dict) -> str:
    """The family of a stored advert row."""
    return row.get("fam") or DEFAULT_FAMILY


def template_key(items) -> str:
    """An advert's list of requirements, as a source: the same list posted again is the same source.

    Order, case and spacing do not make another list."""
    if isinstance(items, str):
        items = items.split("\n")
    norm = sorted({" ".join(str(x).split()).casefold() for x in items or [] if str(x).strip()})
    return _hash("template:" + "\n".join(norm)) if norm else ""

# Objects that name no requirement on their own: fragments of the frame.
GENERIC = {
    # `comparable qualification` and `methodologies` once the list around them is gone (2026-11-10)
    "qualification", "methodologies",
    # one word left from a broken split, read on the list 2026-11-11
    "ample", "have", "higher", "highly", "large", "problem", "position", "well", "field", "function",
    "demonstrate", "role", "user", "setting up", "synthesis", "listening",
    "technical", "equivalent", "work", "it", "development", "business", "experience", "data", "engineering",
    "tools", "team", "industry", "standards", "management", "services", "processes", "organization",
    "structured", "commercial", "production", "frameworks", "relational", "similar application",
    "similar role", "thinking level", "data-management role", "design", "integration", "programming",
    "architecture", "infrastructure", "platform", "systems", "solutions", "technology", "technologies",
    "skills", "knowledge", "environment", "environments", "methods", "concepts", "principles",
    # a topic of debris named after a cut Dutch word (`leergier`): `and`, `combine`, `winform`,
    # `prompt`, `vault`. Shown as `And` once the floor went to 0.4 (the user, 2026-12-04)
    "leergier",
    # dictionary 0.4.9 names the group `process`, not `processes` (above): shown as `Process`,
    # 152 adverts, left for the next round on 2026-12-06 and done in it (2026-12-09)
    "process",
}

# Signals of the run report that say the SPLIT went wrong: these block a run.
# The others measure how much of the run the dictionary already knew.
SPLIT_SIGNALS = ("requirements_per_item", "share_items_llm", "share_items_damaged", "share_one_word")
DROPPED = ("not_counted", "damaged", "no_topic", "degree_suspect", "generic")

BASE, RUNS, DECISIONS = "explore/base.jsonl", "explore/runs/", "explore/decisions/"
INDEX, REQUIREMENTS, BUILT, CATEGORIES = ("explore/index.json", "explore/requirements.json",
                                         "explore/built.json", "explore/categories.json")
# One family's view (`family_files`): INDEX and REQUIREMENTS are the default view, the first of `views`
FAMILY_DIR = "explore/family/"


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def advert_key(posting_id, title: str = "", items: list[str] | None = None) -> str:
    """One advert, one key: its id when it has one, else its title and text."""
    if posting_id not in (None, ""):
        return _hash(f"id:{posting_id}")
    return _hash("text:" + (title or "") + "\n" + "\n".join(items or []))


def obj_of(topic: str) -> str:
    """The explorer's unit, from `req_topic`: one requirement whatever the
    apostrophe or the spacing (`master's` and `master’s` were two before 2026-11-06)."""
    t = (topic or "").removeprefix("language: ").replace("’", "'")
    return " ".join(t.split()).strip().lower()


def keep(r: dict) -> str | None:
    """None if the requirement counts; else why not, one of DROPPED.

    ``r`` carries the requirement's fields under the API's names (`route`,
    `counted`, `space`, `core`, `atom`, `req_topic`)."""
    if r.get("counted") is False or str(r.get("counted")).lower() == "false":
        return "not_counted"
    if r.get("route") == "damaged":
        return "damaged"
    # a name the rules fixed is its own entry, whatever topic the dictionary gave it (OWN_ENTRY)
    own = (r.get("space") or "") != "education" and _merged_core(r.get("core") or "") in OWN_ENTRY
    if not own and (not r.get("req_topic") or r.get("match") == "empty"):
        return "no_topic"
    if errors.degree_flag(r):
        return "degree_suspect"
    if not own and (obj_of(r["req_topic"]) in GENERIC or not obj_of(r["req_topic"])):
        return "generic"
    return None


# The review of the explorer (the user, 2026-12-04, `New project/REVISIONE_EXPLORE_2026-12-02.md`):
# topics of the frozen dictionary whose name is not how their requirement is written, so the
# wording merges of `normalise_req._MERGES` cannot reach them. Read on what each one holds:
# `cloud infrastructure` holds the cloud-native architectures, `engineering teams` leading them,
# `process analysis` process improvement, `detailed` the sense of detail ("Detailed knowledge of
# AWS" is a split to repair, not this). Each topic goes to its requirement; `_merged` then
# applies the wording merges to the result, so both meet under one name.
OBJ_MERGES = {
    "cloud infrastructure": "cloud-native architectures",
    "access control": "identity and access management",
    "lead": "leadership",
    "engineering teams": "leading engineering teams",
    "process analysis": "continuous improvement",
    "detailed": "detail oriented",
    "explain technical concepts to non-technical audiences": "communication",
    "communication across non-technical stakeholders": "communication",
    "communication with technical teams": "communication",
    "the english": "english", "ease with english": "english", "the dutch": "dutch",
    # a degree with no field, written another way: the rules read them as degrees since 0.4.2-0.4.7
    "master's": "education: master (any field)", "bac+5": "education: master (any field)",
    "bachelor's": "education: bachelor (any field)", "hbo": "education: bachelor (any field)",
    "degree programme": "education: degree (any field)",
    "successful completion of technical or business studies": "education: degree (any field)",
}
# Names that are their own requirement wherever the frozen dictionary placed them (2026-12-04).
# Found by sending each name the rules write through the dictionary (a new batch's view):
# `Backend development` sits in the topic `frontend development`, `Embedded systems` in
# `systems` (dropped as generic), `Operating systems` in `linux systems`, `Product ownership`
# in the trait `ownership`, `AI agents` in `ai`, `Managing senior stakeholders` in
# `stakeholders`; `webhooks` in `web`, `trust services` (TrustZone, Trust & Safety) in the
# trait `trustworthiness`. A row whose core is one of them goes to the entry its name makes,
# and is not dropped for its topic (`keep`): the rule decides, not the clustering.
# Names of earlier reviews, found by the same check and moved on the user's call (2026-12-04):
# `Data science` sat in `data engineering`, `Solution architecture` in the trait `solution
# oriented`, `AI tools` and `AI engineering` in `ai`.
# Part D of the review (the user, 2026-12-04): D29 Cloudera and Cloudflare sat in the topic `cloud`;
# D21 the energy sector and D22 the technical training, named by rules 0.4.19, are not the trait
# `energy` or the skill `training` they shared a topic with.
# The same check on dictionary 0.4.7 (rules 0.4.18, 2026-12-04): its clustering placed four names
# elsewhere: `Cloud-native architectures` in `cloud platforms` (66 rows), `Customer-facing role` in
# `customer-centric mindset` (74), `Engineering school` in `engineering`, dropped as generic (16),
# `Frontend development` in `backend development` (82, the mirror of the 0.4.6 placement).
OWN_ENTRY = {"Webhooks", "Trust services", "Backend development", "Embedded systems", "Operating systems",
             "Product ownership", "AI agents", "Managing senior stakeholders",
             "Data science", "Solution architecture", "AI tools", "AI engineering",
             "Cloudera", "Cloudflare", "Energy sector", "Technical training",
             "Cloud-native architectures", "Customer-facing role", "Engineering school", "Frontend development"}
# Names the rules write in their known spelling, so the frozen dictionary can place them: an
# acronym in brackets counts as a name no known core carries, and `Identity and access
# management (IAM)` came out `nuovo`, with no topic, so the explorer dropped it. A reader sees
# them with the acronym, as the review named them.
SHOWN_AS = {
    "identity and access management": "Identity and access management (IAM)",
    "software development lifecycle": "Software development lifecycle (SDLC)",
    "business intelligence": "Business Intelligence (BI)",
    "it service management": "IT service management (ITSM)",
    "product lifecycle management": "Product lifecycle management (PLM)",
}
# Part B of the review (the user, 2026-12-04): the entry is right, its name is not. Keyed by the name
# the explorer would show, so a new dictionary with other topic names still finds it. Read on each
# entry's items first: `Dynamics` is the trait `dynamic` (0 of 77 rows Microsoft Dynamics) and
# `Licensing` is software in 57% of rows, so neither was renamed as proposed.
RENAMED = {
    "AI coding tools": "AI tools", "Messaging": "Messaging systems", "Share": "Knowledge sharing", "Sharing": "Knowledge sharing",
    "Model production": "Production systems", "Data environments": "Data structures",
    "Technical training in telecommunications": "Technical training", "Engineering training": "Technical training",
    # the same entry, named by another wording in dictionary 0.4.7
    "Training in engineering": "Technical training",
    "Configuration": "Configuration management", "Quantitative": "Quantitative analysis",
    "Mechanical": "Mechanical engineering", "Pharmaceutical skills": "Pharmaceutical industry",
    "Legal skills": "Legislation", "Microsoft": "Microsoft technologies", "IOS": "iOS", "Dbt": "dbt",
    "A/B": "A/B testing", "Supplier": "Supplier management",
    "Currently enrolled in Computer Science": "Student in Computer Science",
}
# Part C (and D19): names that are no requirement, not shown (`By` is `or equivalent by experience`,
# `B2` a level cut from its language, `In` from `working in or with X`); `And` was the topic of debris
# `leergier` (GENERIC), here by its name too, for a dictionary that calls it otherwise
DROPPED_NAMES = {"By", "B2", "B2+", "Subject", "Support", "Science", "And", "In"}


@lru_cache(maxsize=None)
def _merged(obj: str) -> str:
    """The user's merges and soft-skill groups (2026-11-24, 2026-11-26, 2026-12-04), on runs
    made before them too: `team spirit` and `teamwork` are one requirement in the explorer."""
    from karimi import normalise_req

    obj = OBJ_MERGES.get(obj, obj)
    if obj.startswith("education: "):
        # `education: bachelor in it` is `education: bachelor in information technology` (0.4.18)
        return normalise_req.edu_field(obj)
    g = normalise_req.soft_group(obj)
    return g.lower() if g != obj else obj


@lru_cache(maxsize=None)
def _merged_core(core: str) -> str:
    from karimi import normalise_req

    return normalise_req.soft_group(core)


def _merge_q(q: list) -> list:
    """One stored requirement with today's merges: the rows of past runs are kept as
    they were made, so the merges are applied when the explorer is built (2026-11-26)."""
    from karimi import normalise_req

    if q[2] == "education":
        return [_merged(q[0]), q[1], q[2], q[3], normalise_req.edu_field(q[4]), *q[5:]]
    core = _merged_core(q[4])
    return [core.lower() if core in OWN_ENTRY else _merged(q[0]), q[1], q[2], q[3], core, *q[5:]]


def _req(r: dict) -> list:
    core = r.get("core") or ""
    if (r.get("space") or "") != "education":
        from karimi import normalise_req

        core = normalise_req.soft_group(core)
    return [_merged(obj_of(r["req_topic"])), r.get("req_group") or "", r.get("space") or "",
            r.get("head_group") or "", core, r.get("level") or "", r.get("degree") or ""]


def gate(check_out: dict | None) -> tuple[bool, str]:
    """Whether a checked run may add to the explorer, and why in one line."""
    if not check_out:
        return False, "not checked yet"
    if not (check_out.get("canaries") or {}).get("trusted"):
        return False, "no trusted judge on this run: nothing verified its decisions"
    for f in check_out.get("findings") or []:
        if f.get("level") == "health" or (f.get("level") == "errors" and f.get("light") == "red"):
            return False, f"{f.get('code')}: {f.get('what')}"
    est = check_out.get("error_estimate")
    if est is None:
        # a run checked before 2026-11-16 has no estimate: the rule it was checked under
        for f in check_out.get("findings") or []:
            code = (f.get("code") or "").split(":", 1)[-1]
            if f.get("level") == "judge" or (f.get("level") == "signals" and code in SPLIT_SIGNALS):
                return False, f"{f.get('code')}: {f.get('what')}"
        return True, "judge trusted and within its reference; splitting signals normal (checked before 2026-11-16)"
    return True, f"judge trusted; about {est['share']:.1%} of requirements estimated wrong, under the red line"


def run_rows(inputs: list[dict], results: list[dict], job: str) -> tuple[list[dict], Counter]:
    """A run's adverts as the explorer stores them, and what each rule dropped.

    A posting of a family the explorer does not know is not stored at all
    (`unknown_family`, counted per posting): its adverts would land in no view."""
    rows, dropped = [], Counter()
    for p, res in zip(inputs, results):
        family = family_key(p.get("family"))
        if family is None:
            dropped["unknown_family"] += 1
            continue
        reqs = []
        for r in res.get("requirements") or []:
            why = keep(r)
            if why:
                dropped[why] += 1
            else:
                reqs.append(_req(r))
        if not reqs:
            continue
        t = res.get("title") or {}
        company = p.get("company") or p.get("company_id") or p.get("company_name") or ""
        country = str(p.get("country") or p.get("geo_country") or "").strip()
        rows.append({"k": advert_key(p.get("id"), p.get("title") or "", p.get("must_have")),
                     "c": _hash(f"company:{company}") if company else "",
                     "t": template_key(p.get("must_have")), "fam": family,
                     "country": COUNTRY_EN.get(country, country), "sen": str(p.get("seniority") or ""),
                     "role": t.get("title_name") or t.get("title_role") or "", "src": job,
                     "rv": t.get("rules_version", ""), "r": reqs})
    return rows, dropped


def export_id(r: dict):
    """A posting's id in an export: `_id` in the August one, `job_id` in the strategy one."""
    for k in ("_id", "job_id", "id"):
        if r.get(k) not in (None, ""):
            return r[k]
    return None


def base_rows(batch: str | Path, export: str | Path, family: str = DEFAULT_FAMILY) -> tuple[list[dict], Counter]:
    """The export's adverts, from the batch the dictionary was frozen from, by the same `keep`.

    ``family`` is the key the adverts are counted under. The export's fields are read
    in either format: the August one (`_id`, `geo_country`, `company_id`, `must_have`
    as text) and the strategy one (`job_id`, `country` as an ISO code, no company,
    `must_have` as a list)."""
    from .versions import RULES_VERSION

    if family not in FAMILIES:
        raise ValueError(f"unknown family {family!r}: one of {sorted(FAMILIES)}")
    batch = Path(batch)
    a = pd.read_parquet(batch / "must_have_atoms.parquet",
                        columns=["posting_id", "atom", "route", "counted", "req_topic", "req_group", "req_space",
                                 "req_head_group", "req_core", "req_level", "req_degree"])
    a = a.rename(columns={"req_space": "space", "req_head_group": "head_group", "req_core": "core",
                          "req_level": "level", "req_degree": "degree"}).fillna("")
    t = pd.read_parquet(batch / "titles.parquet", columns=["posting_id", "title_name"]).drop_duplicates("posting_id")
    roles = dict(zip(t.posting_id, t.title_name.fillna("")))
    meta = {export_id(r): r for r in json.loads(Path(export).read_text(encoding="utf-8"))}
    by, dropped = {}, Counter()
    for r in a.to_dict("records"):
        why = keep(r)
        if why:
            dropped[why] += 1
            continue
        by.setdefault(r["posting_id"], []).append(_req(r))
    rows = []
    for pid, reqs in by.items():
        m = meta.get(pid, {})
        country = str(m.get("geo_country") or m.get("country") or "").strip()
        company = m.get("company_id") or m.get("company") or ""
        rows.append({"k": advert_key(pid), "c": _hash(f"company:{company}") if company else "",
                     "t": template_key(m.get("must_have")), "fam": family,
                     "country": COUNTRY_EN.get(country, country), "sen": m.get("seniority") or "",
                     "role": roles.get(pid, ""), "src": "export", "rv": RULES_VERSION, "r": reqs})
    return rows, dropped


def _shares(col: pd.Series, base: pd.Series, keep_groups: list[str] | None = None) -> list[dict]:
    """Share of each group's adverts that ask for it; groups with too few adverts left out."""
    n = col.value_counts()
    groups = keep_groups if keep_groups is not None else [g for g in base.index if base[g] >= MIN_GROUP_ADS]
    return [{"group": g, "ads": int(n.get(g, 0)), "of": int(base[g]), "share": round(n.get(g, 0) / base[g], 5)}
            for g in groups if g in base.index and base[g] >= MIN_GROUP_ADS]


def category_floors(ads: dict[str, tuple[str, int]], ratio: float = TAIL_RATIO,
                    min_requirements: int = TAIL_MIN_REQUIREMENTS,
                    exempt: tuple[str, ...] = TAIL_EXEMPT) -> dict[str, int]:
    """Each category's floor: TAIL_RATIO of its median requirement's adverts, rounded up.

    ``ads`` is {requirement: (category, adverts)}. A requirement is shown when it has at
    least its category's floor. A category with no floor (too few requirements, or
    exempt) is not in the result and hides nothing."""
    by: dict[str, list[int]] = {}
    for c, n in ads.values():
        by.setdefault(c, []).append(n)
    return {c: math.ceil(ratio * statistics.median(a)) for c, a in by.items()
            if c not in exempt and len(a) >= min_requirements}


_WORD_RE = re.compile(r"\w[\w+#.]*")


def _words(name: str) -> frozenset[str]:
    return frozenset(w.strip(".") for w in _WORD_RE.findall(name.casefold()))


def contained(name: str, shown: list[tuple[str, str, int]]) -> tuple[str, str] | None:
    """The most asked shown requirement whose words are all in ``name``, with its
    category: `Practice of Python` holds `Python`, `Linux OS` holds `Linux`.
    ``shown`` is [(name, category, adverts)]."""
    w = _words(name)
    best = None
    for n, c, a in shown:
        v = _words(n)
        # a one- or two-letter name is inside too much (`C` in `C-level`)
        if v and v < w and max(map(len, v)) > 2 and (best is None or a > best[2]):
            best = (n, c, a)
    return (best[0], best[1]) if best else None


def slugs(objs) -> dict[str, str]:
    """A file name per requirement, unique. Symbols that name languages survive
    (`c++`, `c#`): reduced to letters they all became `c`, one file for three."""
    import re

    out, seen = {}, {}
    for o in objs:
        s = o.lower().replace("c++", "c-plus-plus").replace("c#", "c-sharp").replace(".net", "dotnet")
        s = re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "r"
        n = seen.get(s, 0)
        seen[s] = n + 1
        out[o] = s if n == 0 else f"{s}-{n + 1}"
    return out


def unique(rows: list[dict]) -> list[dict]:
    """Each advert once: the first time its key was seen (the export, then runs in order)."""
    seen, out = set(), []
    for r in rows:
        if r["k"] not in seen:
            seen.add(r["k"])
            out.append(r)
    return out


def aggregate(rows: list[dict], categorise, source: dict, _named_once: bool = False,
              family: tuple[str, str] = (DEFAULT_FAMILY, FAMILY),
              families: list[dict] | None = None) -> tuple[dict, list[dict]]:
    """The explorer's index and one record per requirement shown, from advert rows.

    ``categorise(names, spaces) -> categories``; ``source`` goes into the index
    as given, beside the floors. ``family`` is the view's (key, name) and
    ``families`` every view the site can choose (`rebuild`); the rows are the
    view's already. The five charts per requirement:

    1. roles      — the roles that ask for it most, as a share of that role's adverts;
    2. seniority  — the share at each seniority level, against all its adverts;
    3. asked      — how it is asked (experience, competence, ...) and at what level;
    4. countries  — the share in each country, against all its adverts;
    5. with       — the requirements that come with it: how much more often than
                    anywhere (lift) and how many of its adverts ask for them too.
    """
    from karimi import normalise_req

    rows = in_europe(unique(rows))
    # today's merges, and today's GENERIC: a word added to the list later (`leergier`, 2026-12-04)
    # also leaves the rows stored before it, as the merges reach them (`keep` ran when they were stored)
    rows = [{**r, "r": [q for q in map(_merge_q, r["r"]) if q[0] not in GENERIC]} for r in rows]
    # the source of an advert: its company where the export names one, else its list of requirements
    ads = pd.DataFrame([{"posting_id": r["k"], "company": r["c"] or None, "source": r["c"] or r.get("t") or None,
                         "country": r["country"], "seniority": r["sen"], "title_name": r["role"]} for r in rows])
    a = pd.DataFrame([{"posting_id": r["k"], "obj": q[0], "req_group": q[1], "req_space": q[2],
                       "req_head_group": q[3], "req_core": q[4], "req_level": q[5], "req_degree": q[6]}
                      for r in rows for q in r["r"]])
    total = len(ads)
    role_n = ads.title_name.value_counts()
    country_n = ads.country[ads.country != ""].value_counts()
    sen_n = ads.seniority.value_counts()

    per = a.merge(ads, on="posting_id")
    by_obj = per.groupby("obj")
    stats = pd.DataFrame({"ads": by_obj.posting_id.nunique(), "companies": by_obj.company.nunique(),
                          "sources": by_obj.source.nunique()})
    kept = stats[(stats.ads >= MIN_ADS) & (stats.sources >= MIN_COMPANIES)].sort_values("ads", ascending=False)

    pa = per[per.obj.isin(kept.index)]
    ad_sets = pa.groupby("obj").posting_id.agg(set).to_dict()
    # The name is the topic's largest GROUP, worded as that group is most often
    # written. Counting wordings across the whole topic named `data analysis`
    # `Data` (2026-11-10): its spellings split the count, one bare word did not.
    big = (pa.groupby(["obj", "req_group"]).size().reset_index(name="n").sort_values("n", ascending=False)
           .drop_duplicates("obj"))
    pg = pa.merge(big[["obj", "req_group"]], on=["obj", "req_group"])
    top = (pg.groupby(["obj", "req_space", "req_core"]).size().reset_index(name="n")
           .sort_values(["n", "req_core"], ascending=[False, True]).drop_duplicates("obj"))
    names = {o: SHOWN_AS.get(o) or normalise_req.display(sp, c)
             for o, sp, c in zip(top.obj, top.req_space, top.req_core)}
    names = {o: RENAMED.get(n, n) for o, n in names.items()}
    # Two topics shown under one name are one requirement to a reader (`Responsibility`
    # twice, 2026-11-26): the smaller joins the larger, and the counts are made again.
    first: dict[str, str] = {}
    join: dict[str, str] = {}
    for o in kept.index:
        n = names.get(o, o).casefold()
        if n in first:
            join[o] = first[n]
        else:
            first[n] = o
    if join and not _named_once:
        rows = [{**r, "r": [[join.get(q[0], q[0]), *q[1:]] for q in r["r"]]} for r in rows]
        return aggregate(rows, categorise, source, _named_once=True, family=family, families=families)
    # what the review dropped by its name (part C): not shown, not in the floors, not in `with`
    drop = [o for o in kept.index if names.get(o, o) in DROPPED_NAMES]
    if drop:
        kept = kept.drop(index=drop)
        pa = pa[~pa.obj.isin(drop)]
        ad_sets = {o: s for o, s in ad_sets.items() if o not in drop}
    space = dict(zip(top.obj, top.req_space))
    category = dict(zip(kept.index, categorise([names.get(o, o) for o in kept.index],
                                               [space.get(o, "") for o in kept.index])))
    # the floor per category (TAIL_RATIO): what falls under it is listed, not shown
    floors = category_floors({o: (category[o], int(kept.ads[o])) for o in kept.index})
    under = kept.ads.to_numpy() < [floors.get(category[o], 0) for o in kept.index]
    hidden, kept = kept[under], kept[~under]
    shown_names = [(names.get(o, o), category[o], int(kept.ads[o])) for o in kept.index]
    tail = []
    for o in hidden.index:
        # a degree holds its field by construction (`Bachelor in Finance`, `Finance`): only degrees
        inside = contained(names.get(o, o), [s for s in shown_names if category[o] != categories.EDUCATION
                                             or s[1] == categories.EDUCATION])
        tail.append({"name": names.get(o, o), "category": category[o], "ads": int(hidden.ads[o]),
                     "companies": int(hidden.companies[o]), "sources": int(hidden.sources[o]),
                     "floor": floors[category[o]],
                     "contains": {"name": inside[0], "category": inside[1]} if inside else None})
    order = {c: i for i, c in enumerate(categories.ORDER)}
    tail.sort(key=lambda t: (order.get(t["category"], len(order)), -t["ads"], t["name"]))
    slug = slugs(kept.index)
    meta = ads.set_index("posting_id")
    by_rows = {o: g for o, g in pa.groupby("obj")}
    # Each degree is its own requirement since rules 0.4.0 (`Master in Physics`),
    # so chart 3 shows, for a degree, how often its FIELD is asked at each
    # degree level, across all of them: the user's view of 2026-11-10, kept.
    edu = per[per.req_space == "education"]
    field = edu.req_core.str.split(" in ", n=1).str[1].fillna("").map(normalise_req.canon)
    by_field = edu.assign(field=field).groupby("field").req_degree.value_counts()

    reqs = []
    for o in kept.index:
        s = ad_sets[o]
        m = meta.loc[list(s)]
        rows_o = by_rows[o]
        roles = m.title_name.value_counts()
        roles = roles[(roles.index != "") & roles.index.map(lambda r: role_n.get(r, 0) >= MIN_ROLE_ADS)]
        asked = rows_o.req_head_group.value_counts()
        lv = rows_o.req_level.value_counts()
        core0 = rows_o.req_core.iloc[0]
        f = (normalise_req.canon(core0.split(" in ", 1)[1])
             if rows_o.req_space.iloc[0] == "education" and " in " in core0 else None)
        dg = by_field.loc[f] if f and f in by_field.index.get_level_values(0) else rows_o.req_degree.value_counts()
        withs = []
        for o2 in kept.index:
            if o2 == o:
                continue
            j = len(s & ad_sets[o2])
            if j >= MIN_JOINT:
                withs.append((o2, j, j * total / (len(s) * len(ad_sets[o2]))))
        withs = sorted(withs, key=lambda x: (-x[2], -x[1]))[:TOP_WITH]
        reqs.append({
            "id": slug[o], "name": names.get(o, o), "category": category[o],
            "ads": int(len(s)), "companies": int(kept.companies[o]), "sources": int(kept.sources[o]),
            "share": round(len(s) / total, 5), "family": family[1],
            "roles": sorted([{"role": r, "ads": int(n), "of": int(role_n[r]), "share": round(n / role_n[r], 5)}
                             for r, n in roles.items()], key=lambda x: -x["share"])[:TOP_ROLES],
            "seniority": _shares(m.seniority, sen_n, SENIORITY),
            "asked": [{"how": ASKED.get(k, k), "atoms": int(asked.get(k, 0))} for k in ASKED if asked.get(k, 0)],
            "levels": [{"level": k, "atoms": int(lv.get(k, 0))} for k in LEVELS],
            "degrees": [{"degree": DEGREE_NAME[k], "atoms": int(dg.get(k, 0))} for k in DEGREES if dg.get(k, 0)],
            "atoms": int(len(rows_o)),
            "countries": sorted(_shares(m.country, country_n), key=lambda x: -x["share"]),
            "with": [{"id": slug[o2], "name": names.get(o2, o2), "ads": int(j), "share": round(j / len(s), 5),
                      "lift": round(lift, 2)} for o2, j, lift in withs],
        })

    named = round(float(ads.company.notna().mean()), 4) if total else 1.0
    index = {
        "generated": now(),
        "source": {"adverts": total, **source,
                   # the share of adverts that name their company: under 1, some sources are lists
                   "companies_named": named,
                   "rules": {"min_ads": MIN_ADS, "min_companies": MIN_COMPANIES, "min_sources": MIN_COMPANIES,
                             "min_role_ads": MIN_ROLE_ADS,
                             "min_group_ads": MIN_GROUP_ADS, "min_joint": MIN_JOINT, "tail_ratio": TAIL_RATIO,
                             "tail_min_requirements": TAIL_MIN_REQUIREMENTS, "tail_exempt": list(TAIL_EXEMPT),
                             "category_floors": {c: floors[c] for c in categories.ORDER if c in floors}}},
        "family": family[0],
        "families": families or [{"family": family[1], "key": family[0], "ads": total,
                                  "companies_named": named}],
        # the explorer's browsing window groups by these, in this order (`categories.py`)
        "categories": [c for c in categories.ORDER if any(r["category"] == c for r in reqs)],
        "requirements": [{"id": r["id"], "name": r["name"], "category": r["category"], "ads": r["ads"],
                          "share": r["share"]} for r in reqs],
        # over the floors of every category, under its own: not shown, kept for reading
        "tail": tail,
    }
    return index, reqs


def what(n_export: int, n_runs: int, jobs: int, family: str = DEFAULT_FAMILY,
         present: list[str] | None = None) -> str:
    """The index's one-line description of where the adverts come from.

    ``family`` is a key of FAMILIES or ALL; ``present`` the families of the
    joint view, in order (all of FAMILIES when not given)."""
    if family == ALL:
        keys = present or list(FAMILIES)
        months = ", ".join(EXPORT_OF[k].removeprefix("European export of ") for k in keys)
        w = f"{', and '.join(FAMILIES[k] for k in keys)} job adverts, European exports of {months}"
    else:
        w = f"{FAMILIES[family]} job adverts, {EXPORT_OF[family]}"
    return w + (f", and {n_runs:,} adverts from {jobs} API run{'s' if jobs != 1 else ''} that passed "
                f"their check" if n_runs else "")


def views(rows: list[dict]) -> list[tuple[str, str, list[dict]]]:
    """(key, name, rows) of every view of the explorer: each family with adverts, in the
    order of FAMILIES, and first all of them together when there is more than one.

    The first view is the default one: what `/v1/explore` serves without a family."""
    out = [(k, n, [r for r in rows if fam(r) == k]) for k, n in FAMILIES.items()]
    out = [v for v in out if v[2]]
    if len(out) > 1:
        out.insert(0, (ALL, ALL_NAME, [r for r in rows if fam(r) in FAMILIES]))
    return out


def family_files(key: str) -> tuple[str, str]:
    """Where one family's view is stored: its index and its requirements."""
    return f"{FAMILY_DIR}{key}/index.json", f"{FAMILY_DIR}{key}/requirements.json"

# ---------------------------------------------------------------- the store


def _jsonl(store, name: str) -> list[dict]:
    text = store.read_text(name) or ""
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def contribute(store, job: str, check_out: dict | None = None) -> dict:
    """Decide whether a checked run adds to the explorer; store its adverts if so.

    Always writes the decision (`explore/decisions/<job>.json`), passed or not,
    so the site can say why a run is or is not in the counts."""
    check_out = check_out if check_out is not None else read_json(store, jf(job, "check.json"))
    ok, why = gate(check_out)
    out = {"job": job, "decided": now(), "contributed": ok, "why": why}
    if ok:
        inputs, results = _jsonl(store, jf(job, "input.jsonl")), _jsonl(store, jf(job, "results.jsonl"))
        rows, dropped = run_rows(inputs, results, job)
        store.write_text(f"{RUNS}{job}.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        kept = sum(len(r["r"]) for r in rows)
        out.update(postings=len(rows), of_postings=len(results), requirements=kept,
                   dropped={k: dropped.get(k, 0) for k in DROPPED},
                   families=dict(Counter(r["fam"] for r in rows)),
                   rules_version=(rows[0]["rv"] if rows else ""))
        if dropped.get("unknown_family"):
            out["unknown_family"] = dropped["unknown_family"]     # postings, not requirements
    write_json(store, f"{DECISIONS}{job}.json", out)
    return out


def rebuild(store, judge_url: str | None = None) -> dict:
    """The explorer from the export's adverts and every run that passed; written to the store."""
    base = _jsonl(store, BASE)
    if not base:
        raise FileNotFoundError(f"{BASE} is missing: upload it with the dictionary (`--base`)")
    decisions = [read_json(store, n) for n in store.list(DECISIONS)]
    decisions = sorted([d for d in decisions if d], key=lambda d: d.get("decided", ""))
    run_rows_all, used = [], []
    for d in decisions:
        if d.get("contributed"):
            rows = _jsonl(store, f"{RUNS}{d['job']}.jsonl")
            run_rows_all += rows
            used.append(d["job"])
    rows = [r for r in in_europe(unique(base + run_rows_all)) if fam(r) in FAMILIES]
    asked = read_json(store, CATEGORIES) or {}
    n_asked = len(asked)
    vs = views(rows)
    if not vs:
        raise ValueError("no European advert of a known family to count")
    # the site's menu, the same in every view's index
    menu = [{"family": name, "key": key, "ads": len(v),
             "companies_named": round(sum(1 for r in v if r.get("c")) / len(v), 4)} for key, name, v in vs]
    present = [key for key, _, _ in vs if key != ALL]
    shown_views, default = [], None
    for key, name, v in vs:
        n_runs = sum(1 for r in v if r["src"] in used)
        jobs = len({r["src"] for r in v if r["src"] in used})
        index, reqs = aggregate(v, lambda names, spaces: categories.categorise(names, spaces, asked,
                                                                                judge_url=judge_url,
                                                                                prototypes=False),
                                {"what": what(len(v) - n_runs, n_runs, jobs, key, present),
                                 "from": {"export": len(v) - n_runs, "runs": n_runs, "run_jobs": jobs}},
                                family=(key, name), families=menu)
        index_json = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
        reqs_json = json.dumps({r["id"]: r for r in reqs}, ensure_ascii=False, separators=(",", ":"))
        if default is None:                                     # the first view is the default one
            default = (index, reqs)
            store.write_text(REQUIREMENTS, reqs_json)
            store.write_text(INDEX, index_json)
        if key != ALL:
            f_index, f_reqs = family_files(key)
            store.write_text(f_reqs, reqs_json)
            store.write_text(f_index, index_json)
        shown_views.append({"family": key, "adverts": index["source"]["adverts"], "from": index["source"]["from"],
                            "requirements": len(reqs)})
    if len(asked) > n_asked:
        write_json(store, CATEGORIES, asked)
    index, reqs = default
    previous = {r["id"] for r in (read_json(store, BUILT) or {}).get("shown", [])}
    built = {"built": index["generated"], "adverts": index["source"]["adverts"], "from": index["source"]["from"],
             "requirements": len(reqs), "new_requirements": sorted(r["name"] for r in reqs if previous and
                                                                   r["id"] not in previous),
             "families": shown_views,
             "shown": [{"id": r["id"], "ads": r["ads"]} for r in reqs],
             "decisions": [{k: d.get(k) for k in ("job", "decided", "contributed", "why", "postings", "of_postings",
                                                  "requirements", "dropped", "rules_version")} for d in decisions]}
    write_json(store, BUILT, built)
    return {k: built[k] for k in ("built", "adverts", "from", "requirements", "new_requirements", "families")}


def pending(store) -> list[str]:
    """Checked jobs with no decision yet: runs checked before the explorer existed, or whose step failed."""
    done = {n.removeprefix(DECISIONS).removesuffix(".json") for n in store.list(DECISIONS)}
    return [j for j in store.jobs() if j not in done and store.exists(jf(j, "check.json"))]


def summary(store) -> dict | None:
    """What the site's metrics page shows of this step: the last build and the last decisions."""
    b = read_json(store, BUILT)
    if not b:
        return None
    return {"agent": "publisher", "built": b["built"], "adverts": b["adverts"], "from": b["from"],
            "requirements": b["requirements"], "new_requirements": b.get("new_requirements", [])[:30],
            "decisions": list(reversed(b["decisions"]))[:20]}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", help="write the export's adverts to this file (needs the batch)")
    ap.add_argument("--batch", default=str(Path(__file__).resolve().parent.parent / "New project" / "output"))
    ap.add_argument("--export", default=str(Path(__file__).resolve().parent.parent / "wetransfer_karimi-jobs_2026-08-25_1346"
                                            / "software_data_europe.json"))
    ap.add_argument("--source", action="append", default=[], nargs=3, metavar=("FAMILY", "BATCH", "EXPORT"),
                    help="with --base, one more family's adverts (repeatable): its key, the batch "
                         "folder of its atoms, its export file")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--contribute", metavar="JOB")
    a = ap.parse_args(argv)
    if a.base:
        # the software adverts from --batch/--export, then each --source in turn
        rows, dropped = base_rows(a.batch, a.export)
        for key, batch, export in a.source:
            more, why = base_rows(batch, export, key)
            rows += more
            dropped.update(why)
        Path(a.base).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(json.dumps({"adverts": len(rows), "requirements": sum(len(r["r"]) for r in rows),
                          "families": dict(Counter(r["fam"] for r in rows)), "dropped": dict(dropped)}))
        return
    store = open_store()
    if a.contribute:
        print(json.dumps(contribute(store, a.contribute), ensure_ascii=False))
    if a.rebuild or a.contribute:
        print(json.dumps(rebuild(store, os.environ.get("KARIMI_JUDGE_URL")), ensure_ascii=False))


if __name__ == "__main__":
    main()
