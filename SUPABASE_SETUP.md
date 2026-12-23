# הקמת אימות (Supabase) — צ'קליסט חד-פעמי

כל השלבים כאן הם בחשבון שלך (רק אתה יכול). בסוף תמלא 4 ערכים בקבצי `.env`, ואני אחבר ואוודא את הקוד.

## 1. יצירת פרויקט
1. היכנס ל-https://supabase.com → **New project** (חינם). בחר שם וסיסמת DB.
2. אחרי שנוצר: **Project Settings → API**. העתק:
   - **Project URL** → `SUPABASE_URL` + `VITE_SUPABASE_URL`
   - **anon public** key → `VITE_SUPABASE_ANON_KEY`
   - **service_role** key (סודי!) → `SUPABASE_SERVICE_ROLE_KEY`
   - **JWT Secret** (תחת JWT Settings) → `SUPABASE_JWT_SECRET`

## 2. הפעלת התחברות עם Google
1. **Authentication → Providers → Google → Enable**.
2. Supabase יציג **Callback URL** (למשל `https://xxxx.supabase.co/auth/v1/callback`) — העתק אותו.
3. ב-Google Cloud Console (https://console.cloud.google.com):
   - **APIs & Services → OAuth consent screen** → הגדר (External, שם אפליקציה, מייל).
   - **Credentials → Create Credentials → OAuth client ID → Web application**.
   - תחת **Authorized redirect URIs** הדבק את ה-Callback URL מ-Supabase.
   - העתק את **Client ID** + **Client Secret** → הדבק אותם בחזרה ב-Supabase (Google provider) → Save.

## 3. הפעלת מייל + OTP
- **Authentication → Providers → Email** — מופעל כברירת מחדל. זה תומך ב-OTP (קוד חד-פעמי) דרך `signInWithOtp`.
- (ברירת המחדל: Supabase שולח את המיילים. לנפח גבוה מגדירים SMTP משלך, אבל להתחלה זה מספיק.)

## 4. יצירת הטבלה + RLS
- **SQL Editor** → הדבק את התוכן של [`supabase/schema.sql`](supabase/schema.sql) → **Run**.
- זה יוצר את `user_products` עם Row-Level Security (כל משתמש רק את השורות שלו).

## 5. מילוי ה-.env
- `backend/.env` ← לפי `backend/.env.example` (URL + service_role + JWT secret + `STORAGE_BACKEND=supabase`).
- `frontend/.env` ← לפי `frontend/.env.example` (URL + anon key).

## אחרי זה
תגיד לי "סיימתי" (או תדביק את 4 הערכים), ואני:
- אוסיף התחברות ב-frontend (כפתור Google + מסך OTP) ו-gating של האפליקציה מאחורי login.
- אאמת JWT ב-backend ואחליף את `_default_user()` במשתמש המחובר.
- אממש את `storage/supabase_store.py` מול הטבלה.
- אעביר את 14 הקופות הקיימות שלך לחשבון שלך (מיגרציה חד-פעמית).
- אריץ ואוודא מקצה לקצה (Google + OTP + בידוד נתונים).
