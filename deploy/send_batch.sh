#!/usr/bin/env sh
# Send batch N of the strategy and consulting adverts to the API, as an outside
# caller would, and wait for its result and its check.
#
#   sh deploy/send_batch.sh base         # the dictionary's base: 8,595 postings, no check, no explorer
#   sh deploy/send_batch.sh 1            # the 1,000 postings after the dictionary's base
#   sh deploy/send_batch.sh 1 0.4.21     # and stop if the API is not on rules 0.4.21
#   sh deploy/send_batch.sh base1 0.4.21 # the base's first half again, as a CHECKED run
#   sh deploy/send_batch.sh base2 0.4.21 # and its second half
#
# From 2026-12-09 only strategy and consulting adverts are sent (the user). One
# fixed order of europe_strategy_consulting_jobs.json (seed 20261209, the
# postings that have a must_have: 12,892): its first BASE postings built the
# dictionary and count in the explorer as the export does; the batches follow
# them, so no batch posting was seen by the dictionary. Batch 1 is 1,000, to
# learn from; batch 2 is the rest, one large batch (the check costs the same
# whatever the batch size). The order is made in one place, `order` in
# New project/external_job.py, for this script and for the dictionary's base.
#
# The result lands in New project/output/strategy_postings/batch_NN/; the job id
# is in its client_log.jsonl. The key is read from Secret Manager into the
# environment only: never printed, never on a command line.
#
# The software batches 1-17 (2026-11-15 to 2026-12-05) were drawn the same way
# from software_data_missing_from_ids_used.json, seed 20261115, 1,000 each; they
# are in New project/output/new_postings/ and are not sent again.
#
# `base` sends the base itself (2026-12-09): the same code on Cloud Run's four
# tasks, ~25 minutes, where this machine took hours. A base job is processed and
# nothing else (`api.JobOptions.base`); the client refuses an API that does not
# know it. Its results are what extend_dictionary.py extends 0.4.9 with.
#
# `base1` and `base2` (2026-12-14, the user: "perché non ritestiamo il lotto base
# per intero, in due batch?"): the base was processed to build the dictionary and
# never checked: no inspector, judge, lens or review read it. Sent again as two
# ordinary runs (4,298 + 4,297), each is checked and can be reviewed. Splitting,
# keys and translation are measured as on any batch; the PLACEMENT is not: the
# dictionary learnt these very adverts, so few keys are placed by similarity and
# the judge's share reads better than on unseen adverts. Explore counts each
# advert once, the first time it is seen, so they are not counted twice.
set -eu
N="${1:?batch number, 1 or 2, or base}"
RULES="${2:-}"
PROJECT_ID="${PROJECT_ID:-karimi-normalise-2026}"
URL="https://karimi-api-166523545713.europe-west1.run.app"
SDK="${CLOUDSDK_ROOT:-/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk}"
PY="${KARIMI_PYTHON:-C:/Users/giaco/AppData/Local/Programs/Python/Python311/python.exe}"
EXPORT=europe_strategy_consulting_jobs.json
SEED=20261209
BASE=8595            # two thirds of 12,892 (the user, 2026-12-09)
FLAGS=""
case "$N" in
    base) OFFSET=0;                 SIZE=$BASE; FLAGS="--base" ;;
    1) OFFSET=$BASE;                SIZE=1000 ;;
    2) OFFSET=$((BASE + 1000));     SIZE=3297 ;;
    base1) OFFSET=0;                SIZE=4298 ;;
    base2) OFFSET=4298;             SIZE=$((BASE - 4298)) ;;
    *) echo "batch $N: only base, 1, 2, base1 and base2 are planned"; exit 1 ;;
esac
cd "$(dirname "$0")/.."
if [ "$N" = base ]; then
    OUT="New project/output/strategy/base_job"
elif [ "$N" = base1 ] || [ "$N" = base2 ]; then
    OUT="New project/output/strategy_postings/${N}"
else
    OUT="New project/output/strategy_postings/batch_$(printf %02d "$N")"
fi
[ ! -e "$OUT/results.jsonl" ] || { echo "$OUT already has results: batch $N was sent"; exit 1; }
[ -f "$EXPORT" ] || { echo "$EXPORT is missing: it is copied from the VentuReka folder, never moved"; exit 1; }

H=$(curl -sf -m 120 "$URL/health") || { echo "the API does not answer"; exit 1; }
echo "API: $H"
if [ -n "$RULES" ]; then
    echo "$H" | grep -q "\"rules_version\":\"$RULES\"" || { echo "the API is not on rules $RULES: stop"; exit 1; }
fi

KARIMI_API_KEY="$("$SDK/platform/bundledpython/python.exe" "$SDK/lib/gcloud.py" secrets versions access latest \
    --secret=karimi-api-key --project="$PROJECT_ID" 2>/dev/null)"
[ -n "$KARIMI_API_KEY" ] || { echo "no key from Secret Manager: gcloud auth login?"; exit 1; }
export KARIMI_API_KEY

PYTHONIOENCODING=utf-8 "$PY" "New project/external_job.py" "$EXPORT" "$OUT" \
    --n "$SIZE" --seed "$SEED" --offset "$OFFSET" --family strategy-and-consulting $FLAGS
tail -1 "$OUT/client_log.jsonl"
