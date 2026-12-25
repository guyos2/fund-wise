#!/usr/bin/env bash
# בניית גרסת הענן (Vercel): עמוד הבית הוא docs/index.html, אותו קובץ כמו ב-GitHub Pages,
# והאפליקציה עצמה מוגשת ב-/app (ראו rewrites ב-vercel.json).
set -euo pipefail
cd "$(dirname "$0")/.."
(cd frontend && npm install && npm run build)
mv frontend/dist/index.html frontend/dist/app.html
cp docs/index.html frontend/dist/index.html
