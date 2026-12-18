#!/usr/bin/env bash
# Create .venv and install Govah dependencies (works without `make`).
# Usage (from anywhere): bash scripts/setup.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "python3 not found; set PYTHON=/path/to/python3 and retry" >&2
  exit 1
fi

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "[setup] creating .venv with $("$PY" --version)"
  "$PY" -m venv .venv
fi

echo "[setup] installing dependencies into .venv"
"$ROOT/.venv/bin/python" -m pip install -q --upgrade pip
"$ROOT/.venv/bin/python" -m pip install -q -r "$ROOT/govah/requirements.txt"

echo "[setup] done. Activate with: source .venv/bin/activate"
"$ROOT/.venv/bin/python" -c "import sklearn, joblib, fastapi, typer, pytest; print('imports ok')"
