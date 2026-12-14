"""The inspector agent: every requirement of a run read for the known kinds of error, and what each find means.

    python -m karimi_normalise.inspector                 # the catalogue
    python -m karimi_normalise.inspector --job <id>      # that run's proposals, ready to paste

One agent since 2026-12-13 (the user's call of 2026-11-19: "uniamo inspector
con archivista"). Until then the inspector counted and a second agent, the
archivist, read the counts against the catalogue; the same kind of error was
written in three places. Now:

* the **catalogue** (`error_catalogue.json`) is the one place a kind is
  described: its detector (stage, error, the phrase the site shows), why it
  happens, the rules version that fixed it, the test that guards it;
* the **detectors** are code, in `errors.py` (`inspector_flag`, `item_flags`,
  `inspect`): each requirement takes at most one flag, the first that fires;
* `run` reads a run with both and returns the counts, a few private cases, and
  per kind a verdict:

  * ``fixed_later`` — a rules version fixed it after the one this run used:
    re-running with newer rules repairs it;
  * ``residual``    — fixed, and still found at about the rate measured when
    it was fixed: the leftovers the fix was known not to reach;
  * ``recurs``      — fixed, and found well above that rate: the fix stopped
    working or the input changed. A yellow finding;
  * ``open``        — known and not fixed: the inspector drafts a test.

It PROPOSES, a person approves (the user's call of 2026-11-16, as for every
rule since 2026-11-13): a proposal is the failing cases drafted as a test, the
files to change and the catalogue's hint. It never changes a rule.

**The lens** (since 2026-12-14, the user's call: the explorer agent joined
the inspector). The detectors see only what they were written for. After
them, a language model (Gemini, EU) rereads a sample of the items the
detectors found NOTHING in, with the conventions in force (`CONVENTIONS.md`,
read into its prompt word for word) and the catalogue, and says per item: fine,
or each problem with the catalogue's id, or an id of its own for a kind nobody
named. Until 2026-12-14 that was a second agent whose aim was new kinds; from
batch 6 on it found none, and every find was a known kind on an item the
detectors had passed: a double check of the inspector, which is what it now
is. Its finds never colour a run until it is measured against a person's
review (`review.measure_lens`): on batch 1 it was right on 33% of its split
flags (2026-11-16), under the 60% bar.

Thresholds fixed 2026-11-16, before any run was reviewed: `recurs` needs at
least RECUR_MIN requirements AND a rate over RECUR_FACTOR times the residual.

Stored: the job's private `check.json` keeps everything under `inspector`
(with cases, and the lens's reading under `lens`); the history and the site get
`public` (counts and codes, no text). Runs checked before the merge carry
`degree_suspects` (the counts) and `archivist` (the verdicts) instead, and
before 2026-12-14 the lens's reading as `explorer`: `stored` reads them all.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import time
from collections import defaultdict
from pathlib import Path

from . import errors

AGENT = "inspector"
CATALOGUE: Path = errors.CATALOGUE
RECUR_MIN = 5
RECUR_FACTOR = 3.0
CASES = 5


# ---------------------------------------------------------------- the catalogue


def catalogue(path: Path = CATALOGUE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["entries"]


def by_detector(entries: list[dict] | None = None) -> dict[str, dict]:
    """Detector -> the entry its verdict is read from.

    Several kinds can share one detector (`comma_in_key` watches five, each
    fixed in its own rules version). The detector's own entry, the one with its
    id, is the kind it was written for and the one that carries a measured
    residual, so it is taken; a detector with no own entry takes its first.
    Until 2026-12-13 the last entry in the file won without anyone choosing it,
    which read `shared_tail_lost`, open, as `residual` through a later kind."""
    out: dict[str, dict] = {}
    for e in entries if entries is not None else catalogue():
        d = e.get("detector")
        if d and (d not in out or e["id"] == d):
            out[d] = e
    return out


def _v(s: str | None) -> tuple[int, ...] | None:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def verdict(entry: dict, count: int, of: int, rules_version: str | None) -> tuple[str, str]:
    """What `count` requirements of this kind, out of `of`, mean in a run made with `rules_version`."""
    if entry["status"] != "resolved":
        return "open", "known, not fixed yet: see the proposal"
    fixed, used = _v(entry.get("resolved_in")), _v(rules_version)
    if fixed and used and used < fixed:
        return "fixed_later", f"fixed in rules {entry['resolved_in']}; this run used {rules_version}: re-run it"
    rate = count / of if of else 0.0
    base = (entry.get("residual") or {}).get("rate")
    if base is not None and count >= RECUR_MIN and rate > RECUR_FACTOR * base:
        return "recurs", (f"fixed in {entry['resolved_in']}, yet found at {rate:.2%} against {base:.2%} "
                          f"when it was fixed")
    return "residual", f"fixed in {entry['resolved_in']}; the leftovers the fix does not reach"


def _draft(entry: dict, cases: list[dict], job: str | None, rules_version: str | None) -> str:
    """The failing cases as a test a person completes: the expected output is theirs to write."""
    lines = [f"# Inspector proposal: {entry['id']} ({entry['status']}), from job {job}, rules {rules_version}",
             f"# {entry['title']}. Why: {entry['cause']}"]
    if entry.get("fix_hint"):
        lines.append(f"# Hint: {entry['fix_hint']}")
    lines += [f"# Change: {', '.join(entry.get('rule_files') or [])}; then bump RULES_VERSION and the catalogue.",
              '@pytest.mark.parametrize("item, keys", [']
    for c in cases:
        lines.append(f"    ({c.get('item', '')!r}, [...]),  # now: {c.get('atom', '')!r} -> {c.get('key', '')!r}")
    lines.append("])")
    return "\n".join(lines)


# ---------------------------------------------------------------- one run


def review(inspected: dict | None, rules_version: str | None, job: str | None = None,
           entries: list[dict] | None = None) -> dict | None:
    """The detectors' rows of one run, read against the catalogue.

    ``inspected``: `{"of", "rows", "examples"}`. Returns per kind a count, a
    verdict and why (`found`, no text), the `findings` it raises, and the
    private `proposals` (with the cases' text, for the job's own `check.json`)."""
    if not inspected:
        return None
    known = by_detector(entries)
    of = (inspected.get("of") or {}).get("requirements") or 0
    cases = {x["cause"]: x["cases"] for x in inspected.get("examples") or []}
    found, findings, proposals = [], [], []
    for row in inspected.get("rows") or []:
        entry = known.get(row["cause"])
        if entry is None:
            found.append({"id": row["cause"], "count": row["count"], "verdict": "unknown",
                          "why": "no catalogue entry for this detector"})
            continue
        v, why = verdict(entry, row["count"], of, rules_version)
        found.append({"id": entry["id"], "count": row["count"], "verdict": v, "why": why})
        if v == "recurs":
            findings.append({"level": AGENT, "light": "yellow", "code": f"{AGENT}:{entry['id']}",
                             "what": f"{entry['title']}: {why}"})
        if v in ("open", "recurs"):
            cs = cases.get(row["cause"], [])[:CASES]
            proposals.append({"id": entry["id"], "verdict": v, "rule_files": entry.get("rule_files"),
                              "fix_hint": entry.get("fix_hint"), "cases": cs,
                              "draft": _draft(entry, cs, job, rules_version)})
    return {"agent": AGENT, "of": {"requirements": of}, "found": found, "findings": findings,
            "proposals": proposals}


def run(postings: list[dict], rules_version: str | None, job: str | None = None,
        entries: list[dict] | None = None) -> dict:
    """The inspector on one run: every requirement read by the detectors
    (`errors.inspect`), and what each kind found means against the catalogue.
    Private as a whole (`examples` and `proposals` quote the adverts); `public`
    is what leaves the job's files."""
    dg = errors.inspect(postings)
    inspected = {"of": dg["of"], "rows": errors.table(dg)["rows"], "examples": errors.examples(dg)}
    rv = review(inspected, rules_version, job, entries)
    return {"agent": AGENT, **inspected, **{k: rv[k] for k in ("found", "findings", "proposals")}}


def public(ins: dict | None) -> dict | None:
    """What leaves the job's files: counts, verdicts and codes, no text. Takes a
    `run`, or a block already public (it is idempotent)."""
    if not ins:
        return None
    return {"agent": AGENT, "of": ins.get("of"),
            "rows": [{k: r.get(k) for k in ("stage", "object", "error", "cause", "count")}
                     for r in ins.get("rows") or []],
            "found": [{k: f.get(k) for k in ("id", "count", "verdict")} for f in ins.get("found") or []],
            "proposals": [p["id"] if isinstance(p, dict) else p for p in ins.get("proposals") or []],
            "lens": lens_public(ins.get("lens"))}


def stored(d: dict | None) -> dict | None:
    """The public inspector block of a history line or a `check.json`, of any age.

    Before 2026-12-13 the counts were under `degree_suspects` (the inspector's
    first name, from when it watched degrees only) and the verdicts under
    `archivist`; before 2026-12-14 the lens's reading was the explorer agent's,
    under `explorer`. All are read into the one block."""
    if not d:
        return None
    ins = d.get("inspector")
    if ins is None:
        counts, arch = d.get("degree_suspects"), d.get("archivist")
        if not counts and not arch and not d.get("explorer"):
            return None
        ins = {"of": (counts or {}).get("of") or (arch or {}).get("of"), "rows": (counts or {}).get("rows"),
               "found": (arch or {}).get("found"), "proposals": (arch or {}).get("proposals")}
    if ins.get("lens") is None and d.get("explorer"):
        ins = {**ins, "lens": d["explorer"]}
    return public(ins)


# ---------------------------------------------------------------- measured against a person


def item_detectors(reqs: list[dict]) -> set[str]:
    """Every detector that fires on ONE item (its requirements), not only the first per requirement."""
    hits = {f for f in (errors.inspector_flag(r) for r in reqs) if f}
    hits |= set(errors.item_flags(reqs).values())
    keys = [r.get("key") for r in reqs if r.get("key")]
    if len(keys) != len(set(keys)):
        hits.add("duplicate_key")
    return hits


def measure(postings: list[dict], sample: list[dict], labels: dict[int, str]) -> dict:
    """Each detector against a person's review of a run (`New project/score_review_detectors.py`).

    The review labels an ITEM (`review.py`); a detector fires on the item when
    it fires on any of its requirements. Per detector: the reviewed items it
    fired on (`fired`), how many the person called wrong (`right`, so
    precision), the share of the person's wrong items it found (recall), and
    how often it fires on the whole run (`volume`, what it would add to the
    colour; first flag per requirement, `duplicate_key` not counted). A
    detector enters the colour only once this is read (the user's call of
    2026-11-18). ``labels``: item number -> verdict."""
    from collections import Counter, defaultdict

    by_id = {str(p.get("id")): p for p in postings}
    fired, right, found_any = Counter(), Counter(), set()
    wrong = {n for n, v in labels.items() if v == "incorrect"}
    for it in sample:
        if it["n"] not in labels:
            continue
        p = by_id.get(str(it["posting"]))
        reqs = [r for r in (p or {}).get("requirements", []) if r.get("item_idx") == it["item_idx"]]
        for d in item_detectors(reqs):
            fired[d] += 1
            if it["n"] in wrong:
                right[d] += 1
                found_any.add(it["n"])
    volume, n_reqs = Counter(), 0
    for p in by_id.values():                         # a posting twice in the file counts once
        by_item = defaultdict(list)
        for r in p.get("requirements") or []:
            by_item[r.get("item_idx")].append(r)
            n_reqs += 1
        for rs in by_item.values():
            across = errors.item_flags(rs)
            for j, r in enumerate(rs):
                f = errors.inspector_flag(r) or across.get(j)
                if f:
                    volume[f] += 1
    rows = [{"detector": d, "fired": fired[d], "right": right[d],
             "precision": right[d] / fired[d] if fired[d] else None,
             "recall": right[d] / max(len(wrong), 1), "volume": volume[d]}
            for d in sorted(set(fired) | set(volume), key=lambda d: -fired[d])]
    return {"labelled": len(labels), "wrong": len(wrong), "requirements": n_reqs, "found_any": len(found_any),
            "detectors": rows}


# ---------------------------------------------------------------- a person's decisions


# A person's decisions on the explorer's new kinds (2026-11-16), taken on the
# Metrics page behind a Google sign-in the API checks (`api.py`, /v1/admin).
# Append-only: a later line for the same kind replaces an earlier one. The path
# keeps the archivist's name: it holds real decisions in the bucket.
DECISIONS = "archivist/decisions.jsonl"
_STAGE = {"split": "splitting", "normalisation": "normalisation", "translation": "translation"}


def decisions(store) -> list[dict]:
    text = store.read_text(DECISIONS) or ""
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def latest_decisions(store) -> dict[str, dict]:
    """Kind id -> its latest decision."""
    out: dict[str, dict] = {}
    for d in decisions(store):
        out[d["kind"]] = d
    return out


def decide(store, job: str, kind: str, decision: str, by: str, note: str = "") -> dict:
    """Write a person's decision. The kind is read from the run's own check, never
    taken from the request, so a title cannot be written in from outside."""
    from .store import jf, now, read_json

    if decision not in ("confirm", "reject"):
        raise ValueError("decision is confirm or reject")
    kinds = (lens_of(read_json(store, jf(job, "check.json"))) or {}).get("kinds") or []
    kd = next((k for k in kinds if k.get("id") == kind), None)
    if kd is None:
        raise KeyError(f"no kind {kind!r} in the lens's reading of {job}")
    d = {"job": job, "kind": kind, "decision": decision, "by": by, "at": now(), "note": note[:500],
         "title": kd.get("title"), "shape": kd.get("shape"), "stage": kd.get("stage"),
         "quotes": bool(kd.get("quotes")), "found_by": kd.get("found_by", "explorer")}
    store.write_text(DECISIONS, (store.read_text(DECISIONS) or "") + json.dumps(d, ensure_ascii=False) + "\n")
    return d


def catalogue_with(store, path: Path = CATALOGUE) -> list[dict]:
    """The catalogue, plus the kinds a person confirmed and that no one has written
    into the file yet: open, with no detector until one is written and measured."""
    entries = catalogue(path)
    ids = {e["id"] for e in entries}
    for kind, d in latest_decisions(store).items() if store is not None else []:
        if d["decision"] != "confirm" or kind in ids:
            continue
        entries.append({"id": kind, "title": None if d.get("quotes") else d.get("title"),
                        "stage": _STAGE.get(d.get("stage"), d.get("stage")), "found": d["at"][:10],
                        # `explorer` for the kinds found before the lens joined the inspector
                        "found_by": d.get("found_by", "explorer"),
                        "cause": None if d.get("quotes") else d.get("shape"),
                        "status": "open", "resolved_in": None, "detector": None, "guard": None,
                        "rule_files": [], "confirmed": True, "job": d["job"]})
    return entries


# ---------------------------------------------------------------- the lens
#
# Measured 2026-11-16 as the explorer agent (`New project/score_explorer.py`,
# prompt x1): Gemini 3.5 Flash and Qwen3-14B both found 40 of 40 known errors
# in batch 1; against the hand counts both were right on 33% of their split
# flags. Prompt x2 (2026-11-16) wrote the counting rules into the code and
# fell behind every review after it: on the strategy batches it called
# `managing project budgets` wrong, which the convention of 2026-11-23 calls
# right. Prompt x3 (2026-12-14) reads `CONVENTIONS.md` instead, and the
# grouping call of x1-x2 is gone: it only mapped finds back onto ids the
# catalogue already had, and the reading of each item now names its kind.
#
# Any OpenAI-compatible chat endpoint: llama-server, or Vertex AI's on the EU
# multi-region (`aiplatform.eu.rep.googleapis.com`, location `eu`), the only
# place this project reaches a Gemini model; never the global endpoint.

LENS_MODEL = "google/gemini-3.5-flash"
LENS_PROMPT = "x3"
LENS_SAMPLE = 30
EU_HOST, EU_LOCATION = "aiplatform.eu.rep.googleapis.com", "eu"
CONVENTIONS: Path = Path(__file__).resolve().parent / "CONVENTIONS.md"

_LENS_TASK = """\
You check an automatic pipeline that turns one line of a job advert (an "item")
into separate requirements and gives each a normalised key, with context kept
in other columns (level, years, extra). Say whether what it made is right BY THE
CONVENTIONS BELOW: they are the project's decisions and win over your own taste.
"""

_LENS_WRONG = """\
Wrong is: a requirement lost or two left in one; a piece that is not a whole
requirement; a key that lost the object or names another thing; a frame,
attitude or marker word kept in the key where the conventions take it out; a
degree not read as a degree; text left in another language or translated into
something else.
Not wrong: wording you would have chosen differently when the object is right,
and anything the conventions call right. Judge the KEY: the requirement's own
text is the employer's words, and may keep "is a plus" or "required" when its
key does not.
"""

_LENS_ANSWER = """\
Answer with JSON only:
{"ok": true}
or
{"ok": false, "problems": [{"stage": "split" | "normalisation" | "translation",
  "kind": "<an id from the known kinds; for a kind not among them, a short snake_case id of your own>",
  "what": "<what is wrong here, in a few words>",
  "pattern": "<the general shape of the mistake, for any item like this, without quoting the item>"}]}
Report only clear mistakes. When it is right, answer {"ok": true}.
"""


def conventions() -> str:
    return CONVENTIONS.read_text(encoding="utf-8")


def conventions_hash() -> str:
    """Which conventions a reading was made with: the file changes with every review."""
    return hashlib.sha256(conventions().encode("utf-8")).hexdigest()[:12]


def lens_prompt(entries: list[dict] | None = None, rejected: list[str] = ()) -> str:
    """The lens's system prompt: the task, the conventions word for word, the known kinds.
    ``rejected``: kinds a person turned down, named so the model gives their id again
    instead of proposing them as new."""
    entries = entries if entries is not None else catalogue()
    known = [f"- {e['id']}: {e.get('title') or e['id'].replace('_', ' ')}" for e in entries]
    known += [f"- {k}" for k in rejected if k not in {e["id"] for e in entries}]
    return (f"{_LENS_TASK}\n{conventions()}\n\n{_LENS_WRONG}\nKnown kinds of mistake:\n"
            + "\n".join(known) + f"\n\n{_LENS_ANSWER}")


def lens_message(item: str, english: str | None, reqs: list[dict]) -> str:
    lines = [f"Item: {item}"]
    if english and english != item:
        lines.append(f"Item in English (machine translation): {english}")
    lines.append("Requirements made:" if reqs else "Requirements made: none")
    for r in reqs:
        cols = [f"{c}: {r.get(f)!r}" for c, f in (("level", "level"), ("years", "years_raw"), ("extra", "extra"))
                if r.get(f)]
        flag = "" if r.get("counted", True) else "  [optional, not counted]"
        lines.append(f"- {r.get('atom', '')!r} -> key {r.get('key', '')!r}"
                     + (f"  ({', '.join(cols)})" if cols else "") + flag)
    return "\n".join(lines)


def _parse(text: str) -> dict | None:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        out = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(out, dict) or "ok" not in out:
        return None
    out["problems"] = [p for p in out.get("problems") or [] if isinstance(p, dict)]
    if out["problems"]:
        out["ok"] = False
    return out


class Client:
    """One OpenAI-compatible chat endpoint. ``token`` is a function, called per
    request, so a Vertex AI access token can be refreshed."""

    def __init__(self, base_url: str, model: str, token=None, timeout: int = 600, extra: dict | None = None):
        self.base_url, self.model, self.token, self.timeout = base_url.rstrip("/"), model, token, timeout
        self.extra = extra or {}

    def ask(self, system: str, user: str) -> str:
        import requests

        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token()}"
        # room for a model that reasons before it answers: at 600 half of
        # Gemini 3.5 Flash's answers came back empty, cut inside its reasoning;
        # and JSON only, or it writes its reasoning where the answer goes.
        body = {"model": self.model, "temperature": 0, "max_tokens": 8000,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                **self.extra}
        for attempt in range(4):
            r = requests.post(f"{self.base_url}/chat/completions", json=body, headers=headers, timeout=self.timeout)
            if r.status_code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(5 * 2 ** attempt)
                continue
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"] or ""
        return ""


def vertex_client(project: str | None = None, model: str = LENS_MODEL, token=None) -> Client:
    """Gemini on the EU multi-region. ``token`` defaults to the environment's
    Google credentials (the Cloud Run job's service account)."""
    project = project or os.environ.get("KARIMI_PROJECT") or os.environ.get("GOOGLE_CLOUD_PROJECT")
    if token is None:
        import google.auth
        import google.auth.transport.requests

        creds, found = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        project = project or found

        def token() -> str:
            if not creds.valid:
                creds.refresh(google.auth.transport.requests.Request())
            return creds.token

    url = f"https://{EU_HOST}/v1/projects/{project}/locations/{EU_LOCATION}/endpoints/openapi"
    return Client(url, model, token=token)


def lens_enabled() -> bool:
    """On where the check job is told so; `KARIMI_EXPLORER` is the switch's name before 2026-12-14."""
    return "vertex" in (os.environ.get("KARIMI_LENS", "").lower(), os.environ.get("KARIMI_EXPLORER", "").lower())


def _items(postings: list[dict]) -> list[dict]:
    out = []
    for p in postings:
        by_item: dict[int, list[dict]] = defaultdict(list)
        for r in p.get("requirements") or []:
            by_item[r.get("item_idx", 0)].append(r)
        for idx, rs in sorted(by_item.items()):
            out.append({"posting": str(p.get("id", "")), "item_idx": idx, "item": rs[0].get("item", ""),
                        "english": rs[0].get("item_split") if rs[0].get("translated") else None,
                        "requirements": rs})
    return out


def lens_sample(postings: list[dict], job: str, n: int = LENS_SAMPLE) -> list[dict]:
    """Up to ``n`` items no detector fired on (`item_detectors`, every detector, not
    only the first per requirement): what the rules found is counted already, so the
    lens reads where they saw nothing. Seeded by the job, so a run draws the same items."""
    clean = [it for it in _items(postings) if not item_detectors(it["requirements"])]
    return random.Random(job).sample(clean, min(n, len(clean)))


def _quotes(text: str, items: list[str]) -> bool:
    """Whether ``text`` repeats three words in a row of any item: then it is not
    a shape but a case, and does not leave the job's private files."""
    words = re.findall(r"\w+", text.lower())
    grams = {" ".join(words[i:i + 3]) for i in range(len(words) - 2)}
    for it in items:
        w = re.findall(r"\w+", it.lower())
        if any(" ".join(w[i:i + 3]) in grams for i in range(len(w) - 2)):
            return True
    return False


def _kind_id(k) -> str:
    return re.sub(r"\W+", "_", str(k or "").strip().lower()).strip("_")[:40] or "unnamed"


def lens(postings: list[dict], job: str, client: Client, entries: list[dict] | None = None,
         rejected: list[str] = (), n: int = LENS_SAMPLE, review_items: list[dict] | None = None) -> dict:
    """The lens on one run: a sample the detectors passed, reread against the conventions.

    Per kind, the items it was found in: a catalogue id is a kind the rules know
    and missed here; any other id is ``new``, a candidate a person confirms or
    turns down (`decide`). ``review_items`` (`review.sample`'s items): also read,
    every one, so the lens can be measured against the person's labels
    (`review.measure_lens`); per item number in ``review``. Private as a whole
    (cases quote the adverts); `lens_public` is what leaves the job's files."""
    entries = entries if entries is not None else catalogue()
    system = lens_prompt(entries, rejected)
    by_id = {e["id"]: e for e in entries}
    known = set(by_id) | set(rejected)
    items = lens_sample(postings, job, n)
    where = {(it["posting"], it["item_idx"]): it for it in _items(postings)} if review_items else {}
    asked: dict[tuple, dict | None] = {}

    def read(it: dict) -> dict | None:
        k = (it["posting"], it["item_idx"])
        if k not in asked:
            try:
                asked[k] = _parse(client.ask(system, lens_message(it["item"], it.get("english"),
                                                                  it["requirements"])))
            except Exception:   # noqa: BLE001 - one unreadable answer is a None, not a failed check
                asked[k] = None
        return asked[k]

    answers = [read(it) for it in items]
    kinds: dict[str, dict] = {}
    texts = [it["item"] for it in items] + [r.get("atom", "") for it in items for r in it["requirements"]]
    for k, (it, a) in enumerate(zip(items, answers)):
        for p in (a or {}).get("problems") or []:
            kid = _kind_id(p.get("kind"))
            e = by_id.get(kid)
            kd = kinds.setdefault(kid, {
                "id": kid, "catalogue": kid if kid in known else None, "new": kid not in known,
                "rejected_before": kid in rejected, "stage": p.get("stage"),
                "title": (e or {}).get("title") or kid.replace("_", " ").capitalize(),
                "shape": (e or {}).get("cause") if e else str(p.get("pattern") or "")[:200],
                "found_by": "lens", "items": set(), "cases": []})
            kd["items"].add(k)
            if len(kd["cases"]) < CASES:
                kd["cases"].append({"item": it["item"], "what": p.get("what"),
                                    "made": [(r.get("atom"), r.get("key")) for r in it["requirements"]]})
    out_kinds = []
    for kd in sorted(kinds.values(), key=lambda x: (-len(x["items"]), x["id"])):
        kd["count"] = len(kd.pop("items"))
        kd["quotes"] = bool(kd["new"]) and _quotes(f"{kd['title']} {kd['shape']}", texts)
        out_kinds.append(kd)
    review = None
    if review_items:
        review = {}
        for rv in review_items:
            it = where.get((str(rv["posting"]), rv["item_idx"]))
            if it is None:
                continue
            a = read(it)
            review[str(rv["n"])] = None if a is None else {
                "ok": bool(a["ok"]), "kinds": sorted({_kind_id(p.get("kind")) for p in a.get("problems") or []})}
    return {"agent": AGENT, "part": "lens", "model": client.model, "prompt": LENS_PROMPT,
            "conventions": conventions_hash(), "sampled": len(items),
            "answered": sum(a is not None for a in answers),
            "flagged": sum(bool(a and not a["ok"]) for a in answers),
            "problems": sum(len((a or {}).get("problems") or []) for a in answers),
            "kinds": out_kinds, "review": review}


def lens_public(ex: dict | None) -> dict | None:
    """What leaves the job's files: counts, and a kind's title and shape only when
    they quote no item. No cases, no review. Idempotent, and reads the explorer
    agent's block of runs checked before 2026-12-14 alike."""
    if not ex:
        return None
    keep = ("id", "stage", "catalogue", "new", "count", "rejected_before")
    return {k: ex.get(k) for k in ("agent", "model", "prompt", "conventions", "sampled", "answered", "flagged",
                                   "problems")} | {
        "kinds": [{**{k: kd.get(k) for k in keep},
                   "title": None if kd.get("quotes") else kd.get("title"),
                   "shape": None if kd.get("quotes") else kd.get("shape")} for kd in ex.get("kinds") or []]}


def lens_of(d: dict | None) -> dict | None:
    """The lens's block of a `check.json` or a history line, of either age."""
    if not d:
        return None
    return (d.get("inspector") or {}).get("lens") or d.get("explorer")


def lens_summary(runs: list[dict], decided: dict[str, dict] | None = None, last: int = 20) -> dict:
    """What the site shows of the lens: per run, what it read and the kinds it found,
    and over the runs, the known kinds it found where the detectors had passed the
    item (`missed`: what the rules do not see, a count of items, not an error rate
    until the lens is measured). A new kind already decided shows its decision,
    never who took it."""
    decided = decided or {}
    entries, missed, sampled = [], defaultdict(int), 0
    for r in runs:
        ex = lens_of(r)
        if not ex:
            continue
        sampled += ex.get("sampled") or 0
        kinds = []
        for kd in ex.get("kinds") or []:
            dec = decided.get(kd["id"]) or {}
            kinds.append({**kd, "decision": dec.get("decision") if dec.get("job") == r.get("job") else None})
            if kd.get("catalogue") and not kd.get("rejected_before"):
                missed[kd["catalogue"]] += kd.get("count") or 0
        entries.append({"job": r.get("job"), "checked": r.get("checked"), **ex, "kinds": kinds})
    new = sum(bool(kd.get("new")) and not kd.get("decision") for e in entries for kd in e.get("kinds") or [])
    return {"model": LENS_MODEL, "prompt": LENS_PROMPT, "sample": LENS_SAMPLE, "runs": len(entries),
            "candidates": new, "sampled": sampled,
            "missed": dict(sorted(missed.items(), key=lambda x: -x[1])),
            "entries": entries[-last:][::-1]}


# ---------------------------------------------------------------- the site


def summary(runs: list[dict], entries: list[dict] | None = None, last: int = 20,
            decided: dict[str, dict] | None = None) -> dict:
    """What the site shows: the detectors with what they found over the runs,
    the last runs, the catalogue with what the latest runs found of each
    kind, and the lens (`lens_summary`; ``decided``: `latest_decisions`).
    Counts and codes only, never a requirement."""
    entries = entries if entries is not None else catalogue()
    own = by_detector(entries)
    kinds: dict[str, list[dict]] = {}
    for e in entries:
        if e.get("detector"):
            kinds.setdefault(e["detector"], []).append(e)
    totals = {k: 0 for k in errors.INSPECTOR_DETECTORS}
    per_run, seen = [], {}
    for r in runs:                                   # oldest first: the last one wins
        ins = stored(r)
        if not ins:
            continue
        found = {row["cause"]: row["count"] for row in ins.get("rows") or []}
        for k, n in found.items():
            totals[k] = totals.get(k, 0) + n
        per_run.append({"job": r.get("job"), "checked": r.get("checked"), "rules_version": r.get("rules_version"),
                        "requirements": (ins.get("of") or {}).get("requirements"), "found": found})
        for f in ins.get("found") or []:
            s = seen.setdefault(f["id"], {"runs": 0, "requirements": 0})
            s.update(runs=s["runs"] + 1, requirements=s["requirements"] + f["count"], last_job=r.get("job"),
                     last_checked=r.get("checked"), last_verdict=f["verdict"], last_count=f["count"])
    detectors = []
    for k, (stage, error) in errors.INSPECTOR_DETECTORS.items():
        e = own.get(k) or {}
        ks = kinds.get(k) or []
        detectors.append({"key": k, "text": errors.CAUSES[k], "stage": stage, "error": error,
                          "status": e.get("status"),
                          "resolved_in": e.get("resolved_in") if e.get("status") == "resolved" else None,
                          "kinds": len(ks), "kinds_open": sum(x["status"] != "resolved" for x in ks),
                          "last_fixed_in": max((x["resolved_in"] for x in ks if _v(x.get("resolved_in"))),
                                               key=_v, default=None)})
    keep = ("id", "title", "stage", "found", "found_by", "cause", "status", "resolved_in", "detector", "guard",
            "confirmed")
    return {"agent": AGENT, "runs": len(per_run), "totals": totals, "detectors": detectors,
            "entries": per_run[-last:][::-1],
            "catalogue": [{**{k: e.get(k) for k in keep}, "seen": seen.get(e["id"])} for e in entries],
            "open": sum(e["status"] != "resolved" for e in entries),
            "recur": {"min": RECUR_MIN, "factor": RECUR_FACTOR},
            "lens": lens_summary(runs, decided, last)}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="The inspector: the catalogue of errors, or one run's proposals.")
    p.add_argument("--job", help="print the proposals and the lens's kinds, with cases, for this job")
    a = p.parse_args(argv)
    if a.job:
        from .store import jf, open_store, read_json

        c = read_json(open_store(), jf(a.job, "check.json")) or {}
        props = (c.get("inspector") or c.get("archivist") or {}).get("proposals") or []
        print("\n\n".join(p["draft"] for p in props) or "no proposals for this job")
        # the lens's kinds with their cases: what a person confirms or turns down
        for kd in (lens_of(c) or {}).get("kinds") or []:
            tag = "NEW" if kd.get("new") else f"= {kd.get('catalogue')}"
            print(f"{tag:28} {kd['id']} ({kd.get('count')}): {kd.get('title')} - {kd.get('shape')}")
            for cs in kd.get("cases") or []:
                print(f"      {cs['item'][:90]}\n        {cs['what']}  | made: {cs['made']}")
        return
    for e in catalogue():
        print(f"{e['status']:9} {e['id']:26} {e.get('resolved_in') or '':20} {e['title']}")


if __name__ == "__main__":
    main()
