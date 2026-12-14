"""The open-weight LLM test (2026-12-12): can a model split what the rules leave whole?

    python "New project/llm_bench.py" build-strategy        # 160 `llm` items of strategy batch 1, two halves
    python "New project/llm_bench.py" sheet                 # the person's labelling file (blind)
    python "New project/llm_bench.py" labels                # the labels read, checked and frozen (sha256)
    python "New project/llm_bench.py" build-software        # the harm check: reviewed software items
    python "New project/llm_bench.py" ask --model qwen35-9b --bench strategy --half dev
    python "New project/llm_bench.py" score --half holdout

WHAT IS MEASURED. The items the rules route to `llm` (`atomise.route`): one piece
that looks compound and that the rules cannot separate, 18.8% of the items of
strategy batch 1. A model gets the item's English text and returns its pieces;
the pieces go through today's rules (`normalise_requirement`, `decompose`) as
`split_posting` would take them, so the model only cuts.

WHY STRATEGY. The first benchmark was the person's reviews of software batches
2-17, and it was in-sample for the rules: 17 rounds of rules were written from
those very notes. Re-read with rules 0.4.20, 52 of the 120 wrong `llm` items had
left the route and only ~10-15 of the 292 still there needed a split, so no model
could have reached the bar. Strategy batch 1 was never used to write a rule.
The reviewed software items stay, as a HARM check: 186 items the person accepted
whole must stay whole (`build-software`).

THE RIGHT ANSWER. 160 distinct items drawn at random (seed SEED), labelled BLIND
by the person: the item only, never the rules' or a model's output. Per item the
requirements as in the review notes (`A / B / C`), `=` for one requirement, `-`
for none, `?` when unsure (left out), optional parts in [brackets] (not counted).
Frozen by sha256 before any model is read on the held-out half.

AN ITEM IS RIGHT (the user, 2026-12-12) when the cut is the person's: the same
number of counted requirements, and with two or more, each piece answering one
of theirs, one to one, by its words (`cut_right`). The key's wording is the
rules' and is the same for every contestant. The strict reading (keys equal to
the person's names through the same rules) is reported beside it.

THE PASS RULE (the user, 2026-12-12, before any model ran). On the held-out half
a model passes if
* its items right are at least the rules' + 10 points;
* it breaks at most 5% of the items the rules already had right;
* at least 99% of its answers parse.
Among those that pass the smallest wins, unless a bigger one is 5 points better.
The development half is for writing the prompt; its examples come from there only.

What leaves this machine: the item's English text, to the private GPU service in
europe-west1 (`deploy/llm_bench.sh`) or to Gemini on Vertex AI's EU endpoint.
Everything written goes to `New project/output/llm_bench/` (not in git: it holds
advert text).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "New project" / "output" / "llm_bench"
SOFTWARE_BATCHES = ROOT / "New project" / "output" / "new_postings"
STRATEGY_BATCH = ROOT / "New project" / "output" / "strategy_postings" / "batch_01"
DICT = ROOT / "New project" / "output" / "dictionaries" / "0.5.0"
SDK = Path(r"C:\Users\giaco\AppData\Local\Google\Cloud SDK\google-cloud-sdk")
PROJECT, REGION, SERVICE = "karimi-normalise-2026", "europe-west1", "karimi-llm-bench"
SEED = 20261212
N_STRATEGY = 160
SHEET = OUT / "etichette_strategy.csv"

# name -> billions of parameters (the pass rule's "smallest"); gemini is the reference only
MODELS = {"qwen35-9b": 9, "gemma4-12b": 12, "qwen3-14b": 14, "mistral32-24b": 24, "gemini": None}
PASS = {"gain": 0.10, "broken": 0.05, "parsed": 0.99, "bigger_by": 0.05}
PROMPT_VERSION = "split-v2"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _canon(text: str) -> str:
    return " ".join((text or "").lower().split())


# ---------------------------------------------------------------- the rules, today


class _CasingOnly:
    """The dictionary's capitals and nothing more: a key does not depend on where its
    core is placed, so no lookup (and no embedding model) is needed."""

    version = ""

    def __init__(self, casing: dict):
        self.casing = casing

    def lookup_requirements(self, parts):
        return [SimpleNamespace(group="", topic="", status="", cosine=None, via="", by="") for _ in parts]

    def name(self, _):
        return ""


def reqs_of(pieces: list[str], text: str, was: bool) -> list[tuple[str, str, bool]]:
    """(atom, key, counted) for the pieces of one item, as `split_posting` makes them
    from atoms: the item as the tagger's context, one ask once, optional parts uncounted."""
    from karimi import atomise as atom, config, normalise_req, pos

    config.SPLIT_REPAIRS, config.SPLIT_POS = True, True
    pieces = [p.strip() for p in pieces if isinstance(p, str) and p.strip()]
    if not pieces:
        return []
    pos.set_context(text)
    keep = normalise_req.keep_once([normalise_req.normalise_requirement(a, was) for a in pieces])
    atoms = [a for a, k in zip(pieces, keep) if k]
    counts = atom.counted(atoms)
    norms = [normalise_req.normalise_requirement(a, was) for a in atoms]
    parts = normalise_req.inherit_years(text, [normalise_req.decompose(n) for n in norms], atoms=norms)
    return [(a, p["key"], bool(c)) for a, p, c in zip(atoms, parts, counts)]


# ---------------------------------------------------------------- an item right: the cut

_STOP = {"a", "an", "the", "of", "in", "on", "with", "and", "or", "to", "for", "as", "at", "by", "from", "into",
         "within", "across", "using", "via", "your", "you", "be", "is", "are", "who", "that", "its", "their",
         "skill", "skills", "experience", "experienced", "knowledge", "ability", "able", "capability", "capacity",
         "proficiency", "proficient", "understanding", "familiarity", "familiar", "strong", "good", "excellent",
         "solid", "proven", "deep", "demonstrated", "hands-on", "relevant", "very", "high", "highly", "level",
         "years", "year", "minimum", "least", "plus", "ideally", "preferably", "preferred", "etc"}


def stems(text: str, frames: bool = False) -> set[str]:
    """The words that say WHAT, cut to four letters: `communicative` and `communication`
    meet, `uniting` and `unite` too. Frames, levels and years are not what is asked,
    unless ``frames``: a requirement written only in such words (`experience`)."""
    out = set()
    for w in re.findall(r"[a-z0-9][a-z0-9+#./-]*", (text or "").lower()):
        w = w.strip(".-/")
        if not w or (w in _STOP and not frames) or re.fullmatch(r"\d+\+?", w):
            continue
        out.add(w[:4])
    return out


def _answers(name: str, piece: str, key: str) -> bool:
    """A piece answers one of the person's requirements: half its words or more are in
    the piece or in its key, or the whole key is in the person's words."""
    g, p, k = stems(name), stems(piece), stems(key)
    if not g:                       # `experience`, `degree and experience`: read the frame words too
        g, p, k = stems(name, True), stems(piece, True), stems(key, True)
        if not g:
            return False
    return 2 * len(g & p) >= len(g) or 2 * len(g & k) >= len(g) or (bool(k) and k <= g)


def cut_right(names: list[str], preds: list[tuple[str, str]]) -> bool:
    """The person's counted requirements against the counted (piece, key) of a contestant."""
    if len(names) != len(preds):
        return False
    if len(names) <= 1:
        return True
    # one piece holding two of the person's requirements whole is a merge, whatever the count.
    # Two requirements with the same stems cannot show one: `interpersonal skills` and
    # `intercultural skills` are both {inte}, and every piece "held" both (found 2026-12-13
    # on dev [61], a right answer scored as a merge).
    for piece, _ in preds:
        held = {frozenset(stems(n)) for n in names if stems(n) and stems(n) <= stems(piece)}
        if len(held) >= 2:
            return False
    ok = [[_answers(n, piece, key) for piece, key in preds] for n in names]
    used = [False] * len(preds)

    def assign(i: int) -> bool:
        if i == len(names):
            return True
        for j in range(len(preds)):
            if ok[i][j] and not used[j]:
                used[j] = True
                if assign(i + 1):
                    return True
                used[j] = False
        return False

    return assign(0)


# ---------------------------------------------------------------- 1. the benchmarks


def build_strategy(n: int = N_STRATEGY) -> None:
    """n distinct `llm` items of strategy batch 1 at random, alternately dev and holdout."""
    from karimi_normalise.versions import RULES_VERSION

    seen, pool = set(), []
    for p in _jsonl(STRATEGY_BATCH / "results.jsonl"):
        by = defaultdict(list)
        for r in p.get("requirements") or []:
            by[r["item_idx"]].append(r)
        for idx, rs in sorted(by.items()):
            if rs[0]["route"] != "llm":
                continue
            if rs[0].get("rules_version") != RULES_VERSION:
                raise SystemExit(f"batch made with rules {rs[0].get('rules_version')}, today is {RULES_VERSION}")
            k = _canon(rs[0]["item_split"])
            if k in seen:                       # the export repeats whole lists: one item once
                continue
            seen.add(k)
            pool.append({"id": f"s1:{p['id']}:{idx}", "posting": p["id"], "item_idx": idx, "item": rs[0]["item"],
                         "english": rs[0]["item_split"], "translated": bool(rs[0].get("translated")),
                         "today": {"rules_version": RULES_VERSION, "route": "llm",
                                   "pieces": [r["atom"] for r in rs]}})
    pool.sort(key=lambda r: r["id"])
    pick = random.Random(SEED).sample(pool, n)
    for i, r in enumerate(pick):
        r["n"], r["half"] = i + 1, ("dev" if i % 2 == 0 else "holdout")
    _write_jsonl(OUT / "strategy.jsonl", pick)
    print(f"{len(pool)} distinct llm items in strategy batch 1; {n} drawn -> {OUT / 'strategy.jsonl'}")


def _job_dirs() -> dict[str, Path]:
    out = {}
    for d in sorted(SOFTWARE_BATCHES.glob("batch_*")):
        for x in _jsonl(d / "client_log.jsonl"):
            if x.get("step") == "created":
                out[x["job"]] = d
    return out


def build_software(reviews: Path) -> None:
    """The harm check: every reviewed software item re-read by today's rules; kept are
    those still `llm` that the person accepted whole (then `llm`, verdict correct)."""
    from karimi_normalise import Dictionary, split_posting
    from karimi_normalise.versions import RULES_VERSION

    shim = _CasingOnly(Dictionary(DICT).casing)
    dirs = _job_dirs()
    rows, seen = [], Counter()
    for rd in sorted(reviews.iterdir()):
        job = rd.name
        if not (rd / "labels.jsonl").exists() or job not in dirs:
            continue
        labels = {x["n"]: x for x in _jsonl(rd / "labels.jsonl")[-1]["labels"]}
        sample = {it["n"]: it for it in json.loads((rd / "sample.json").read_text(encoding="utf-8"))["items"]}
        want = {str(sample[n]["posting"]) for n in labels if n in sample}
        posts = {str(p["id"]): p for p in _jsonl(dirs[job] / "postings.jsonl") if str(p["id"]) in want}
        results = {str(p["id"]): p for p in _jsonl(dirs[job] / "results.jsonl") if str(p["id"]) in want}
        today = {}
        for pid, p in posts.items():
            english = {r["item"]: (r["item_split"], "given")
                       for r in results[pid]["requirements"] if r.get("translated")}
            # every item the batch translated comes with its English; nothing is translated again
            today[pid] = split_posting(p["must_have"], shim, True, None, None,
                                       lambda pairs: {q: q[1] for q in pairs}, english)
        for n, lab in sorted(labels.items()):
            it = sample.get(n)
            if it is None:
                continue
            pid, idx = str(it["posting"]), it["item_idx"]
            reqs = [r for r in today.get(pid, []) if r.item_idx == idx]
            then = [r for r in results[pid]["requirements"] if r.get("item_idx") == idx]
            seen["labelled"] += 1
            if not reqs or not then:
                continue
            seen[f"today_{reqs[0].route}"] += 1
            if reqs[0].route != "llm" or lab["verdict"] != "correct" or then[0].get("route") != "llm":
                continue
            rows.append({"id": f"{job}:{n}", "batch": dirs[job].name, "item": reqs[0].item,
                         "english": reqs[0].item_split, "translated": reqs[0].translated,
                         "today": {"rules_version": RULES_VERSION, "route": "llm", "pieces": [r.atom for r in reqs]}})
    _write_jsonl(OUT / "software.jsonl", rows)
    print(json.dumps({"reviewed": dict(seen), "accepted_whole_still_llm": len(rows)}, indent=1))


# ---------------------------------------------------------------- 2. the person's labels


def sheet() -> None:
    """The labelling file: number, the item in English, the original when translated,
    and an empty column. Nothing the rules or a model made of it."""
    rows = sorted(_jsonl(OUT / "strategy.jsonl"), key=lambda r: r["n"])
    if SHEET.exists():
        raise SystemExit(f"{SHEET} exists: it may hold labels already. Move it aside first.")
    with SHEET.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["n", "voce", "originale", "requisiti"])
        for r in rows:
            w.writerow([r["n"], r["english"], r["item"] if r["translated"] else "", ""])
    print(f"{len(rows)} items -> {SHEET}")


_SEP = re.compile(r"\s+/\s*|\s*/\s+|;")


def parse_label(text: str) -> dict:
    """`=` one requirement, `-` none, `?` unsure, else `A / B / C`; [x] optional, not counted."""
    t = (text or "").strip()
    if not t:
        return {"kind": "missing"}
    if t == "=":
        return {"kind": "one", "names": [], "count": 1}
    if t == "-":
        return {"kind": "none", "names": [], "count": 0}
    if t.startswith("?"):
        return {"kind": "unsure"}
    parts = [x.strip() for x in _SEP.split(t) if x and x.strip()]
    names = [x for x in parts if not re.fullmatch(r"\[.*\]", x)]
    optional = [x.strip("[] ") for x in parts if re.fullmatch(r"\[.*\]", x)]
    if not names:
        return {"kind": "none", "names": [], "optional": optional, "count": 0}
    return {"kind": "list", "names": names, "optional": optional, "count": len(names)}


def labels(force: bool = False, sheet: Path = SHEET, author: str = "person") -> None:
    """Read the filled sheet, check every row, freeze the right answers.

    `author` travels into the lock and into every report: labels made by an LLM
    (Claude, 2026-12-13, on the user's request) measure agreement with that
    LLM, not with the person, and must never be reported as the person's."""
    lock = OUT / "gold_strategy.lock.json"
    if lock.exists() and not force:
        raise SystemExit("labels already frozen: pass --force only if no held-out answer has been scored")
    raw = Path(sheet).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    delim = ";" if text.splitlines()[0].count(";") >= text.splitlines()[0].count(",") else ","
    got = {int(r["n"]): r.get("requisiti", "") for r in csv.DictReader(text.splitlines(), delimiter=delim)
           if (r.get("n") or "").strip().isdigit()}
    rows = {r["n"]: r for r in _jsonl(OUT / "strategy.jsonl")}
    gold, kinds, missing = [], Counter(), []
    for n, r in sorted(rows.items()):
        lab = parse_label(got.get(n, ""))
        kinds[lab["kind"]] += 1
        if lab["kind"] == "missing":
            missing.append(n)
            continue
        gold.append({"id": r["id"], "n": n, "half": r["half"], "label": got.get(n, ""), **lab})
    print(f"labels: {dict(kinds)}")
    if missing:
        raise SystemExit(f"{len(missing)} rows without a label: {missing[:20]}")
    _write_jsonl(OUT / "gold_strategy.jsonl", gold)
    digest = hashlib.sha256((OUT / "gold_strategy.jsonl").read_bytes()).hexdigest()
    lock.write_text(json.dumps({"sha256": digest, "items": len(gold), "kinds": dict(kinds),
                                "author": author, "sheet": Path(sheet).name,
                                "frozen": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1), encoding="utf-8")
    print(f"frozen: {len(gold)} labels, sha256 {digest[:16]}")


def _gold() -> dict[str, dict]:
    lock = json.loads((OUT / "gold_strategy.lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256((OUT / "gold_strategy.jsonl").read_bytes()).hexdigest() != lock["sha256"]:
        raise SystemExit("gold_strategy.jsonl changed after it was frozen")
    return {g["id"]: g for g in _jsonl(OUT / "gold_strategy.jsonl")}


# ---------------------------------------------------------------- 3. asking a model


def _prompt() -> tuple[str, list[tuple[str, list[str]]]]:
    """The instructions and the worked examples (from the development half only)."""
    p = json.loads((OUT / "prompts" / f"{PROMPT_VERSION}.json").read_text(encoding="utf-8"))
    return p["system"], [(e["item"], e["requirements"]) for e in p["examples"]]


def messages(item: str) -> list[dict]:
    system, examples = _prompt()
    out = [{"role": "system", "content": system}]
    for text, reqs in examples:
        out += [{"role": "user", "content": text},
                {"role": "assistant", "content": json.dumps({"requirements": reqs}, ensure_ascii=False)}]
    return out + [{"role": "user", "content": item}]


SCHEMA = {"type": "object", "properties": {"requirements": {"type": "array", "items": {"type": "string"}}},
          "required": ["requirements"]}


def parse(content: str) -> list[str] | None:
    """The pieces, or None when the answer is not the JSON asked for. An empty list is an answer."""
    m = re.search(r"\{.*\}", content or "", re.S)
    if not m:
        return None
    try:
        out = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    reqs = out.get("requirements") if isinstance(out, dict) else None
    if not isinstance(reqs, list) or not all(isinstance(x, str) for x in reqs):
        return None
    return [x.strip() for x in reqs if x.strip()]


def _gcloud(*args: str) -> str:
    """gcloud through its own Python, never gcloud.cmd (the `>` trap of 2026-11)."""
    r = subprocess.run([str(SDK / "platform/bundledpython/python.exe"), str(SDK / "lib/gcloud.py"), *args],
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


class _Token:
    """An identity token for the private service, renewed every 40 minutes."""

    def __init__(self):
        self.value, self.at = "", 0.0

    def __call__(self) -> str:
        if time.time() - self.at > 2400:
            self.value, self.at = _gcloud("auth", "print-identity-token"), time.time()
        return self.value


def _post(url: str, body: dict, token, timeout: int = 900) -> dict:
    import requests

    for attempt in range(5):
        try:
            r = requests.post(url, json=body, timeout=timeout,
                              headers={"Content-Type": "application/json", "Authorization": f"Bearer {token()}"})
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(10 * 2 ** attempt)
            continue
        if r.status_code in (429, 500, 502, 503, 504) and attempt < 4:
            time.sleep(10 * 2 ** attempt)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("no answer")


def _items(bench: str, half: str) -> list[dict]:
    rows = _jsonl(OUT / f"{bench}.jsonl")
    return rows if half == "all" else [r for r in rows if r.get("half") == half]


def ask(model: str, bench: str, half: str, url: str | None, limit: int | None) -> None:
    """Each item once, one at a time (a batch of requests on one GPU is not reproducible),
    answers cached by item and prompt: nothing is paid for twice."""
    rows = _items(bench, half)[: limit or None]
    cache_path = OUT / "answers" / f"{model}__{PROMPT_VERSION}.jsonl"
    done = {a["id"] for a in _jsonl(cache_path)}
    todo = [r for r in rows if r["id"] not in done]
    if model == "gemini":
        from karimi_normalise import explorer

        vc = explorer.vertex_client(PROJECT)
        endpoint, token = f"{vc.base_url}/chat/completions", vc.token
        extra = {"model": explorer.MODEL, "max_tokens": 4000, "response_format": {"type": "json_object"}}
    else:
        url = url or _gcloud("run", "services", "describe", SERVICE, f"--project={PROJECT}", f"--region={REGION}",
                             "--format=value(status.url)")
        endpoint, token = f"{url.rstrip('/')}/v1/chat/completions", _Token()
        extra = {"model": model, "max_tokens": 600, "seed": 0,
                 "response_format": {"type": "json_schema", "json_schema": {"name": "split", "schema": SCHEMA}},
                 "chat_template_kwargs": {"enable_thinking": False}}
    print(f"{model}: {len(todo)} of {len(rows)} items to ask ({bench}, {half})", flush=True)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("a", encoding="utf-8") as f:
        for i, r in enumerate(todo, 1):
            body = {"temperature": 0, "messages": messages(r["english"]), **extra}
            t0 = time.time()
            out = _post(endpoint, body, token)
            content = out["choices"][0]["message"].get("content") or ""
            usage = out.get("usage") or {}
            f.write(json.dumps({"id": r["id"], "model": model, "prompt": PROMPT_VERSION, "content": content,
                                "pieces": parse(content), "seconds": round(time.time() - t0, 2),
                                "tokens_in": usage.get("prompt_tokens"), "tokens_out": usage.get("completion_tokens")},
                               ensure_ascii=False) + "\n")
            f.flush()
            if i % 20 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}", flush=True)


# ---------------------------------------------------------------- 4. the measure


def _counted(pieces: list[str], r: dict) -> list[tuple[str, str]]:
    return [(a, k) for a, k, c in reqs_of(pieces, r["english"], r["translated"]) if c]


def _strict(names: list[str], preds: list[tuple[str, str]], r: dict) -> bool:
    gold = Counter(_canon(k) for _, k in _counted(names, r))
    return gold == Counter(_canon(k) for _, k in preds)


def _judge(g: dict, preds: list[tuple[str, str]], r: dict) -> tuple[bool, bool]:
    if g["kind"] == "one":
        return len(preds) == 1, len(preds) == 1
    if g["kind"] == "none":
        return not preds, not preds
    return cut_right(g["names"], preds), _strict(g["names"], preds, r)


def score(half: str) -> dict:
    gold = _gold()
    rows = {r["id"]: r for r in _items("strategy", half) if r["id"] in gold and gold[r["id"]]["kind"] != "unsure"}
    ids = sorted(rows)
    rules = {i: _judge(gold[i], _counted(rows[i]["today"]["pieces"], rows[i]), rows[i]) for i in ids}
    rules_right = {i for i in ids if rules[i][0]}
    soft = {r["id"]: r for r in _jsonl(OUT / "software.jsonl")}
    report = {"half": half, "items": len(ids), "prompt": PROMPT_VERSION, "pass_rule": PASS,
              "gold": dict(Counter(gold[i]["kind"] for i in ids)),
              "rules": {"right": len(rules_right), "share_right": round(len(rules_right) / len(ids), 4),
                        "strict_right": sum(rules[i][1] for i in ids)},
              "models": {}}
    for model in MODELS:
        ans = {a["id"]: a for a in _jsonl(OUT / "answers" / f"{model}__{PROMPT_VERSION}.jsonl")}
        got = [i for i in ids if i in ans]
        if not got:
            continue
        right, strict, parsed, secs = set(), 0, 0, []
        for i in got:
            a, r = ans[i], rows[i]
            if a["pieces"] is not None:
                parsed += 1
                preds = _counted(a["pieces"], r)
            else:
                preds = _counted(r["today"]["pieces"], r)       # unreadable: the rules' output stays
            ok, st = _judge(gold[i], preds, r)
            if ok:
                right.add(i)
            strict += st
            secs.append(a.get("seconds") or 0)
        base = rules_right & set(got)
        m = {"answered": len(got), "complete": len(got) == len(ids),
             "right": len(right), "share_right": round(len(right) / len(got), 4),
             "rules_share_right_same_items": round(len(base) / len(got), 4),
             "gain": round((len(right) - len(base)) / len(got), 4),
             "fixed": len(right - base), "broken": len(base - right),
             "share_broken": round(len(base - right) / len(base), 4) if base else None,
             "parsed": round(parsed / len(got), 4), "strict_right": strict,
             "seconds_median": sorted(secs)[len(secs) // 2] if secs else None}
        # the harm check: software items the person accepted whole
        sw = [a for i, a in ans.items() if i in soft]
        if sw:
            kept = sum(1 for a in sw if a["pieces"] is not None and len(_counted(a["pieces"], soft[a["id"]])) == 1)
            m["software_whole_kept"] = f"{kept}/{len(sw)}"
        m["passes"] = bool(MODELS[model] is not None and m["complete"] and m["gain"] >= PASS["gain"]
                           and (m["share_broken"] or 0) <= PASS["broken"] and m["parsed"] >= PASS["parsed"])
        report["models"][model] = m
    passing = sorted((k for k, v in report["models"].items() if v["passes"]), key=lambda k: MODELS[k])
    winner = passing[0] if passing else None
    for k in passing[1:]:
        if report["models"][k]["share_right"] >= report["models"][winner]["share_right"] + PASS["bigger_by"]:
            winner = k
    report["winner"] = winner
    report["labels_by"] = json.loads((OUT / "gold_strategy.lock.json").read_text(encoding="utf-8")).get("author", "person")
    (OUT / f"report_{half}_{PROMPT_VERSION}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"{half}: {len(ids)} items {report['gold']}; rules right {report['rules']['share_right']:.1%} "
          f"(strict {report['rules']['strict_right']})")
    print(f"{'model':14s} {'n':>4s} {'right':>7s} {'rules':>7s} {'gain':>7s} {'fixed':>5s} {'broke':>5s} "
          f"{'broke%':>7s} {'parsed':>7s} {'strict':>6s} {'s/it':>5s} {'sw whole':>9s} pass")
    for k, v in report["models"].items():
        print(f"{k:14s} {v['answered']:4d} {v['share_right']:7.1%} {v['rules_share_right_same_items']:7.1%} "
              f"{v['gain']:+7.1%} {v['fixed']:5d} {v['broken']:5d} {(v['share_broken'] or 0):7.1%} "
              f"{v['parsed']:7.1%} {v['strict_right']:6d} {v['seconds_median'] or 0:5.1f} "
              f"{v.get('software_whole_kept', '-'):>9s} {'yes' if v['passes'] else 'no'}")
    print("winner:", winner)
    return report


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-strategy")
    sub.add_parser("sheet")
    lb = sub.add_parser("labels")
    lb.add_argument("--force", action="store_true")
    lb.add_argument("--sheet", default=str(SHEET))
    lb.add_argument("--author", default="person", choices=["person", "claude"])
    bs = sub.add_parser("build-software")
    bs.add_argument("--reviews", default=str(OUT / "reviews"))
    a = sub.add_parser("ask")
    a.add_argument("--model", required=True, choices=list(MODELS))
    a.add_argument("--bench", default="strategy", choices=["strategy", "software"])
    a.add_argument("--half", default="all", choices=["dev", "holdout", "all"])
    a.add_argument("--url")
    a.add_argument("--limit", type=int)
    s = sub.add_parser("score")
    s.add_argument("--half", required=True, choices=["dev", "holdout"])
    args = p.parse_args(argv)
    if args.cmd == "build-strategy":
        build_strategy()
    elif args.cmd == "sheet":
        sheet()
    elif args.cmd == "labels":
        labels(args.force, Path(args.sheet), args.author)
    elif args.cmd == "build-software":
        build_software(Path(args.reviews))
    elif args.cmd == "ask":
        ask(args.model, args.bench, args.half, args.url, args.limit)
    else:
        score(args.half)


if __name__ == "__main__":
    main()
