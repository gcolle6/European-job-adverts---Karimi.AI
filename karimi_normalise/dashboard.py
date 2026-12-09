"""What the public site shows: aggregates over every run, never a requirement.

    GET /v1/metrics            (no key: the site fetches it from the browser)

Built from `history/runs.jsonl` (one line per checked run, written by
`check.py`), the quality card of the version in service, and the judge's
reference. Counts, shares, lights and versions only. The site is a reader of
this one object; whatever it draws, it draws from here.
"""

from __future__ import annotations

import json

from .archivist import catalogue_with, latest_decisions
from .check import ERROR_RED, ERROR_YELLOW
from .archivist import public as archivist_public
from .archivist import summary as archivist_summary
from .explorer import public as explorer_public
from .explorer import summary as explorer_summary
from .review import summary as review_summary
from .store import now
from .versions import RULES_VERSION

LAST = 60


def _quality_summary(q: dict | None) -> dict | None:
    if not q:
        return None
    s = q.get("split_count", {}).get("blind_half", {})
    pairs = q.get("pairs", {}).get("blind", {})
    lv = (q.get("lookup_vs_batch") or {}).get("by_match", {})

    def rate(cell):
        return round(cell["errors"] / cell["pairs"], 4) if cell and cell.get("pairs") else None

    return {
        "generated": q.get("generated"), "release": q.get("release"),
        "tests_passed": q.get("tests", {}).get("passed"), "tests_total": q.get("tests", {}).get("total"),
        "split_exact": s.get("exact"), "split_exact_ci95": s.get("exact_ci95"), "split_items": s.get("items"),
        "requirement_wrong_merges": rate(pairs.get("requirement_group", {}).get("merged")),
        "requirement_missed_merges": rate(pairs.get("requirement_group", {}).get("apart")),
        "role_wrong_merges": rate(pairs.get("role", {}).get("merged")),
        "role_missed_merges": rate(pairs.get("role", {}).get("apart")),
        "lookup_group_agrees": (lv.get("group") or {}).get("same_group"),
        "lookup_topic_agrees": (lv.get("topic") or {}).get("same_topic"),
        "parity_with_batch": (q.get("parity_with_batch") or {}).get("share_identical"),
    }


def _error_table(counts: dict, of: dict, runs: int, split: dict | None) -> dict:
    """The error table, each row with the denominator it is a share of.

    Normalisation: every run's judged errors summed, out of the decisions the
    judge was shown, per object. Splitting: the version's own measure on the
    hand-counted items (``split``, `score_split_errors.py` via the quality
    card), out of those items; `errors.py` says why it is not per run."""
    from .errors import CAUSES, ERRORS

    counts = dict(counts)
    for row in (split or {}).get("rows") or []:
        counts[(row["stage"], row["object"], row["error"], row["cause"])] = row["count"]
    denominator = {("splitting", "requirement"): ((split or {}).get("of") or {}).get("items_hand_counted", 0),
                   ("normalisation", "requirement"): of.get("judged_requirements", 0),
                   ("normalisation", "role"): of.get("judged_roles", 0)}
    rows = []
    for (stage, obj, error, cause), n in sorted(counts.items(), key=lambda x: -x[1]):
        d = denominator.get((stage, obj), 0)
        rows.append({"stage": stage, "object": obj, "error": error,
                     "error_text": ERRORS.get((stage, obj), {}).get(error, error),
                     "cause": cause, "cause_text": CAUSES.get(cause, cause),
                     "count": n, "of": d, "share": round(n / d, 4) if d else None})
    return {"runs": runs, "of": {**of, "items_hand_counted": denominator[("splitting", "requirement")]},
            "rows": rows, "splitting": {k: (split or {}).get(k) for k in ("rules_version", "per_run_instruments")}
            if split else None}


_RUN = ("job", "checked", "source", "state", "overall", "postings", "requirements", "seconds", "lights", "judge",
        "canaries_missed", "rules_version", "dict_version")
_DETAIL = ("signals", "findings", "judge_detail", "canaries", "split_suspects", "degree_suspects", "to_check",
           "curator", "archivist", "explorer", "error_estimate", "novelty")


def _with_texts(rows: list[dict] | None) -> list[dict]:
    from .errors import CAUSES, ERRORS

    return [{**r, "error_text": ERRORS.get((r["stage"], r["object"]), {}).get(r["error"], r["error"]),
             "cause_text": CAUSES.get(r["cause"], r["cause"])} for r in rows or []]


def _run(store, r: dict) -> dict:
    """One run as the site shows it: the history line, plus its detail.

    A line written before 2026-11-09 has no detail; it is rebuilt from the
    job's `check.json` and `report.json` through `check.run_detail`, which keeps
    only counts and codes. Splitting suspects are where to look, not errors
    (`errors.py`), and the site says so."""
    out = {k: r.get(k) for k in _RUN}
    detail = {k: r.get(k) for k in _DETAIL}
    if r.get("signals") is None and r.get("job") and r.get("state") == "done":
        from .check import run_detail
        from .store import jf, read_json

        c = read_json(store, jf(r["job"], "check.json")) or {}
        detail = {**run_detail(read_json(store, jf(r["job"], "report.json")), c.get("findings") or [],
                               c.get("judge"), c.get("canaries"), c.get("split_suspects"),
                               c.get("degree_suspects")),
                  "curator": c.get("curator"), "archivist": archivist_public(c.get("archivist")),
                  "explorer": explorer_public(c.get("explorer")),
                  "error_estimate": c.get("error_estimate"), "novelty": c.get("novelty")}
    e = r.get("errors")
    out.update(detail, errors={"of": e.get("of"), "rows": _with_texts(e.get("rows"))} if e else None)
    for k in ("split_suspects", "degree_suspects"):
        if out.get(k):
            out[k] = {**out[k], "rows": _with_texts(out[k].get("rows"))}
    return _colour_rule(_too_small(out))


def _too_small(r: dict) -> dict:
    """A run under the smallest reference size, read as `metrics.run_report` now reads it.

    Lines checked before 2026-11-13 carry signal lights against runs ten times
    their size: the one-posting test of 11/11 was red for one one-word
    requirement in nine. Its signals go grey and stop counting towards the
    run's colour; findings from the judge or the run's state still count."""
    from .check import _ORDER
    from .reference import SIZES

    if r.get("postings") is None or r["postings"] >= SIZES[0] or not r.get("lights"):
        return r
    findings = [f for f in r.get("findings") or [] if f.get("level") != "signals"]
    signals = {k: {**v, "light": "grey"} for k, v in (r.get("signals") or {}).items()} or r.get("signals")
    overall = max((f["light"] for f in findings), key=_ORDER.get, default="green") \
        if r.get("findings") is not None else r.get("overall")
    return {**r, "lights": {k: "grey" for k in r["lights"]}, "signals": signals, "findings": findings,
            "overall": overall}


def _colour_rule(r: dict) -> dict:
    """A run checked before 2026-11-16, read by the colour rule of that day: the
    colour says how many errors a run made, not how new its adverts are.

    Its novelty signals become `info` and leave its findings; a shape signal is
    at most yellow; the judge's findings stay, the errors they were. There is no
    error estimate to add: the line did not keep the counts it needs. Marked
    `colour_reread` so the site can say so."""
    from .check import _ORDER
    from .metrics import NOVELTY

    if r.get("error_estimate") is not None or not r.get("lights"):
        return r

    def light(k: str, v: str) -> str:
        if v == "grey":
            return v
        return "info" if k in NOVELTY else ("yellow" if v == "red" else v)

    lights = {k: light(k, v) for k, v in r["lights"].items()}
    signals = {k: {**v, "light": light(k, v.get("light")), "family": "novelty" if k in NOVELTY else "shape",
                   "unusual": v.get("light") in ("yellow", "red")}
               for k, v in (r.get("signals") or {}).items()} or r.get("signals")
    findings = r.get("findings")
    if findings is not None:
        findings = [{**f, "light": "yellow"} if f.get("level") == "signals" else f for f in findings
                    if not ((f.get("level") in ("signals", "drift")) and (f.get("code") or "").split(":")[-1] in NOVELTY)]
        overall = max((f["light"] for f in findings), key=_ORDER.get, default="green")
    else:
        overall = max((v for k, v in lights.items() if k not in NOVELTY), key=lambda x: _ORDER.get(x, 0),
                      default="green")
    return {**r, "lights": lights, "signals": signals, "findings": findings, "overall": overall,
            "colour_reread": True}


PENDING_HOURS = 24


def _inspector(runs: list[dict]) -> dict:
    """The inspector agent's log: per run, what each of its detectors found, and
    the rules version each kind was fixed in (the archivist's catalogue). Counts
    and codes only."""
    from .archivist import by_detector
    from .errors import CAUSES, INSPECTOR, INSPECTOR_DETECTORS

    resolved = {k: e.get("resolved_in") if e["status"] == "resolved" else None for k, e in by_detector().items()}
    entries, totals = [], {k: 0 for k in INSPECTOR_DETECTORS}
    for r in runs:
        d = r.get("degree_suspects")
        if not d:
            continue
        found = {row["cause"]: row["count"] for row in d.get("rows") or []}
        for k, n in found.items():
            totals[k] = totals.get(k, 0) + n
        entries.append({"job": r.get("job"), "checked": r.get("checked"), "rules_version": r.get("rules_version"),
                        "requirements": (d.get("of") or {}).get("requirements"), "found": found})
    return {"agent": INSPECTOR, "runs": len(entries), "totals": totals,
            "detectors": [{"key": k, "text": CAUSES[k], "resolved_in": resolved.get(k)} for k in INSPECTOR_DETECTORS],
            "entries": entries[-20:][::-1]}


def _curator(store) -> dict | None:
    from . import curator

    try:
        return curator.summary(store)
    except Exception:   # noqa: BLE001 - the site shows the rest without it
        return None


def _publisher(store) -> dict | None:
    """The explorer's last build and which runs went into it, and why (`explore.py`)."""
    from . import explore

    try:
        return explore.summary(store)
    except Exception:   # noqa: BLE001 - the site shows the rest without it
        return None


def _pending(store, seen: set[str]) -> list[dict]:
    """Runs the check has not reached yet, so a call shows on the site when it ends.

    The history gets a run only when its check is done, minutes later
    (2026-11-10: the user saw Chiara's call missing and took it for a broken
    site). These are read from the job's own `status.json`: counts only, no
    lights, marked ``pending``. Older than PENDING_HOURS, a run the check never
    reached is the sweep's business (`check.sweep`), not the site's."""
    import datetime as dt

    from .store import jf, read_json

    out = []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=PENDING_HOURS)
    for job in store.jobs():
        if job in seen:
            continue
        s = read_json(store, jf(job, "status.json")) or {}
        if s.get("base"):                  # a dictionary's base, not a run (`api.JobOptions.base`)
            continue
        when = s.get("finished") or s.get("updated") or s.get("created")
        try:
            recent = when and dt.datetime.fromisoformat(when) >= cutoff
        except ValueError:
            recent = False
        if not recent or s.get("state") not in ("queued", "running", "done"):
            continue
        out.append({**{k: None for k in _RUN}, "job": job, "checked": when, "source": s.get("source"),
                    "state": s.get("state"), "postings": s.get("postings_total"), "seconds": s.get("seconds"),
                    "rules_version": s.get("rules_version"), "dict_version": s.get("dict_version"),
                    "pending": True, "retest_of": s.get("retest_of")})
    return out


def _retest(t: dict) -> dict:
    """A retest as its original's row shows it: today's colour, and how much
    better or worse the same postings came out, both read by today's
    instruments (`check.retest_baseline`). `change` is in points of the share
    of requirements estimated wrong: below zero is better."""
    if t.get("pending"):
        return {"job": t["job"], "pending": True, "rules_version": t.get("rules_version"),
                "dict_version": t.get("dict_version")}
    est, base = t.get("error_estimate") or {}, t.get("baseline") or {}
    keep = ("share", "light", "complete")
    change = (round(est["share"] - base["share"], 4)
              if est.get("share") is not None and base.get("share") is not None else None)
    return {"job": t["job"], "checked": t.get("checked"), "state": t.get("state"), "overall": t.get("overall"),
            "requirements": t.get("requirements"), "error_estimate": {k: est.get(k) for k in keep} if est else None,
            "baseline": {k: base.get(k) for k in keep} if base else None, "change": change,
            "rules_version": t.get("rules_version"), "dict_version": t.get("dict_version")}


def aggregate(store, quality: dict | None, dict_version: str, judge_reference: dict | None = None) -> dict:
    text = store.read_text("history/runs.jsonl") or ""
    lines = [_colour_rule(_too_small(json.loads(x))) for x in text.splitlines() if x.strip()]
    # A retest is the same postings again under today's rules (2026-11-19): it
    # sits on its original's row, the latest one only, and counts nowhere else.
    runs = [r for r in lines if not r.get("retest_of")]
    retests = {r["retest_of"]: r for r in lines if r.get("retest_of")}
    done = [r for r in runs if r.get("state") == "done"]
    # Shape signals by colour; novelty signals by whether the run was unusual,
    # and on which side: they carry no colour (2026-11-16).
    from .metrics import NOVELTY

    lights, novelty = {}, {}
    for r in runs:
        for k, v in (r.get("lights") or {}).items():
            if v == "grey":
                continue
            if k in NOVELTY:
                s = (r.get("signals") or {}).get(k) or {}
                side = s.get("side") if s.get("unusual") else None
                if s.get("unusual") and side is None:
                    side = "low" if k == "share_known" else "high"      # old lines: the trouble side
                c = novelty.setdefault(k, {"usual": 0, "high": 0, "low": 0})
                c[side or "usual"] += 1
                continue
            lights.setdefault(k, {"green": 0, "yellow": 0, "red": 0})
            lights[k][v] = lights[k].get(v, 0) + 1
    estimates = [r["error_estimate"] for r in done if r.get("error_estimate")]
    errors, of, with_errors = {}, {}, 0
    for r in done:
        e = r.get("errors")
        if not e:
            continue
        with_errors += 1
        for k, v in (e.get("of") or {}).items():
            of[k] = of.get(k, 0) + (v or 0)
        for row in e.get("rows") or []:
            key = (row["stage"], row["object"], row["error"], row["cause"])
            errors[key] = errors.get(key, 0) + row["count"]
    judge = {}
    for r in done:
        for k, v in (r.get("judge") or {}).items():
            if v is not None:
                judge.setdefault(k, []).append(v)
    pending = _pending(store, {r.get("job") for r in lines})
    retests.update({p["retest_of"]: p for p in pending if p.get("retest_of")})
    return {
        "generated": now(),
        "versions": {"rules_version": RULES_VERSION, "dict_version": dict_version},
        "quality": _quality_summary(quality),
        "judge_reference": {k: v.get("share") for k, v in (judge_reference or {}).get("rates", {}).items()}
        if judge_reference else None,
        "totals": {
            "runs": len(runs), "runs_done": len(done), "runs_failed": sum(r.get("state") == "failed" for r in runs),
            "postings": sum(r.get("postings") or 0 for r in done),
            "requirements": sum(r.get("requirements") or 0 for r in done),
            "overall": {c: sum(r.get("overall") == c for r in runs) for c in ("green", "yellow", "red")},
        },
        "signals": lights,
        "novelty": novelty,
        # a person's reviews of runs (`review.py`): the human measure, agents against it
        "review": review_summary(store, list(dict.fromkeys(r["job"] for r in done if r.get("job")))),
        "error_estimate": {
            "runs": len(estimates),
            "mean_share": round(sum(e["share"] for e in estimates) / len(estimates), 4) if estimates else None,
            "by_light": {c: sum(e["light"] == c for e in estimates) for c in ("green", "yellow", "red")},
            "thresholds": {"yellow": ERROR_YELLOW, "red": ERROR_RED},
        },
        "judge": {k: {"runs": len(v), "mean_flagged_share": round(sum(v) / len(v), 4)} for k, v in judge.items()},
        "errors": _error_table(errors, of, with_errors, (quality or {}).get("split_errors")),
        "agents": {"curator": _curator(store), "inspector": _inspector(runs), "publisher": _publisher(store),
                   "archivist": archivist_summary(runs, catalogue_with(store)),
                   "explorer": explorer_summary(runs, decided=latest_decisions(store))},
        "runs": [r for r in pending if not r.get("retest_of")]
        + [{**_run(store, r), "retest": _retest(retests[r["job"]]) if r.get("job") in retests else None}
           for r in runs[-LAST:]][::-1],
    }
