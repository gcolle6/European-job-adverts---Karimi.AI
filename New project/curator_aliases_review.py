"""The curator's joins still standing, as a sheet a person decides on (2026-12-14).

The curator agent is being removed (the user's call, 2026-12-14): it made few
joins, the judge passed nearly all of them, and some of those were wrong
(`Communicative English (B2+)` -> `B2+`). The joins still standing are not
thrown away: a person reads them here, and the ones kept become entries of the
rules' closed list of spellings (`normalise_req.ALIASES`), so the next runs
place them exactly as before, by a rule a person wrote.

    python "New project/curator_aliases_review.py" [path/to/aliases.jsonl]

Default log: `New project/output/curator_aliases_live.jsonl`, the live log
copied down from the store (`gs://<bucket>/curator/aliases.jsonl`). Writes
`New project/output/curator_aliases_review.csv`: one row per standing join, a
suggestion with its reason, and an empty `decision` column (keep / drop).
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi import normalise_req as nr  # noqa: E402

OUT = ROOT / "New project" / "output"
DEFAULT = OUT / "curator_aliases_live.jsonl"


def standing(lines: list[dict]) -> list[dict]:
    """The joins that still apply: the last word on each variant is `resolved` (`curator.aliases`)."""
    last: dict[tuple, dict] = {}
    for e in lines:
        k = (e.get("space", ""), nr.canon(e.get("variant", "")))
        if e.get("status") == "resolved":
            last[k] = e
        elif e.get("status") == "rejected":
            last.pop(k, None)
    return list(last.values())


def suggest(e: dict) -> tuple[str, str]:
    """A first reading, for the person to confirm: what the join loses, if anything."""
    v, t = e["variant"], e["target_core"]
    m = re.match(r"^(?P<out>.+?)\s*\((?P<in>[^()]+)\)$", v)
    if m and ("," in m.group("in") or " and " in m.group("in")):
        return "drop", "the bracket lists names the join loses"
    if re.fullmatch(r"[ABC][12]\+?", t):
        return "drop", "a language joined to its level"
    if t.islower() and len(t.split()) == 1 and e.get("detector") == "generic_suffix":
        return "check", "a common word, not a product name"
    if t.isupper() and len(t) <= 4 and e.get("detector") == "bracket":
        return "check", "a short acronym: is it only this?"
    return "keep", ""


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = sorted(standing(lines), key=lambda e: (e.get("detector", ""), e["variant"].lower()))
    out = OUT / "curator_aliases_review.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variant", "target_core", "target_name", "detector", "suggestion", "why", "decision"])
        for e in rows:
            s, why = suggest(e)
            w.writerow([e["variant"], e["target_core"], e.get("target_name", ""), e.get("detector", ""), s, why, ""])
    print(f"{len(lines)} lines in {path.name}, {len(rows)} joins standing -> {out}")
    for e in rows:
        s, why = suggest(e)
        print(f"{s:6} {e['variant'][:48]:48} -> {e['target_core'][:28]:28} {e.get('detector', ''):14} {why}")


if __name__ == "__main__":
    main()
