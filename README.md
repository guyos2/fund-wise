# גמלע Wise

כל החסכונות שלך, מכל החברות, במסך אחד: קרן השתלמות, קופת גמל, גמל להשקעה (כולל חיסכון
לכל ילד) וקרן פנסיה. כל קופה מושווית מול קבוצת ההשוואה שלה: קופות מאותו סוג ומאותו מסלול
השקעה אצל כל החברות.

עמוד הבית: https://guyos2.github.io/fund-wise/

> ⚠️ הכלי מציג נתונים ציבוריים של רשות שוק ההון לצורכי מידע בלבד. הוא **אינו ייעוץ
> השקעות** ואינו תחליף לייעוץ פנסיוני מורשה.

## איך זה עובד

- מוסיפים לתיק את הקופות שלך מתוך קטלוג חי של כל הקופות בשוק.
- הדשבורד מציג תשואות לפי טווחי זמן שבוחרים (חודש, 4 חודשים, מתחילת השנה, שנה, שנתיים,
  3 שנים, 5 שנים; ברירת המחדל: חודש, שנה, שנתיים, 5 שנים).
- כל קופה מסומנת כמובילה, בממוצע או בפיגור, לפי הפער מממוצע הקטגוריה ב-12 החודשים האחרונים.
- לכל קופה אפשר לפתוח השוואה מלאה מול המתחרים וניתוח מעמיק (תשואה מאז הצטרפות, win-rate חודשי).

## התקנה (בפקודה אחת)

נדרש Python. אם הוא לא מותקן במחשב, ההתקנה מורידה עותק פרטי באופן אוטומטי. לא נדרשת סיסמת מנהל.

**Mac / Linux** (ב-Terminal):

```bash
curl -fsSL https://raw.githubusercontent.com/guyos2/fund-wise/main/docs/install.sh | bash
```

**Windows** (ב-PowerShell):

```powershell
irm https://raw.githubusercontent.com/guyos2/fund-wise/main/docs/install.ps1 | iex
```

ההתקנה:

1. משתמשת ב-[uv](https://docs.astral.sh/uv) כדי להשיג Python. אם uv חסר, הוא מותקן בתיקיית
   המשתמש. אם יש במחשב Python מתאים (3.10 ומעלה) משתמשים בו, ואם אין, uv מוריד עותק פרטי.
   Node לא נדרש: הממשק מגיע בנוי מראש.
2. מורידה את הגרסה האחרונה (`gemelwise.zip` מה-[Release](https://github.com/guyos2/fund-wise/releases/latest)
   האחרון) ומתקינה את התלויות בסביבה פרטית.
3. יוצרת קיצור דרך בשם `GemelWise`: בתיקיית היישומים ב-Mac, בשולחן העבודה ובתפריט התחל
   ב-Windows, ובתפריט היישומים ב-Linux.
4. מפעילה את האפליקציה ופותחת אותה בדפדפן (`http://127.0.0.1:8765`).

**עדכון:** מריצים את אותה פקודה שוב. כשיש גרסה חדשה מופיע "גרסה חדשה" ליד שם האפליקציה,
ולחיצה מציגה מה השתנה ואת הפקודה. לשם כך האפליקציה בודקת פעם ביום ב-GitHub
מה הגרסה האחרונה, בלי לשלוח מידע על התיק.

**איפה הדברים נמצאים:**

| מערכת | תיקייה |
|-------|--------|
| Mac | `~/Library/Application Support/GemelWise` |
| Windows | `%LOCALAPPDATA%\GemelWise` |
| Linux | `~/.local/share/gemelwise` |

בתיקייה: `funds.db` (התיק שלך, SQLite), `server.log`, ותת-תיקייה `app` עם קוד האפליקציה.
עדכון מחליף רק את `app`, כך שהתיק נשמר. לגיבוי מעתיקים את `funds.db`.

**הסרה:** מוחקים את התיקייה שלמעלה ואת קיצור הדרך (`~/Applications/GemelWise.app` ב-Mac,
`GemelWise.lnk` בשולחן העבודה ובתפריט התחל ב-Windows).
אם השרת רץ, קודם עוצרים אותו: `python start.py stop` מתוך תיקיית `app` (עם ה-Python של
`app/.venv`), או פשוט מפעילים מחדש את המחשב.

במצב הזה:

- **אין התחברות.** האפליקציה מיועדת למשתמש יחיד על המחשב שלו, והשרת מאזין רק ל-`127.0.0.1`
  ודוחה בקשות שמגיעות מאתרים אחרים בדפדפן.
- **נתוני הקרנות נמשכים חי מ-data.gov.il.** אין צורך במפתח. הטעינה הראשונה של קבוצת
  השוואה גדולה יכולה לקחת כמה שניות, ואחר כך היא נשמרת בזיכרון. כפתור "רענון" מושך מחדש.

## פיתוח (הרצה מהקוד)

דרישות: **Python 3.12+** ו-**Node.js 20+**.

```bash
git clone https://github.com/guyos2/fund-wise.git
cd fund-wise

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm install)

./run.sh
```

נפתח ב-http://localhost:5173 (Vite עם hot reload). ב-Windows: הפעל בנפרד
`.venv\Scripts\python -m uvicorn backend.main:app --port 8000` ו-`cd frontend && npm run dev`.
בהרצה מהקוד התיק נשמר ב-`funds.db` בתיקיית הפרויקט (לשינוי: `FUNDS_DB_PATH`).

לבניית חבילת ההתקנה מקומית: `python tools/build_package.py` (נוצר `build/gemelwise.zip`).
לבדיקת סקריפט ההתקנה מול החבילה המקומית:
`GEMELWISE_ZIP_URL=$PWD/build/gemelwise.zip bash docs/install.sh`.

## שחרור גרסה

העלאה ל-`main` מריצה בדיקות בלבד. המשתמשים מקבלים גרסה רק כשמפרסמים תג `vX.Y.Z`
(תיקון: `1.0.1`, יכולת חדשה: `1.1.0`, שינוי ששובר משהו קיים: `2.0.0`):

```bash
git tag -a v1.1.0 -m "- מה השתנה, שורה לכל שינוי"
git push origin v1.1.0
```

`.github/workflows/release.yml` בודק, בונה את חבילת ההתקנה ומפרסם Release. הטקסט של התג הוא
תיאור הגרסה, והוא מוצג למשתמשים בהודעה "גרסה חדשה". אפשר גם ליצור Release עם תג חדש באתר
GitHub; במקרה כזה ההתקנה לא זמינה במשך כמה דקות, עד שהחבילה נבנית ומצורפת.

## גרסת הענן (חשבון אונליין)

אותו קוד רץ גם כאתר עם התחברות: Vercel לאתר, Supabase לחשבונות ולנתונים. ההקמה מוסברת
ב-[SUPABASE_SETUP.md](SUPABASE_SETUP.md). בהתקנה המקומית שום דבר מזה לא פעיל.

## מקור הנתונים

- **data.gov.il**: CKAN API חינמי של רשות שוק ההון, ביטוח וחיסכון.
- Datasets: `gemelnet` (גמל/השתלמות/פיצויים) ו-`pensia-net` (פנסיה).
- **תדירות:** פעם בחודש. הרשות מפרסמת את תשואות החודש כ-2–3 שבועות אחרי סיומו.

## בדיקות

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
./test.sh          # מהיר, אופליין: backend (pytest) + frontend (Vitest)
./test.sh --live   # בדיקות מול ה-API החי
```

## מבנה

| נתיב | תפקיד |
|------|-------|
| `frontend/` | ה-UI (React + Vite + Tailwind) |
| `backend/main.py` | ה-API (FastAPI): רשימת מעקב, חיפוש, קבוצות השוואה, ניתוח מעמיק |
| `cma_api.py` | client ל-CKAN של data.gov.il: קטלוג קרנות ותשואות |
| `datasource.py` | בחירת מקור הנתונים: `live` (data.gov.il) או `snapshot` (Supabase) |
| `fund_search.py` | חיפוש קופות להוספה: התאמה לפי מילים, חברות ומסלולים מרכזיים קודם |
| `updates.py` | בדיקה אם פורסמה גרסה חדשה, והודעה בממשק |
| `tracks.py` | מסלול ההשקעה של כל קופה (לפי גמל-נט / פנסיה-נט), שקובע מול מי משווים |
| `peer_ranking.py`, `returns.py` | הגדרת קבוצת השוואה, דירוג וחישובי תשואה |
| `storage/` | שכבת אחסון: `local_store` (SQLite) ו-`supabase_store` |
| `config.py` | מזהי ה-datasets, סוגי מוצר, ובחירת מצב אחסון/אימות |
| `start.py` | מפעיל ההתקנה המקומית: שרת אחד שמגיש API וממשק, ופותח דפדפן |
| `docs/` | עמוד הנחיתה וסקריפטי ההתקנה (`install.sh`, `install.ps1`) |
| `tools/` | בניית חבילת ההתקנה (`build_package.py`) והאייקונים |
| `app.py` | גרסת Streamlit הישנה (legacy, `requirements-streamlit.txt`) |
