"""A person's review of a run: the human label every agent is measured against.

The check's colour counts the errors the inspector knows and estimates the
rest of the normalisation from the judge's sample; splitting errors and kinds
nobody has named are in neither (`check.error_estimate`). So "we found X
errors" could not be said of any run. Asked 2026-11-16: the project lead
reviews a random sample of a run on the Metrics page, signed in (`api.py`,
/v1/admin), and that label is the measure.

* **the sample**: SIZE items drawn at random from the whole run, seeded by the
  job, so it is the same sample whenever it is opened. Drawn once and kept
  (`sample.json`), with what each agent said of each item, which the reviewer
  never sees: a label given knowing the agents' verdict would measure them
  against themselves;
* **the label**: each item correct, acceptable or incorrect, as a whole (the
  split, the keys, the translation), with an optional note. At least
  MIN_LABELS before it can be sent; sent again with more, the latest replaces
  it, and every submission is kept. `acceptable` since 2026-12-09 (the user,
  three votes from the first strategy batch): not wrong, not as a person would
  write it either; it counts as not wrong, is counted apart, and no rule is
  written for it, only for the incorrect;
* **the measure**: the share of items wrong with its 95% interval (Wilson),
  and each agent against it: how many of the inspector's flagged items were
  wrong (precision) and how many wrong items it flagged (recall); the check's
  own estimate beside the person's figure;
* **the judge** (since 2026-12-13, the user: "importante"): until then the
  judge, about two points of every run's colour, was calibrated once on 74
  software pairs (2026-11-05) and never read against a review. The check now
  also asks it every decision taken by similarity inside the review's own
  sample (`check.review_pairs`, the same items, since the sample is seeded by
  the job), kept in `judge.json`. An item it rejects a pair of is flagged;
  precision is how many flagged items the person called wrong, recall is
  read on the wrong items it COULD see (those holding such a decision), since
  a split or a translation is not its question. Read only on samples that SHOW
  where a key was placed (`placed`, `placed_with`): before, the person saw
  `atom -> key` and never the group, so `Temenos` filed beside `Meraki` looked
  right; on those 16 reviews the judge's 30% precision measured the review's
  blind spot, not the judge (`New project/score_review_judge.py`);
* **the inspector's lens** (since 2026-12-14, when the explorer agent joined
  the inspector): the check also has the lens read EVERY item of the review's
  sample, kept in `lens.json` (per item: fine or not, and the kinds' ids). An
  item it calls wrong is flagged; precision and recall as for the inspector's
  detectors, on all the labelled items, and beside them the recall of the
  inspector as a whole, detectors OR lens: what the double check adds. Until
  this is read on reviews, the lens's finds never colour a run.

Items are shown in their drawn order and the label says whether the ones
labelled are the first N: skipping the hard ones would make a run look better
than it is. What leaves the job's files is counts; items and notes never do.
"""

from __future__ import annotations

import json
import math
import random
from collections import defaultdict

from .store import jf, now, read_json, write_json

SIZE = 100
MIN_LABELS = 50
VERDICTS = ("correct", "acceptable", "incorrect")


def _sample_path(job: str) -> str:
    return f"reviews/{job}/sample.json"


def _labels_path(job: str) -> str:
    return f"reviews/{job}/labels.jsonl"


def _judge_path(job: str) -> str:
    return f"reviews/{job}/judge.json"


def _lens_path(job: str) -> str:
    return f"reviews/{job}/lens.json"


def write_lens(store, job: str, items: dict, model: str, prompt: str, conventions: str) -> dict:
    """The lens's reading of the review's sample (`inspector.lens`, ``review``), kept beside
    it: per item fine or not and the kinds' ids, no text."""
    out = {"job": job, "made": now(), "model": model, "prompt": prompt, "conventions": conventions,
           "items": {str(n): v for n, v in sorted(items.items(), key=lambda x: int(x[0])) if v is not None}}
    write_json(store, _lens_path(job), out)
    return out


def measure_lens(items_read: dict, labels: list[dict], sample_items: dict[int, dict]) -> dict:
    """The lens against the person's labels on one run, and what it adds to the detectors.
    ``items_read``: item -> {ok, kinds}; ``sample_items``: n -> the drawn item (its detectors)."""
    lr = {int(n): v for n, v in items_read.items() if v is not None}
    done = {lab["n"] for lab in labels}
    wrong = {lab["n"] for lab in labels if lab["verdict"] == "incorrect"}
    read = {n for n in done if n in lr}
    flagged = {n for n in read if not lr[n]["ok"]}
    rules = {n for n in read if (sample_items.get(n) or {}).get("inspector")}
    either = flagged | rules
    return {"read": len(read), "read_incorrect": len(read & wrong),
            "flagged": len(flagged), "flagged_incorrect": len(flagged & wrong),
            "precision": _rate(len(flagged & wrong), len(flagged)),
            "recall": _rate(len(flagged & wrong), len(read & wrong)),
            # the double check: wrong items found by the detectors or the lens, on the same items
            "with_rules_flagged": len(either), "with_rules_incorrect": len(either & wrong),
            "rules_incorrect": len(rules & wrong), "rules_recall": _rate(len(rules & wrong), len(read & wrong)),
            "with_rules_recall": _rate(len(either & wrong), len(read & wrong))}


def placed_pairs(postings: list[dict], items: list[dict]) -> list[dict]:
    """Every decision taken by similarity (a group or a topic) inside the sample's
    items, as a pair the judge reads exactly as the check does
    (`check.pairs_from_results`), with the item's number ``n``."""
    where = {(it["posting"], it["item_idx"]): it["n"] for it in items}
    rows = []
    for p in postings:
        for r in p.get("requirements") or []:
            n = where.get((str(p.get("id", "")), r.get("item_idx", 0)))
            if n is not None and r.get("match") in ("group", "topic") and r.get("match_via"):
                rows.append({"n": n, "sample": r["match"], "kind": "requirement", "a": r["core"],
                             "b": r["match_via"], "context": r.get("head_group") or "(no head)",
                             "a_example": r.get("atom", "")})
    return rows


def judge_items(judged: list[dict]) -> dict[int, dict]:
    """Per item: how many of its pairs the judge read, and how many it called DIFFERENT."""
    out: dict[int, dict] = {}
    for x in judged:
        s = out.setdefault(int(x["n"]), {"pairs": 0, "different": 0})
        v = x.get("judge_same")
        if v is None or v != v:          # unanswered (None, or NaN out of a DataFrame)
            continue
        s["pairs"] += 1
        s["different"] += int(not bool(v))
    return {n: s for n, s in out.items() if s["pairs"]}


def write_judge(store, job: str, judged: list[dict], model: str, prompt: str) -> dict:
    """The judge's reading of the review's sample, kept beside it. Counts per item, no text."""
    out = {"job": job, "made": now(), "model": model, "prompt": prompt,
           "items": {str(n): s for n, s in sorted(judge_items(judged).items())}}
    write_json(store, _judge_path(job), out)
    return out


def measure_judge(items_judged: dict, labels: list[dict]) -> dict:
    """The judge against the person's labels on one run. ``items_judged``: item -> pairs, different."""
    j = {int(n): s for n, s in items_judged.items()}
    done = {lab["n"] for lab in labels}
    wrong = {lab["n"] for lab in labels if lab["verdict"] == "incorrect"}
    seen = {n for n in done if j.get(n, {}).get("pairs")}
    flagged = {n for n in seen if j[n]["different"]}
    return {"seen": len(seen), "seen_incorrect": len(seen & wrong),
            "pairs": sum(j[n]["pairs"] for n in seen), "different": sum(j[n]["different"] for n in seen),
            "flagged": len(flagged), "flagged_incorrect": len(flagged & wrong),
            "precision": _rate(len(flagged & wrong), len(flagged)),
            "recall": _rate(len(flagged & wrong), len(seen & wrong))}


def _placed(r: dict) -> dict:
    by_similarity = r.get("match") in ("group", "topic") and r.get("match_via")
    return {"placed": r["match"] if by_similarity else "", "placed_with": r["match_via"] if by_similarity else ""}


def shows_placement(items: list[dict]) -> bool:
    """Whether the person saw where keys were placed: samples drawn before 2026-12-13 did not,
    so a label on them says nothing about the judge's question."""
    return any("placed" in m for it in items for m in it.get("made") or [])


def draw(postings: list[dict], job: str, n: int = SIZE) -> list[dict]:
    """SIZE items of the run at random, each with what the run made of it and,
    privately, what the inspector's detectors said."""
    from .errors import inspector_flag

    items = []
    for p in postings:
        by_item: dict[int, list[dict]] = defaultdict(list)
        for r in p.get("requirements") or []:
            by_item[r.get("item_idx", 0)].append(r)
        for idx, rs in sorted(by_item.items()):
            items.append({"posting": str(p.get("id", "")), "item_idx": idx, "item": rs[0].get("item", ""),
                          "english": rs[0].get("item_split") if rs[0].get("translated") else None,
                          # the complementary columns beside the key, so the person sees the
                          # context the key leaves out (the user, 2026-11-26: `understanding`)
                          "made": [{"atom": r.get("atom", ""), "key": r.get("key", ""),
                                    "counted": bool(r.get("counted", True)),
                                    "head": r.get("head") or "", "level": r.get("level") or "",
                                    "years": r.get("years_raw") or "", "extra": r.get("extra") or "",
                                    # where a key placed by similarity went: the decision the judge
                                    # reads, which `atom -> key` alone does not show (2026-12-13)
                                    **_placed(r)}
                                   for r in rs],
                          "inspector": sorted({f for f in (inspector_flag(r) for r in rs) if f})})
    rnd = random.Random(f"review:{job}")
    picked = rnd.sample(items, min(n, len(items)))
    return [{"n": k, **it} for k, it in enumerate(picked)]


def sample(store, job: str) -> list[dict]:
    """The run's sample, drawn on first use and kept."""
    kept = read_json(store, _sample_path(job))
    if kept is not None:
        return kept["items"]
    with store.open_read(jf(job, "results.jsonl")) as f:
        postings = [json.loads(x) for x in f if x.strip()]
    items = draw(postings, job)
    write_json(store, _sample_path(job), {"job": job, "drawn": now(), "size": len(items), "items": items})
    return items


def for_reviewer(items: list[dict]) -> list[dict]:
    """What the reviewer sees: the item and what was made of it, never an agent's verdict."""
    return [{k: it[k] for k in ("n", "item", "english", "made")} for it in items]


def submissions(store, job: str) -> list[dict]:
    text = store.read_text(_labels_path(job)) or ""
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def submit(store, job: str, labels: list[dict], by: str) -> dict:
    """Keep a person's labels; at least MIN_LABELS, each on an item of the sample."""
    items = {it["n"]: it for it in sample(store, job)}
    seen, clean = set(), []
    for lab in labels:
        n, verdict = lab.get("n"), lab.get("verdict")
        if n not in items or verdict not in VERDICTS or n in seen:
            raise ValueError(f"label {lab!r}: an item of the sample, once, correct, acceptable or incorrect")
        seen.add(n)
        clean.append({"n": n, "verdict": verdict, "note": str(lab.get("note") or "")[:1000]})
    if len(clean) < min(MIN_LABELS, len(items)):
        raise ValueError(f"at least {MIN_LABELS} items, {len(clean)} labelled")
    line = {"job": job, "by": by, "at": now(), "count": len(clean), "labels": sorted(clean, key=lambda x: x["n"])}
    old = store.read_text(_labels_path(job)) or ""
    store.write_text(_labels_path(job), old + json.dumps(line, ensure_ascii=False) + "\n")
    return score(store, job)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)


def _rate(k: int, n: int) -> float | None:
    return round(k / n, 4) if n else None


def score(store, job: str) -> dict | None:
    """The latest review of a run, measured: the person's figure and each agent against it. Counts only."""
    subs = submissions(store, job)
    if not subs:
        return None
    last = subs[-1]
    items = {it["n"]: it for it in sample(store, job)}
    labs = [lab for lab in last["labels"] if lab["n"] in items]
    wrong = {lab["n"] for lab in labs if lab["verdict"] == "incorrect"}
    fair = {lab["n"] for lab in labs if lab["verdict"] == "acceptable"}
    done = {lab["n"] for lab in labs}
    flagged = {n for n in done if items[n]["inspector"]}
    prefix = next((k for k in range(len(items) + 1) if k not in done), len(items))
    check = read_json(store, jf(job, "check.json")) or {}
    est = check.get("error_estimate") or {}
    # the judge is read only where the person saw what it judges (measured 2026-12-13 on the 16
    # reviews before: 30% precision, mostly real misplacements the review did not show)
    jd = read_json(store, _judge_path(job)) if shows_placement(list(items.values())) else None
    ld = read_json(store, _lens_path(job))
    return {
        "job": job, "at": last["at"], "submissions": len(subs), "labelled": len(labs), "of": len(items),
        "in_order": prefix == len(labs),
        "incorrect": len(wrong), "share_incorrect": _rate(len(wrong), len(labs)),
        "ci95": wilson(len(wrong), len(labs)),
        "acceptable": len(fair), "share_acceptable": _rate(len(fair), len(labs)),
        "inspector": {"flagged": len(flagged), "flagged_incorrect": len(flagged & wrong),
                      "precision": _rate(len(flagged & wrong), len(flagged)),
                      "recall": _rate(len(flagged & wrong), len(wrong))},
        # None until the judge has read this sample (runs checked before 2026-12-13: `score_review_judge.py`)
        "judge": {**measure_judge(jd.get("items") or {}, labs), "model": jd.get("model")} if jd else None,
        # None until the lens has read this sample (runs checked before 2026-12-14)
        "lens": {**measure_lens(ld.get("items") or {}, labs, items), "model": ld.get("model"),
                 "prompt": ld.get("prompt")} if ld else None,
        # the check counts requirements, the person items: shown side by side, not as one figure
        "check_estimate": est.get("share"), "check_light": est.get("light"),
    }


def summary(store, jobs: list[str]) -> dict:
    """What the site shows: every reviewed run among ``jobs``, and the reviews pooled."""
    reviews = [s for s in (score(store, j) for j in jobs if store.exists(_labels_path(j))) if s]
    lab = sum(r["labelled"] for r in reviews)
    wrong = sum(r["incorrect"] for r in reviews)
    fair = sum(r.get("acceptable", 0) for r in reviews)
    fl = sum(r["inspector"]["flagged"] for r in reviews)
    tp = sum(r["inspector"]["flagged_incorrect"] for r in reviews)
    js = [r["judge"] for r in reviews if r.get("judge")]
    jf_, jtp = sum(x["flagged"] for x in js), sum(x["flagged_incorrect"] for x in js)
    jseen = sum(x["seen_incorrect"] for x in js)
    ls = [r["lens"] for r in reviews if r.get("lens")]
    lf, ltp, lseen = (sum(x[k] for x in ls) for k in ("flagged", "flagged_incorrect", "read_incorrect"))
    return {"size": SIZE, "min_labels": MIN_LABELS, "verdicts": list(VERDICTS), "reviews": reviews[::-1],
            "pooled": {"labelled": lab, "incorrect": wrong, "share_incorrect": _rate(wrong, lab),
                       "ci95": wilson(wrong, lab), "acceptable": fair, "share_acceptable": _rate(fair, lab),
                       "inspector_precision": _rate(tp, fl), "inspector_recall": _rate(tp, wrong),
                       "judge_reviews": len(js), "judge_seen": sum(x["seen"] for x in js),
                       "judge_flagged": jf_, "judge_precision": _rate(jtp, jf_),
                       "judge_recall": _rate(jtp, jseen),
                       "lens_reviews": len(ls), "lens_read": sum(x["read"] for x in ls),
                       "lens_flagged": lf, "lens_precision": _rate(ltp, lf), "lens_recall": _rate(ltp, lseen),
                       "rules_recall": _rate(sum(x["rules_incorrect"] for x in ls), lseen),
                       "with_rules_recall": _rate(sum(x["with_rules_incorrect"] for x in ls), lseen)}}
