#!/usr/bin/env bash
set -euo pipefail

if [[ ! -w "${ANNOTATION_DATA_DIR:-/var/data}" ]]; then
    echo "The study data directory must be mounted and writable." >&2
    exit 1
fi

exec python -m streamlit run app/app.py \
    --server.address 0.0.0.0 --server.port "${PORT:-8750}" --server.headless true
