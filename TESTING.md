# תוכנית הבדיקות (Test Plan) — מסמך חי

> **כלל הזהב:** כל פיצ'ר חדש מעדכן את המסמך הזה. לפני שכותבים קוד — ממלאים את
> [צ'קליסט הפיצ'ר](#צקליסט-פיצר-חדש-ממלאים-לפני-שכותבים-קוד), כותבים את הבדיקה
> שנכשלת (אדום), מממשים (ירוק), ומוסיפים את הבדיקה ל[מטריצה](#מטריצת-כיסוי--מה-מכסה-כל-מודול).

## איך מריצים

```bash
./test.sh          # מהיר: backend (unit+integration) + frontend (Vitest), אופליין. בכל שינוי וב-CI.
./test.sh --live   # רשת/חוזה: data.gov.il + Supabase. לפני deploy / שבועי.
./test.sh --all    # הכל.
pytest tests/test_returns.py -q        # קובץ backend בודד
pytest -k watchlist                    # בדיקת backend לפי שם
cd frontend && npm test                # רק frontend (Vitest)
cd frontend && npm run test:watch      # frontend במצב watch
```

## השכבות — מה רץ מתי

| שכבה | מה | רשת? | מתי רצה |
|------|-----|------|---------|
| **1 · Unit (backend)** | חישובים/לוגיקה טהורים (`returns`, `peer_ranking`, `datasource` מיפוי, `harbituach`) | לא | **כל שינוי** |
| **1 · Unit (frontend)** | לוגיקה טהורה ב-`frontend/src/logic.js` (Vitest) | לא | **כל שינוי frontend** |
| **2 · Integration** | endpoints דרך `TestClient` + fakes (`test_api`) | לא | **כל שינוי backend** |
| **3 · Live/Contract** | `cma_api` חי + זהות snapshot (`test_snapshot_parity`) — מסומנות `@live` | כן | לפני deploy / שבועי |
| **4 · E2E/חזותי** | headless screenshots | כן | שינויי UI |

שכבות 1+2 = **הסוויטה המהירה** (ברירת המחדל של `./test.sh` ושל שער ה-CI). שכבה 3
מודרת ב-`pytest.ini` (`-m "not live"`) כי היא איטית/שבירה.

## הכלל: איזו בדיקה לאיזה פיצ'ר

| סוג הפיצ'ר | פרוגרסיה (בדיקה חדשה) | רגרסיה (מה שרץ אוטומטית) |
|-----------|----------------------|--------------------------|
| לוגיקה/חישוב טהור (backend) | unit חדש בשכבה 1 | כל שכבה 1 |
| endpoint חדש / שינוי זרימה | integration ב-`test_api` | שכבות 1+2 |
| שינוי מקור-נתונים / סכמה | בדיקת חוזה בשכבה 3 | 1+2 (+3 לפני deploy) |
| לוגיקת frontend | **חילוץ ל-`logic.js` + Vitest ב-`logic.test.js`** | כל ה-Vitest |
| UI קוסמטי בלבד (עיצוב/טקסט) | אין | מריצים את הסוויטה המהירה בכל זאת (בחינם) |

> **לוגיקת frontend נבדקת רק כשהיא טהורה.** לכן מחלצים חישוב/סינון/סיווג מתוך
> `App.jsx` ל-`frontend/src/logic.js` (בלי React), ובודקים אותו ב-`logic.test.js`.
> JSX/רכיבים ויזואליים → שכבה 4 (screenshot), לא Vitest.

**גם "פיצ'ר שצריך רק unit של עצמו" מריץ את כל הסוויטה המהירה** — היא בחינם ומהווה גייט רגרסיה.

---

## צ'קליסט פיצ'ר חדש (ממלאים *לפני* שכותבים קוד)

מעתיקים את הבלוק, ממלאים, ומדביקים ב-PR / בהודעת הקומיט:

```
### Test plan: <שם הפיצ'ר>
- מה הפיצ'ר משנה (מודולים/קבצים): ...
- סוג (לפי הטבלה למעלה): ...
- בדיקות חדשות (פרוגרסיה):
  - [ ] tests/<file>::<test>  — מה הוא מאמת
- סיכון רגרסיה — אילו בדיקות קיימות חייבות להישאר ירוקות: ...
- שכבה שתרוץ: [ ] מהיר  [ ] +live לפני deploy  [ ] +screenshot
- עדכנתי את מטריצת הכיסוי ב-TESTING.md: [ ]
```

---

## מטריצת כיסוי — מה מכסה כל מודול

| מודול / פיצ'ר | קובץ הבדיקה | שכבה | מכסה |
|---------------|-------------|------|------|
| חישובי תשואה (אינדקס, טריילינג, מאז-הצטרפות) | `test_returns.py` | 1 | compounding, מיון, חלון חסר, חודש ריק=0 |
| חיפוש קופות להוספה | `test_fund_search.py` | 1 | סדר מילים, נרמול, חברות ומסלולים מרכזיים קודם, limit |
| רענון נתוני הענן (`snapshot_build.py`) | `test_snapshot_build.py` | 1 | השלמת חודשים חסרים, תיקונים בדיעבד, עצירה כשחודש ריק |
| מחיקת חשבון ובידוד בין משתמשים | `test_accounts.py` | 2 | רק החשבון של המחובר, משתמש אחר לא רואה ולא משנה, חסום במקומי |
| הודעה על גרסה חדשה | `test_updates.py` | 1 | השוואת גרסאות, מטמון, כישלון רשת, כבוי בענן |
| סיווג מסלולים | `test_tracks.py` | 1 | מסלולי פנסיה מהשם, איחוד רישומים כפולים בגמל, הפרדה בין מסלולים |
| דירוג / peer group / דגל ביצועים | `test_peer_ranking.py` | 1 | בידוד לפי peer_key, מקום, אחוזון, צבעים |
| ייבוא הר-הביטוח | `test_harbituach_import.py` | 1 | כותרת דינמית, סיווג, התאמת חברה, bulk |
| מיפוי snapshot (CKAN↔עמודות) | `test_datasource.py` | 1 | FIELD_MAP שלם, round-trip, הזנה ל-to_quote |
| סיווג tiles צד-שרת (`kpi.py`) | `test_kpi.py` | 1 | ספי ±1%, חסר-נתונים, ספירות — **משקף את `logic.test.js`** |
| תזכורת חודשית — אצווה + מייל (`reminders.py`) | `test_reminders.py` | 1 | `is_due`, `select_batch` (תקרה/סדר/tiebreak), subject+HTML |
| `/api/meta` (ציבורי) | `test_api.py` | 2 | 200, period |
| `/api/watchlist` + אימות | `test_api.py` | 2 | 401 בלי טוקן, catAvgYtd, peerCount, sinceJoin |
| `/api/category` | `test_api.py` | 2 | focused+peers, מיון, sinceJoin למתחרים, 404 |
| `/api/deepdive` | `test_api.py` | 2 | win-rate, monthlyHistory, exposures |
| `/api/search` | `test_api.py` | 2 | רשימה, סינון לפי type |
| `/api/email-prefs` + `/unsubscribe` | `test_api.py` | 2 | 401 בלי טוקן, GET/PUT העדפה, הסרה לפי token (תקף/לא-תקף/one-click) |
| לוגיקת frontend (סטטוס/KPI/סינון) | `frontend/src/logic.test.js` | 1 (Vitest) | `fundStatus` (ספים/גבולות), `computeKpiStats`, `filterWatchlist` (קוד/שם/כינוי/סוג/סטטוס) |
| מקור נתונים live | `test_cma_api.py` | 3 `@live` | datasets חיים מחזירים נתונים תקינים |
| זהות live↔snapshot | `test_snapshot_parity.py` | 3 `@live` | ספירות + היסטוריה byte-identical |

### פערים ידועים (מועמדים לבדיקות עתידיות)
- `storage/supabase_store.py` — נבדק בעקיפין דרך `@live` בלבד.
- עריכה/הסרה/שינוי-שם (`PATCH`/`DELETE` watchlist) — אין integration ייעודי עדיין.

---

## CI

`.github/workflows/tests.yml` מריץ שני jobs על כל push/PR — `backend` (pytest מהיר) ו-`frontend`
(Vitest) — בלי רשת, בלי secrets. אדום חוסם. workflows נפרדים (עם secrets, לא חוסמים מיזוג):
`snapshot.yml` — רענון ה-snapshot השבועי; `reminders.yml` — שליחת התזכורת החודשית היומית (≤100/יום).
