"""Each inspector detector measured against a person's review of a run.

    python "New project/score_review_detectors.py" <batch dir> <sample.json> <labels.jsonl>

The measure itself is `karimi_normalise.inspector.measure` since 2026-12-13
(the inspector and the archivist became one agent); this script reads the
files and prints. The review labels an ITEM correct or incorrect
(`karimi_normalise/review.py`). A detector fires on the item when it fires on
any of its requirements. Per detector: the reviewed items it fired on, how
many of them the person called wrong (precision), the share of the person's
wrong items it found (recall), and how often it fires on the whole run
(volume — what it would add to the colour). The requirements are read from
the run's own `results.jsonl`, so the detectors judge exactly what the person
judged, with today's code.

A detector enters the colour only when its precision on a review is high
enough that it does not invent errors (2026-11-18, the user's call: errors a
person finds become rules for future inspections, but measured first).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise.inspector import item_detectors, measure  # noqa: E402,F401  (item_detectors: old callers)


def main(batch: str, sample_path: str, labels_path: str) -> None:
    postings = [json.loads(x) for x in open(Path(batch) / "results.jsonl", encoding="utf-8") if x.strip()]
    sample = json.load(open(sample_path, encoding="utf-8"))["items"]
    subs = [json.loads(x) for x in open(labels_path, encoding="utf-8") if x.strip()]
    labels = {x["n"]: x["verdict"] for x in subs[-1]["labels"]}

    m = measure(postings, sample, labels)
    print(f"{m['labelled']} items labelled, {m['wrong']} wrong; {m['requirements']} requirements in the run")
    print(f"{'detector':26s} {'fired':>5s} {'right':>5s} {'prec':>6s} {'recall':>7s} {'run vol':>8s}")
    for r in m["detectors"]:
        prec = r["precision"] if r["precision"] is not None else float("nan")
        print(f"{r['detector']:26s} {r['fired']:5d} {r['right']:5d} {prec:6.2f} {r['recall']:7.2f} {r['volume']:8d}")
    print(f"any detector: found {m['found_any']} of {m['wrong']} wrong items")


if __name__ == "__main__":
    main(*sys.argv[1:4])
