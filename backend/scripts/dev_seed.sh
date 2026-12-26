#!/usr/bin/env bash

set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$BACKEND_DIR"

export ENVIRONMENT=development
export ML_PROVIDER=mock
export POSTGRES_DB=edupath

if [[ ! -f .env ]]; then
    echo "Missing .env. Run ./scripts/dev_setup.sh first." >&2
    exit 1
fi

exec uv run python -m app.cli.seed_demo "$@"
