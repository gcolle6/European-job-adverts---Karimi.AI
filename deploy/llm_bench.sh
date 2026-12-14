#!/usr/bin/env sh
# The open-weight LLM test (2026-12-12): one PRIVATE GPU service in the EU that
# serves the four models the test compares, one at a time (llama.cpp router mode).
# Run ONE STEP AT A TIME, from the repository's folder, in Git Bash:
#
#   sh deploy/llm_bench.sh 1        # the models bucket and the service's own account (~1 min)
#   sh deploy/llm_bench.sh 2        # Cloud Build: the server image and the four models (~15-20 min)
#   sh deploy/llm_bench.sh 3        # the GPU service: private, scale to zero, at most 1 GPU (~3 min)
#   sh deploy/llm_bench.sh status   # what is there (changes nothing)
#   sh deploy/llm_bench.sh down     # delete the service: no GPU can start any more
#   sh deploy/llm_bench.sh purge    # also delete the models (~36 GB) and the image
#
# Costs (Cloud Run price list, 2026-12): an L4 without zonal redundancy is
# $0.0001867/s, about $0.67 an hour, plus 8 vCPU and 32 GiB while an instance
# runs: about $1.3 an hour in all, nothing while it is scaled to zero. The models
# cost about $0.7 a month in the bucket until `purge`.
#
# Everything in europe-west1 (the EU rule of 2026-11-04). The service accepts
# only calls signed by a Google account with run.invoker on the project (you):
# `New project/llm_bench.py` signs them with `gcloud auth print-identity-token`.
# Requirement text travels from this PC to Belgium and back; nothing is stored there.
set -eu
# Git Bash rewrites arguments that look like /paths into C:/Program Files/Git/...
# (it turned mount-path=/models into a Windows path, 2026-12-13): not for the
# two arguments that carry /models. Not MSYS_NO_PATHCONV: gcloud's own path needs it.
export MSYS2_ARG_CONV_EXCL="--add-volume-mount=;--args="
export PATH="$PATH:/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk/bin"
_bp="/c/Users/giaco/AppData/Local/Google/Cloud SDK/google-cloud-sdk/platform/bundledpython/python.exe"
[ -f "$_bp" ] && export CLOUDSDK_PYTHON="$_bp"

PROJECT_ID="${PROJECT_ID:-karimi-normalise-2026}"
REGION="${REGION:-europe-west1}"
MODELS="gs://${PROJECT_ID}-llm-models"
BUILD="gs://${PROJECT_ID}-build"
SA="karimi-llm@${PROJECT_ID}.iam.gserviceaccount.com"
SERVICE="karimi-llm-bench"
LLAMA_TAG="server-cuda12-b12767"          # as in deploy/cloudbuild_llm_bench.yaml
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/karimi/llama-server:${LLAMA_TAG}"

case "${1:?which step: 1, 2, 3, status, down, purge}" in
1)  # where the models live, and an account that can only read them. Safe to run again.
    gcloud storage buckets describe "$MODELS" --project="$PROJECT_ID" > /dev/null 2>&1 \
        || gcloud storage buckets create "$MODELS" --project="$PROJECT_ID" --location="$REGION" \
            --uniform-bucket-level-access
    if ! gcloud iam service-accounts describe "$SA" --project="$PROJECT_ID" > /dev/null 2>&1; then
        gcloud iam service-accounts create karimi-llm --project="$PROJECT_ID" \
            --display-name="karimi LLM test (Cloud Run GPU service)"
        sleep 15     # a new account takes a moment to be visible to the bucket's policy
    fi
    gcloud storage buckets add-iam-policy-binding "$MODELS" --member="serviceAccount:$SA" \
        --role=roles/storage.objectViewer > /dev/null
    gcloud storage buckets describe "$MODELS" --project="$PROJECT_ID" --format="value(name,location)"
    ;;
2)  # the server image and the models, built in the EU; the source is this folder
    gcloud builds submit --project="$PROJECT_ID" --region="$REGION" \
        --config=deploy/cloudbuild_llm_bench.yaml --gcs-source-staging-dir="${BUILD}/source" \
        --substitutions="_REGION=${REGION},_MODELS=${MODELS}"
    ;;
3)  # the service. Private (--no-allow-unauthenticated), one instance at most,
    # zero when idle. The router reads models.ini from the bucket, loads the model a
    # request names, one at a time; --load-mode none reads the file once into the GPU
    # rather than mapping it from the bucket. Reasoning off for every model.
    gcloud run deploy "$SERVICE" --project="$PROJECT_ID" --region="$REGION" --image="$IMAGE" \
        --service-account="$SA" --no-allow-unauthenticated \
        --gpu=1 --gpu-type=nvidia-l4 --no-gpu-zonal-redundancy \
        --cpu=8 --memory=32Gi --no-cpu-throttling --execution-environment=gen2 \
        --min-instances=0 --max-instances=1 --concurrency=8 --timeout=900 --port=8080 \
        --add-volume="name=models,type=cloud-storage,bucket=${PROJECT_ID}-llm-models,readonly=true" \
        --add-volume-mount="volume=models,mount-path=/models" \
        --args="--models-preset,/models/models.ini,--models-max,1,--load-mode,none,--reasoning,off,--no-webui"
    gcloud run services describe "$SERVICE" --project="$PROJECT_ID" --region="$REGION" \
        --format="value(status.url)"
    ;;
status)
    gcloud run services list --project="$PROJECT_ID" --region="$REGION" \
        --filter="metadata.name=$SERVICE" --format="table(metadata.name,status.url,status.conditions[0].status)"
    gcloud storage ls -l "$MODELS/" 2>/dev/null || echo "no models bucket"
    ;;
down)
    gcloud run services delete "$SERVICE" --project="$PROJECT_ID" --region="$REGION" --quiet
    ;;
purge)
    gcloud run services delete "$SERVICE" --project="$PROJECT_ID" --region="$REGION" --quiet || true
    gcloud storage rm -r "$MODELS"
    gcloud artifacts docker images delete "$IMAGE" --project="$PROJECT_ID" --quiet || true
    ;;
*)  echo "unknown step: $1"; exit 1 ;;
esac
