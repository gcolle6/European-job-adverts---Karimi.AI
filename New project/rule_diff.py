"""What a change to the rules changes: a fixed sample of items, before and after, line by line.

    # 1. the rules BEFORE the change, from a worktree of the last release (absolute path)
    git worktree add ../wt-base <commit of the last release>
    python "New project/rule_diff.py" save base 1-10 3000 --code C:/Users/.../wt-base
    python "New project/rule_diff.py" save base11 11 4000 --code C:/Users/.../wt-base

    # 2. after editing the rules in the repo: every changed item, old lines (-) and new (+)
    python "New project/rule_diff.py" diff base 1-10 3000
    python "New project/rule_diff.py" diff base11 11 4000

Read EVERY changed line before a release: a rule written for one review note
changes items nobody looked at, and this is where the regressions are found (six
in 0.4.14, two in 0.4.15). The sample is drawn with a fixed seed from the items
of the batches named, so `save` and `diff` read the same items. The batch just
reviewed is the development set; the earlier ones are the control.

Items run with their own English (`item_split`), and the dictionary is the
repo's latest, so only the split and normalisation rules can change the output.
Moved into the project 2026-12-01 from two working copies (batches 1-10, batch 11).
"""
import json
import os
import random
import sys
from collections import OrderedDict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "New project/output/rule_diff"
SEED = 20261123


def batches(spec: str) -> list[Path]:
    """`1-10`, `11` or `3,5,7` -> the results files of those batches."""
    ks = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        ks += range(int(a), int(b or a) + 1)
    return [REPO / f"New project/output/new_postings/batch_{k:02d}/results.jsonl" for k in ks]


def items(files: list[Path]) -> "OrderedDict[str, str]":
    seen = OrderedDict()
    for f in files:
        for line in f.open(encoding="utf-8"):
            for r in json.loads(line).get("requirements") or []:
                seen.setdefault(r["item"], r.get("item_split") or r["item"])
    return seen


def run(its, pick):
    from karimi_normalise import Dictionary, process

    store = REPO / "New project/output/dictionaries"
    dicts = sorted([p for p in store.iterdir() if p.is_dir() and all(x.isdigit() for x in p.name.split("."))],
                   key=lambda p: tuple(int(x) for x in p.name.split(".")))
    d = Dictionary(str(dicts[-1]))
    keys = [k for k in its if k in pick]
    out = {}
    for i in range(0, len(keys), 400):
        chunk = keys[i:i + 400]
        res = process([{"id": k, "must_have": [k], "must_have_english": [its[k]]} for k in chunk], d)
        for p in res["postings"]:
            out[p["id"]] = [" | ".join(str((r if isinstance(r, dict) else r.__dict__).get(f) or "")
                                       for f in ("atom", "key", "years_min", "level", "extra"))
                            for r in p["requirements"]]
        print(f"{min(i + 400, len(keys))}/{len(keys)}", file=sys.stderr, flush=True)
    return out


def main(argv: list[str]) -> None:
    code = REPO
    if "--code" in argv:
        i = argv.index("--code")
        code = Path(argv[i + 1])
        if not code.is_absolute():
            raise SystemExit("--code needs an absolute path (a relative one fails to import the package)")
        del argv[i:i + 2]
    sys.path.insert(0, str(code))
    os.chdir(code)
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    cmd, name, spec, n = argv[0], argv[1], argv[2], int(argv[3])
    its = items(batches(spec))
    random.seed(SEED)
    pick = set(random.sample(sorted(its), min(n, len(its))))
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{name}.json"
    if cmd == "save":
        f.write_text(json.dumps(run(its, pick), ensure_ascii=False), encoding="utf-8")
        print(f"saved {len(pick)} items -> {f}")
        return
    base = json.loads(f.read_text(encoding="utf-8"))
    now = run(its, pick)
    changed = [k for k in now if base.get(k) != now[k]]
    print(f"run: {len(now)} items, changed: {len(changed)}")
    for k in changed:
        print(f"\n# {k}")
        for x in base.get(k, []):
            if x not in now[k]:
                print(f"  - {x}")
        for x in now[k]:
            if x not in base.get(k, []):
                print(f"  + {x}")


if __name__ == "__main__":
    if len(sys.argv) < 5 or sys.argv[1] not in ("save", "diff"):
        raise SystemExit(__doc__)
    main(sys.argv[1:])
