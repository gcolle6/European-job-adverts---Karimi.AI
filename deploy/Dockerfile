# One image for both Cloud Run pieces: the API service (the CMD below) and the
# batch job (`python -m karimi_normalise.job`, set at deploy time).
# Built by Cloud Build in an EU region (deploy/cloudbuild.yaml).
#
# Since 2026-12-09 it starts FROM the base image (deploy/Dockerfile.base): the
# libraries and every model, built once. This file adds what changes with a
# release, the code and the dictionary, so a deploy takes minutes, not twenty.
# The code runs from /app (PYTHONPATH), as it always did: the package was
# installed too, but `python -m` and uvicorn import from the working folder.
#
# ~4 GB with the base: a cold start takes tens of seconds, which is why large
# volumes go through the job, not a request.

ARG BASE
FROM ${BASE}

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app HF_HUB_OFFLINE=1 \
    KARIMI_DICT=/app/dictionary KARIMI_QUALITY=/app/dictionary/quality.json

COPY pyproject.toml ./
COPY karimi ./karimi
COPY karimi_normalise ./karimi_normalise

# The dictionary is not in git (it is made from the adverts): Cloud Build copies
# it from the EU bucket into the build context before this step.
COPY dictionary ./dictionary

CMD ["sh", "-c", "uvicorn karimi_normalise.api:app --host 0.0.0.0 --port ${PORT:-8080} --workers 1"]
