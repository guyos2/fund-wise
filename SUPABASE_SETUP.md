# גרסת הענן: הקמה ותפעול

אותו קוד רץ בשני מצבים. בלי משתני הסביבה שכאן הוא רץ מקומית, בלי חשבון.

| רכיב | תפקיד |
|---|---|
| Supabase | חשבונות, תיקים ועותק של נתוני הקרנות |
| Vercel | האתר וה-API |
| GitHub Actions | רענון נתונים, פעם ביום |
| Resend | שליחת קישורי כניסה במייל (אופציונלי) |
| PostHog | מדידת שימוש (אופציונלי) |

## 1. Supabase
1. ב-**SQL Editor** מריצים את שני קובצי ה-SQL שבתיקיית `supabase/`. אפשר להריץ
   אותם שוב בלי לפגוע בנתונים. כשגרסה חדשה מוסיפה טבלה, מריצים לפני שפורסים אותה.
2. **Authentication → Providers → Google**: מפעילים, ומדביקים Client ID ו-Secret מ-Google Cloud
   (Credentials → OAuth client ID → Web application). ה-Callback URL ש-Supabase מציג נכנס שם
   ל-Authorized redirect URIs.
3. ב-Google Cloud, במסך ההסכמה של OAuth, האפליקציה צריכה להיות **In production**. במצב Testing
   רק משתמשי בדיקה יכולים להתחבר. כתובת מדיניות הפרטיות: `https://<האתר>/privacy`.
4. **Authentication → URL Configuration**: כתובת האתר ב-Site URL וב-Redirect URLs.

## 2. Vercel
מחברים את הריפו לפרויקט ומגדירים ל-Production:

| משתנה | ערך |
|---|---|
| `SUPABASE_URL`, `VITE_SUPABASE_URL` | כתובת הפרויקט |
| `SUPABASE_SERVICE_ROLE_KEY` | מפתח סודי, לשרת בלבד |
| `VITE_SUPABASE_ANON_KEY` | המפתח הציבורי |
| `STORAGE_BACKEND` | `supabase` |
| `DATA_SOURCE` | `snapshot` |
| `VITE_CONTACT_EMAIL` | כתובת לפניות, מוצגת במדיניות הפרטיות |
| `VITE_EMAIL_LOGIN` | `true`, רק אחרי סעיף 4 |
| `VITE_POSTHOG_KEY` | מפתח הפרויקט (`phc_...`), רק אחרי סעיף 9. ריק = אין מדידה |

משתני `VITE_` נצרבים בבנייה, ולכן אחרי שינוי צריך לפרוס מחדש.

## 3. רענון הנתונים
ב-GitHub, תחת Settings → Secrets and variables → Actions:
- **Secrets**: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
- **Variables**: `CLOUD` = `on`

`snapshot.yml` רץ פעם ביום ומשלים כל חודש שחסר, ועוד חודשיים אחורה לתיקונים בדיעבד. אם
data.gov.il לא זמין, האתר ממשיך להציג את החודש המלא האחרון, הריצה נכשלת ו-GitHub שולח מייל.
השנים שלפני 2024 לא נשמרות ב-Supabase: הן נקראות ישירות מ-data.gov.il, ורק למי שהצטרף לפני כן.
הרצה ידנית: Actions → Refresh fund snapshot → Run workflow.

GitHub מכבה ריצות מתוזמנות בריפו ציבורי אחרי 60 יום בלי פעילות. מפעילים מחדש באותו מסך.

## 4. כניסה עם קישור למייל (אופציונלי)
1. ב-Resend מוסיפים דומיין ומאמתים אותו. בלי דומיין מאומת Resend שולח רק לכתובת של בעל החשבון.
2. ב-Supabase, הגדרות SMTP של Authentication: שרת `smtp.resend.com`, פורט `465`, משתמש `resend`,
   סיסמה: מפתח API של Resend, וכתובת שולח בדומיין המאומת.
3. בתבניות המייל **Magic link** ו-**Confirm signup** מדביקים את `supabase/login_email.html`. בלי
   זה הקישור עובד רק בדפדפן שבו ביקשו אותו, ולא כשפותחים את המייל בטלפון.
4. ב-Vercel: `VITE_EMAIL_LOGIN` = `true`, ופריסה מחדש. בתצוגה מקדימה האפשרות מוצגת תמיד.

## 5. מפתח אישי לאייג׳נט
"חיבור אייג׳נט" בראש המסך יוצר מפתח שמאפשר לאייג׳נט לנהל את התיק דרך ה-API, בלי דפדפן. אין מה להגדיר
מעבר לטבלה `agent_keys` שב-`schema.sql`. מפתח אחד לכל משתמש, בתוקף לשנה, ונשמר ממנו רק hash.
לביטול של מפתח מסוים מהצד של המפעיל מוחקים את השורה שלו מהטבלה. ההוראות לאייג׳נט: `frontend/public/llms.txt`.

## 6. הודעות במייל
אחרי שיש בתיק שתי קופות האפליקציה שואלת פעם אחת אם לשלוח תזכורות וגם תוכן שיווקי. הבחירה נשמרת
בטבלה `email_prefs`, וב"החשבון שלי" אפשר לבטל כל אחד מהם בנפרד. השליחה עצמה עוד לא קיימת. כשמוסיפים אותה:
- שולחים רק למי שהעמודה המתאימה אצלו `true`. תוכן שיווקי רק לפי `marketing`.
- בכל מייל: קישור ל-`/unsubscribe?token=<unsubscribe_token>`, והכותרות `List-Unsubscribe` (עם
  `/api/unsubscribe?token=...`) ו-`List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
- במייל שיווקי, לפי סעיף 30א לחוק התקשורת: המילה "פרסומת" בתחילת הכותרת, ושם, כתובת ופרטי קשר של השולח.
- צריך דומיין מאומת ב-Resend, כמו בסעיף 4.

## 7. הגנות
- **מכסה:** עד 50 קופות למשתמש, נאכף ב-`supabase/schema.sql` וב-`MAX_FUNDS` שב-`backend/main.py`. משנים בשניהם.
- **הגבלת קצב (Vercel):** Firewall → Rules → New Rule. תנאי: Request Path מתחיל ב-`/api/`. פעולה: Rate Limit,
  Fixed Window, 60 שניות, 120 בקשות, לפי IP, ותשובת 429. שומרים ומפרסמים (Publish).
- **`main` (GitHub):** Settings → Rules → Rulesets → New branch ruleset, במצב Active על ה-default branch:
  Restrict deletions, Block force pushes, Require a pull request (0 אישורים), ו-Require status checks עם
  `backend` ו-`frontend`. בלי זה הבדיקות לא חוסמות מיזוג, וסקריפטי ההתקנה מוגשים ישירות מ-`main`.
- **כותרות אבטחה:** ב-`vercel.json`. ה-CSP מתיר רק את הסקריפטים שלנו, ולכן שירות חיצוני חדש (סקריפט, גופן, API)
  מחייב הוספה שם. שינוי בסקריפט שב-`docs/index.html` מחייב hash חדש, ו-`tests/test_security_config.py` נכשל עד שמעדכנים.
  סרגל הכלים של Vercel בתצוגה מקדימה נחסם גם הוא.

## 8. פתיחה לציבור
- עמוד הבית של הענן הוא אותו קובץ, `docs/index.html`; האפליקציה עצמה ב-`/app`.
- ממלאים את `CLOUD_URL` ב-`docs/index.html`, ואז מופיע גם ב-GitHub Pages הקישור לחשבון אונליין.
- עוברים על `frontend/src/Privacy.jsx` עם עורך דין.

## 9. מדידת שימוש (אופציונלי)
1. ב-[eu.posthog.com](https://eu.posthog.com) פותחים פרויקט. חייב להיות באזור EU: לשם שולח הקוד, וזה מה שכתוב במדיניות הפרטיות.
2. בהגדרות הפרויקט מפעילים **Discard client IP data**.
3. מעתיקים את ה-Project API key (ציבורי, מתחיל ב-`phc_`) ל-`VITE_POSTHOG_KEY` ב-Vercel, ל-Production בלבד, ופורסים מחדש.

נשלחות צפיות בדפים וארבעה אירועים:

| אירוע | מתי |
|---|---|
| `signup_completed` | כניסה ראשונה לחשבון חדש |
| `fund_added` | קופה נוספה דרך האתר. `product_type`: `hishtalmut`, `gemel`, `gemel_invest` או `pension` |
| `comparison_opened` | השוואה למתחרים נפתחה ונטענה |
| `agent_key_created` | נוצר מפתח לאייג׳נט (לא בהחלפה) |

באפליקציה (`/app`) נשלחות גם הקלטות מסך, אם מפעילים **Session replay** בהגדרות הפרויקט ב-PostHog. כיבוי שם עוצר אותן בלי פריסה.
- הטקסט, השדות והמאפיינים של הדף מוסתרים בדפדפן לפי `RECORDING` ב-`analytics.js`. ההגדרות האלה גוברות על מה שמסומן ב-PostHog, כולל הודעות קונסול ובקשות רשת.
- במדיניות הפרטיות כתוב שההקלטות נשמרות עד 30 יום. מי שמאריך את זה ב-PostHog צריך לעדכן גם אותה.
- כדאי להגדיר תקרת חיוב ל-Session replay, כי ההקלטות נספרות בנפרד מהאירועים.

פעולות של אייג׳נט דרך ה-API לא נמדדות. הקוד ב-`frontend/src/analytics.js`. שינוי במה שנשלח מחייב עדכון של `Privacy.jsx`.
