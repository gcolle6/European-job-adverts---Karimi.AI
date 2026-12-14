"""The inspector's lens measured against every review already made, locally.

    python "New project/score_review_lens.py"                      # every reviewed batch, Gemini (EU)
    python "New project/score_review_lens.py" --only batch_17      # one batch first, to see it work
    python "New project/score_review_lens.py" --write              # also write reviews/<job>/lens.json

Since 2026-12-14 the check has the lens read every item of the review's sample
(`inspector.lens`, ``review_items``), so every new review measures it
(`review.measure_lens`). Runs checked before have no such reading: this script
makes it, with the same prompt (x3, `CONVENTIONS.md` word for word) and the
same model, on the run's `results.jsonl` and the review's `sample.json` and
`labels.jsonl`, all already on this machine. Gemini is reached on the EU
endpoint with your own `gcloud` sign-in (`score_explorer._client`).

An item is flagged when the lens calls it wrong. Precision: flagged items the
person called incorrect. Recall: incorrect items it flagged. Beside them, the
recall of the detectors alone and of detectors OR lens on the same items: what
the double check adds. The bar the lens must clear before its finds may colour
a run is the one set for the explorer on 2026-11-16, before this measure:
precision at least 0.60.

Answers are kept in `output/inspector_lens/<job>.jsonl` and reused on the next
run with the same prompt and conventions, so a batch is paid for once.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "New project"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from karimi_normalise import inspector, review  # noqa: E402
from karimi_normalise.store import now  # noqa: E402

OUT = HERE / "output"
MIN_PRECISION = 0.60


class Cached:
    """A client that answers from the file when the same question was asked before."""

    def __init__(self, client, path: Path):
        self.client, self.model, self.path = client, client.model, path
        key = f"{inspector.LENS_PROMPT}:{inspector.conventions_hash()}:{client.model}"
        self.key, self.seen = key, {}
        if path.exists():
            for x in path.read_text(encoding="utf-8").splitlines():
                if x.strip():
                    d = json.loads(x)
                    if d["key"] == key:
                        self.seen[d["user"]] = d["answer"]

    def ask(self, system: str, user: str) -> str:
        if user not in self.seen:
            self.seen[user] = self.client.ask(system, user)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"key": self.key, "user": user, "answer": self.seen[user]}, ensure_ascii=False)
                        + "\n")
        return self.seen[user]


def main(argv: list[str] | None = None) -> None:
    import score_explorer

    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--llm", default="vertex", choices=("vertex", "local"))
    p.add_argument("--model")
    p.add_argument("--batches", nargs="+", default=[str(OUT / "new_postings"), str(OUT / "strategy_postings")])
    p.add_argument("--reviews", default=str(OUT / "llm_bench" / "reviews"))
    p.add_argument("--only", nargs="*", help="batch folder names, e.g. batch_17")
    p.add_argument("--write", action="store_true", help="write lens.json beside each review")
    a = p.parse_args(argv)

    client, name = score_explorer._client(a.llm, a.model)
    cache_dir = OUT / "inspector_lens"
    cache_dir.mkdir(parents=True, exist_ok=True)
    runs, detail = [], []
    for root in a.batches:
        for batch in sorted(Path(root).glob("batch_*")):
            if a.only and batch.name not in a.only:
                continue
            c = batch / "check.json"
            job = json.loads(c.read_text(encoding="utf-8")).get("job") if c.exists() else None
            rv = Path(a.reviews) / str(job)
            if not job or not (rv / "labels.jsonl").exists():
                continue
            postings = [json.loads(x) for x in (batch / "results.jsonl").open(encoding="utf-8") if x.strip()]
            items = json.loads((rv / "sample.json").read_text(encoding="utf-8"))["items"]
            subs = [json.loads(x) for x in (rv / "labels.jsonl").read_text(encoding="utf-8").splitlines()
                    if x.strip()]
            labels = [x for x in subs[-1]["labels"] if x["n"] < len(items)]
            done = {x["n"] for x in labels}
            ex = inspector.lens(postings, job, Cached(client, cache_dir / f"{job}.jsonl"), n=0,
                                review_items=[it for it in items if it["n"] in done])
            m = review.measure_lens(ex["review"], labels, {it["n"]: it for it in items})
            runs.append({"batch": f"{Path(root).name}/{batch.name}", "job": job, **m})
            verdict = {x["n"]: x for x in labels}
            for it in items:
                if it["n"] not in done:
                    continue
                lr = ex["review"].get(str(it["n"]))
                detail.append({"batch": batch.name, "n": it["n"], "item": it["item"],
                               "made": " | ".join(f"{x['atom']} -> {x['key']}" for x in it["made"]),
                               "person": verdict[it["n"]]["verdict"], "note": verdict[it["n"]].get("note", ""),
                               "detectors": ", ".join(it.get("inspector") or []),
                               "lens": "" if lr is None else ("ok" if lr["ok"] else "WRONG"),
                               "lens_kinds": "" if lr is None else ", ".join(lr["kinds"])})
            if a.write:
                review_items = {k: v for k, v in ex["review"].items() if v is not None}
                out = {"job": job, "made": now(),
                       "model": name, "prompt": inspector.LENS_PROMPT,
                       "conventions": inspector.conventions_hash(), "items": review_items,
                       "by": "score_review_lens.py"}
                (rv / "lens.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
            print(f"{batch.name} {job}: read {m['read']}, lens flagged {m['flagged']}, "
                  f"{m['flagged_incorrect']} wrong for the person (of {m['read_incorrect']} wrong); "
                  f"recall detectors {m['rules_recall']}, detectors or lens {m['with_rules_recall']}", flush=True)

    if not runs:
        print("no reviewed run found")
        return
    t = pd.DataFrame(runs)
    fl, tp, wrong = t.flagged.sum(), t.flagged_incorrect.sum(), t.read_incorrect.sum()
    rules, either = t.rules_incorrect.sum(), t.with_rules_incorrect.sum()
    print(f"\n{len(t)} reviews, {t.read.sum()} items read, {wrong} wrong for the person")
    print(f"lens precision {tp}/{fl} = {tp / fl:.2f} (bar {MIN_PRECISION:.2f})" if fl else "lens: nothing flagged")
    if wrong:
        print(f"lens recall {tp}/{wrong} = {tp / wrong:.2f}")
        print(f"detectors alone {rules}/{wrong} = {rules / wrong:.2f}; detectors or lens {either}/{wrong} "
              f"= {either / wrong:.2f}")
    path = OUT / "inspector_lens" / "review_lens_items.csv"
    pd.DataFrame(detail).to_csv(path, index=False, encoding="utf-8-sig")
    print(f"every item with the person's verdict and the lens's: {path}")
    if a.write:
        print("\nto show them on the site (Git Bash, from Karimi.ai):")
        for r in runs:
            print(f"  gcloud storage cp \"{Path(a.reviews) / r['job'] / 'lens.json'}\" "
                  f"gs://karimi-normalise-2026-jobs/reviews/{r['job']}/lens.json")


if __name__ == "__main__":
    main()
