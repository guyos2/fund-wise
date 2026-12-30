// שכבת גישה ל-backend (FastAPI). ה-dev server מפרוקסי /api אל localhost:8000.
import { supabase } from './supabase';

const j = async (url, opts = {}) => {
  // במצב local אין supabase client ואין טוקן — ה-backend לא דורש אימות.
  const token = supabase ? (await supabase.auth.getSession()).data.session?.access_token : null;
  const headers = { ...(opts.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const r = await fetch(url, { ...opts, headers });
  if (!r.ok) throw Object.assign(new Error(`${r.status} ${url}`), { status: r.status });
  return r.json();
};

export const api = {
  meta: () => j('/api/meta'),
  // התקנה מקומית: הגרסה המותקנת, ו-update אם פורסמה חדשה ממנה (אחרת null).
  updateInfo: () => j('/api/update'),
  // מצב local: מנקה את זיכרון הנתונים בשרת ומושך מחדש מ-data.gov.il. מחזיר meta מעודכן.
  refresh: () => j('/api/refresh', { method: 'POST' }),
  watchlist: () => j('/api/watchlist'),
  category: (dataset, fundId) => j(`/api/category/${dataset}/${fundId}`),
  deepDive: (dataset, fundId) => j(`/api/deepdive/${dataset}/${fundId}`),
  search: (q, type) =>
    j(`/api/search?q=${encodeURIComponent(q)}&type=${encodeURIComponent(type)}&limit=60`),
  addFund: (dataset, fundId, nickname) =>
    j('/api/watchlist', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dataset, fund_id: fundId, nickname }),
    }),
  // 404: הקופה כבר הוסרה (למשל בכרטיסייה אחרת), וזה מה שהמשתמש ביקש.
  removeFund: (dataset, fundId) =>
    j(`/api/watchlist/${dataset}/${fundId}`, { method: 'DELETE' })
      .catch((e) => { if (e.status !== 404) throw e; }),
  renameFund: (dataset, fundId, nickname) =>
    j(`/api/watchlist/${dataset}/${fundId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nickname }),
    }),
  setJoinDate: (dataset, fundId, joinDate) =>
    j(`/api/watchlist/${dataset}/${fundId}/joindate`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ join_date: joinDate }),
    }),
  // המפתח האישי של אייג׳נט. המפתח עצמו חוזר רק מהיצירה, ואחר כך רק התאריכים שלו (או null).
  agentKey: () => j('/api/agent-key'),
  createAgentKey: () => j('/api/agent-key', { method: 'POST' }),
  deleteAgentKey: () => j('/api/agent-key', { method: 'DELETE' }),
  // הסכמה להודעות במייל: {reminders, marketing}, או null אם עוד לא נשאלה השאלה.
  emailPrefs: () => j('/api/email-prefs'),
  saveEmailPrefs: (prefs) =>
    j('/api/email-prefs', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(prefs),
    }),
  unsubscribe: (token) => j(`/api/unsubscribe?token=${encodeURIComponent(token)}`, { method: 'POST' }),
  deleteAccount: () => j('/api/account', { method: 'DELETE' }),
};
