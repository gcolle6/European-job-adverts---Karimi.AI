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
files to change and the catalogue's hint. It never changes a rule. Finding
kinds nobody has named yet is the explorer's job (`explorer.py`).

Thresholds fixed 2026-11-16, before any run was reviewed: `recurs` needs at
least RECUR_MIN requirements AND a rate over RECUR_FACTOR times the residual.

Stored: the job's private `check.json` keeps everything under `inspector`
(with cases); the history and the site get `public` (counts and codes, no
text). Runs checked before the merge carry `degree_suspects` (the counts) and
`archivist` (the verdicts) instead: `stored` reads either.
"""

from __future__ import annotations

import argparse
import json
import re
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
            "proposals": [p["id"] if isinstance(p, dict) else p for p in ins.get("proposals") or []]}


def stored(d: dict | None) -> dict | None:
    """The public inspector block of a history line or a `check.json`, of either age.

    Before 2026-12-13 the counts were under `degree_suspects` (the inspector's
    first name, from when it watched degrees only) and the verdicts under
    `archivist`; both are read into the one block."""
    if not d:
        return None
    ins = d.get("inspector")
    if ins is None:
        counts, arch = d.get("degree_suspects"), d.get("archivist")
        if not counts and not arch:
            return None
        ins = {"of": (counts or {}).get("of") or (arch or {}).get("of"), "rows": (counts or {}).get("rows"),
               "found": (arch or {}).get("found"), "proposals": (arch or {}).get("proposals")}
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
    kinds = ((read_json(store, jf(job, "check.json")) or {}).get("explorer") or {}).get("kinds") or []
    kd = next((k for k in kinds if k.get("id") == kind), None)
    if kd is None:
        raise KeyError(f"no kind {kind!r} in the explorer's reading of {job}")
    d = {"job": job, "kind": kind, "decision": decision, "by": by, "at": now(), "note": note[:500],
         "title": kd.get("title"), "shape": kd.get("shape"), "stage": kd.get("stage"),
         "quotes": bool(kd.get("quotes"))}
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
                        "found_by": "explorer", "cause": None if d.get("quotes") else d.get("shape"),
                        "status": "open", "resolved_in": None, "detector": None, "guard": None,
                        "rule_files": [], "confirmed": True, "job": d["job"]})
    return entries


# ---------------------------------------------------------------- the site


def summary(runs: list[dict], entries: list[dict] | None = None, last: int = 20) -> dict:
    """What the site shows: the detectors with what they found over the runs,
    the last runs, and the catalogue with what the latest runs found of each
    kind. Counts and codes only, never a requirement."""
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
            "recur": {"min": RECUR_MIN, "factor": RECUR_FACTOR}}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="The inspector: the catalogue of errors, or one run's proposals.")
    p.add_argument("--job", help="print the proposals the inspector wrote for this job")
    a = p.parse_args(argv)
    if a.job:
        from .store import jf, open_store, read_json

        c = read_json(open_store(), jf(a.job, "check.json")) or {}
        props = (c.get("inspector") or c.get("archivist") or {}).get("proposals") or []
        print("\n\n".join(p["draft"] for p in props) or "no proposals for this job")
        return
    for e in catalogue():
        print(f"{e['status']:9} {e['id']:26} {e.get('resolved_in') or '':20} {e['title']}")


if __name__ == "__main__":
    main()
