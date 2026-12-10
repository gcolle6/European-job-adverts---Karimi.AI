"""The API answers exactly what the library answers, and a job runs end to end.

    python -m pytest tests/test_api.py

All local: the store is a temporary folder, the run and the check happen in
this process (`_launch`, `_launch_check` replaced), so nothing here needs GCP
or a judge. What only GCP can show (signed URLs, the Cloud Run Jobs) is
checked by hand once, as `deploy/gcp_setup.sh` says.
"""

from __future__ import annotations

import csv
import importlib
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from karimi_normalise.freeze import STORE  # noqa: E402

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

KEY = "test-key-123"
POSTINGS = [
    {"id": "a1", "title": "Senior Data Engineer (m/w/d)", "company": "ACME",
     "must_have": ["3+ years of Python and SQL", "Experience with Docker and Kubernetes"]},
    {"id": "a2", "title": "Frontend Developer",
     "must_have": ["Solid knowledge of React", "Fluent English"]},
]


@pytest.fixture()
def api(tmp_path, monkeypatch):
    dicts = sorted(STORE.glob("*/manifest.json")) if STORE.exists() else []
    if not dicts:
        pytest.skip("no frozen dictionary on this machine")
    monkeypatch.setenv("KARIMI_DICT", str(dicts[-1].parent))
    monkeypatch.setenv("KARIMI_STORE", str(tmp_path / "jobs"))
    monkeypatch.setenv("KARIMI_API_KEY", KEY)
    monkeypatch.delenv("KARIMI_RUN_JOB", raising=False)
    monkeypatch.delenv("KARIMI_RUN_CHECK", raising=False)
    from karimi_normalise import api as mod
    mod = importlib.reload(mod)
    from karimi_normalise import check, job

    # The run and the check in this process, at once: the test reads the result straight after.
    monkeypatch.setattr(mod, "_launch", lambda j: (job.run(j, mod._store, mod._dict), "inline")[1])
    monkeypatch.setattr(mod, "_launch_check", lambda j: check.check(j, mod._store))
    monkeypatch.setattr(job, "after", lambda j, s: check.check(j, s))
    return mod, TestClient(mod.app, headers={"X-API-Key": KEY})


def _library(mod) -> list[dict]:
    from karimi_normalise import process
    out = process(POSTINGS, mod._dict, translate=False)
    return mod._postings_out(out)


def _path(url: str) -> str:
    return url.split("testserver", 1)[1]


def test_key_is_required_except_on_open_paths(api):
    mod, c = api
    bare = TestClient(mod.app)
    assert bare.get("/health").status_code == 200
    assert bare.get("/v1/metrics").status_code == 200
    assert bare.get("/v1/explore").status_code == 404            # open, and not built yet in a new store
    assert bare.get("/v1/explore/req/python").status_code == 404
    assert "def main" in bare.get("/try_api.py").text
    assert bare.get("/API.md").text.startswith("# karimi-normalise API")
    assert bare.post("/v1/process", json={"postings": POSTINGS}).status_code == 401
    assert bare.post("/v1/process", json={"postings": POSTINGS}, headers={"X-API-Key": "wrong"}).status_code == 401


def test_process_equals_library_and_is_kept_and_checked(api):
    mod, c = api
    r = c.post("/v1/process", json={"postings": POSTINGS, "translate": False})
    assert r.status_code == 200
    body = r.json()
    assert body["postings"] == json.loads(json.dumps(_library(mod)))
    assert body["report"]["versions"]["dict_version"] == mod._dict.version
    # kept like a job, with the two CSV tables, and checked at once (inline here)
    assert set(body["files"]) >= {"results", "report", "requirements", "postings", "check"}
    s = c.get(f"/v1/jobs/{body['job']}").json()
    assert (s["source"], s["state"], s["postings_total"]) == ("process", "done", 2)
    chk = c.get(_path(body["files"]["check"])).json()
    assert chk["job"] == body["job"] and chk["overall"] in ("green", "yellow", "red")
    rows = list(csv.DictReader(io.StringIO(c.get(_path(body["files"]["postings"])).text)))
    assert [r["id"] for r in rows] == ["a1", "a2"]
    assert rows[0]["company"] == "ACME"                      # the caller's own column travels through
    assert int(rows[0]["n_requirements"]) == len(body["postings"][0]["requirements"])
    reqs = list(csv.DictReader(io.StringIO(c.get(_path(body["files"]["requirements"])).text)))
    assert len(reqs) == sum(len(p["requirements"]) for p in body["postings"])
    assert {r["posting_id"] for r in reqs} == {"a1", "a2"}
    # and the site's aggregate sees it, with no requirement text
    m = c.get("/v1/metrics").json()
    assert m["totals"]["runs"] == 1 and m["runs"][0]["source"] == "process"
    assert "Python" not in json.dumps(m)


def test_too_many_postings_go_to_a_job(api):
    mod, c = api
    r = c.post("/v1/process", json={"postings": [POSTINGS[0]] * (mod.MAX_SYNC + 1)})
    assert r.status_code == 413


def test_job_round_trip(api):
    mod, c = api
    r = c.post("/v1/jobs", json={"translate": False})
    assert r.status_code == 201
    job, up = r.json()["job"], r.json()["upload"]
    assert c.post(f"/v1/jobs/{job}/start").status_code == 409          # no input yet
    body = "\n".join(json.dumps(p) for p in POSTINGS)
    r = c.put(_path(up["url"]), content=body, headers=up["headers"])
    assert r.json() == {"job": job, "postings": 2}
    assert c.post(f"/v1/jobs/{job}/start").status_code == 202
    s = c.get(f"/v1/jobs/{job}").json()
    assert (s["state"], s["postings_done"], s["postings_total"]) == ("done", 2, 2)
    res = c.get(f"/v1/jobs/{job}/result").json()
    lines = c.get(_path(res["results"])).text.splitlines()
    assert [json.loads(x) for x in lines] == json.loads(json.dumps(_library(mod)))
    report = c.get(_path(res["report"])).json()
    assert report["summary"]["postings"] == 2
    chk = c.get(_path(res["check"])).json()      # the check ran after the job
    assert chk["job"] == job and chk["overall"] in ("green", "yellow", "red")
    assert c.get(_path(res["postings"])).text.startswith("id,")
    assert c.post(f"/v1/jobs/{job}/start").status_code == 409          # once only
    m = c.get("/v1/metrics").json()
    assert m["totals"]["postings"] == 2 and m["runs"][0]["job"] == job


def _run_job(c, opts: dict) -> str:
    r = c.post("/v1/jobs", json=opts)
    assert r.status_code == 201, r.text
    job, up = r.json()["job"], r.json()["upload"]
    c.put(_path(up["url"]), content="\n".join(json.dumps(p) for p in POSTINGS), headers=up["headers"])
    assert c.post(f"/v1/jobs/{job}/start").status_code == 202
    return job


def test_a_retest_sits_on_its_original_row(api):
    """2026-11-19: the same postings again under today's rules show on the
    original's row, with the original measured again by today's inspector,
    and are no run of their own in the table or the totals."""
    mod, c = api
    first = _run_job(c, {"translate": False})
    assert c.post("/v1/jobs", json={"retest_of": "0123456789abcdef"}).status_code == 404
    again = _run_job(c, {"translate": False, "retest_of": first})
    assert c.post("/v1/jobs", json={"retest_of": again}).status_code == 409    # name the original
    m = c.get("/v1/metrics").json()
    assert [r["job"] for r in m["runs"]] == [first]
    assert m["totals"]["runs"] == 1 and m["totals"]["postings"] == 2
    t = m["runs"][0]["retest"]
    assert t["job"] == again and t["rules_version"] == m["runs"][0]["rules_version"]
    # same postings, same rules: no change, and the baseline is the original read today
    assert t["baseline"]["share"] == t["error_estimate"]["share"] and t["change"] == 0
    from karimi_normalise.store import jf, read_json

    assert read_json(mod._store, jf(again, "check.json"))["retest_of"] == first


def test_job_refuses_bad_input_and_unknown_ids(api):
    mod, c = api
    job = c.post("/v1/jobs", json={}).json()["job"]
    r = c.put(f"/v1/jobs/{job}/input", content='{"title": "no must_have"}')
    assert r.status_code == 400 and "line 1" in r.json()["detail"]
    assert c.get("/v1/jobs/../../etc").status_code == 404
    assert c.get("/v1/jobs/0123456789abcdef").status_code == 404
    assert c.get(f"/v1/jobs/{job}/files/input.jsonl").status_code == 404  # only results leave


def test_health_says_what_this_code_knows_and_a_base_job_is_marked(api):
    mod, c = api
    from karimi_normalise.store import jf, read_json

    # the client refuses an API without these (external_job.send): an old one would ignore the fields
    assert {"families", "base_jobs", "tasks"} <= set(c.get("/health").json()["features"])
    job = c.post("/v1/jobs", json={"base": True}).json()["job"]
    assert read_json(mod._store, jf(job, "status.json"))["base"] is True
    plain = c.post("/v1/jobs", json={}).json()["job"]
    assert "base" not in read_json(mod._store, jf(plain, "status.json"))


def test_explore_serves_each_family_and_all_of_them_together(api):
    mod, c = api
    from karimi_normalise import explore

    def row(i, topic, fam, company=""):
        return {"k": explore.advert_key(f"{fam}-{i}"), "c": company, "t": explore.template_key([f"x {i}"]),
                "fam": fam, "country": "France", "sen": "Senior", "role": "Consultant", "src": "export",
                "rv": "0.4.20", "r": [[topic, topic, "", "experience", topic.title(), "", ""]]}

    base = [row(i, "python", "software-and-data", f"c{i % 10}") for i in range(40)]
    base += [row(i, "excel", "strategy-and-consulting") for i in range(40)]
    mod._store.write_text(explore.BASE, "".join(json.dumps(r) + "\n" for r in base))
    explore.rebuild(mod._store)
    bare = TestClient(mod.app)                         # open, like the site reads it
    ix = bare.get("/v1/explore").json()
    assert ix["family"] == "all" and [f["key"] for f in ix["families"]] == [
        "all", "software-and-data", "strategy-and-consulting"]
    assert bare.get("/v1/explore?family=all").json()["family"] == "all"
    s = bare.get("/v1/explore", params={"family": "strategy-and-consulting"}).json()
    assert [r["name"] for r in s["requirements"]] == ["Excel"]
    rid = s["requirements"][0]["id"]
    r = bare.get(f"/v1/explore/req/{rid}", params={"family": "strategy-and-consulting"}).json()
    assert r["family"] == "Strategy and consulting" and r["ads"] == 40
    assert bare.get(f"/v1/explore/req/{rid}", params={"family": "software-and-data"}).status_code == 404
    assert bare.get("/v1/explore", params={"family": "../explore"}).status_code == 400
    assert bare.get("/v1/explore", params={"family": "sales"}).status_code == 404


def test_a_job_run_on_several_tasks_writes_what_one_task_writes(api, monkeypatch):
    mod, c = api
    from karimi_normalise import job as jobmod
    from karimi_normalise.store import jf, read_json, write_json

    monkeypatch.setattr(jobmod, "CHUNK", 1)              # one posting a chunk: two chunks for three tasks
    monkeypatch.setattr(jobmod, "after", lambda j, s: None)
    one, many = "a" * 16, "b" * 16
    for j in (one, many):
        mod._store.write_text(jf(j, "input.jsonl"), "".join(json.dumps(p) + "\n" for p in POSTINGS))
        write_json(mod._store, jf(j, "status.json"), {"job": j, "state": "queued", "translate": False})
    jobmod.run(one, mod._store, mod._dict, 0, 1)
    # task 2 has no chunk, task 1 the second; task 0, last here, is the one that sees both done
    outs = [jobmod.run(many, mod._store, mod._dict, t, 3) for t in (2, 1, 0)]
    assert [o["state"] for o in outs] == ["share_done", "share_done", "done"]
    for f in ("results.jsonl", "requirements.csv", "postings.csv"):
        assert mod._store.read_text(jf(one, f)) == mod._store.read_text(jf(many, f)), f
    assert read_json(mod._store, jf(one, "report.json")) == read_json(mod._store, jf(many, "report.json"))
    s = read_json(mod._store, jf(many, "status.json"))
    assert (s["state"], s["postings_done"], s["tasks"]) == ("done", 2, 3)
    # a task started again after the end finds every chunk written and nothing left to finish
    assert jobmod.run(many, mod._store, mod._dict, 1, 3)["state"] == "share_done"


def test_every_task_gets_as_many_chunks():
    from karimi_normalise.job import CHUNK, chunk_size

    # the base job of 2026-12-10 (18 chunks of 500: 5, 5, 4, 4) and the first batch after it
    assert chunk_size(8595, 4) == 430 and chunk_size(1000, 4) == 250
    for n in [*range(60), 499, 500, 501, 1000, 2001, 3297, 8595, 12892, 40000]:
        for tasks in (2, 3, 4, 8):
            size = chunk_size(n, tasks)
            chunks = [min(size, n - i) for i in range(0, n, size)]
            counts = [len(chunks[t::tasks]) for t in range(tasks)]
            load = [sum(chunks[t::tasks]) for t in range(tasks)]
            assert 1 <= size <= CHUNK, (n, tasks)
            assert max(counts) - min(counts) <= 1, (n, tasks)
            # the busiest task: an even share, give or take a posting a chunk
            assert max(load) <= -(-n // tasks) + max(counts), (n, tasks, size)
