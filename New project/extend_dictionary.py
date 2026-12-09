"""A dictionary extended, not rebuilt: an old one, plus what a new family brings that it cannot place.

    python "New project/extend_dictionary.py" 0.5.0                     # from 0.4.9 and the strategy base
    python "New project/extend_dictionary.py" 0.5.0 --aliases <folder>  # with the curator's aliases

Decided 2026-12-09 (the user): the strategy and consulting adverts join the
dictionary the software ones made, and the software part does not move. So
nothing of dictionary 0.4.9 is touched: every core, group, topic, name and
count stays, and software adverts are read as before. What is added is only
what 0.4.9 could not place.

Input: the strategy base, processed by the library against 0.4.9
(`strategy_base.py`), so each requirement carries the lookup the API gave it:

* `known` (the same core, another spelling, a bare core, a curator alias) or
  `group` (a known core at cosine 0.90+): the API already places it in a group
  of 0.4.9. Not added: adding it would change nothing it is looked up as, and
  could rename a software group (a group is named by its commonest spelling);
* `topic` (0.80-0.90) or `nuovo`: no group would take it. These cores are the
  new part. They are grouped among themselves as the batch groups
  (`group_requirements.assign`: each core joins its most frequent neighbour at
  0.90+, one hop, same space, same names; spellings one canon apart joined),
  so a strategy requirement written three ways is one group.

A new group's topic: the 0.4.9 topic its head core was near (0.80-0.90), so
`Stakeholder engagement` sits beside the software groups of its theme; a group
whose head was near none takes the topic its other members were near, by
occurrences; the rest are put in topics among themselves at 0.80, as the batch
does (`group_requirements.topics`).

Titles alike: a role 0.4.9 knows, or a spelling variant of one, is placed by
the lookup; the new roles are grouped by `normalise_title.group_titles`, the
batch's rule, and named by their commonest wording.

The run-report bands (`reference.json`) and the title acronyms are 0.4.9's:
they describe software runs, which do not change. A strategy run is read
against them; where its shape differs it shows a yellow `unusual shape`, never
an error (the colour follows errors since 2026-11-16).

Writes the dictionary under `New project/output/dictionaries/<version>/`, never
over one, with `extends` in its manifest; then the strategy base as the
explorer counts it, looked up in the new dictionary
(`New project/output/strategy/must_have_atoms.parquet`, `titles.parquet`), and
`extend_<version>_summary.json` beside them.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import group_requirements as gr  # noqa: E402
from karimi import embed  # noqa: E402
from karimi import normalise_req  # noqa: E402
from karimi import normalise_title as nt  # noqa: E402
from karimi_normalise import Dictionary, curator  # noqa: E402
from karimi_normalise import dictionary as dc  # noqa: E402
from karimi_normalise.store import LocalStore  # noqa: E402
from karimi_normalise.versions import RULES_VERSION, fingerprint  # noqa: E402

STORE = HERE / "output" / "dictionaries"
STRATEGY = HERE / "output" / "strategy"
NEW = ("topic", "nuovo")            # lookups no group took: the cores this adds


def atoms_of(results: Path) -> pd.DataFrame:
    """One row per requirement of the base, with the lookup the API gave it."""
    rows = []
    for line in results.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        p = json.loads(line)
        for r in p["requirements"]:
            rows.append({"posting_id": p["id"], **r})
    return pd.DataFrame(rows)


def titles_of(results: Path) -> pd.DataFrame:
    rows = []
    for line in results.read_text(encoding="utf-8").splitlines():
        if line.strip():
            p = json.loads(line)
            if p.get("title"):
                rows.append({"posting_id": p["id"], **p["title"]})
    return pd.DataFrame(rows)


def new_groups(new: pd.DataFrame, old_groups: set[str], threshold: float) -> tuple[pd.DataFrame, int]:
    """The new cores grouped among themselves, as the batch groups; a key 0.4.9 has is joined, counted."""
    c = new[["req_space", "req_core", "n"]].reset_index(drop=True)
    v = gr.vectors(c.req_core.tolist())
    out = gr.assign(c[["req_space", "req_core"]].copy(), c, v, threshold)
    group = dict(zip(zip(out.req_space, out.req_core), out.req_group))
    head = dict(zip(zip(out.req_space, out.req_core), out.req_group_core))
    new = new.assign(req_group=[group[(s, k)] for s, k in zip(new.req_space, new.req_core)],
                     head_core=[head[(s, k)] for s, k in zip(new.req_space, new.req_core)])
    return new, int(new.req_group.isin(old_groups).sum())


def new_topics(new: pd.DataFrame, old_topic_of: dict[str, str], threshold: float) -> pd.DataFrame:
    """A topic for each new group: the 0.4.9 topic its head was near, else its members', else a new one."""
    topic: dict[str, str] = {}
    for g, sub in new.groupby("req_group"):
        if g in old_topic_of:                                   # a key 0.4.9 already has: its topic
            topic[g] = old_topic_of[g]
            continue
        headrow = sub[sub.req_core == sub.head_core.iloc[0]]
        if len(headrow) and headrow.match.iloc[0] == "topic" and headrow.near_topic.iloc[0]:
            topic[g] = headrow.near_topic.iloc[0]
            continue
        near = sub[(sub.match == "topic") & (sub.near_topic != "")]
        if len(near):
            topic[g] = near.groupby("near_topic").n.sum().sort_values(ascending=False).index[0]
    rest = new[~new.req_group.isin(topic)]
    if len(rest):
        # the batch's second level, on the groups left: each embedded by its commonest wording
        units = rest[["req_group", "req_space", "req_core", "n"]]
        rep = (units.sort_values("n", ascending=False).drop_duplicates("req_group")
               .rename(columns={"req_core": "rep"})[["req_group", "req_space", "rep"]])
        size = units.groupby("req_group").n.sum().rename("n").reset_index()
        g = rep.merge(size, on="req_group").reset_index(drop=True)
        c = g.rename(columns={"rep": "req_core"})[["req_space", "req_core", "n"]]
        v = gr.vectors(c.req_core.tolist())
        out = gr.assign(c[["req_space", "req_core"]].copy(), c, v, threshold)
        by_rep = dict(zip(zip(out.req_space, out.req_core), out.req_group))
        for grp, sp, r in zip(g.req_group, g.req_space, g.rep):
            topic[grp] = by_rep[(sp, r)]
    return new.assign(req_topic=new.req_group.map(topic))


def new_titles(t: pd.DataFrame, acronyms: dict) -> pd.DataFrame:
    """The base's roles no title group of 0.4.9 takes, grouped by the batch's rule."""
    t = t[(t.match == "nuovo") & (t.title_role.str.strip() != "")]
    if t.empty:
        return pd.DataFrame(columns=["title_role", "title_key", "title_group", "title_name", "n"])
    groups = nt.group_titles(t.title_role.tolist(), acronyms)
    t = t.assign(title_key=[nt.key(r, acronyms) for r in t.title_role])
    t = t.assign(title_group=t.title_key.map(groups))
    name = t.groupby("title_group").title_role.agg(lambda s: s.str.strip().value_counts().index[0])
    t = t.assign(title_name=t.title_group.map(name))
    return (t.groupby("title_role").agg(title_key=("title_key", "first"), title_group=("title_group", "first"),
                                        title_name=("title_name", "first"), n=("posting_id", "size"))
            .reset_index())


def topic_heads(c: pd.DataFrame) -> dict[str, str]:
    """Each topic's commonest group, by occurrences: the group a topic is named after (`Dictionary`)."""
    gn = (c.groupby(["req_topic", "req_group"]).n.sum().reset_index()
          .sort_values("n", ascending=False, kind="stable").drop_duplicates("req_topic"))
    return dict(zip(gn.req_topic, gn.req_group))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("version")
    a.add_argument("--base", default="0.4.9", help="the dictionary extended")
    a.add_argument("--results", default=str(STRATEGY / "base_results.jsonl"))
    a.add_argument("--aliases", help="a folder holding curator/aliases.jsonl, the bucket's copy")
    a.add_argument("--store", default=str(STORE), help="where the new dictionary goes (a dry run: elsewhere)")
    a.add_argument("--out", default=str(STRATEGY), help="where the base's tables and the summary go")
    a = a.parse_args()
    src, out = STORE / a.base, Path(a.store) / a.version
    strategy = Path(a.out)
    strategy.mkdir(parents=True, exist_ok=True)
    if out.exists():
        sys.exit(f"{out} exists: a dictionary is never overwritten, choose a new version")
    old = Dictionary(src)                                       # checks its files against its manifest
    m0 = old.manifest
    c0 = pd.read_parquet(src / "req_cores.parquet")
    v0 = np.load(src / "req_vectors.npy")
    t0 = pd.read_parquet(src / "titles.parquet")
    acronyms = json.loads((src / "title_acronyms.json").read_text(encoding="utf-8"))
    results = Path(a.results)

    atoms = atoms_of(results)
    atoms = atoms.assign(near_topic=atoms.req_topic.fillna(""))
    cores = atoms[atoms.core.str.strip() != ""]
    by_lookup = cores.match.value_counts().to_dict()
    s = (cores.groupby(["space", "core"])
         .agg(n=("atom", "size"), match=("match", "first"), near_topic=("near_topic", "first"))
         .reset_index().rename(columns={"space": "req_space", "core": "req_core"}))
    new = s[s.match.isin(NEW)].reset_index(drop=True)
    assert not ((s.match == "non_cercato").any()), "cores not looked up: install the embedding model"
    new, joined_old = new_groups(new, set(c0.req_group), m0["group_threshold"])
    old_topic_of = dict(zip(c0.req_group, c0.req_topic))
    new = new_topics(new, old_topic_of, m0["topic_threshold"])

    add = new[["req_space", "req_core", "n", "req_group", "req_topic"]]
    # A new core that lands in a group 0.4.9 has (its key already there, `keys_old_already_had`)
    # never renames it: a group is named by its commonest spelling, and 0.4.9's rows come
    # first, so at most the group's own top count keeps its name.
    top = c0.groupby("req_group").n.max()
    add = add.assign(n=[min(n, int(top[g])) if g in top.index else n for n, g in zip(add.n, add.req_group)])
    c1 = pd.concat([c0, add.astype(c0.dtypes.to_dict())], ignore_index=True)
    assert not c1.duplicated(["req_space", "req_core"]).any(), "a core added twice"
    phrases, vecs = embed.load_corpus(gr.CACHE)
    idx = {p: i for i, p in enumerate(phrases)}
    va = vecs[[idx[c] for c in add.req_core]].astype(np.float32)
    va /= np.linalg.norm(va, axis=1, keepdims=True)
    v1 = np.concatenate([v0, va.astype(np.float16)])

    tn = new_titles(titles_of(results), acronyms)
    t1 = pd.concat([t0, tn.astype({k: v for k, v in t0.dtypes.to_dict().items() if k in tn})], ignore_index=True)

    out.mkdir(parents=True)
    c1.to_parquet(out / "req_cores.parquet", index=False)
    np.save(out / "req_vectors.npy", v1)
    t1.to_parquet(out / "titles.parquet", index=False)
    shutil.copyfile(src / "title_acronyms.json", out / "title_acronyms.json")
    shutil.copyfile(src / "reference.json", out / "reference.json")
    topics_into_old = int(add.drop_duplicates("req_group").req_topic.isin(set(c0.req_topic)).sum())
    # a 0.4.9 topic whose commonest group is now a strategy one is named after it: said, not hidden
    h0, h1 = topic_heads(c0), topic_heads(c1)
    renamed = {t: [h0[t], h1[t]] for t in h0 if h1.get(t) != h0[t]}
    manifest = {
        "dict_version": a.version,
        "created": dt.date.today().isoformat(),
        "rules_version": RULES_VERSION,
        "rules_fingerprint": fingerprint(),
        "embed_model": m0["embed_model"],
        "group_threshold": m0["group_threshold"],
        "topic_threshold": m0["topic_threshold"],
        "extends": {"dict_version": m0["dict_version"], "manifest_sha256": dc.sha256(src / "manifest.json"),
                    "how": "every row of it kept; added the base cores and roles it could not place"},
        "families": ["software-and-data", "strategy-and-consulting"],
        "source": {**m0.get("source", {}), "strategy base_results.jsonl": dc.sha256(results),
                   "strategy export": "europe_strategy_consulting_jobs.json, seed 20261209, first 8,595"},
        "counts": {"req_cores": len(c1), "req_groups": int(c1.req_group.nunique()),
                   "req_topics": int(c1.req_topic.nunique()), "title_keys": int(t1.title_key.nunique()),
                   "title_groups": int(t1.title_group.nunique())},
        "sha256": {f: dc.sha256(out / f) for f in dc.FILES + ["reference.json"]},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # the base as the explorer counts it, placed by the new dictionary (and the aliases, as the API)
    d = Dictionary(out)
    if a.aliases:
        curator.attach(d, LocalStore(a.aliases))
    keys = list(zip(atoms.space.fillna(""), atoms.core.fillna("")))
    looked = dict(zip(dict.fromkeys(keys), d.lookup_requirements(list(dict.fromkeys(keys)))))
    atoms = atoms.assign(req_group=[looked[k].group for k in keys], req_topic=[looked[k].topic for k in keys],
                         match=[looked[k].status for k in keys])
    table = atoms.rename(columns={"space": "req_space", "head_group": "req_head_group", "core": "req_core",
                                  "level": "req_level", "degree": "req_degree"})
    keep = ["posting_id", "item_idx", "item", "item_split", "translated", "route", "atom_idx", "atom",
            "atom_norm", "nice_to_have", "counted", "req_space", "req_head_group", "req_core", "req_level",
            "req_degree", "req_group", "req_topic", "match"]
    table[keep].to_parquet(strategy / "must_have_atoms.parquet", index=False)
    tt = titles_of(results)
    tt = tt.assign(title_name=[d.lookup_title(r)[2] for r in tt.title_role.fillna("")])
    tt[["posting_id", "title", "title_role", "title_key", "title_name"]].to_parquet(strategy / "titles.parquet",
                                                                                   index=False)
    after = collections.Counter(table.match)
    summary = {
        "version": a.version, "extends": a.base,
        "base": {"postings": int(atoms.posting_id.nunique()), "requirements": len(atoms),
                 "lookups_in_old": by_lookup, "lookups_in_new": dict(after)},
        "added": {"cores": len(add), "groups": int(add.req_group.nunique()),
                  "groups_in_a_topic_of_old": topics_into_old,
                  "topics_new": int(len(set(add.req_topic) - set(c0.req_topic))),
                  "keys_old_already_had": joined_old,
                  "old_topics_now_named_by_a_new_group": len(renamed),
                  "old_topics_renamed_examples": dict(list(renamed.items())[:20]),
                  "titles": len(tn), "title_groups": int(tn.title_group.nunique()) if len(tn) else 0},
        "counts": manifest["counts"],
    }
    (strategy / f"extend_{a.version}_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                                                               encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
