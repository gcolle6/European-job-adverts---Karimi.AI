#!/usr/bin/env bash
# The local half of a release that EXTENDS a dictionary with a new role family,
# instead of rebuilding it (2026-12-09, the user: strategy and consulting join the
# software dictionary, and the software part does not move). Stops at the first
# step that fails. The deploy is `deploy/gcp_setup.sh 20` afterwards, with the
# explorer's base uploaded beside it (the last line says how).
#
#   bash deploy/extend_chain.sh 0.5.0             # DICT_VERSION; extends 0.4.9
#
# Before: the code committed (the manifest names the rules), and the local judge
# answering on port 8080, as for deploy/release_chain.sh:
#
#   ~/.docker/bin/inference/llama-server.exe -m model/judge.gguf --port 8080 -c 8192
#
# Each step, what it gives:
#   aliases   the curator's resolved spellings, copied from the bucket (read only),
#             so the base is looked up as the API looks it up
#   base      the strategy base (the first 8,595 postings of the batches' order)
#             through the library against 0.4.9: the Cloud Run base job's results if
#             they are there (send_batch.sh base), else here, resumable
#   extend    0.4.9 kept whole, plus the cores and roles it could not place
#   parity    the software side against 0.4.9's batch on 200 postings: how much moved
#   quality   the quality card the API serves (blind counts, exact share)
#   check     the judge's reference on our own data, the yardstick of every run
#   explore   the explorer's base: the software export's adverts and the strategy base's
set -euo pipefail
DICT="${1:?dictionary version, e.g. 0.5.0}"
BASE_DICT="${BASE_DICT:-0.4.9}"
JUDGE="${KARIMI_JUDGE_URL:-http://localhost:8080}"
cd "$(dirname "$0")/.."
PY="${KARIMI_PYTHON:-C:/Users/giaco/AppData/Local/Programs/Python/Python311/python.exe}"
SDK="${CLOUDSDK_ROOT:-/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk}"
STRATEGY="New project/output/strategy"
ALIASES="$STRATEGY/aliases_store"
export PYTHONIOENCODING=utf-8
step() { echo "### $(date +%H:%M:%S) $*"; }

step precheck
if [ -d "New project/output/dictionaries/$DICT" ]; then
    echo "dictionary $DICT exists: a frozen version is never rebuilt, pick the next number"; exit 1
fi
curl -sf -m 10 "$JUDGE/health" > /dev/null || { echo "the judge does not answer on $JUDGE: start it first"; exit 1; }
[ -z "$(git status --porcelain karimi karimi_normalise "New project/strategy_base.py" \
        "New project/extend_dictionary.py")" ] || { echo "uncommitted code: commit first"; exit 1; }

step aliases
mkdir -p "$ALIASES/curator"
"$SDK/platform/bundledpython/python.exe" "$SDK/lib/gcloud.py" storage cp \
    gs://karimi-normalise-2026-jobs/curator/aliases.jsonl "$ALIASES/curator/aliases.jsonl"
# The base on Cloud Run (`sh deploy/send_batch.sh base`, ~25 minutes on four tasks) when it is
# there; else on this machine, the same code, hours when the machine is busy (2026-12-09).
if [ -s "$STRATEGY/base_job/results.jsonl" ]; then
    RESULTS="$STRATEGY/base_job/results.jsonl"
    step "base: the Cloud Run job's ($RESULTS)"
else
    RESULTS="$STRATEGY/base_results.jsonl"
    step base;  "$PY" "New project/strategy_base.py" --aliases "$ALIASES"
fi
step extend;   "$PY" "New project/extend_dictionary.py" "$DICT" --base "$BASE_DICT" --aliases "$ALIASES" \
                   --results "$RESULTS"
step parity;   "$PY" -m karimi_normalise.parity --dict "$DICT" --n 200
step quality;  "$PY" -m karimi_normalise.quality --dict "$DICT"
step check;    "$PY" -m karimi_normalise.check --reference "$DICT" --judge-url "$JUDGE"
step explore;  "$PY" -m karimi_normalise.explore --base "$STRATEGY/explore_base.jsonl" \
                   --source strategy-and-consulting "$STRATEGY" europe_strategy_consulting_jobs.json
step done
echo "next: PROJECT_ID=karimi-normalise-2026 DICT_VERSION=$DICT RULES_VERSION=<rules> sh deploy/gcp_setup.sh 20"
echo "then: gcloud storage cp \"$STRATEGY/explore_base.jsonl\" gs://karimi-normalise-2026-jobs/explore/base.jsonl"
echo "      (keep the old one first: gcloud storage cp gs://karimi-normalise-2026-jobs/explore/base.jsonl backup/)"
