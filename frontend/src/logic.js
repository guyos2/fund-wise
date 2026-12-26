// לוגיקה טהורה של הדשבורד — ללא React, כדי שתהיה ניתנת לבדיקה ב-Vitest.
// App.jsx מייבא מכאן; הבדיקות ב-logic.test.js מכסות את אותן פונקציות.

// סטטוס הקופה מול ממוצע הקטגוריה (12 חודשים אחרונים) — לוגיקה יחידה לכרטיסי ה-KPI, לסינון ולתגיות.
export const STATUS = {
  top: { label: 'מוביל', pill: 'bg-white text-slate-700 border-slate-300', dot: 'bg-[#5f8f7b]' },
  avg: { label: 'במעקב', pill: 'bg-white text-slate-700 border-slate-300', dot: 'bg-[#b08d57]' },
  lag: { label: 'בפיגור', pill: 'bg-white text-slate-700 border-slate-300', dot: 'bg-[#bf5450]' },
};

// מסווג קופה: 'top' אם תשואת השנה (y1) גבוהה ב-1%+ מממוצע הקטגוריה, 'lag' אם נמוכה ב-1%+, אחרת 'avg'.
// בלי נתוני השוואה → 'avg' עם diff=null (עקבי עם ספירת ה-KPI).
export function fundStatus(f) {
  if (f.returns?.y1 == null || f.catAvgY1 == null) return { key: 'avg', diff: null };
  const diff = f.returns.y1 - f.catAvgY1;
  if (diff >= 1.0) return { key: 'top', diff };
  if (diff >= -1.0) return { key: 'avg', diff };
  return { key: 'lag', diff };
}

// ספירת הקופות בכל קבוצת סטטוס (לכרטיסי ה-KPI העליונים).
export function computeKpiStats(watchlist) {
  let topCount = 0, avgCount = 0, lagCount = 0;
  for (const f of watchlist) {
    const k = fundStatus(f).key;
    if (k === 'top') topCount++;
    else if (k === 'lag') lagCount++;
    else avgCount++;
  }
  return { topCount, avgCount, lagCount };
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

// מיון ברירת המחדל בפאנל ההשוואה: "מאז הצטרפות" אם הוגדר מועד, אחרת שנה, אחרת
// מתחילת השנה, אחרת הטווח הראשון שמוצג.
export function defaultSortKey(joinDate, selected) {
  if (joinDate) return 'sinceJoin';
  return ['y1', 'ytd'].find((k) => selected.includes(k)) || selected[0];
}

// האם שם החברה המנהלת כבר מופיע בשם הקופה ("כלל פנסיה וגמל" בתוך "כלל גמל לעתיד"),
// ואז אין צורך להציג אותו שוב. משווים מילה שלמה, כדי ש"כלל" לא יזוהה בתוך "כללי".
const words = (s) => (s || '').replace(/["'״׳.,()\-–—]/g, ' ').split(/\s+/).filter(Boolean)
  .map((w) => w.replace(/^ה(?=.{4,})/, ''));
export function nameHasCompany(name, company) {
  const brand = words(company)[0];
  return !!brand && words(name).includes(brand);
}
