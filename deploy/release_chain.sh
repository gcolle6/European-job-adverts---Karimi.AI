#!/usr/bin/env bash
# The local half of a release: a new dictionary built and measured on this machine.
# Stops at the first step that fails. Nothing leaves the machine; the deploy is
# `deploy/gcp_setup.sh 20` afterwards (or deploy/ship.sh, which does both).
#
#   bash deploy/release_chain.sh 0.4.16 0.4.6        # RULES_VERSION DICT_VERSION
#
# Before: the rules are committed with RULES_VERSION and RULES_FINGERPRINT bumped
# (karimi_normalise/versions.py; tests/test_library.py fails until both are), and the
# local judge answers on port 8080:
#
#   ~/.docker/bin/inference/llama-server.exe -m model/judge.gguf --port 8080 -c 8192
#
# About 40 minutes. Each step, what it gives:
#   translate  the export's must_have into English            (opus-mt, local)
#   split      every item into requirements, by the rules
#   assign     each requirement to a group, cosine >= 0.90
#   topic      each group to a topic, cosine >= 0.80
#   freeze     the dictionary DICT_VERSION, a sha256 per file, never edited again
#   parity     the API's code against the batch's, on 200 postings (want >= 99%)
#   quality    the quality card the API serves (blind counts, exact share)
#   check      the judge's reference on our own data, the yardstick of every run
#   explore    the site's fallback data (../karimi-normalise-site/public/data/explore)
set -euo pipefail
RULES="${1:?rules version, e.g. 0.4.16}"
DICT="${2:?dictionary version, e.g. 0.4.6}"
JUDGE="${KARIMI_JUDGE_URL:-http://localhost:8080}"
cd "$(dirname "$0")/.."
PY="${KARIMI_PYTHON:-C:/Users/giaco/AppData/Local/Programs/Python/Python311/python.exe}"
export PYTHONIOENCODING=utf-8
step() { echo "### $(date +%H:%M:%S) $*"; }

step precheck
if [ -d "New project/output/dictionaries/$DICT" ]; then
    echo "dictionary $DICT exists: a frozen version is never rebuilt, pick the next number"; exit 1
fi
curl -sf -m 10 "$JUDGE/health" > /dev/null || { echo "the judge does not answer on $JUDGE: start it first"; exit 1; }
"$PY" -c "import sys; sys.path.insert(0, '.'); from karimi_normalise.versions import RULES_VERSION, RULES_FINGERPRINT, fingerprint; \
assert RULES_VERSION == '$RULES', f'versions.py says {RULES_VERSION}, not $RULES'; \
assert fingerprint() == RULES_FINGERPRINT, 'the rules changed since RULES_FINGERPRINT was set: bump it'"
[ -z "$(git status --porcelain karimi karimi_normalise)" ] || { echo "uncommitted rules: commit first, so the version names one code"; exit 1; }

step translate;  "$PY" "New project/translate_must_have.py"
step split;      "$PY" "New project/split_must_have.py"
step assign;     "$PY" "New project/group_requirements.py" --assign 0.90
step topic;      "$PY" "New project/group_requirements.py" --topic 0.80
step freeze;     "$PY" -m karimi_normalise.freeze --version "$DICT"
step parity;     "$PY" -m karimi_normalise.parity --dict "$DICT" --n 200
step quality;    "$PY" -m karimi_normalise.quality --dict "$DICT"
step check;      "$PY" -m karimi_normalise.check --reference "$DICT" --judge-url "$JUDGE"
step explore;    KARIMI_JUDGE_URL="$JUDGE" "$PY" "New project/site_requirements.py" "../karimi-normalise-site/public/data/explore"
step done
echo "next: PROJECT_ID=karimi-normalise-2026 DICT_VERSION=$DICT RULES_VERSION=$RULES sh deploy/gcp_setup.sh 20"
