#!/usr/bin/env bash
# מריץ את ה-backend (FastAPI) ואת ה-frontend (Vite) יחד. עצירה: Ctrl+C.
set -e
cd "$(dirname "$0")"

echo "▶ מפעיל backend (FastAPI) על :8000 ..."
.venv/bin/python -m uvicorn backend.main:app --port 8000 &
BACK=$!

echo "▶ מפעיל frontend (Vite) על :5173 ..."
( cd frontend && npm run dev ) &
FRONT=$!

trap "echo '⏹ עוצר...'; kill $BACK $FRONT 2>/dev/null" INT TERM
echo "✅ פתוח בדפדפן: http://localhost:5173"
wait
