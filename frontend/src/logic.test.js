import { describe, it, expect } from 'vitest';
import {
  fundStatus, computeKpiStats, filterWatchlist,
  TIMEFRAMES, DEFAULT_TIMEFRAMES, parseTimeframes, toggleTimeframe, defaultSortKey,
  ymSlash, lateStart, sortByReturn, averageReturn, topFundId, gapColor, parseMonth, sourceName,
  listFromHash, initialPick, itemsToSave,
} from './logic';

const fund = (over = {}) => ({
  name: 'קרן א', nickname: '', company: 'מגדל', code: '100', type: 'קרן השתלמות',
  returns: { y1: 10 }, catAvgY1: 10, ...over,
});

describe('fundStatus', () => {
  it('מסווג מוביל כש-YTD גבוה ב-1%+ מהממוצע', () => {
    expect(fundStatus(fund({ returns: { y1: 11 }, catAvgY1: 10 })).key).toBe('top');
  });
  it('מסווג בפיגור כש-YTD נמוך ב-1%+ מהממוצע', () => {
    expect(fundStatus(fund({ returns: { y1: 8.9 }, catAvgY1: 10 })).key).toBe('lag');
  });
  it('מסווג במעקב בתוך ±1%', () => {
    expect(fundStatus(fund({ returns: { y1: 10.5 }, catAvgY1: 10 })).key).toBe('avg');
  });
  it('גבולות הסף: בדיוק +1% = מוביל, בדיוק -1% = במעקב', () => {
    expect(fundStatus(fund({ returns: { y1: 11 }, catAvgY1: 10 })).key).toBe('top');
    expect(fundStatus(fund({ returns: { y1: 9 }, catAvgY1: 10 })).key).toBe('avg');
    expect(fundStatus(fund({ returns: { y1: 8.99 }, catAvgY1: 10 })).key).toBe('lag');
  });
  it('פער של 1% בדיוק לא נופל בגלל נקודה צפה', () => {
    expect(fundStatus(fund({ returns: { y1: 5.1 }, catAvgY1: 4.1 })).key).toBe('top');  // 0.9999999999999996
    expect(fundStatus(fund({ returns: { y1: 1.1 }, catAvgY1: 2.1 })).key).toBe('avg');
    expect(fundStatus(fund({ returns: { y1: 7.3 }, catAvgY1: 8.3 })).key).toBe('avg');  // -1.0000000000000009
  });
  it('בלי נתוני השוואה → none עם diff=null', () => {
    expect(fundStatus(fund({ catAvgY1: null }))).toEqual({ key: 'none', diff: null });
    expect(fundStatus(fund({ returns: { y1: null }, catAvgY1: 10 }))).toEqual({ key: 'none', diff: null });
  });
  it('מחזיר את הפער (diff) מול הממוצע', () => {
    expect(fundStatus(fund({ returns: { y1: 12 }, catAvgY1: 10 })).diff).toBeCloseTo(2);
  });
});

describe('computeKpiStats', () => {
  it('סופר נכון לכל קבוצה', () => {
    const wl = [
      fund({ returns: { y1: 15 }, catAvgY1: 10 }), // top
      fund({ returns: { y1: 15 }, catAvgY1: 10 }), // top
      fund({ returns: { y1: 10 }, catAvgY1: 10 }), // avg
      fund({ returns: { y1: 5 }, catAvgY1: 10 }),  // lag
      fund({ catAvgY1: null }),                     // חסר נתונים: לא נספר באף כרטיס
    ];
    expect(computeKpiStats(wl)).toEqual({ topCount: 2, avgCount: 1, lagCount: 1, noDataCount: 1 });
  });
  it('תיק ריק → אפסים', () => {
    expect(computeKpiStats([])).toEqual({ topCount: 0, avgCount: 0, lagCount: 0, noDataCount: 0 });
  });
});

describe('filterWatchlist', () => {
  const wl = [
    fund({ name: 'פניקס השתלמות', code: '968', type: 'קרן השתלמות', returns: { y1: 15 }, catAvgY1: 10 }),
    fund({ name: 'מגדל גמל', code: '13264', type: 'קופת גמל', returns: { y1: 5 }, catAvgY1: 10 }),
    fund({ name: 'הראל פנסיה', nickname: 'הפנסיה שלי', code: '555', type: 'קרן פנסיה', returns: { y1: 10 }, catAvgY1: 10 }),
  ];
  it('בלי סינון → הכל', () => {
    expect(filterWatchlist(wl)).toHaveLength(3);
  });
  it('מסנן לפי קוד', () => {
    expect(filterWatchlist(wl, '968').map((f) => f.code)).toEqual(['968']);
  });
  it('מסנן לפי סוג', () => {
    expect(filterWatchlist(wl, 'קופת גמל')).toHaveLength(1);
  });
  it('מסנן לפי כינוי', () => {
    expect(filterWatchlist(wl, 'הפנסיה שלי')).toHaveLength(1);
  });
  it('לא רגיש לרווחים מיותרים', () => {
    expect(filterWatchlist(wl, '  968  ')).toHaveLength(1);
  });
  it('מסנן לפי סטטוס (tile)', () => {
    expect(filterWatchlist(wl, '', 'top').map((f) => f.code)).toEqual(['968']);
    expect(filterWatchlist(wl, '', 'lag').map((f) => f.code)).toEqual(['13264']);
  });
  it('קופה בלי נתוני שנה לא מופיעה באף סינון סטטוס', () => {
    const noData = [fund({ returns: { y1: null } })];
    expect(filterWatchlist(noData)).toHaveLength(1);
    ['top', 'avg', 'lag'].forEach((s) => expect(filterWatchlist(noData, '', s)).toHaveLength(0));
  });
  it('משלב טקסט + סטטוס', () => {
    expect(filterWatchlist(wl, 'קרן', 'avg').map((f) => f.code)).toEqual(['555']);
  });
});

describe('timeframes', () => {
  it('ברירת מחדל: חודש, שנה, שנתיים, 5 שנים', () => {
    expect(DEFAULT_TIMEFRAMES).toEqual(['m1', 'y1', 'y2', 'y5']);
    expect(DEFAULT_TIMEFRAMES.every((k) => TIMEFRAMES.some((t) => t.key === k))).toBe(true);
  });
  it('בחירה שמורה חסרה או פגומה → ברירת המחדל', () => {
    expect(parseTimeframes(null)).toEqual(DEFAULT_TIMEFRAMES);
    expect(parseTimeframes('not json')).toEqual(DEFAULT_TIMEFRAMES);
    expect(parseTimeframes('[]')).toEqual(DEFAULT_TIMEFRAMES);
    expect(parseTimeframes('["bogus","c:202401-"]')).toEqual(DEFAULT_TIMEFRAMES);
  });
  it('קורא בחירה שמורה, מסנן ערכים לא מוכרים ושומר סדר קבוע', () => {
    expect(parseTimeframes('["y5","m1","bogus"]')).toEqual(['m1', 'y5']);
  });
  it('toggle מוסיף ומסיר בסדר הקבוע', () => {
    expect(toggleTimeframe(['m1', 'y5'], 'y1')).toEqual(['m1', 'y1', 'y5']);
    expect(toggleTimeframe(['m1', 'y1', 'y5'], 'y1')).toEqual(['m1', 'y5']);
  });
  it('לא מאפשר להסיר את הטווח האחרון', () => {
    expect(toggleTimeframe(['y3'], 'y3')).toEqual(['y3']);
  });
  it('מיון ברירת מחדל: הצטרפות > שנה > מתחילת השנה > הטווח הראשון', () => {
    expect(defaultSortKey('202401', ['m1'])).toBe('sinceJoin');
    expect(defaultSortKey(null, ['m1', 'ytd', 'y1'])).toBe('y1');
    expect(defaultSortKey(null, ['m1', 'ytd'])).toBe('ytd');
    expect(defaultSortKey(null, ['y3', 'y5'])).toBe('y3');
  });
});

describe('lateStart', () => {
  it('מחזיר את תחילת המדידה רק כשהיא מאוחרת מההצטרפות', () => {
    expect(lateStart('201901', '202401')).toBe('202401');
    expect(lateStart('202501', '202501')).toBe(null);
    expect(lateStart('201901', null)).toBe(null);
    expect(lateStart(null, null)).toBe(null);
  });
  it('ymSlash', () => { expect(ymSlash('202401')).toBe('01/2024'); });
});

describe('השוואה בפאנל', () => {
  const f = (id, y1) => ({ id, returns: { y1 } });
  const funds = [f('a', null), f('b', -2), f('c', 3), f('d', undefined), f('e', 0)];
  it('קופה בלי נתון בסוף, בשני הכיוונים', () => {
    expect(sortByReturn(funds, 'y1', 'desc').map((x) => x.id)).toEqual(['c', 'e', 'b', 'a', 'd']);
    expect(sortByReturn(funds, 'y1', 'asc').map((x) => x.id)).toEqual(['b', 'e', 'c', 'a', 'd']);
  });
  it('הממוצע מתעלם מקופות בלי נתון, אבל לא מ-0%', () => {
    expect(averageReturn(funds, 'y1')).toBe(0.33);
    expect(averageReturn([f('a', null)], 'y1')).toBeNull();
  });
  it('אין מובילה כשלאף קופה אין נתון', () => {
    expect(topFundId(funds, 'y1')).toBe('c');
    expect(topFundId([f('a', null), f('d', null)], 'y1')).toBeNull();
    expect(topFundId([], 'y1')).toBeNull();
  });
  it('תשואה שלילית לא בירוק', () => {
    expect(gapColor(-0.01)).toContain('status-lag');
    expect(gapColor(0.01)).toContain('status-top');
    expect(gapColor(0)).not.toMatch(/status-/);
    expect(gapColor(null)).not.toMatch(/status-/);
  });
});

describe('parseMonth', () => {
  const now = new Date(2026, 11, 27);
  it('חודש תקין משני הפורמטים', () => {
    expect(parseMonth('2019-05', now)).toBe('201905');
    expect(parseMonth('05/2019', now)).toBe('201905');
    expect(parseMonth(' 5/2019 ', now)).toBe('201905');
    expect(parseMonth('2026-12', now)).toBe('202612');
  });
  it('ערך חלקי, לא תקין או עתידי נדחה', () => {
    for (const v of ['0002-05', '0201-05', '2019', '13/2019', '00/2019', '2027-01', 'abc', '']) {
      expect(parseMonth(v, now)).toBeNull();
    }
  });
});

describe('sourceName', () => {
  it('קרן פנסיה מגיעה מפנסיה-נט, וכל השאר מגמל-נט', () => {
    expect(sourceName('pensia')).toBe('פנסיה-נט');
    expect(sourceName('gemel')).toBe('גמל-נט');
  });
});

describe('הוספת רשימת קופות', () => {
  const option = (id, over = {}) => ({ id: `gemel-${id}`, dataset: 'gemel', fund_id: id, isOwned: false, joinDate: null, ...over });
  const item = (options, over = {}) => ({ status: options.length === 1 ? 'found' : 'choose', options, joinDate: null, ...over });

  it('קורא קישור מוכן, ומתעלם מכל hash אחר', () => {
    expect(listFromHash('#add=154:202001,2184')).toBe('154:202001\n2184');
    expect(listFromHash(`#add=${encodeURIComponent('הראל השתלמות כללי, 2184')}`)).toBe('הראל השתלמות כללי\n2184');
    for (const h of ['', '#install', '#add=', '#add=,', '#add=%E0%A4%A', '#access_token=x']) expect(listFromHash(h)).toBe(null);
  });
  it('מסמן מראש רק התאמה יחידה שלא דורסת כלום', () => {
    expect(initialPick(item([option('1')]))).toEqual({ fundId: 'gemel-1', checked: true });
    expect(initialPick(item([option('1'), option('2')]))).toEqual({ fundId: '', checked: false });
    expect(initialPick(item([]))).toEqual({ fundId: '', checked: false });
    expect(initialPick(item([option('1', { isOwned: true })])).checked).toBe(false);
    expect(initialPick(item([option('1', { isOwned: true })], { joinDate: '202001' })).checked).toBe(true);
    expect(initialPick(item([option('1', { isOwned: true, joinDate: '201901' })], { joinDate: '202001' })).checked).toBe(false);
  });
  it('שומר רק מה שסומן, וכל קופה פעם אחת', () => {
    const items = [item([option('1')], { joinDate: '202001' }), item([option('1')]), item([option('2')]), item([option('3', { isOwned: true })])];
    const picks = [
      { fundId: 'gemel-1', checked: true }, { fundId: 'gemel-1', checked: true },
      { fundId: 'gemel-2', checked: false }, { fundId: 'gemel-3', checked: true },
    ];
    expect(itemsToSave(items, picks)).toEqual([{ dataset: 'gemel', fund_id: '1', join_date: '202001' }]);
  });
});
