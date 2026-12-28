import { listFromHash } from './logic';

// רשימה שהגיעה בקישור מחכה כאן עד שהמשתמש מחובר. sessionStorage שורד את הכניסה עם Google,
// ונמחק כשהכרטיסייה נסגרת. קישור כניסה במייל נפתח בכרטיסייה חדשה, ושם צריך לפתוח את הקישור שוב.
const KEY = 'funds.pendingList';
let pending = null; // כש-sessionStorage חסום

// קורא את הקישור ומנקה אותו מהכתובת, כדי שרענון לא יציע את אותה רשימה שוב.
export function keepListFromUrl() {
  const text = listFromHash(window.location.hash);
  if (!text) return false;
  window.history.replaceState(null, '', window.location.pathname + window.location.search);
  pending = text;
  try { sessionStorage.setItem(KEY, text); } catch { /* נשארת בזיכרון */ }
  return true;
}

const read = () => { try { return sessionStorage.getItem(KEY) || pending; } catch { return pending; } };

export const hasPendingList = () => Boolean(read());

export function takePendingList() {
  const text = read();
  pending = null;
  try { sessionStorage.removeItem(KEY); } catch { /* לא נשמר שם */ }
  return text;
}
