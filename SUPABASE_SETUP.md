# גרסת הענן: הקמה ותפעול

אותו קוד רץ בשני מצבים. בלי משתני הסביבה שכאן הוא רץ מקומית, בלי חשבון.

| רכיב | תפקיד |
|---|---|
| Supabase | חשבונות, תיקים ועותק של נתוני הקרנות |
| Vercel | האתר וה-API |
| GitHub Actions | רענון נתונים, פעם ביום |
| Resend | שליחת קישורי כניסה במייל (אופציונלי) |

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
   זה הקישור עובד רק בדפדפן שבו ביקשו אותו, ולא כשפותחים את המייל בטלפון. הכותרת (Subject) בשתיהן:
   `קישור הכניסה שלך לגמלע Wise`.
4. ב-**Authentication → Rate Limits** מעלים את מספר המיילים בשעה לפי הצורך. ברירת המחדל עם SMTP היא 30.
5. ב-Vercel: `VITE_EMAIL_LOGIN` = `true`, ופריסה מחדש. בתצוגה מקדימה האפשרות מוצגת תמיד.

## 5. מפתח אישי לאייג׳נט
"חיבור אייג׳נט" בראש המסך יוצר מפתח שמאפשר לאייג׳נט לנהל את התיק דרך ה-API, בלי דפדפן. אין מה להגדיר
מעבר לטבלה `agent_keys` שב-`schema.sql`. מפתח אחד לכל משתמש, בתוקף לשנה, ונשמר ממנו רק hash.
לביטול של מפתח מסוים מהצד של המפעיל מוחקים את השורה שלו מהטבלה. ההוראות לאייג׳נט: `frontend/public/llms.txt`.

## 6. הודעות במייל
אחרי שיש בתיק שתי קופות האפליקציה שואלת פעם אחת אם לשלוח תזכורות וגם תוכן שיווקי. הבחירה נשמרת
בטבלה `email_prefs`, ובתחתית המסך אפשר לבטל כל אחד מהם בנפרד. השליחה עצמה עוד לא קיימת. כשמוסיפים אותה:
- שולחים רק למי שהעמודה המתאימה אצלו `true`. תוכן שיווקי רק לפי `marketing`.
- בכל מייל: קישור ל-`/unsubscribe?token=<unsubscribe_token>`, והכותרות `List-Unsubscribe` (עם
  `/api/unsubscribe?token=...`) ו-`List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
- במייל שיווקי, לפי סעיף 30א לחוק התקשורת: המילה "פרסומת" בתחילת הכותרת, ושם, כתובת ופרטי קשר של השולח.
- צריך דומיין מאומת ב-Resend, כמו בסעיף 4.

## 7. פתיחה לציבור
- עמוד הבית של הענן הוא אותו קובץ, `docs/index.html`; האפליקציה עצמה ב-`/app`.
- ממלאים את `CLOUD_URL` ב-`docs/index.html`, ואז מופיע גם ב-GitHub Pages הקישור לחשבון אונליין.
- עוברים על `frontend/src/Privacy.jsx` עם עורך דין.
