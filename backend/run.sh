#!/usr/bin/env bash
# Convenience script: creates a venv (if missing), installs dependencies,
# and starts the API on http://localhost:8000
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q -r requirements.txt
echo "Starting CemGuard AI backend on http://localhost:8000 (docs at /docs)"
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
