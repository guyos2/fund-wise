#!/usr/bin/env bash
# בניית גרסת הענן (Vercel): עמוד הבית הוא docs/index.html, אותו קובץ כמו ב-GitHub Pages,
# והאפליקציה עצמה מוגשת ב-/app (ראו rewrites ב-vercel.json).
set -euo pipefail
cd "$(dirname "$0")/.."
# בתצוגה מקדימה הכניסה עם מייל מוצגת תמיד, כדי שאפשר יהיה לבדוק אותה לפני שמדליקים באתר.
if [ "${VERCEL_ENV:-}" = preview ]; then export VITE_EMAIL_LOGIN=true; fi
(cd frontend && npm ci && npm run build && node prerender.mjs)
mv frontend/dist/index.html frontend/dist/app.html
# הקישורים לחשבון אונליין מוסתרים ב-docs/index.html בשביל GitHub Pages. כאן הם גלויים מיד, גם בלי JavaScript.
sed -e 's/ data-cloud hidden>/ data-cloud>/' -e '/class="tabs"/s/ hidden>/>/' docs/index.html > frontend/dist/index.html
if grep -q 'data-cloud hidden' frontend/dist/index.html; then echo "build_cloud: נשאר קישור מוסתר" >&2; exit 1; fi
# מדידת שימוש בעמוד הבית, רק אם הוגדרה. ב-GitHub Pages אין מדידה.
if [ -n "${VITE_POSTHOG_KEY:-}" ]; then
  home_js=$(node -p "require('./frontend/dist/.vite/manifest.json')['src/home.js'].file")
  sed -i.bak "s#</head>#<script type=\"module\" src=\"/$home_js\"></script></head>#" frontend/dist/index.html
  rm -r frontend/dist/index.html.bak frontend/dist/.vite
  grep -q "$home_js" frontend/dist/index.html || { echo "build_cloud: המדידה לא נוספה לעמוד הבית" >&2; exit 1; }
fi
