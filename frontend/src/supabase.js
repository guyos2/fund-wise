import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;

// מצב אימות — זהה ללוגיקה ב-backend (config.AUTH_MODE):
// "local" (ברירת מחדל כשאין VITE_SUPABASE_URL) = משתמש יחיד בלי התחברות ובלי Supabase.
// "supabase" = התחברות Google / OTP.
export const AUTH_MODE = (import.meta.env.VITE_AUTH_MODE || (url ? 'supabase' : 'local')).toLowerCase();
export const LOCAL_MODE = AUTH_MODE === 'local';

// התחברות עם קוד למייל דורשת ספק מיילים (SMTP) ב-Supabase, ולכן כבויה כברירת מחדל.
export const EMAIL_LOGIN = import.meta.env.VITE_EMAIL_LOGIN === 'true';

// PKCE flow: ה-OAuth חוזר עם ?code= (במקום #access_token), ו-supabase-js מחליף אותו
// ל-session בקריאה אחת (exchangeCodeForSession) שמחזירה גם את המשתמש — ובכך נמנעת
// הקריאה הנפרדת ל-/auth/v1/user שמחזירה 401 בזרימת implicit. זו גם הזרימה המומלצת ל-SPA.
// במצב local אין client בכלל (null).
export const supabase = LOCAL_MODE
  ? null
  : createClient(url, import.meta.env.VITE_SUPABASE_ANON_KEY, { auth: { flowType: 'pkce' } });
