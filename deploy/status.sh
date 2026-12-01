#!/usr/bin/env sh
# What is running in production, in one look. Reads only: changes nothing.
#
#   sh deploy/status.sh            # versions, revisions, last executions, errors of the last 24h
#   sh deploy/status.sh 3d         # errors of the last three days instead
#
# gcloud is called through its own Python (lib/gcloud.py), never through gcloud.cmd:
# on this machine gcloud.cmd passes arguments through cmd.exe, and a `>` in a log
# filter becomes a file redirect, so the query runs with the wrong filter and an
# empty answer proves nothing (2026-11-15).
set -u
PROJECT_ID="${PROJECT_ID:-karimi-normalise-2026}"
REGION="${REGION:-europe-west1}"
FRESH="${1:-1d}"
SDK="${CLOUDSDK_ROOT:-/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk}"
G() { "$SDK/platform/bundledpython/python.exe" "$SDK/lib/gcloud.py" "$@" --project="$PROJECT_ID"; }
URL="https://karimi-api-166523545713.europe-west1.run.app"

echo "== the API answers, and with which versions"
curl -s -m 60 "$URL/health"; echo

echo
echo "== the API's revisions: which one serves the traffic"
G run revisions list --service=karimi-api --region="$REGION" --limit=4 \
    --format="table(metadata.name, metadata.creationTimestamp.date('%Y-%m-%d %H:%M'), status.conditions[0].status:label=READY)"
G run services describe karimi-api --region="$REGION" --format="value(status.traffic)"

echo
echo "== the image each job runs"
for j in karimi-batch karimi-check karimi-sweep; do
    printf "%-14s " "$j"
    G run jobs describe "$j" --region="$REGION" --format="value(spec.template.spec.template.spec.containers[0].image)"
done

echo
echo "== the last executions of each job (a FAILED one is a job that died, not a red run)"
for j in karimi-batch karimi-check karimi-sweep; do
    G run jobs executions list --job="$j" --region="$REGION" --limit=3 \
        --format="table(metadata.name, metadata.creationTimestamp.date('%m-%d %H:%M'):label=STARTED, status.succeededCount:label=OK, status.failedCount:label=FAILED)"
done

echo
echo "== errors in the logs, last $FRESH"
G logging read "severity>=ERROR" --freshness="$FRESH" --limit=10 \
    --format="table(timestamp.date('%m-%d %H:%M'), resource.labels.job_name, resource.labels.service_name, jsonPayload.event, textPayload.slice(:80))"
echo "(nothing above = no errors in the last $FRESH; the same query finds the sweep's"
echo " own lines with jsonPayload.event=\"karimi_sweep\", so an empty answer is real)"
