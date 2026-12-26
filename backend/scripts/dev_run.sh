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

HOST="${BACKEND_HOST:-127.0.0.1}"
PORT="${BACKEND_PORT:-8001}"

echo "Starting EduPath AI backend..."
echo "API: http://${HOST}:${PORT}/api/v1"
echo "Swagger UI: http://${HOST}:${PORT}/docs"

exec uv run uvicorn app.main:app \
    --host "$HOST" \
    --port "$PORT" \
    --reload
