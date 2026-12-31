import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;

// מצב אימות — זהה ללוגיקה ב-backend (config.AUTH_MODE):
// "local" (ברירת מחדל כשאין VITE_SUPABASE_URL) = משתמש יחיד בלי התחברות ובלי Supabase.
// "supabase" = התחברות Google / OTP.
export const AUTH_MODE = (import.meta.env.VITE_AUTH_MODE || (url ? 'supabase' : 'local')).toLowerCase();
export const LOCAL_MODE = AUTH_MODE === 'local';

// התחברות עם קישור למייל דורשת ספק מיילים (SMTP) ב-Supabase, ולכן כבויה כברירת מחדל.
export const EMAIL_LOGIN = import.meta.env.VITE_EMAIL_LOGIN === 'true';

// נקרא לפני createClient, שמנקה את הכתובת. Supabase מחזיר שגיאות גם ב-query וגם ב-hash.
const URL_PARAMS = new URLSearchParams(
  window.location.search || window.location.hash.replace(/^#/, ''));

// הטעינה הזו היא חזרה מכניסה, ולא רענון של דף שכבר מחוברים בו.
export const RETURNED_FROM_LOGIN = URL_PARAMS.has('code') || URL_PARAMS.has('token_hash');

// PKCE flow: ה-OAuth חוזר עם ?code= (במקום #access_token), ו-supabase-js מחליף אותו
// ל-session בקריאה אחת (exchangeCodeForSession) שמחזירה גם את המשתמש — ובכך נמנעת
// הקריאה הנפרדת ל-/auth/v1/user שמחזירה 401 בזרימת implicit. זו גם הזרימה המומלצת ל-SPA.
// במצב local אין client בכלל (null).
export const supabase = LOCAL_MODE
  ? null
  : createClient(url, import.meta.env.VITE_SUPABASE_ANON_KEY, { auth: { flowType: 'pkce' } });

// חזרה מקישור כניסה או מ-Google. נקרא פעם אחת בטעינה; מחזיר הודעת שגיאה למשתמש, או null.
async function finishLoginFromUrl(params) {
  const tokenHash = params.get('token_hash');
  const failed = params.get('error');
  let message = null;
  if (tokenHash) {
    // תבנית המייל שלנו (SUPABASE_SETUP.md): עובד גם כשהקישור נפתח בדפדפן או במכשיר אחר.
    const { error } = await supabase.auth.verifyOtp({ token_hash: tokenHash, type: 'email' });
    if (error) message = 'הקישור כבר נוצל או שפג תוקפו. אפשר לבקש קישור חדש.';
  } else if (failed) {
    message = params.get('error_code') === 'otp_expired'
      ? 'הקישור כבר נוצל או שפג תוקפו. אפשר לבקש קישור חדש.'
      : 'הכניסה לא הושלמה. אפשר לנסות שוב.';
  } else if (params.get('code')) {
    // supabase-js מחליף את הקוד בעצמו, ומצליח רק בדפדפן שבו ביקשו את הקישור.
    const { data } = await supabase.auth.getSession();
    if (!data.session) message = 'צריך לפתוח את הקישור באותו דפדפן שבו ביקשת אותו. אפשר לבקש קישור חדש.';
  } else {
    return null;
  }
  window.history.replaceState(null, '', window.location.pathname);
  return message;
}

export const loginFromUrl = LOCAL_MODE
  ? Promise.resolve(null)
  : finishLoginFromUrl(URL_PARAMS);
