// שכבת גישה ל-backend (FastAPI). ה-dev server מפרוקסי /api אל localhost:8000.
import { supabase } from './supabase';

const j = async (url, opts = {}) => {
  // במצב local אין supabase client ואין טוקן — ה-backend לא דורש אימות.
  const token = supabase ? (await supabase.auth.getSession()).data.session?.access_token : null;
  const headers = { ...(opts.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const r = await fetch(url, { ...opts, headers });
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
};

const post = (url, body) =>
  j(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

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
    post('/api/watchlist', { dataset, fund_id: fundId, nickname }),
  // רשימה שהודבקה: matchList רק מתאים לקופות, ו-addFunds שומר את מה שאושר.
  matchList: (text) => post('/api/watchlist/match', { text }),
  addFunds: (items) => post('/api/watchlist/bulk', { items }),
  removeFund: (dataset, fundId) =>
    j(`/api/watchlist/${dataset}/${fundId}`, { method: 'DELETE' }),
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
  deleteAccount: () => j('/api/account', { method: 'DELETE' }),
};
