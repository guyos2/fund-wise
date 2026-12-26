import { describe, it, expect } from 'vitest';
import {
  fundStatus, computeKpiStats, filterWatchlist,
  TIMEFRAMES, DEFAULT_TIMEFRAMES, parseTimeframes, toggleTimeframe, defaultSortKey, nameHasCompany,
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
  it('בלי נתוני השוואה → במעקב עם diff=null', () => {
    expect(fundStatus(fund({ catAvgY1: null })).key).toBe('avg');
    expect(fundStatus(fund({ returns: { y1: null }, catAvgY1: 10 })).diff).toBeNull();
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
      fund({ catAvgY1: null }),                     // avg (חסר נתונים)
    ];
    expect(computeKpiStats(wl)).toEqual({ topCount: 2, avgCount: 2, lagCount: 1 });
  });
  it('תיק ריק → אפסים', () => {
    expect(computeKpiStats([])).toEqual({ topCount: 0, avgCount: 0, lagCount: 0 });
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

describe('nameHasCompany', () => {
  it('מזהה את החברה בתוך שם הקופה', () => {
    expect(nameHasCompany('כלל גמל לעתיד עוקב מדד S&P 500', 'כלל פנסיה וגמל בע"מ')).toBe(true);
    expect(nameHasCompany('הפניקס השתלמות מניות', 'הפניקס פנסיה וגמל בע"מ')).toBe(true);
  });
  it('לא מסתיר את החברה כשהיא לא מופיעה בשם', () => {
    expect(nameHasCompany('קופה כללית לפיצויים', 'כלל פנסיה וגמל בע"מ')).toBe(false);
    expect(nameHasCompany('קרן השתלמות לעובדי בנק ישראל', 'מיטב גמל ופנסיה בע"מ')).toBe(false);
    expect(nameHasCompany('קרן כלשהי', undefined)).toBe(false);
  });
});
