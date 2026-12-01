#!/usr/bin/env sh
# Send batch N of the new postings to the API, as an outside caller would, and
# wait for its result and its check. About an hour: ten minutes of run, the rest
# is the check (the judge on Cloud Run).
#
#   sh deploy/send_batch.sh 14            # postings 13000-13999 of the export
#   sh deploy/send_batch.sh 14 0.4.16     # and stop if the API is not on rules 0.4.16
#
# Batch N is the N-th thousand of software_data_missing_from_ids_used.json, drawn with
# the same seed every time, so a batch is the same postings whoever sends it. The
# result lands in New project/output/new_postings/batch_NN/; the job id is in its
# client_log.jsonl. The key is read from Secret Manager into the environment only:
# never printed, never on a command line.
set -eu
N="${1:?batch number, e.g. 14}"
RULES="${2:-}"
PROJECT_ID="${PROJECT_ID:-karimi-normalise-2026}"
URL="https://karimi-api-166523545713.europe-west1.run.app"
SDK="${CLOUDSDK_ROOT:-/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk}"
PY="${KARIMI_PYTHON:-C:/Users/giaco/AppData/Local/Programs/Python/Python311/python.exe}"
cd "$(dirname "$0")/.."
OUT="New project/output/new_postings/batch_$(printf %02d "$N")"
[ ! -e "$OUT/results.jsonl" ] || { echo "$OUT already has results: batch $N was sent"; exit 1; }

H=$(curl -sf -m 120 "$URL/health") || { echo "the API does not answer"; exit 1; }
echo "API: $H"
if [ -n "$RULES" ]; then
    echo "$H" | grep -q "\"rules_version\":\"$RULES\"" || { echo "the API is not on rules $RULES: stop"; exit 1; }
fi

KARIMI_API_KEY="$("$SDK/platform/bundledpython/python.exe" "$SDK/lib/gcloud.py" secrets versions access latest \
    --secret=karimi-api-key --project="$PROJECT_ID" 2>/dev/null)"
[ -n "$KARIMI_API_KEY" ] || { echo "no key from Secret Manager: gcloud auth login?"; exit 1; }
export KARIMI_API_KEY

PYTHONIOENCODING=utf-8 "$PY" "New project/external_job.py" software_data_missing_from_ids_used.json "$OUT" \
    --n 1000 --seed 20261115 --offset $(( (N - 1) * 1000 ))
tail -1 "$OUT/client_log.jsonl"
