#!/bin/sh
# The tag of a base image: a hash of exactly what goes into it. The same inputs
# give the same tag, so a base is built once and reused until one of them
# changes (deploy/Dockerfile.base, deploy/Dockerfile.check-base).
#
#   sh deploy/base_tag.sh main                 # the libraries and the models
#   sh deploy/base_tag.sh check <model sha256>  # the libraries, llama.cpp's build, the judge
#
# Line endings are dropped first, so a checkout with Windows line endings gives
# the tag a Linux one does.
set -eu
case "${1:?main or check}" in
    main)  cat pyproject.toml deploy/Dockerfile.base karimi_normalise/translate.py karimi/embed.py ;;
    check) cat pyproject.toml deploy/Dockerfile.check-base; echo "${2:?the judge model's sha256}" ;;
    *)     echo "main or check, not $1" >&2; exit 1 ;;
esac | tr -d '\r' | sha256sum | cut -c1-16
