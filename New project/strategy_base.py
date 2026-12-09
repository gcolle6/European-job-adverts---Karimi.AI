"""The strategy and consulting base: the postings the joint dictionary is built from.

    python "New project/strategy_base.py"                       # process, resumable (about an hour)
    python "New project/strategy_base.py" --aliases <folder>    # with the curator's aliases (a store folder)

Decided 2026-12-09 (the user): from that day only strategy and consulting adverts
are processed, and the dictionary is not rebuilt from zero: dictionary 0.4.9
stays as it is, and what the strategy adverts bring that it does not know is
added to it (`extend_dictionary.py`). Two thirds of the export is the base, the
rest goes out in batches (`deploy/send_batch.sh`), so every batch posting is one
the dictionary has not seen. The order is the batches' own (`external_job.order`,
seed 20261209), so base and batches cannot overlap.

Each base posting goes through the library's `process`, against dictionary
0.4.9: the same code, translation and lookup the API runs on a batch, so the
base is placed exactly as a batch would place it. No second pipeline to keep in
step (the batch scripts of the software export stop at 99.35% parity with the
API). Locally, nothing leaves the machine. The curator's resolved spellings live
in the bucket; `--aliases` points at a local copy (`curator/aliases.jsonl`
inside the folder) so the lookups are the API's to the alias.

Writes `New project/output/strategy/`: `base_postings.jsonl` (what was sent),
`base_parts/<chunk>.jsonl` (one per 500 postings, so a stopped run resumes), and
`base_results.jsonl` (all of them, in order, as a job's `results.jsonl`).
Gitignored: advert text.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import external_job as ej  # noqa: E402
from karimi_normalise import Dictionary, curator, process  # noqa: E402
from karimi_normalise.store import LocalStore  # noqa: E402
from karimi_normalise.translate import TranslationCache  # noqa: E402

EXPORT = ROOT / "europe_strategy_consulting_jobs.json"
SEED = 20261209
BASE = 8595              # two thirds of the 12,892 postings with a must_have (the user, 2026-12-09)
FAMILY = "strategy-and-consulting"
DICT = HERE / "output" / "dictionaries" / "0.4.9"
OUT = HERE / "output" / "strategy"
CHUNK = 500


def base_postings() -> list[dict]:
    """The base: the first BASE postings of the batches' order, as the client sends them."""
    return [ej.posting(r, FAMILY) for r in ej.order(EXPORT, SEED)[:BASE]]


def _line(p: dict) -> dict:
    return {"id": p["id"], "requirements": [r.to_dict() for r in p["requirements"]],
            "title": p["title"].to_dict() if p["title"] else None}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--aliases", help="a folder holding curator/aliases.jsonl, the bucket's copy")
    a = a.parse_args()
    parts = OUT / "base_parts"
    parts.mkdir(parents=True, exist_ok=True)
    postings = base_postings()
    (OUT / "base_postings.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in postings),
                                             encoding="utf-8")
    d = Dictionary(DICT)
    if a.aliases:
        print(f"curator aliases attached: {curator.attach(d, LocalStore(a.aliases))}", flush=True)
    # Translation is the costly step: kept in a file (the library's format, the batch's keys), so a
    # stopped run translates nothing twice. Same translations as in memory: the cache only remembers.
    cache = TranslationCache(OUT / "translate_cache.jsonl")
    print(f"base: {len(postings):,} postings, dictionary {d.version}, {len(cache):,} translations kept",
          flush=True)
    starts = list(range(0, len(postings), CHUNK))
    t0 = time.time()
    for c, i in enumerate(starts):
        f = parts / f"{c:05d}.jsonl"
        if f.exists():
            continue
        t1 = time.time()
        out = process(postings[i:i + CHUNK], d, translate=True, cache=cache)
        tmp = f.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(_line(p), ensure_ascii=False) + "\n" for p in out["postings"]),
                       encoding="utf-8")
        tmp.replace(f)                       # a chunk is there whole, or not at all
        print(f"chunk {c + 1}/{len(starts)}: {time.time() - t1:.0f} s, {(time.time() - t0) / 60:.1f} min in all",
              flush=True)
    lines = [x for c in range(len(starts)) for x in (parts / f"{c:05d}.jsonl").read_text(encoding="utf-8").splitlines()
             if x.strip()]
    (OUT / "base_results.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"-> {OUT / 'base_results.jsonl'}: {len(lines):,} postings", flush=True)


if __name__ == "__main__":
    main()
