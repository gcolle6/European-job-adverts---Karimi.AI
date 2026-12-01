#!/usr/bin/env bash
# A whole release, start to end: the local chain, the deploy, the version check,
# then the next batch. What was done by hand for every round from 0.4.4 on.
#
#   bash deploy/ship.sh 0.4.16 0.4.6 14      # RULES_VERSION DICT_VERSION BATCH
#
# Two hours or so; run it in a terminal you leave open. Each part writes its own
# log under New project/output/ship/<rules>/, and the script stops at the first
# failure, so a red line here means nothing after it ran.
set -euo pipefail
RULES="${1:?rules version}"; DICT="${2:?dictionary version}"; BATCH="${3:?next batch number}"
cd "$(dirname "$0")/.."
LOG="New project/output/ship/$RULES"
mkdir -p "$LOG"
step() { echo "### $(date +%H:%M:%S) $*"; }

step "chain (log: $LOG/chain.log)"
bash deploy/release_chain.sh "$RULES" "$DICT" > "$LOG/chain.log" 2>&1 || { tail -20 "$LOG/chain.log"; exit 1; }
step "deploy (log: $LOG/deploy.log)"
PROJECT_ID=karimi-normalise-2026 DICT_VERSION="$DICT" RULES_VERSION="$RULES" sh deploy/gcp_setup.sh 20 \
    > "$LOG/deploy.log" 2>&1 || { tail -20 "$LOG/deploy.log"; exit 1; }
step "batch $BATCH (log: $LOG/batch.log)"
sh deploy/send_batch.sh "$BATCH" "$RULES" > "$LOG/batch.log" 2>&1 || { tail -20 "$LOG/batch.log"; exit 1; }
tail -2 "$LOG/batch.log"
step done
