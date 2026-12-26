#!/usr/bin/env bash

set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$BACKEND_DIR"

export ENVIRONMENT=development
export ML_PROVIDER=mock
export POSTGRES_DB=edupath

echo "=== EduPath AI Development Setup ==="

for command in uv docker; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "Required command not found: $command" >&2
        exit 1
    fi
done

docker compose version >/dev/null

if [[ ! -f .env ]]; then
    cp .env.example .env
    echo "Created .env from .env.example"
else
    echo "Preserving existing .env"
fi

echo "Installing Python 3.12..."
uv python install 3.12

echo "Installing locked dependencies..."
uv sync --locked

echo "Starting PostgreSQL..."
docker compose \
    --env-file .env \
    -f ../compose.yaml \
    up -d --wait

echo "Applying database migrations..."
uv run alembic upgrade head

echo "Initializing mock ML models..."
uv run python -m app.cli.initialize_models

echo
echo "Development setup completed."
echo "Populate demo data: ./scripts/dev_seed.sh"
echo "Start backend:      ./scripts/dev_run.sh"
