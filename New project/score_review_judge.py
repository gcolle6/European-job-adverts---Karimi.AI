"""The judge measured against every review already made, locally.

    llama-server -m model/judge.gguf --port 8080 -c 8192        # the local judge, as the chains use it
    python "New project/score_review_judge.py"                   # measure, print
    python "New project/score_review_judge.py" --write           # also write reviews/<job>/judge.json

Since 2026-12-13 the check asks the judge the decisions taken by similarity
inside the review's own items, so every new review measures it
(`karimi_normalise/review.py`, `measure_judge`). Runs checked before that
have no such answers: this script asks them, with the same model, prompt and
questions as the check (`check.judge`), on the run's `results.jsonl` and the
review's `sample.json` and `labels.jsonl`, all already on this machine.

An item is flagged when the judge rejects at least one of its pairs.
Precision: flagged items the person called incorrect. Recall: read only on
the incorrect items that hold a decision by similarity, since a split or a
translation is not the judge's question. The person labels the whole item,
so a flagged item wrong for another reason still counts as right: precision
is an upper bound of what the judge itself gets right, and the pairs CSV is
there to read it.

`--write` leaves `judge.json` beside each review here; to show it on the
site, copy those files to the bucket's `reviews/<job>/` (the command is
printed at the end).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise import check, review  # noqa: E402

OUT = ROOT / "New project" / "output"


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--url", default="http://127.0.0.1:8080")
    p.add_argument("--batches", default=str(OUT / "new_postings"))
    p.add_argument("--reviews", default=str(OUT / "llm_bench" / "reviews"))
    p.add_argument("--write", action="store_true", help="write judge.json beside each review")
    a = p.parse_args(argv)

    runs, detail = [], []
    for batch in sorted(Path(a.batches).glob("batch_*")):
        c = batch / "check.json"
        job = json.loads(c.read_text(encoding="utf-8")).get("job") if c.exists() else None
        rv = Path(a.reviews) / str(job)
        if not job or not (rv / "labels.jsonl").exists():
            continue
        postings = [json.loads(x) for x in (batch / "results.jsonl").open(encoding="utf-8") if x.strip()]
        items = json.loads((rv / "sample.json").read_text(encoding="utf-8"))["items"]
        subs = [json.loads(x) for x in (rv / "labels.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        labels = [x for x in subs[-1]["labels"] if x["n"] < len(items)]
        pairs = pd.DataFrame(review.placed_pairs(postings, items),
                             columns=["n", "sample", "kind", "a", "b", "context", "a_example"])
        pairs = pairs.drop_duplicates(["n", "sample", "a", "b"]).reset_index(drop=True)
        judged = check.judge(pairs, a.url) if len(pairs) else pairs.assign(judge_same=None, text="")
        recs = judged.to_dict("records")
        m = review.measure_judge(review.judge_items(recs), labels)
        runs.append({"batch": batch.name, "job": job, **m})
        verdict = {x["n"]: x for x in labels}
        for r in recs:
            lab = verdict.get(int(r["n"]), {})
            detail.append({"batch": batch.name, "n": r["n"], "sample": r["sample"], "a": r["a"], "b": r["b"],
                           "judge": "SAME" if r.get("judge_same") is True else
                           "DIFFERENT" if r.get("judge_same") is False else "",
                           "person": lab.get("verdict", ""), "note": lab.get("note", ""), "reason": r.get("text", "")})
        if a.write:
            out = {"job": job, "made": check.now(), "model": check.JUDGE_NAME, "prompt": check.JUDGE_PROMPT,
                   "items": {str(n): s for n, s in sorted(review.judge_items(recs).items())},
                   "by": "score_review_judge.py"}
            (rv / "judge.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"{batch.name} {job}: {m['seen']} items with a decision by similarity ({m['pairs']} pairs), "
              f"judge flagged {m['flagged']}, {m['flagged_incorrect']} wrong for the person; "
              f"wrong items it could see {m['seen_incorrect']}", flush=True)

    if not runs:
        print("no reviewed run found")
        return
    t = pd.DataFrame(runs)
    fl, tp, seen_w = t.flagged.sum(), t.flagged_incorrect.sum(), t.seen_incorrect.sum()
    print(f"\n{len(t)} reviews: {t.seen.sum()} items seen, {t.pairs.sum()} pairs, "
          f"{t['different'].sum()} called DIFFERENT")
    print(f"precision {tp}/{fl} = {tp / fl:.2f}" if fl else "precision: nothing flagged")
    print(f"recall on the wrong items it could see {tp}/{seen_w} = {tp / seen_w:.2f}" if seen_w else "recall: -")
    path = OUT / "tester" / "review_judge_pairs.csv"
    pd.DataFrame(detail).to_csv(path, index=False, encoding="utf-8-sig")
    print(f"every pair with the person's verdict: {path}")
    if a.write:
        print("\nto show them on the site (Git Bash, from Karimi.ai):")
        for r in runs:
            print(f"  gcloud storage cp \"{Path(a.reviews) / r['job'] / 'judge.json'}\" "
                  f"gs://karimi-normalise-2026-jobs/reviews/{r['job']}/judge.json")


if __name__ == "__main__":
    main()
