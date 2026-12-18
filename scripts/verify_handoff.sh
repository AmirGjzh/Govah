#!/usr/bin/env bash
# Handoff verification: run the full offline check (tests + build + eval).
# Usage (from repo root): bash scripts/verify_handoff.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PY="$ROOT/.venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi

echo "[1/4] python: $("$PY" --version)"
echo "[2/4] pytest"
(cd govah && "$PY" -m pytest -q)

echo "[3/4] build (offline pipeline)"
(cd govah && "$PY" -m govah.cli.main build > /tmp/govah_build_verify.log)
tail -n 5 /tmp/govah_build_verify.log || true

echo "[4/4] eval (held-out test)"
(cd govah && "$PY" eval/run_eval.py > /tmp/govah_eval_verify.log)
tail -n 3 /tmp/govah_eval_verify.log || true

"$PY" - <<'PY'
import json
from pathlib import Path

root = Path.cwd()
r = json.loads((root / "govah" / "eval" / "eval_report.json").read_text(encoding="utf-8"))
t = r["review_sentence_eval"]["test"]
mode = "ml_pure" if t.get("ml_pure") else ("hybrid" if t.get("hybrid") else "heuristic")
m = t[mode]
print(
    "OK | mode={} | test n={} | {} aspect micro-F1={} | polarity weighted-F1={} | llm_used={}".format(
        r["mode"],
        t["n_units"],
        mode,
        m["aspect"]["micro_f1"],
        m["polarity"]["weighted_f1"],
        r["pipeline_sanity"].get("llm_used"),
    )
)
if r["mode"] != "offline_ml":
    raise SystemExit("expected offline_ml mode (models missing?)")
if r["pipeline_sanity"].get("llm_used"):
    raise SystemExit("LLM must not be used in offline verification")
PY

echo "verify_handoff: PASS"
