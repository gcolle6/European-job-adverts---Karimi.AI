"""One large run, start to finish: the Cloud Run Job behind `POST /v1/jobs/{id}/start`.

    python -m karimi_normalise.job --job <id>        # or KARIMI_JOB_ID=<id>

Reads `<id>/input.jsonl` from the store (`store.py`), runs `process` on it
CHUNK postings at a time, appends each posting to `<id>/results.jsonl` and
keeps `<id>/status.json` current, then writes `<id>/report.json`, the run
report over the WHOLE job, and the two CSV tables (`exports.py`).

Why a job and not a request: a Cloud Run request ends at 60 minutes, and
100,000 requirements (~50,000 items) take about an hour. Measured on Cloud
Run, 4 CPUs, 2026-11-06: 2,247 items in 172 s, 28% of them translated, so
1.3 minutes per 1,000 items. (A laptop measurement the day before gave 8.1,
taken while a Docker build ran beside it: not the number to plan with.) A
job runs until it is done (up to 24 hours) and costs nothing while none runs.

Chunks keep memory flat and make progress visible. The result is the same as
one `process` call over everything: translation is cached per item within the
job, and the report is rebuilt from all postings at the end.

**Several tasks** (2026-12-09, the user: less time per batch). When the Cloud
Run Job runs as N tasks, every task reads the same input and processes every
N-th chunk, the chunks cut so that each task gets as many (`chunk_size`),
writing each to `<id>/parts/<size>-<chunk>.jsonl`. A task that ends
looks whether every chunk is there; the first to see them all (the bucket
lets one task create `parts/finisher`, `store.create_once`) joins them in
order into `results.jsonl` and writes what one task writes: the report from
all postings, the tables, the curator's detections, `done`, the check. So
the files are the same files, in about a quarter of the time at four tasks.
A task that dies leaves its chunks missing: nobody finishes, and the sweep
finds the execution failed, as it finds a single task killed.

The log says how many and how long, never what: one `karimi_timing` line per
chunk (postings, items, seconds), no requirement text.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

from . import Dictionary, check, curator, exports, process
from .metrics import run_report
from .requirements import Requirement
from .store import jf, now, open_store, read_json, write_json
from .titles import Title
from .versions import RULES_VERSION

CHUNK = 500
PARTS = "parts/"


def _status(store, job: str, **change) -> dict:
    s = read_json(store, jf(job, "status.json")) or {"job": job}
    s.update(change, updated=now())
    write_json(store, jf(job, "status.json"), s)
    return s


def _line(p: dict) -> dict:
    """One posting of `process`'s output as `results.jsonl` holds it."""
    return {"id": p["id"], "requirements": [r.to_dict() for r in p["requirements"]],
            "title": p["title"].to_dict() if p["title"] else None}


def _part(job: str, chunk: int, size: int) -> str:
    """One chunk's results. The size is in the name: a run taken up again by code
    that cuts chunks differently redoes them, rather than joining pieces that do not fit."""
    return jf(job, f"{PARTS}{size}-{chunk:05d}.jsonl")


def chunk_size(n: int, tasks: int) -> int:
    """Chunks for N tasks: each task gets as many, to within one, none above CHUNK.

    Fixed chunks of 500 left tasks idle at the end. The base job of 2026-12-10
    (8,595 postings, four tasks) made 18 chunks: two tasks had five, two had
    four, and the last chunk ran alone for 7 of the job's 37 minutes. 1,000
    postings would have made two chunks, and two of the four tasks nothing to
    do. Cut here: 8,595 -> 20 chunks of 430, five a task; 1,000 -> four of 250.
    The results do not depend on the cut, as they never depended on CHUNK
    ("Chunks keep memory flat", above)."""
    per_task = -(-n // tasks)
    k = max(1, -(-per_task // CHUNK))          # chunks a task
    return max(1, -(-per_task // k))


def run(job: str, store=None, dictionary=None, task: int | None = None, tasks: int | None = None) -> dict:
    """The run. ``task`` and ``tasks`` default to the Cloud Run task (`check.task_slot`)."""
    if task is None or tasks is None:
        task, tasks = check.task_slot()
    store = store or open_store()
    s = read_json(store, jf(job, "status.json")) or {}
    try:
        d = dictionary or Dictionary(os.environ["KARIMI_DICT"])
        curator.attach(d, store)          # the spellings the curator agent resolved so far
        with store.open_read(jf(job, "input.jsonl")) as f:
            postings = [json.loads(line) for line in f if line.strip()]
        if task == 0:
            _status(store, job, state="running", started=now(), postings_total=len(postings), postings_done=0,
                    rules_version=RULES_VERSION, dict_version=d.version, tasks=tasks)
        check._log("INFO", event="karimi_job_start", job=job, postings=len(postings), task=task, tasks=tasks)
        if tasks > 1:
            return _run_share(job, store, d, postings, s, task, tasks)
        runs, titles, results, t0 = [], [], [], time.time()
        with store.open_write(jf(job, "results.jsonl")) as out:
            for i in range(0, len(postings), CHUNK):
                t1 = time.time()
                part = process(postings[i:i + CHUNK], d, translate=s.get("translate", True))
                for p in part["postings"]:
                    line = _line(p)
                    out.write(json.dumps(line, ensure_ascii=False) + "\n")
                    results.append(line)
                    runs.append(p["requirements"])
                    titles += [p["title"]] if p["title"] else []
                done = min(i + CHUNK, len(postings))
                _status(store, job, postings_done=done)
                check._log("INFO", event="karimi_timing", job=job, postings=done - i,
                           items=sum(len(p.get("must_have") or []) for p in postings[i:done]),
                           seconds=round(time.time() - t1, 1), done=done, total=len(postings))
        return _finish(job, store, d, postings, results, runs, titles, round(time.time() - t0, 1))
    except Exception as e:  # the status must say it failed, or the caller waits for ever
        _status(store, job, state="failed", finished=now(), error=f"{type(e).__name__}: {e}")
        check._log("ERROR", event="karimi_job_failed", job=job, error=type(e).__name__, task=task)
        after(job, store)
        raise


def _run_share(job: str, store, d, postings: list[dict], s: dict, task: int, tasks: int) -> dict:
    """One task's chunks, then the end of the run if this task is the one that sees every chunk done."""
    size = chunk_size(len(postings), tasks)
    starts = list(range(0, len(postings), size))
    for c, i in enumerate(starts):
        if c % tasks != task or store.exists(_part(job, c, size)):
            continue
        t1 = time.time()
        end = min(i + size, len(postings))
        part = process(postings[i:end], d, translate=s.get("translate", True))
        store.write_text(_part(job, c, size), "".join(json.dumps(_line(p), ensure_ascii=False) + "\n"
                                                      for p in part["postings"]))
        # progress from the chunks written, whoever wrote them: no task's count is lost
        done = sum(min(size, len(postings) - j) for k, j in enumerate(starts) if store.exists(_part(job, k, size)))
        _status(store, job, postings_done=done)
        check._log("INFO", event="karimi_timing", job=job, postings=end - i,
                   items=sum(len(p.get("must_have") or []) for p in postings[i:end]),
                   seconds=round(time.time() - t1, 1), done=done, total=len(postings), task=task)
    if not all(store.exists(_part(job, c, size)) for c in range(len(starts))):
        return {"job": job, "task": task, "state": "share_done"}      # a later task finishes the run
    if not store.create_once(jf(job, f"{PARTS}finisher"), str(task)):
        return {"job": job, "task": task, "state": "share_done"}      # another task saw it first
    results = []
    for c in range(len(starts)):
        results += [json.loads(x) for x in (store.read_text(_part(job, c, size)) or "").splitlines() if x.strip()]
    if len(results) != len(postings):       # pieces that do not add up: fail, never a short result
        raise RuntimeError(f"the chunks hold {len(results)} postings, the input {len(postings)}")
    store.write_text(jf(job, "results.jsonl"), "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results))
    runs = [[Requirement(**r) for r in res.get("requirements") or []] for res in results]
    titles = [Title(**res["title"]) for res in results if res.get("title")]
    started = (read_json(store, jf(job, "status.json")) or {}).get("started")
    seconds = round((dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(started)).total_seconds(), 1) \
        if started else None
    return _finish(job, store, d, postings, results, runs, titles, seconds)


def _finish(job: str, store, d, postings, results, runs, titles, seconds) -> dict:
    """What every run writes at its end, from all its postings: report, tables, detections, done, check."""
    write_json(store, jf(job, "report.json"), run_report(runs, titles, d))
    req_csv, post_csv = exports.tables(postings, results)
    store.write_text(jf(job, "requirements.csv"), req_csv)
    store.write_text(jf(job, "postings.csv"), post_csv)
    curator.save_detected(store, job, curator.detect(results, d, job))
    out = _status(store, job, state="done", finished=now(), seconds=seconds)
    check._log("INFO", event="karimi_job_done", job=job, postings=len(postings),
               requirements=sum(len(r) for r in runs), seconds=out["seconds"])
    after(job, store)
    return out


def after(job: str, store) -> None:
    """The check (`check.py`). With `KARIMI_RUN_CHECK` set it is its own Cloud Run
    Job, which carries the judge; otherwise it runs here, with the judge only if
    `KARIMI_JUDGE_URL` points at one. A check that fails never fails the run.

    A base job (`base`, the postings a dictionary is built from) has none: it is
    not a run, and its adverts reach the explorer with the dictionary."""
    if (read_json(store, jf(job, "status.json")) or {}).get("base"):
        check._log("INFO", event="karimi_base_job_done", job=job)
        return
    try:
        name = os.environ.get("KARIMI_RUN_CHECK")
        if name:
            check.start_cloud_job(name, job)
        else:
            check.check(job, store, judge_url=os.environ.get("KARIMI_JUDGE_URL"))
    except Exception as e:  # noqa: BLE001
        check._log("ERROR", event="karimi_check_failed", job=job, error=type(e).__name__)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--job", default=os.environ.get("KARIMI_JOB_ID"))
    args = p.parse_args(argv)
    if not args.job:
        sys.exit("no job id: --job or KARIMI_JOB_ID")
    print(json.dumps(run(args.job)))


if __name__ == "__main__":
    main()
