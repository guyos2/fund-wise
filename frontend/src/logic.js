// לוגיקה טהורה של הדשבורד — ללא React, כדי שתהיה ניתנת לבדיקה ב-Vitest.
// App.jsx מייבא מכאן; הבדיקות ב-logic.test.js מכסות את אותן פונקציות.

// סטטוס הקופה מול ממוצע הקטגוריה (12 חודשים אחרונים) — לוגיקה יחידה לכרטיסי ה-KPI, לסינון ולתגיות.
export const STATUS = {
  top: { label: 'מובילות', pill: 'bg-white text-slate-700 border-slate-300', dot: 'bg-status-top' },
  avg: { label: 'בממוצע', pill: 'bg-white text-slate-700 border-slate-300', dot: 'bg-status-avg' },
  lag: { label: 'בפיגור', pill: 'bg-white text-slate-700 border-slate-300', dot: 'bg-status-lag' },
};

const round2 = (v) => Number(v.toFixed(2));

// מסווג קופה: 'top' אם תשואת השנה (y1) גבוהה ב-1%+ מממוצע הקטגוריה, 'lag' אם נמוכה ב-1%+, אחרת 'avg'.
// בלי תשואת שנה או ממוצע להשוואה → 'none': הקופה לא נספרת באף כרטיס.
export function fundStatus(f) {
  if (f.returns?.y1 == null || f.catAvgY1 == null) return { key: 'none', diff: null };
  const diff = round2(f.returns.y1 - f.catAvgY1); // בלי עיגול, 5.1 פחות 4.1 יוצא 0.9999999
  if (diff >= 1.0) return { key: 'top', diff };
  if (diff >= -1.0) return { key: 'avg', diff };
  return { key: 'lag', diff };
}

// ספירת הקופות בכל קבוצת סטטוס (לכרטיסי ה-KPI העליונים).
export function computeKpiStats(watchlist) {
  let topCount = 0, avgCount = 0, lagCount = 0, noDataCount = 0;
  for (const f of watchlist) {
    const k = fundStatus(f).key;
    if (k === 'top') topCount++;
    else if (k === 'lag') lagCount++;
    else if (k === 'avg') avgCount++;
    else noDataCount++;
  }
  return { topCount, avgCount, lagCount, noDataCount };
}

// סינון התיק לפי טקסט חופשי (שם/כינוי/חברה/קוד/סוג) + סינון סטטוס (tiles).
export function filterWatchlist(watchlist, search = '', statusFilter = null) {
  const q = (search || '').trim().toLowerCase();
  return watchlist.filter((f) => {
    const matchesText = !q || [f.name, f.nickname, f.company, f.code, f.type]
      .some((v) => v != null && String(v).toLowerCase().includes(q));
    return matchesText && (!statusFilter || fundStatus(f).key === statusFilter);
  });
}

// ---------- טווחי זמן להשוואה (המשתמש בוחר אילו מוצגים) ----------
export const TIMEFRAMES = [
  { key: 'm1', label: 'חודש' },
  { key: 'm4', label: '4 חודשים' },
  { key: 'ytd', label: 'מתחילת השנה' },
  { key: 'y1', label: 'שנה' },
  { key: 'y2', label: 'שנתיים' },
  { key: 'y3', label: '3 שנים' },
  { key: 'y5', label: '5 שנים' },
];
const TF_KEYS = TIMEFRAMES.map((t) => t.key);
export const DEFAULT_TIMEFRAMES = ['m1', 'y1', 'y2', 'y5'];
export const TIMEFRAMES_STORAGE_KEY = 'funds.visibleTimeframes';

const normalize = (keys) => TF_KEYS.filter((k) => keys.includes(k));

// קורא את הבחירה השמורה (מחרוזת JSON מ-localStorage). ערך חסר/פגום/ריק → ברירת המחדל.
export function parseTimeframes(raw) {
  try {
    const arr = JSON.parse(raw);
    if (Array.isArray(arr)) {
      const valid = normalize(arr);
      if (valid.length) return valid;
    }
  } catch { /* ערך פגום — חוזרים לברירת המחדל */ }
  return [...DEFAULT_TIMEFRAMES];
}

export const isDefaultTimeframes = (selected) =>
  selected.length === DEFAULT_TIMEFRAMES.length && DEFAULT_TIMEFRAMES.every((k) => selected.includes(k));

// מוסיף/מסיר טווח. שומר תמיד את הסדר הקבוע, ולא מאפשר להסיר את האחרון.
export function toggleTimeframe(selected, key) {
  const has = selected.includes(key);
  if (has && selected.length === 1) return selected;
  return normalize(has ? selected.filter((k) => k !== key) : [...selected, key]);
}

// ---------- השוואה בפאנל ----------
// ממיין לפי טווח. קופה בלי נתון תמיד בסוף, בשני הכיוונים.
export function sortByReturn(funds, key, direction = 'desc') {
  return [...funds].sort((a, b) => {
    const va = a.returns[key] ?? null, vb = b.returns[key] ?? null;
    if (va === null || vb === null) return (va === null) - (vb === null);
    return direction === 'desc' ? vb - va : va - vb;
  });
}

// ממוצע פשוט של הקופות שיש להן נתון בטווח. null אם אין אף אחת.
export function averageReturn(funds, key) {
  const vals = funds.map((f) => f.returns[key]).filter((v) => v != null);
  return vals.length ? round2(vals.reduce((a, b) => a + b, 0) / vals.length) : null;
}

// הקופה המובילה בטווח, או null אם לאף קופה אין נתון.
export function topFundId(funds, key) {
  const best = sortByReturn(funds, key)[0];
  return best && best.returns[key] != null ? best.id : null;
}

// צבע לפי הפער מהממוצע בלבד. תשואה עצמה תמיד בצבע הטקסט: רק הפער אומר אם הקופה טובה מהאחרות.
export const gapColor = (gap) =>
  (gap == null ? 'text-slate-600' : gap < 0 ? 'text-status-lag' : gap > 0 ? 'text-status-top' : 'text-slate-700');

// ---------- חודש הצטרפות ----------
// קורא "2019-05" (בורר החודש) או "05/2019" (הקלדה בדפדפן בלי בורר) ומחזיר "201905".
// null אם זה לא חודש שלם ותקין: בזמן הקלדת השנה הדפדפן שולח גם ערכים כמו "0020-05".
export function parseMonth(text, now = new Date()) {
  const m = /^(\d{4})-(\d{1,2})$/.exec(text.trim());
  const s = /^(\d{1,2})[/.](\d{4})$/.exec(text.trim());
  if (!m && !s) return null;
  const [y, mo] = m ? [+m[1], +m[2]] : [+s[2], +s[1]];
  const ym = `${y}${String(mo).padStart(2, '0')}`;
  const current = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}`;
  return y >= 1900 && mo >= 1 && mo <= 12 && ym <= current ? ym : null;
}

// "202401" -> "01/2024"
export const ymSlash = (d) => `${d.slice(4, 6)}/${d.slice(0, 4)}`;

// החודש שממנו נמדדת בפועל התשואה "מאז הצטרפות", אם הוא מאוחר מההצטרפות (חסרים לקופה
// נתונים קודמים). null כשהמדידה מתחילה בהצטרפות עצמה.
export const lateStart = (joinDate, sinceFrom) =>
  (joinDate && sinceFrom && sinceFrom > joinDate ? sinceFrom : null);

// מיון ברירת המחדל בפאנל ההשוואה: "מאז הצטרפות" אם הוגדר מועד, אחרת שנה, אחרת
// מתחילת השנה, אחרת הטווח הראשון שמוצג.
export function defaultSortKey(joinDate, selected) {
  if (joinDate) return 'sinceJoin';
  return ['y1', 'ytd'].find((k) => selected.includes(k)) || selected[0];
}

// שם המקור הרשמי של הנתונים: קרנות הפנסיה מגיעות מפנסיה-נט, וכל השאר מגמל-נט.
export const sourceName = (dataset) => (dataset === 'pensia' ? 'פנסיה-נט' : 'גמל-נט');

// ---------- הוספת רשימת קופות ----------
// קישור מוכן, למשל /app#add=154:202001,2184 (מספר קופה, ואפשר חודש הצטרפות אחרי נקודתיים).
// מחזיר טקסט עם שורה לכל קופה, או null אם זה לא קישור כזה. ה-hash לא נשלח לשרת עם הבקשה לעמוד.
export function listFromHash(hash) {
  const raw = /^#add=(.+)$/s.exec(hash || '')?.[1];
  if (!raw) return null;
  let text;
  try { text = decodeURIComponent(raw); } catch { return null; } // קידוד שבור
  const lines = text.split(/[,\n]/).map((s) => s.trim()).filter(Boolean);
  return lines.length ? lines.join('\n') : null;
}

// מה שמסומן מראש אחרי ההתאמה. רק התאמה יחידה נבחרת לבד, ודריסה של חודש הצטרפות שמור
// (או קופה שכבר בתיק ואין בה מה לעדכן) מחכה לסימון של המשתמש.
export function initialPick(item) {
  const fund = item.status === 'found' ? item.options[0] : null;
  const change = fund && listChange(fund, item.joinDate);
  return { fundId: fund?.id || '', checked: change === 'add' || change === 'date' };
}

// מה ישתנה בתיק: 'add' קופה חדשה, 'date' חודש הצטרפות ראשון, 'replace' חודש אחר, 'none' כלום.
export function listChange(fund, joinDate) {
  if (!fund.isOwned) return 'add';
  if (!joinDate || joinDate === fund.joinDate) return 'none';
  return fund.joinDate ? 'replace' : 'date';
}

// הקופות לשמירה, בלי כפילויות: שתי שורות של אותה קופה נשמרות פעם אחת, עם חודש ההצטרפות אם צוין.
export function itemsToSave(items, picks) {
  const out = new Map();
  items.forEach((item, i) => {
    const fund = item.options.find((o) => o.id === picks[i].fundId);
    if (!fund || !picks[i].checked || listChange(fund, item.joinDate) === 'none') return;
    const joinDate = item.joinDate || out.get(fund.id)?.join_date || null;
    out.set(fund.id, { dataset: fund.dataset, fund_id: fund.fund_id, join_date: joinDate });
  });
  return [...out.values()];
}
