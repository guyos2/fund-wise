#!/usr/bin/env bash
# סוויטת הבדיקות של הפרויקט.
#   ./test.sh          — מהיר: backend (unit+integration, אופליין) + frontend (Vitest). בכל שינוי וב-CI.
#   ./test.sh --live   — רק בדיקות הרשת/חוזה (data.gov.il, Supabase). לפני deploy.
#   ./test.sh --all    — הכל (מהיר + live).
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python

run_frontend() {
  if [ -d frontend/node_modules ]; then
    echo "▶ frontend (Vitest)"; (cd frontend && npm test --silent)
  else
    echo "⚠ frontend/node_modules חסר — דלג על Vitest (הרץ: cd frontend && npm install)"
  fi
}

case "${1:-fast}" in
  --live) echo "▶ live/contract tests (network)"; $PY -m pytest -m "live" "${@:2}" ;;
  --all)  echo "▶ backend (all)"; $PY -m pytest -m "" "${@:2}"; run_frontend ;;
  *)      echo "▶ backend (unit + integration)"; $PY -m pytest "$@"; run_frontend ;;
esac
