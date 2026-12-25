# גרסת הענן: הקמה ותפעול

אותו קוד רץ בשני מצבים. בלי משתני הסביבה שכאן הוא רץ מקומית, בלי חשבון.

| רכיב | תפקיד |
|---|---|
| Supabase | חשבונות, תיקים ועותק של נתוני הקרנות |
| Vercel | האתר וה-API |
| GitHub Actions | רענון נתונים ותזכורות, פעם ביום |
| Resend | מיילים: קוד התחברות ותזכורת חודשית (אופציונלי) |

## 1. Supabase
1. ב-**SQL Editor** מריצים את שלושת הקבצים שבתיקיית `supabase/`.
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
הרצה ידנית: Actions → Refresh fund snapshot → Run workflow.

GitHub מכבה ריצות מתוזמנות בריפו ציבורי אחרי 60 יום בלי פעילות. מפעילים מחדש באותו מסך.

## 4. מיילים עם Resend (אופציונלי)
1. ב-Resend מוסיפים דומיין ומאמתים אותו. בלי דומיין מאומת Resend שולח רק לכתובת של בעל החשבון.
2. **קוד התחברות**: ב-Supabase, הגדרות SMTP של Authentication: שרת `smtp.resend.com`, פורט `465`,
   משתמש `resend`, סיסמה: מפתח API של Resend. בתבניות המייל **Magic Link** ו-**Confirm signup**
   צריך להופיע `{{ .Token }}`, אחרת נשלח קישור ולא קוד. ואז `VITE_EMAIL_LOGIN=true` ב-Vercel.
3. **תזכורת חודשית**: ב-GitHub, Secret בשם `RESEND_API_KEY`, ו-Variables בשם `REMINDER_FROM`
   (כתובת בדומיין המאומת) ו-`APP_URL` (כתובת האתר). בלי `REMINDER_FROM` לא נשלח כלום.

## 5. פתיחה לציבור
- עמוד הבית של הענן הוא אותו קובץ, `docs/index.html`; האפליקציה עצמה ב-`/app`.
- ממלאים את `CLOUD_URL` ב-`docs/index.html`, ואז מופיע גם ב-GitHub Pages הקישור לחשבון אונליין.
- עוברים על `frontend/src/Privacy.jsx` עם עורך דין.
