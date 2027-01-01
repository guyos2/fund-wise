import React, { useState, useMemo, useEffect, useCallback, useRef } from 'react';
import { createPortal } from 'react-dom';
import {
  ArrowUpDown, X, Search, TrendingUp, Info, Plus, Check,
  Calendar, ChevronDown, Layers, Loader2, Trophy, LogOut,
  MoreVertical, Pencil, Trash2, RefreshCw, SlidersHorizontal,
  BarChart3, ScanSearch, Bot,
} from 'lucide-react';
import { api } from './api';
import { supabase, loginFromUrl, LOCAL_MODE } from './supabase';
import posthog from './posthog.js';
import Login from './Login';
import UpdateNotice from './UpdateNotice';
import AgentKey from './AgentKey';
import EmailPrefs, { EmailPrompt } from './EmailPrefs';
import Dialog, { useDialog } from './Dialog';
import LogoMark from './LogoMark';
import Wordmark from './Wordmark';
import { Button, CloseButton, ErrorNotice, FilterChip, MineTag } from './ui';
import {
  STATUS, fundStatus, computeKpiStats, filterWatchlist,
  TIMEFRAMES, TIMEFRAMES_STORAGE_KEY, parseTimeframes, toggleTimeframe, defaultSortKey, isDefaultTimeframes,
  ymSlash, lateStart, sortByReturn, averageReturn, topFundId, placeOf, gapColor, parseMonth, sourceName,
} from './logic';

// העדפת תצוגה בלבד (אילו טווחים מוצגים) — נשמרת בדפדפן. localStorage עלול להיות חסום.
const readStoredTimeframes = () => {
  try { return parseTimeframes(localStorage.getItem(TIMEFRAMES_STORAGE_KEY)); } catch { return parseTimeframes(null); }
};
const SAVE_FAILED = 'השמירה נכשלה. אפשר לנסות שוב בעוד רגע.';
const FUNDS_BEFORE_PROMPT = 2; // כמה קופות בתיק לפני ששואלים על תזכורות
const TYPE_FILTERS = ['הכל', 'קרן השתלמות', 'קופת גמל', 'גמל להשקעה', 'קרן פנסיה'];

// פלוס רק לפער מהממוצע (withSign). מינוס אמיתי (U+2212): המקף של Heebo קצר מדי ליד ספרות.
const pct = (v, withSign = false) =>
  `${withSign && v > 0 ? '+' : ''}${v.toFixed(2)}%`.replace('-', '\u2212');

// "202512" <-> ערך של <input type="month"> שהוא "2025-12"
const ymToInput = (d) => (d && d.length >= 6 ? `${d.slice(0, 4)}-${d.slice(4, 6)}` : '');
const ymLabel = (d) => new Date(+d.slice(0, 4), +d.slice(4, 6) - 1)
  .toLocaleDateString('he-IL', { month: 'long', year: 'numeric' });
const thisMonth = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
};
// Firefox ו-Safari במחשב: אין בורר חודש, והשדה הוא טקסט רגיל.
const HAS_MONTH_PICKER = (() => {
  const i = document.createElement('input');
  i.type = 'month';
  return i.type === 'month';
})();

export default function App() {
  const [loginError, setLoginError] = useState(null); // קישור כניסה שפג או נפתח בדפדפן אחר
  const [session, setSession] = useState(undefined); // undefined=טוען, null=לא מחובר
  const [meta, setMeta] = useState(null);
  const [watchlist, setWatchlist] = useState([]);
  const [loadingWatch, setLoadingWatch] = useState(true);
  const [watchError, setWatchError] = useState(false); // הטעינה האחרונה נכשלה
  const [watchlistSearch, setWatchlistSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState(null); // null | 'top' | 'avg' | 'lag'
  const [refreshing, setRefreshing] = useState(false); // רענון ידני מ-data.gov.il (מצב local)
  const [visibleTf, setVisibleTf] = useState(readStoredTimeframes); // טווחי הזמן שמוצגים להשוואה

  // Side panel
  const [isPanelOpen, setIsPanelOpen] = useState(false);
  const [panelData, setPanelData] = useState(null); // {focused, peers}
  const [panelLoading, setPanelLoading] = useState(false);
  const [panelError, setPanelError] = useState(null); // הקופה שהטעינה שלה נכשלה
  const panelRequest = useRef(0); // רק התשובה לבקשה האחרונה מוצגת
  const [panelSortKey, setPanelSortKey] = useState('ytd');
  const [panelSortDirection, setPanelSortDirection] = useState('desc');

  // Search modal
  const [isSearchModalOpen, setIsSearchModalOpen] = useState(false);
  const [addFundSearch, setAddFundSearch] = useState('');
  const [selectedTypeFilter, setSelectedTypeFilter] = useState('הכל');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchDoneKey, setSearchDoneKey] = useState(null);
  const [searchError, setSearchError] = useState(false);
  const searchRequest = useRef(0);
  const [togglingId, setTogglingId] = useState(null); // הוספה/הסרה שרצה עכשיו

  // Deep dive modal
  const [deepDive, setDeepDive] = useState(null);
  const deepRequest = useRef(0);

  // עריכת שם / הסרה
  const [renaming, setRenaming] = useState(null); // {fund, value}
  const [removing, setRemoving] = useState(null); // fund
  const [rowBusy, setRowBusy] = useState(false);
  const [agentKeyOpen, setAgentKeyOpen] = useState(false); // חלון המפתח לאייג׳נט
  const [deletingAccount, setDeletingAccount] = useState(false); // חלון מחיקת החשבון פתוח
  const [emailPrefs, setEmailPrefs] = useState(undefined); // undefined=לא ידוע, null=עוד לא נשאלה השאלה
  const [emailPrefsOpen, setEmailPrefsOpen] = useState(false);
  // שמירה שנכשלה, ומוצגת ליד מה שלא נשמר: 'search', 'dialog' או המזהה של הקופה (חודש הצטרפות).
  const [saveFailed, setSaveFailed] = useState(null);

  const refreshWatchlist = useCallback(async () => {
    setLoadingWatch(true);
    // בכשל נשארים עם התיק שכבר הוצג, ומסמנים שגיאה: תיק ריק היה נראה כאילו הקופות נמחקו.
    try { setWatchlist(await api.watchlist()); setWatchError(false); posthog.logger.info('watchlist loaded'); }
    catch (e) { setWatchError(true); posthog.logger.error('watchlist load failed', { status: e.status }); }
    finally { setLoadingWatch(false); }
  }, []);

  // מעקב אחרי מצב ההתחברות.
  // במצב local אין התחברות: "session" קבוע כדי שהאפליקציה תיטען מיד.
  useEffect(() => {
    if (LOCAL_MODE) { setSession({ local: true, user: {} }); return undefined; }
    // נרשמים לשינויים רק אחרי שהטיפול בקישור הסתיים, אחרת דף הכניסה מופיע לפני התוצאה.
    let sub; let cancelled = false;
    loginFromUrl.then((err) => {
      if (cancelled) return;
      setLoginError(err);
      sub = supabase.auth.onAuthStateChange((_e, s) => {
        if (s) setLoginError(null);
        else { setWatchlist([]); setEmailPrefs(undefined); } // שהתיק לא יישאר בזיכרון למי שיתחבר אחר כך
        // reset רק ביציאה ממשתמש מזוהה (או בהחלפת חשבון), כדי לא לאבד את המזהה האנונימי.
        if (posthog.get_property('$user_state') === 'identified' && posthog.get_distinct_id() !== s?.user.id) posthog.reset();
        if (s) posthog.identify(s.user.id, { email: s.user.email, name: s.user.user_metadata?.full_name });
        setSession(s ?? null);
      }).data.subscription;
    });
    return () => { cancelled = true; sub?.unsubscribe(); };
  }, []);

  // טעינת נתונים רק אחרי התחברות.
  useEffect(() => {
    if (!session) return;
    api.meta().then(setMeta).catch(() => {});
    refreshWatchlist();
    if (!LOCAL_MODE) api.emailPrefs().then(setEmailPrefs).catch(() => {}); // בכשל פשוט לא שואלים
  }, [session, refreshWatchlist]);

  const deleteAccount = useCallback(async () => {
    setRowBusy(true); setSaveFailed(null);
    try {
      await api.deleteAccount();
    } catch { setSaveFailed('dialog'); return; } finally { setRowBusy(false); }
    posthog.capture('account_deleted'); // לפני ה-signOut, שמאפס את הזיהוי
    setDeletingAccount(false);
    // scope local: המשתמש כבר לא קיים בשרת, צריך רק לנקות את הדפדפן
    await supabase.auth.signOut({ scope: 'local' });
  }, []);

  // רענון ידני (מצב local): השרת מנקה את הזיכרון ומושך מחדש מ-data.gov.il.
  const refreshData = useCallback(async () => {
    setRefreshing(true);
    try {
      setMeta(await api.refresh());
      await refreshWatchlist();
    } catch { /* נשארים עם הנתונים הקיימים */ } finally { setRefreshing(false); }
  }, [refreshWatchlist]);

  // KPI: תשואת 12 החודשים האחרונים מול ממוצע הקטגוריה (±1.0%)
  const kpiStats = useMemo(() => computeKpiStats(watchlist), [watchlist]);

  const gemelMeta = meta?.gemel;

  // ----- Side panel derived data -----
  const categoryPeers = panelData?.peers || [];
  const focusedFund = panelData?.focused;
  const panelJoinDate = panelData?.joinDate;
  const panelLateStart = lateStart(panelJoinDate, panelData?.sinceFrom);

  // כשיש מועד הצטרפות — מוסיפים עמודת "מאז הצטרפות" בראש רשימת התקופות להשוואה.
  const toggleTf = (k) => setVisibleTf((s) => toggleTimeframe(s, k));
  const activeTimeframes = useMemo(() => TIMEFRAMES.filter((t) => visibleTf.includes(t.key)), [visibleTf]);
  const compareTimeframes = useMemo(
    () => (panelJoinDate
      ? [{ key: 'sinceJoin', label: panelLateStart ? `מאז ${ymSlash(panelLateStart)}` : 'מאז הצטרפות' }, ...activeTimeframes]
      : activeTimeframes),
    [panelJoinDate, panelLateStart, activeTimeframes],
  );

  // שמירת הבחירה + אם עמודת המיון בפאנל הוסתרה — עוברים למיון ברירת המחדל.
  useEffect(() => {
    try { localStorage.setItem(TIMEFRAMES_STORAGE_KEY, JSON.stringify(visibleTf)); } catch { /* לא קריטי */ }
    setPanelSortKey((k) => (k === 'sinceJoin' || visibleTf.includes(k) ? k : defaultSortKey(null, visibleTf)));
  }, [visibleTf]);

  const sortedPeers = useMemo(
    () => sortByReturn(categoryPeers, panelSortKey, panelSortDirection),
    [categoryPeers, panelSortKey, panelSortDirection],
  );

  const categoryAverages = useMemo(() => {
    const out = {};
    [{ key: 'sinceJoin' }, ...activeTimeframes].forEach(({ key }) => {
      out[key] = averageReturn(categoryPeers, key);
    });
    return out;
  }, [categoryPeers, activeTimeframes]);

  const panelPeriod = meta?.[focusedFund?.dataset]?.periodLabel;
  const panelSource = `${panelPeriod ? `הנתונים נכונים ל${panelPeriod} · ` : ''}מקור: ${sourceName(focusedFund?.dataset)}, רשות שוק ההון`;
  const joinNote = !panelJoinDate ? null : panelLateStart
    ? `הצטרפת ב-${ymSlash(panelJoinDate)}, אבל אין נתונים רציפים לקופה לפני ${ymSlash(panelLateStart)}. לכן כל הקופות נמדדות מאז ${ymSlash(panelLateStart)}`
    : `עמודת "מאז הצטרפות" מציגה את תשואת כל קופה מאז ההצטרפות שלך ב-${ymSlash(panelJoinDate)}`;
  const topPerformerId = useMemo(() => topFundId(categoryPeers, panelSortKey), [categoryPeers, panelSortKey]);

  const handlePanelSort = (key) => {
    if (panelSortKey === key) setPanelSortDirection((p) => (p === 'desc' ? 'asc' : 'desc'));
    else { setPanelSortKey(key); setPanelSortDirection('desc'); }
  };

  const openComparisonPanel = async (fund) => {
    const request = ++panelRequest.current;
    setIsPanelOpen(true);
    setPanelError(null);
    setPanelLoading(true);
    setPanelData(null);
    try {
      const data = await api.category(fund.dataset, fund.fund_id);
      if (request !== panelRequest.current) return; // בינתיים נפתחה קופה אחרת
      posthog.capture('fund_comparison_viewed', { dataset: fund.dataset, fund_type: fund.type });
      setPanelData(data);
      // אם הגדרת מועד הצטרפות — מתחילים ממוינים לפי "מאז הצטרפות" (זו ההשוואה הרלוונטית).
      setPanelSortKey(defaultSortKey(data.joinDate, visibleTf));
      setPanelSortDirection('desc');
    } catch (e) {
      posthog.logger.error('fund comparison load failed', { dataset: fund.dataset, status: e.status });
      if (request === panelRequest.current) setPanelError(fund);
    } finally { if (request === panelRequest.current) setPanelLoading(false); }
  };

  const openDeepDive = async (fund) => {
    const request = ++deepRequest.current;
    setDeepDive({ loading: true, name: fund.name });
    let next;
    try { next = await api.deepDive(fund.dataset, fund.fund_id); }
    catch (e) {
      posthog.logger.error('fund deep dive load failed', { dataset: fund.dataset, status: e.status });
      next = { error: true, name: fund.name, fund };
    }
    if (request !== deepRequest.current) return; // לא אם נסגר או נפתחה קופה אחרת
    if (!next.error) posthog.capture('fund_deep_dive_viewed', { dataset: fund.dataset, fund_type: fund.type });
    setDeepDive(next);
  };
  const closeDeepDive = () => { deepRequest.current++; setDeepDive(null); };

  // "לא נמצאו" מוצג רק אחרי שהחיפוש הנוכחי באמת חזר (searchDoneKey), לא בזמן ההמתנה.
  const searchKey = `${addFundSearch.trim()}|${selectedTypeFilter}`;
  const runSearch = useCallback(async () => {
    const request = ++searchRequest.current;
    setSearchLoading(true);
    let results = [], failed = false;
    try { results = await api.search(addFundSearch, selectedTypeFilter); }
    catch { failed = true; }
    if (request !== searchRequest.current) return; // תשובה לחיפוש קודם
    setSearchResults(results);
    setSearchError(failed);
    setSearchLoading(false);
    setSearchDoneKey(searchKey);
  }, [addFundSearch, selectedTypeFilter, searchKey]);

  useEffect(() => {
    if (!isSearchModalOpen) return;
    const t = setTimeout(runSearch, 250);
    return () => clearTimeout(t);
  }, [isSearchModalOpen, runSearch]);

  const addFromSearch = async (fund) => {
    if (togglingId) return; // לחיצה כפולה הייתה מוסיפה את הקופה פעמיים
    setTogglingId(fund.id); setSaveFailed(null);
    try {
      await api.addFund(fund.dataset, fund.fund_id, fund.name);
      posthog.capture('fund_added', { dataset: fund.dataset, fund_type: fund.type });
      await Promise.all([refreshWatchlist(), runSearch()]);
    } catch (e) {
      if (e.status === 409) posthog.capture('fund_limit_reached', { dataset: fund.dataset, fund_type: fund.type });
      else posthog.logger.error('fund add failed', { dataset: fund.dataset, status: e.status });
      setSaveFailed(e.status === 409 ? 'full' : 'search');
    } finally { setTogglingId(null); }
  };

  const setJoin = async (fund, ym) => {
    setSaveFailed(null);
    try { await api.setJoinDate(fund.dataset, fund.fund_id, ym); }
    catch { setSaveFailed(fund.id); return; }
    posthog.capture('fund_join_date_saved', { dataset: fund.dataset, fund_type: fund.type, has_join_date: Boolean(ym) });
    await refreshWatchlist();
  };

  const doRename = async () => {
    const name = (renaming?.value || '').trim();
    if (!name) return;
    setRowBusy(true); setSaveFailed(null);
    try {
      await api.renameFund(renaming.fund.dataset, renaming.fund.fund_id, name);
      setRenaming(null);
      await refreshWatchlist();
    } catch { setSaveFailed('dialog'); } finally { setRowBusy(false); }
  };

  const doRemove = async () => {
    if (!removing) return;
    setRowBusy(true); setSaveFailed(null);
    try {
      await api.removeFund(removing.dataset, removing.fund_id);
      posthog.capture('fund_removed', { dataset: removing.dataset, fund_type: removing.type });
      setRemoving(null);
      await Promise.all([refreshWatchlist(), isSearchModalOpen && runSearch()]);
    } catch { setSaveFailed('dialog'); } finally { setRowBusy(false); }
  };

  const filteredWatch = filterWatchlist(watchlist, watchlistSearch, statusFilter);

  const deepWinRate = deepDive?.winRate;

  // שואלים רק כשהתיק מוכן ושום חלון לא פתוח, כדי לא לקטוע הוספה של קופות.
  const askAboutEmail = emailPrefs === null && !loadingWatch && !watchError && watchlist.length >= FUNDS_BEFORE_PROMPT
    && !(isSearchModalOpen || isPanelOpen || deepDive || renaming || removing || agentKeyOpen || emailPrefsOpen || deletingAccount);

  const closePanel = () => setIsPanelOpen(false);
  const closeSearch = () => { setIsSearchModalOpen(false); setSaveFailed(null); };
  const closeRowDialog = () => { setRenaming(null); setRemoving(null); setDeletingAccount(false); setSaveFailed(null); };
  const panelRef = useDialog(isPanelOpen, closePanel);

  useEffect(() => { if (session) document.title = 'הקופות שלי · גמלע Wise'; }, [session]);

  // שער התחברות: טעינה / מסך login / האפליקציה.
  if (session === undefined) {
    return <div className="min-h-screen bg-slate-100 flex items-center justify-center"><Loader2 className="w-7 h-7 animate-spin text-slate-400" /></div>;
  }
  if (session === null) return <Login linkError={loginError} />;

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 font-sans relative overflow-x-hidden" dir="rtl">

      {/* HEADER */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-2 sm:gap-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-b from-slate-800 to-slate-900"><LogoMark /></div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-[22px] leading-7 font-extrabold text-slate-900"><Wordmark /></h1>
                {LOCAL_MODE && <UpdateNotice />}
              </div>
            </div>
          </div>
          <div className="hidden md:flex items-center gap-2 bg-slate-50 px-3 py-1.5 rounded-lg border border-slate-200 text-xs text-slate-600 whitespace-nowrap">
            <Calendar className="w-3.5 h-3.5 text-slate-400" />
            <span>הנתונים נכונים ל<strong>{gemelMeta?.periodLabel || '-—'}</strong></span>
            {/* במסכים בינוניים מציגים רק את החודש + רענון; תאריך העדכון מ-lg */}
            <span className="text-slate-600 hidden lg:inline">|</span>
            <span className="text-slate-600 hidden lg:inline">עדכון אחרון: {gemelMeta?.updated || '—'} (גמל-נט)</span>
            {LOCAL_MODE && (<>
              <span className="text-slate-300">|</span>
              <button onClick={refreshData} disabled={refreshing}
                title="רענון נתונים מ-data.gov.il" aria-label="רענון נתונים"
                className="inline-flex items-center gap-1 text-slate-600 hover:text-slate-900 disabled:opacity-60 disabled:cursor-wait cursor-pointer transition">
                <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
                <span>{refreshing ? 'מרענן…' : 'רענון'}</span>
              </button>
            </>)}
          </div>
          <div className="flex items-center gap-1.5 sm:gap-2 flex-shrink-0">
            <Button variant="primary" onClick={() => setIsSearchModalOpen(true)} aria-label="הוספת קופה" className="max-sm:w-11 max-sm:px-0">
              <Plus className="w-4 h-4" /><span className="hidden sm:inline">הוספת קופה</span>
            </Button>
            {!LOCAL_MODE && (<>
            <Button onClick={() => setAgentKeyOpen(true)} title="חיבור אייג׳נט AI לתיק שלך" aria-label="חיבור אייג׳נט" className="max-sm:w-11 max-sm:px-0">
              <Bot className="w-4 h-4" /><span className="hidden sm:inline">חיבור אייג׳נט</span>
            </Button>
            <button onClick={() => supabase.auth.signOut()} title={`יציאה (${session.user?.email || ''})`} aria-label="יציאה"
              className="inline-flex items-center justify-center w-11 h-11 border border-line-strong text-slate-600 hover:text-status-lag rounded-lg transition cursor-pointer">
              <LogOut className="w-4 h-4" />
            </button>
            </>)}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">

        {/* KPI CARDS — מוסתרים כשהתיק ריק (שלושה אפסים לא אומרים כלום) */}
        {((loadingWatch && !watchError) || watchlist.length > 0) && (
        <div className="grid grid-cols-3 gap-2 md:gap-4">
          <KpiCard status="top" value={kpiStats.topCount} title="מובילות"
            note="לפחות אחוז אחד מעל ממוצע הקטגוריה בשנה האחרונה"
            active={statusFilter === 'top'} onClick={() => setStatusFilter((s) => (s === 'top' ? null : 'top'))} />
          <KpiCard status="avg" value={kpiStats.avgCount} title="בממוצע"
            note="עד אחוז אחד מהממוצע"
            active={statusFilter === 'avg'} onClick={() => setStatusFilter((s) => (s === 'avg' ? null : 'avg'))} />
          <KpiCard status="lag" value={kpiStats.lagCount} title="בפיגור"
            note="יותר מאחוז אחד מתחת לממוצע"
            active={statusFilter === 'lag'} onClick={() => setStatusFilter((s) => (s === 'lag' ? null : 'lag'))} />
          {kpiStats.noDataCount > 0 && (
            <p className="col-span-3 text-xs text-slate-600">
              {kpiStats.noDataCount === 1 ? 'קופה אחת בלי נתוני שנה' : `${kpiStats.noDataCount} קופות בלי נתוני שנה`}
            </p>
          )}
        </div>
        )}

        {/* WATCHLIST */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50/60">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2 flex-wrap">
                <span>הקופות שלי</span>
                {watchlist.length > 0 && (
                  <span className="text-xs font-semibold text-slate-600 bg-slate-200 px-2 py-0.5 rounded-full">{watchlist.length === 1 ? 'קופה אחת' : `${watchlist.length} קופות`}</span>
                )}
                {statusFilter && (
                  <button onClick={() => setStatusFilter(null)}
                    aria-label={`ביטול הסינון: ${STATUS[statusFilter].label}`}
                    className={`tap-area inline-flex items-center gap-1.5 text-xs font-bold px-2 py-0.5 rounded-full border cursor-pointer ${STATUS[statusFilter].pill}`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${STATUS[statusFilter].dot}`} />
                    {STATUS[statusFilter].label} ({filteredWatch.length})
                    <X className="w-3 h-3" />
                  </button>
                )}
              </h2>
            </div>
            {watchlist.length > 0 && (
            <div className="flex items-center gap-2 w-full sm:w-auto">
              <TimeframePicker selected={visibleTf} onToggle={toggleTf} />
              <div className="relative w-full sm:w-64">
                <Search className="absolute right-3 inset-y-0 my-auto h-3.5 w-3.5 text-slate-400" />
                <input type="text" aria-label="סינון הקופות" placeholder="סינון לפי שם, קוד או סוג" value={watchlistSearch}
                  onChange={(e) => setWatchlistSearch(e.target.value)}
                  className="field tap h-9 w-full pl-3 pr-8 bg-white border border-line-strong rounded-lg text-sm max-md:text-base text-slate-800 placeholder-slate-600 transition" />
              </div>
            </div>
            )}
          </div>

          {watchError && !loadingWatch && <LoadError hasData={watchlist.length > 0} onRetry={refreshWatchlist} />}
          {loadingWatch ? (
            <div className="p-12 flex items-center justify-center text-slate-400"><Loader2 className="w-6 h-6 animate-spin" /></div>
          ) : watchlist.length === 0 ? !watchError && (
            <EmptyWelcome onAdd={() => setIsSearchModalOpen(true)} />
          ) : filteredWatch.length === 0 ? (
            <NoMatches status={statusFilter} search={watchlistSearch.trim()}
              onClear={() => { setStatusFilter(null); setWatchlistSearch(''); }} />
          ) : (
            <>
            {/* MOBILE: cards */}
            <div className="md:hidden bg-slate-100 pt-2 space-y-2">
              {filteredWatch.map((fund) => (
                <FundCard key={fund.id} fund={fund} timeframes={activeTimeframes}
                  onCompare={() => openComparisonPanel(fund)} onDeep={() => openDeepDive(fund)}
                  onSetJoin={(v) => setJoin(fund, v)} joinFailed={saveFailed === fund.id}
                  onRename={() => setRenaming({ fund, value: fund.nickname || fund.name })}
                  onRemove={() => setRemoving(fund)} />
              ))}
            </div>
            {/* DESKTOP: table */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-right text-sm border-collapse">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-xs text-slate-600 font-semibold">
                    <th className="py-3.5 px-4">סוג</th>
                    <th className="py-3.5 px-4">שם הקופה</th>
                    {activeTimeframes.map((tf) => <th key={tf.key} className="py-3.5 px-3 text-center">{tf.label}</th>)}
                    <th className="py-3.5 px-3 text-center">
                      <span className="relative group inline-flex items-center gap-1 cursor-help" tabIndex={0}>
                        מאז הצטרפות
                        <Info className="w-3.5 h-3.5 text-slate-400 group-hover:text-slate-600" />
                        <span role="tooltip"
                          className="pointer-events-none absolute top-full mt-2 left-1/2 -translate-x-1/2 z-30 w-56 rounded-lg bg-slate-900 px-3 py-2 text-xs font-medium leading-relaxed text-slate-100 shadow-lg opacity-0 transition group-hover:opacity-100 group-focus:opacity-100">
                          אחרי הוספת חודש ההצטרפות אפשר לראות את התשואה מאז, ולהשוות אותה לקופות אחרות באותה תקופה.
                        </span>
                      </span>
                    </th>
                    <th className="py-3.5 px-4 text-center">פעולות</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 text-slate-700">
                  {filteredWatch.map((fund) => (
                    <tr key={fund.id} onClick={() => openComparisonPanel(fund)}
                      className="hover:bg-slate-50/80 transition cursor-pointer">
                      <td className="py-4 px-4 text-xs font-medium text-slate-600">{fund.type}</td>
                      <td className="py-4 px-4 font-bold text-slate-900">
                        <span>{fund.nickname || fund.name}</span>
                        <NoDataTag fund={fund} />
                        <span className="block text-xs font-normal text-slate-600">{fund.company} · קוד {fund.code}</span>
                      </td>
                      {activeTimeframes.map((tf) => (
                        <td key={tf.key} className="py-4 px-3 text-center tabular-nums text-sm text-slate-900">
                          <Return value={fund.returns[tf.key]} />
                        </td>
                      ))}
                      <td className="py-4 px-3 text-center" onClick={(e) => e.stopPropagation()}>
                        <JoinMonth fund={fund} onSetJoin={(v) => setJoin(fund, v)} empty="הוספת חודש" />
                        {fund.joinDate && <div className="mt-1"><JoinReturn fund={fund} /></div>}
                        {saveFailed === fund.id && <ErrorNotice className="mt-2 max-w-48 mx-auto">{SAVE_FAILED}</ErrorNotice>}
                      </td>
                      <td className="py-4 px-4 text-center" onClick={(e) => e.stopPropagation()}>
                        <div className="flex items-center justify-center gap-1.5">
                          <Button size="sm" onClick={() => openComparisonPanel(fund)}>
                            <BarChart3 className="w-4 h-4 text-amber-600" />השוואה
                          </Button>
                          <Button size="sm" onClick={() => openDeepDive(fund)}>
                            <ScanSearch className="w-4 h-4 text-amber-600" />פירוט
                          </Button>
                          <RowMenu align="left"
                            onRename={() => setRenaming({ fund, value: fund.nickname || fund.name })}
                            onRemove={() => setRemoving(fund)} />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            </>
          )}
        </div>

        {/* MOBILE: discreet data-freshness */}
        <p className="md:hidden text-center text-xs text-slate-600 pt-1">
          הנתונים נכונים ל{gemelMeta?.periodLabel || '-—'} · מקור: גמל-נט ופנסיה-נט
        </p>
        {watchlist.length > 0 && <Disclaimer className="text-center" />}
      </main>

      {!LOCAL_MODE && (
        <footer className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-8 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-slate-600">
          <span>חשבון: <bdi>{session.user?.email}</bdi></span>
          <a href="/terms" className="tap-area underline hover:text-slate-800">תנאי שימוש</a>
          <a href="/privacy" className="tap-area underline hover:text-slate-800">מדיניות פרטיות</a>
          <button onClick={() => setEmailPrefsOpen(true)} className="tap-area underline hover:text-slate-800 cursor-pointer">הודעות במייל</button>
          <button onClick={() => setDeletingAccount(true)} className="tap-area underline hover:text-status-lag cursor-pointer">מחיקת חשבון</button>
        </footer>
      )}

      {/* MOBILE: full-screen comparison sheet */}
      {isPanelOpen && (
        <MobileCompareSheet
          focusedFund={focusedFund} peers={sortedPeers} loading={panelLoading} onRetry={panelError && (() => openComparisonPanel(panelError))} timeframes={compareTimeframes}
          sortKey={panelSortKey} setSortKey={(k) => { setPanelSortKey(k); setPanelSortDirection('desc'); }}
          averages={categoryAverages} picker={<TimeframePicker compact selected={visibleTf} onToggle={toggleTf} />} peerCount={categoryPeers.length} source={panelSource}
          lateStartNote={panelLateStart && panelSortKey === 'sinceJoin' ? joinNote : null}
          onClose={closePanel} />
      )}

      {/* DESKTOP: SIDE PANEL DRAWER */}
      {isPanelOpen && <div onClick={closePanel} className="hidden md:block fixed inset-0 bg-slate-900/30 backdrop-blur-sm z-40" />}
      <aside ref={panelRef} role="dialog" aria-modal="true" aria-label="השוואה לקופות בקטגוריה" tabIndex={-1} inert={isPanelOpen ? undefined : ''}
        style={{ left: 0, top: 0, bottom: 0, transform: isPanelOpen ? 'translateX(0)' : 'translateX(-100%)' }}
        className={`hidden md:flex fixed w-full lg:w-[88%] max-w-[1280px] bg-white border-l border-slate-200 z-50 flex-col outline-none transition-transform duration-300 ease-in-out ${isPanelOpen ? 'shadow-2xl' : ''}`}>
        {panelLoading || !focusedFund ? (
          <>
            <div className="p-5 border-b border-slate-200 bg-slate-50 flex items-start justify-between">
              <h2 className="text-xl font-extrabold text-slate-900">{COMPARE_TITLE}</h2>
              <CloseButton onClick={closePanel} />
            </div>
            <div className="flex-1 flex items-center justify-center text-slate-400">
              {panelError ? <RetryNote onRetry={() => openComparisonPanel(panelError)} />
                : isPanelOpen && <Loader2 className="w-7 h-7 animate-spin" />}
            </div>
          </>
        ) : (
          <>
            <div className="p-5 border-b border-slate-200 bg-slate-50 flex items-start justify-between gap-6">
              <div className="flex-1 min-w-0">
                <h2 className="text-xl font-extrabold text-slate-900">{COMPARE_TITLE}</h2>
                <p className="mt-1 text-base font-bold text-slate-900">{fundName(focusedFund)}</p>
                <p className="text-xs text-slate-600">קוד {focusedFund.code} · <bdi>{focusedFund.category}</bdi> · {categoryPeers.length} קופות</p>
              </div>
              <CloseButton onClick={closePanel} />
            </div>

            <div className="px-6 py-3 border-b border-slate-200 text-xs text-slate-600 flex items-center justify-between gap-2 flex-wrap">
              {joinNote && (
                <div className="flex items-center gap-2"><Info className="w-4 h-4 text-slate-400 flex-shrink-0" />
                  <span>{joinNote}</span></div>
              )}
              <div className="ms-auto flex items-center gap-2">
              <TimeframePicker selected={visibleTf} onToggle={toggleTf} />
              <span className="text-xs font-medium text-slate-600">
                מיון לפי {compareTimeframes.find((t) => t.key === panelSortKey)?.label}, {panelSortDirection === 'desc' ? 'מהגבוה לנמוך' : 'מהנמוך לגבוה'}
              </span>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-6">
              <div className="border border-slate-200 rounded-xl overflow-x-auto shadow-sm">
                <table className="w-full text-right text-sm border-collapse">
                  <thead>
                    <tr className="bg-slate-100 border-b border-slate-200 text-xs text-slate-600 font-bold">
                      <th className="py-3.5 px-4 min-w-[270px]">שם הקופה</th>
                      {compareTimeframes.map((tf) => {
                        const isSorted = panelSortKey === tf.key;
                        return (
                          <th key={tf.key} aria-sort={!isSorted ? 'none' : panelSortDirection === 'desc' ? 'descending' : 'ascending'}
                            className={`p-0 transition ${isSorted ? 'bg-gold-soft text-gold-ink' : 'hover:bg-slate-200/60'}`}>
                            <button onClick={() => handlePanelSort(tf.key)}
                              className="w-full flex items-center justify-center gap-1 py-3.5 px-3 cursor-pointer select-none focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-slate-900">
                              <span>{tf.label}</span>
                              <ArrowUpDown aria-hidden="true" className={`w-3 h-3 ${isSorted ? 'text-gold-ink opacity-100' : 'opacity-30'}`} />
                            </button>
                          </th>
                        );
                      })}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 text-slate-800">
                    {sortedPeers.map((fund) => {
                      const isUserFund = fund.isOwned;
                      const isTop = fund.id === topPerformerId;
                      return (
                        <tr key={fund.id} className={`transition ${isUserFund ? 'bg-mine-soft shadow-[inset_-4px_0_0_var(--color-mine)]' : 'hover:bg-slate-50'}`}>
                          <td className="py-3.5 px-4">
                            <span className="font-bold text-slate-900">{fundName(fund)}</span>
                            {isTop && <span className="ms-2 inline-block whitespace-nowrap text-xs bg-amber-400 text-slate-900 font-bold px-2 py-0.5 rounded-full">מקום 1</span>}
                            {isUserFund && <MineTag className="ms-2" />}
                          </td>
                          {compareTimeframes.map((tf) => (
                            <td key={tf.key} className={`py-3.5 px-3 text-center tabular-nums text-sm ${panelSortKey === tf.key ? 'bg-gold-soft/50 font-semibold text-slate-900' : ''}`}>
                              <Return value={fund.returns[tf.key]} />
                            </td>
                          ))}
                        </tr>
                      );
                    })}
                    <tr className="bg-gold-soft font-bold text-gold-ink">
                      <td className="py-4 px-4"><div className="flex items-center gap-2">
                                                <span>ממוצע הקטגוריה</span>
                      </div></td>
                      {compareTimeframes.map((tf) => (
                        <td key={tf.key} className="py-4 px-3 text-center tabular-nums text-sm font-semibold"><Return value={categoryAverages[tf.key]} /></td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div className="p-4 border-t border-slate-200 bg-slate-50 text-xs text-slate-600">
              <span>{panelSource}</span>
              <Disclaimer className="mt-0.5" />
            </div>
          </>
        )}
      </aside>

      {/* SEARCH & ADD MODAL */}
      {isSearchModalOpen && (
        <Dialog label="הוספת קופה לתיק האישי" onClose={closeSearch} className="max-w-2xl overflow-hidden flex flex-col max-h-[85vh]">
            <div className="p-5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
              <div>
                <h3 className="text-base font-bold text-slate-900">הוספת קופה לתיק האישי</h3>
                <p className="text-xs text-slate-600">חיפוש והוספה של קופות לתיק האישי</p>
              </div>
              <CloseButton onClick={closeSearch} />
            </div>
            <div className="p-5 border-b border-slate-200 space-y-3 bg-white">
              <div className="relative">
                <Search className="absolute right-3.5 inset-y-0 my-auto h-4 w-4 text-slate-400" />
                <input type="text" data-autofocus aria-label="חיפוש קופה" value={addFundSearch} onChange={(e) => setAddFundSearch(e.target.value)}
                  placeholder="שם קופה, חברה או קוד"
                  className="field h-11 w-full pl-4 pr-10 bg-slate-50 border border-line-strong rounded-lg text-sm max-md:text-base text-slate-800 placeholder-slate-600 focus:bg-white transition" />
              </div>
              <div className="flex items-center gap-2 overflow-x-auto">
                {TYPE_FILTERS.map((type) => (
                  <FilterChip key={type} onClick={() => setSelectedTypeFilter(type)} selected={selectedTypeFilter === type}>{type === 'הכל' ? 'הכול' : type}</FilterChip>
                ))}
              </div>
            </div>
            {saveFailed === 'search' && <ErrorNotice className="mx-5 mt-4">{SAVE_FAILED}</ErrorNotice>}
            {saveFailed === 'full' && <ErrorNotice className="mx-5 mt-4">התיק מלא. צריך להסיר קופה כדי להוסיף אחרת.</ErrorNotice>}
            <div className="flex-1 overflow-y-auto p-5 divide-y divide-slate-100">
              {searchLoading || searchDoneKey !== searchKey ? (
                <div className="py-10 flex justify-center text-slate-400"><Loader2 className="w-6 h-6 animate-spin" /></div>
              ) : searchError ? (
                <div className="py-10"><RetryNote onRetry={runSearch} /></div>
              ) : searchResults.length === 0 ? (
                <div className="py-10 text-center text-sm text-slate-600">לא נמצאו קופות. אפשר לקצר את השם, או לחפש בכל הסוגים.</div>
              ) : searchResults.map((fund) => (
                <div key={fund.id} className="py-3.5 flex items-center justify-between gap-3 max-md:flex-col max-md:items-stretch max-md:gap-2 hover:bg-slate-50/50 px-2 transition">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                      <span className="text-sm font-bold text-slate-900">{fund.name}</span>
                      <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full border border-slate-200 flex-shrink-0">{fund.type}</span>
                      {fund.isOwned && <span className="inline-flex items-center gap-1 text-xs font-bold bg-slate-200 text-slate-900 px-2 py-0.5 rounded-full flex-shrink-0"><Check className="w-3 h-3" aria-hidden="true" />בתיק</span>}
                    </div>
                    <div className="text-xs text-slate-600 mt-0.5"><span className="max-md:hidden"><strong className="text-slate-900">קוד {fund.code}</strong> · </span>{fund.company} · {fund.category}</div>
                  </div>
                  {/* בנייד הכפתור מתחת לפרטים, ומספר הקופה לצידו: כך השם מקבל את כל הרוחב. */}
                  <div className="flex items-center justify-between gap-3 flex-shrink-0">
                    <strong className="md:hidden text-sm text-slate-900">קוד {fund.code}</strong>
                    {fund.isOwned
                      ? <Button size="sm" onClick={() => setRemoving(fund)} className="w-32"><Trash2 className="w-4 h-4" />הסרה</Button>
                      : <Button size="sm" variant="primary" disabled={togglingId !== null} onClick={() => addFromSearch(fund)} className="w-32"><Plus className="w-4 h-4" />הוספה לתיק</Button>}
                  </div>
                </div>
              ))}
            </div>
        </Dialog>
      )}

      {/* DEEP DIVE MODAL */}
      {deepDive && (
        <Dialog label={`פירוט: ${deepDive.name}`} onClose={closeDeepDive} className="max-w-4xl overflow-hidden flex flex-col max-h-[90vh]">
            <div className="p-5 border-b border-slate-200 flex items-start justify-between bg-slate-50">
              <div>
                <span className="text-xs font-bold bg-amber-100 text-amber-900 px-2.5 py-0.5 rounded-full border border-amber-200">פירוט לפי חודשים</span>
                <h2 className="text-xl font-extrabold text-slate-900 mt-1">{deepDive.name}</h2>
                {deepDive.company && <p className="text-xs text-slate-600">{deepDive.company} · {deepDive.category} · קוד {deepDive.code}</p>}
              </div>
              <CloseButton onClick={closeDeepDive} />
            </div>
            {deepDive.loading ? (
              <div className="p-16 flex justify-center text-slate-400"><Loader2 className="w-7 h-7 animate-spin" /></div>
            ) : deepDive.error ? (
              <div className="p-16"><RetryNote onRetry={() => openDeepDive(deepDive.fund)} /></div>
            ) : (
              <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="bg-blue-50/60 p-4 rounded-xl border border-blue-100">
                    <span className="text-xs font-semibold text-blue-800 block">חודשים מעל הממוצע</span>
                    <div className="mt-1"><span className="text-2xl font-extrabold text-blue-900">{deepWinRate?.wins} מתוך {deepWinRate?.total}</span></div>
                    <p className="text-xs text-blue-800 mt-1">ב-12 החודשים האחרונים</p>
                  </div>
                  <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                    <span className="text-xs font-semibold text-slate-600 block">מדד שארפ</span>
                    <div className="mt-1"><span className="text-2xl font-extrabold text-slate-900">{deepDive.sharpeRatio ?? <NoData />}</span></div>
                    <p className="text-xs text-slate-600 mt-1">תשואה ביחס לסיכון</p>
                  </div>
                  <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
                    <span className="text-xs font-semibold text-slate-600 block">דמי ניהול ממוצעים</span>
                    <div className="mt-1"><span className="text-2xl font-extrabold text-slate-900">{!deepDive.avgMgmtFee || deepDive.avgMgmtFee === '—' ? <NoData /> : deepDive.avgMgmtFee}</span></div>
                  </div>
                </div>

                <div className="border border-slate-200 rounded-xl overflow-hidden">
                  <div className="bg-slate-50 px-4 py-2.5 border-b border-slate-200 flex items-center gap-2">
                    <Trophy className="w-4 h-4 text-amber-500" />
                    <h3 className="text-sm font-bold text-slate-800">תשואה חודשית מול ממוצע הקטגוריה</h3>
                  </div>
                  <table className="w-full text-right text-sm">
                    <thead>
                      <tr className="bg-white border-b border-slate-200 text-xs text-slate-600 font-semibold">
                        <th className="py-2.5 px-4">חודש</th>
                        <th className="py-2.5 px-3 text-center">תשואת הקופה</th>
                        <th className="py-2.5 px-3 text-center">ממוצע קטגוריה</th>
                        <th className="py-2.5 px-3 text-center">פער מהממוצע</th>
                        <th className="py-2.5 px-4 text-center hidden sm:table-cell">תוצאה</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(deepDive.monthlyHistory || []).map((m) => {
                        const diff = m.fundReturn != null && m.catAvg != null ? m.fundReturn - m.catAvg : null;
                        const result = MONTH_RESULT[m.result] || MONTH_RESULT.none;
                        return (
                          <tr key={m.month} className={result.row}>
                            <td className="py-2.5 px-4 tabular-nums text-sm text-slate-600">{m.month}</td>
                            <td className="py-2.5 px-3 text-center tabular-nums text-sm font-bold text-slate-900"><Return value={m.fundReturn} /></td>
                            <td className="py-2.5 px-3 text-center tabular-nums text-sm text-slate-600"><Return value={m.catAvg} /></td>
                            <td className={`py-2.5 px-3 text-center tabular-nums text-sm font-bold ${result.text}`}><Return value={diff} signed /></td>
                            <td className="py-2.5 px-4 text-center hidden sm:table-cell">
                              <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${result.pill}`}>{result.label}</span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
        </Dialog>
      )}

      {/* RENAME MODAL */}
      {renaming && (
        <Dialog label="עריכת שם הקופה" onClose={closeRowDialog} className="max-w-sm p-5">
          <form onSubmit={(e) => { e.preventDefault(); doRename(); }}>
            <DialogTitle icon={<Pencil className="w-4 h-4 text-slate-600" />}>עריכת שם הקופה</DialogTitle>
            <p className="text-xs text-slate-600 mt-1 mb-3">{renaming.fund.name} · קוד {renaming.fund.code}</p>
            <input data-autofocus aria-label="שם הקופה" value={renaming.value}
              onChange={(e) => setRenaming({ ...renaming, value: e.target.value })}
              className="field h-11 w-full border border-line-strong rounded-lg px-3 text-sm max-md:text-base" />
            {saveFailed === 'dialog' && <ErrorNotice className="mt-3">{SAVE_FAILED}</ErrorNotice>}
            <div className="flex gap-2 mt-4">
              <Button type="submit" variant="primary" busy={rowBusy} disabled={!renaming.value.trim()} className="flex-1">שמירה</Button>
              <Button onClick={closeRowDialog}>ביטול</Button>
            </div>
          </form>
        </Dialog>
      )}

      {removing && (
        <ConfirmDialog title="הסרת קופה מהתיק" action="הסרה" busy={rowBusy} onConfirm={doRemove} onClose={closeRowDialog}
          error={saveFailed === 'dialog' && SAVE_FAILED}>
          להסיר את <strong className="text-slate-900">{removing.nickname || removing.name}</strong> מהמעקב? ניתן להוסיף אותה שוב בכל עת.
        </ConfirmDialog>
      )}

      {agentKeyOpen && <AgentKey onClose={() => setAgentKeyOpen(false)} />}

      {askAboutEmail && <EmailPrompt email={session.user?.email} onDone={setEmailPrefs} />}
      {emailPrefsOpen && <EmailPrefs onSaved={setEmailPrefs} onClose={() => setEmailPrefsOpen(false)} />}

      {deletingAccount && (
        <ConfirmDialog title="מחיקת חשבון" action="מחיקת החשבון" busy={rowBusy} onConfirm={deleteAccount} onClose={closeRowDialog}
          error={saveFailed === 'dialog' && 'המחיקה נכשלה. אפשר לנסות שוב בעוד רגע.'}>
          למחוק את החשבון ואת כל הקופות שהוספת? לא ניתן לשחזר אך ניתן להוסיף מחדש בעתיד.
        </ConfirmDialog>
      )}
    </div>
  );
}

function DialogTitle({ icon, children }) {
  return <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">{icon}{children}</h3>;
}

// אישור לפעולה שמוחקת משהו.
function ConfirmDialog({ title, action, busy, error, onConfirm, onClose, children }) {
  return (
    <Dialog label={title} onClose={onClose} className="max-w-sm p-5">
      <DialogTitle icon={<Trash2 className="w-4 h-4 text-status-lag" />}>{title}</DialogTitle>
      <p className="text-sm text-slate-600 mt-2">{children}</p>
      <ErrorNotice className="mt-3">{error}</ErrorNotice>
      <div className="flex gap-2 mt-4">
        <Button variant="danger" busy={busy} onClick={onConfirm} className="flex-1">{action}</Button>
        <Button onClick={onClose}>ביטול</Button>
      </div>
    </Dialog>
  );
}

// ---------- תפריט ⋯ לשורה/כרטיס: עריכת שם / הסרה ----------
// מיקום fixed (מחושב מהכפתור) כדי לא להיחתך ע"י overflow של הטבלה.
function RowMenu({ onRename, onRemove }) {
  const [pos, setPos] = useState(null); // {top, left} או null (סגור)
  const btnRef = useRef(null);
  const menuRef = useDialog(!!pos, () => setPos(null));
  const stop = (e) => e.stopPropagation();
  const toggle = (e) => {
    stop(e);
    if (pos) { setPos(null); return; }
    const r = btnRef.current.getBoundingClientRect();
    setPos({ top: r.bottom + 4, left: Math.max(8, r.right - 144) });
  };
  return (
    <div className="inline-block" onClick={stop}>
      <button ref={btnRef} onClick={toggle} title="אפשרויות" aria-label="אפשרויות" aria-haspopup="dialog" aria-expanded={!!pos}
        className="tap inline-flex items-center justify-center w-9 h-9 rounded-lg text-slate-600 hover:text-slate-700 hover:bg-slate-100 transition cursor-pointer">
        <MoreVertical className="w-4 h-4" />
      </button>
      {pos && (
        <>
          <div className="fixed inset-0 z-[55]" onClick={(e) => { stop(e); setPos(null); }} />
          <div ref={menuRef} role="dialog" aria-label="אפשרויות" tabIndex={-1}
            className="fixed z-[56] w-36 bg-white border border-slate-200 rounded-xl shadow-lg overflow-hidden py-1 outline-none"
            style={{ top: pos.top, left: pos.left }}>
            <button data-autofocus onClick={(e) => { stop(e); setPos(null); onRename(); }}
              className="tap w-full h-9 flex items-center gap-2 px-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition cursor-pointer">
              <Pencil className="w-4 h-4" /> עריכת שם
            </button>
            <button onClick={(e) => { stop(e); setPos(null); onRemove(); }}
              className="tap w-full h-9 flex items-center gap-2 px-3 text-sm font-semibold text-status-lag hover:bg-status-lag-soft/50 transition cursor-pointer">
              <Trash2 className="w-4 h-4" /> הסרה מהתיק
            </button>
          </div>
        </>
      )}
    </div>
  );
}

// ---------- בחירת טווחי הזמן שמוצגים להשוואה ----------
// compact: רק האייקון, כשאין מקום לטקסט (ההשוואה בנייד).
function TimeframePicker({ selected, onToggle, compact = false }) {
  const [pos, setPos] = useState(null); // {top, left} או null (סגור)
  const btnRef = useRef(null);
  const boxRef = useDialog(!!pos, () => setPos(null));
  const toggle = () => {
    if (pos) { setPos(null); return; }
    const r = btnRef.current.getBoundingClientRect();
    setPos({ top: r.bottom + 4, left: Math.max(8, Math.min(r.left, window.innerWidth - 200)) });
  };
  return (
    <div className="inline-block flex-shrink-0">
      <button ref={btnRef} onClick={toggle} aria-haspopup="dialog" aria-expanded={!!pos} title="בחירת טווחי זמן להשוואה" aria-label={compact ? 'בחירת טווחים' : undefined}
        className={`tap h-9 inline-flex items-center gap-1.5 text-sm font-semibold px-3 rounded-lg border transition cursor-pointer ${
          pos ? 'bg-slate-100 border-slate-900 text-slate-900' : 'bg-white border-line-strong text-slate-600 hover:border-slate-900'}`}>
        <SlidersHorizontal className={compact ? 'w-5 h-5' : 'w-4 h-4'} />
        {!compact && <span>טווחים</span>}
        {!compact && !isDefaultTimeframes(selected) && <span className="text-xs font-bold bg-slate-900 text-amber-400 rounded-full px-1.5">{selected.length}</span>}
      </button>
      {pos && createPortal(
        <>
          <div className="fixed inset-0 z-[55]" onClick={() => setPos(null)} />
          <div ref={boxRef} role="dialog" aria-label="טווחים להשוואה" tabIndex={-1}
            className="fixed z-[56] w-48 bg-white border border-slate-200 rounded-xl shadow-lg py-2 outline-none"
            style={{ top: pos.top, left: pos.left }} dir="rtl">
            <div className="px-3 pb-1.5 text-xs font-bold text-slate-600">טווחים להשוואה</div>
            {TIMEFRAMES.map((t) => {
              const on = selected.includes(t.key);
              const last = on && selected.length === 1;
              return (
                <label key={t.key} title={last ? 'צריך להשאיר לפחות טווח אחד' : undefined}
                  className={`tap flex items-center gap-2 px-3 py-1.5 text-sm text-slate-700 ${last ? 'opacity-60 cursor-not-allowed' : 'hover:bg-slate-50 cursor-pointer'}`}>
                  <input type="checkbox" checked={on} disabled={last} onChange={() => onToggle(t.key)}
                    className="accent-slate-900 w-4 h-4" />
                  {t.label}
                </label>
              );
            })}
          </div>
        </>,
        document.body,
      )}
    </div>
  );
}

// ---------- Mobile: portfolio fund card ----------
// חודש ההצטרפות, במובייל ובדסקטופ. בורר החודש של הדפדפן שקוף ומונח מעל הטקסט: כך התאריך
// מוצג בעברית ובעיצוב שלנו, והלחיצה עדיין פותחת את הבורר הרגיל.
function JoinMonth({ fund, onSetJoin, prefix, empty }) {
  const [draft, setDraft] = useState(null); // מה שמוקלד עכשיו, לפני שזה חודש שלם
  if (!HAS_MONTH_PICKER) {
    const saved = fund.joinDate ? ymSlash(fund.joinDate) : '';
    const text = draft ?? saved;
    const commit = () => {
      const ym = text.trim() ? parseMonth(text) : '';
      if (ym !== null && ym !== (fund.joinDate || '')) onSetJoin(ym || null);
      if (ym !== null) setDraft(null);
    };
    return (
      <label className="inline-flex items-center gap-1 text-xs text-slate-600 whitespace-nowrap">
        {prefix}
        <input type="text" inputMode="numeric" dir="ltr" aria-label="חודש הצטרפות" placeholder="MM/YYYY" value={text}
          aria-invalid={text.trim() !== '' && parseMonth(text) === null}
          onChange={(e) => setDraft(e.target.value)} onBlur={commit}
          onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); }}
          className="field tap h-9 w-24 px-1.5 text-center font-semibold text-slate-800 text-sm max-md:text-base border border-line-strong rounded-lg aria-[invalid=true]:border-status-lag" />
      </label>
    );
  }
  const onMonth = (e) => {
    const ym = e.target.value ? parseMonth(e.target.value) : '';
    if (ym === null) { setDraft(e.target.value); return; }
    setDraft(null);
    onSetJoin(ym || null);
  };
  const openPicker = (e) => { try { e.currentTarget.showPicker?.(); } catch { /* הבורר נפתח גם לבד */ } };
  return (
    <span className="relative inline-flex items-center gap-1 text-xs text-slate-600 whitespace-nowrap rounded-lg focus-within:outline-2 focus-within:outline-offset-4 focus-within:outline-slate-900">
      {fund.joinDate ? <>{prefix}<span className="font-semibold text-slate-800">{ymLabel(fund.joinDate)}</span></> : empty}
      <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
      <input type="month" aria-label="חודש הצטרפות" value={draft ?? ymToInput(fund.joinDate)} max={thisMonth()}
        onClick={openPicker} onChange={onMonth} onBlur={() => setDraft(null)}
        className="absolute -inset-y-3.5 inset-x-0 w-full opacity-0 cursor-pointer" />
    </span>
  );
}

function JoinReturn({ fund }) {
  const v = fund.returnSinceJoin;
  const late = lateStart(fund.joinDate, fund.sinceFrom);
  return (
    <span className="inline-block text-center">
      <span className="text-sm font-bold text-slate-900"><Return value={v} /></span>
      {late && (
        <span title="אין נתונים רציפים לקופה לפני החודש הזה, ולכן זו לא התשואה המלאה מאז ההצטרפות"
          className="block text-xs text-slate-600 whitespace-nowrap">רק מאז {ymSlash(late)}</span>
      )}
    </span>
  );
}

// תוצאת חודש בפירוט מול ממוצע הקטגוריה (מחושבת בשרת). none = חסר נתון, ואין מה להשוות.
const MONTH_RESULT = {
  win: { label: 'מעל הממוצע', row: 'bg-status-top-soft/25', text: 'text-status-top', pill: 'bg-status-top-soft text-status-top' },
  lag: { label: 'מתחת לממוצע', row: 'bg-status-lag-soft/25', text: 'text-status-lag', pill: 'bg-status-lag-soft text-status-lag' },
  tie: { label: 'שווה לממוצע', row: '', text: 'text-slate-700', pill: 'bg-slate-100 text-slate-600' },
  none: { label: 'אין נתון', row: '', text: 'text-slate-600', pill: 'bg-slate-100 text-slate-600' },
};

function RetryNote({ onRetry }) {
  return (
    <div role="alert" className="text-center text-sm text-slate-600">
      <p>הטעינה נכשלה. ייתכן שיש תקלה זמנית במקור הנתונים או בחיבור.</p>
      <Button variant="primary" onClick={onRetry} className="mt-4">ניסיון נוסף</Button>
    </div>
  );
}

// קופה בלי תשואת שנה (למשל חדשה): אין מול מה להשוות, והיא לא נספרת בכרטיסי המצב.
function NoDataTag({ fund }) {
  if (fundStatus(fund).key !== 'none') return null;
  return <>{' '}<span className="inline-block whitespace-nowrap text-xs font-semibold text-slate-700 bg-slate-200 px-2 py-0.5 rounded-full">אין מספיק נתונים</span></>;
}

// גילוי נאות, מתחת לכל מסך שמשווה תשואות.
function Disclaimer({ className = '' }) {
  return <p className={`text-xs text-slate-600 ${className}`}>גמלע Wise מציג מידע ואינו ייעוץ השקעות. תשואת עבר אינה מבטיחה תשואה עתידית. עשויות להיות סטיות בנתונים ויש להסתמך על כלים רשמיים של רשות שוק ההון.</p>;
}

// הסינון לא השאיר אף קופה.
function NoMatches({ status, search, onClear }) {
  return (
    <div role="status" className="px-6 py-12 text-center text-sm text-slate-600">
      <strong className="block mb-1 text-base text-slate-900">אין קופות {status && !search ? STATUS[status].label : 'שמתאימות לסינון'}</strong>
      <p>{status && !search ? NO_MATCHES[status] : <>
        אף קופה בתיק לא מתאימה לחיפוש <bdi className="font-semibold text-slate-900">{search}</bdi>{status && ` בין הקופות ${STATUS[status].label}`}.
      </>}</p>
      <Button onClick={onClear} className="mt-5">הצגת כל הקופות</Button>
    </div>
  );
}
const NO_MATCHES = {
  top: 'אין כרגע בתיק קופה שנמצאת לפחות אחוז אחד מעל ממוצע הקטגוריה.',
  avg: 'אין כרגע בתיק קופה שנמצאת עד אחוז אחד מממוצע הקטגוריה.',
  lag: 'אין כרגע בתיק קופה שנמצאת יותר מאחוז אחד מתחת לממוצע הקטגוריה.',
};

// הטעינה נכשלה. עם תיק שכבר מוצג זו רק שורה מעליו.
function LoadError({ hasData, onRetry }) {
  return (
    <div role="alert" className={hasData
      ? 'px-4 py-2.5 bg-status-lag-soft text-sm text-status-lag flex flex-wrap items-center justify-between gap-2'
      : 'px-6 py-12 text-center text-sm text-slate-600'}>
      <p>{hasData ? 'העדכון נכשל. מוצגים הנתונים מהטעינה הקודמת.' : (
        <><strong className="block mb-1 text-base text-slate-900">לא הצלחנו לטעון את התיק</strong>הקופות שלך שמורות. ייתכן שיש תקלה זמנית במקור הנתונים או בחיבור.</>
      )}</p>
      {hasData
        ? <button onClick={onRetry} className="tap-area font-bold underline cursor-pointer">ניסיון נוסף</button>
        : <Button variant="primary" onClick={onRetry} className="mt-5">ניסיון נוסף</Button>}
    </div>
  );
}

// שורת "מאז הצטרפות" בכרטיס.
function JoinRow({ fund, onSetJoin }) {
  return (
    <div className="mt-2 bg-slate-50 rounded-lg px-3 py-2.5 flex items-center justify-between gap-3 text-xs" onClick={(e) => e.stopPropagation()}>
      <JoinMonth fund={fund} onSetJoin={onSetJoin} prefix="מאז הצטרפות " empty="הוספת חודש הצטרפות" />
      {fund.joinDate && <JoinReturn fund={fund} />}
    </div>
  );
}

function FundCard({ fund, timeframes, onCompare, onDeep, onSetJoin, joinFailed, onRename, onRemove }) {
  return (
    <div className="p-4 bg-white border-y border-slate-200 last:border-b-0 active:bg-slate-50 transition" onClick={onCompare}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="font-bold text-slate-900 text-sm">{fund.nickname || fund.name}<NoDataTag fund={fund} /></div>
          <div className="text-xs text-slate-600 mt-0.5 truncate">{fund.company} · קוד {fund.code}</div>
        </div>
        <div className="flex items-center gap-1 flex-shrink-0">
          <span className="text-xs font-semibold text-slate-600 bg-slate-100 border border-slate-200 px-2 py-0.5 rounded-full">{fund.type}</span>
          <RowMenu align="left" onRename={onRename} onRemove={onRemove} />
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2 mt-3">
        {timeframes.map((tf) => {
          const v = fund.returns[tf.key];
          return (
            <div key={tf.key} className="bg-slate-50 rounded-lg px-2 py-1.5 text-center">
              <div className="text-xs text-slate-600 font-medium">{tf.label}</div>
              <div className="text-sm font-bold text-slate-900"><Return value={v} /></div>
            </div>
          );
        })}
      </div>
      <JoinRow fund={fund} onSetJoin={onSetJoin} />
      {joinFailed && <ErrorNotice className="mt-2">{SAVE_FAILED}</ErrorNotice>}
      <div className="flex gap-2 mt-3" onClick={(e) => e.stopPropagation()}>
        <Button variant="primary" onClick={onCompare} className="flex-1"><BarChart3 className="w-4 h-4" />השוואה</Button>
        <Button onClick={onDeep} className="flex-1"><ScanSearch className="w-4 h-4 text-amber-600" />פירוט</Button>
      </div>
    </div>
  );
}

// ---------- Mobile: category comparison full-screen sheet ----------
const COMPARE_TITLE = 'השוואה לקופות בקטגוריה';
const fundName = (fund) => fund.name.replace('S&P 500', 'S&P\u00a0500');

function MobileCompareSheet({ focusedFund, peers, loading, onRetry, timeframes, sortKey, setSortKey, averages, peerCount, source, lateStartNote, picker, onClose }) {
  const ref = useDialog(true, onClose);
  const avg = averages[sortKey];
  return (
    <div ref={ref} role="dialog" aria-modal="true" aria-label={COMPARE_TITLE} tabIndex={-1}
      className="md:hidden fixed inset-0 z-50 bg-slate-100 flex flex-col outline-none" dir="rtl">
      <div className="bg-slate-50 px-4 py-2 flex items-center justify-between gap-2 flex-shrink-0 border-b border-slate-200">
        <h2 className="text-xl font-extrabold text-slate-900">{COMPARE_TITLE}</h2>
        <CloseButton onClick={onClose} />
      </div>

      {loading || !focusedFund ? (
        <div className="flex-1 flex items-center justify-center text-slate-400">
          {onRetry ? <RetryNote onRetry={onRetry} /> : <Loader2 className="w-7 h-7 animate-spin" />}
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto">
          <div className="bg-white px-4 pt-4 pb-1">
            <h3 className="text-base font-bold text-slate-900">{fundName(focusedFund)}</h3>
            <p className="text-xs font-medium text-slate-600"><bdi>{focusedFund.category}</bdi> · {peerCount} קופות</p>
          </div>
          <div className="sticky top-0 z-10 bg-white border-b border-slate-200 pe-4 py-3 flex items-center gap-2">
            <div role="group" aria-label="תקופה" className="flex-1 flex items-center gap-2 overflow-x-auto min-w-0 ps-4">
              {timeframes.map((t) => (
                <FilterChip key={t.key} onClick={() => setSortKey(t.key)} selected={sortKey === t.key}>{t.label}</FilterChip>
              ))}
            </div>
            {picker}
          </div>

          <div className="p-4 space-y-4">
            {lateStartNote && <p className="text-xs font-medium text-slate-600">{lateStartNote}</p>}

            <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
              <div className="px-4 py-2 bg-slate-50 border-b border-slate-200 flex justify-between gap-3 text-xs font-medium text-slate-600">
                <span>שם הקופה</span>
                <span>תשואה ופער מהממוצע</span>
              </div>
              <ol className="divide-y divide-slate-200">
                {peers.map((fund) => <PeerRow key={fund.id} fund={fund} rank={placeOf(peers, fund.id, sortKey).rank} sortKey={sortKey} avg={avg} />)}
              </ol>
              <div className="px-4 py-3 bg-gold-soft text-gold-ink flex items-center justify-between gap-3 text-sm font-bold">
                <span>ממוצע הקטגוריה</span>
                <Return value={avg} />
              </div>
            </div>

            <div className="text-xs text-slate-600">
              <p>{source}</p>
              <Disclaimer />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// קו במקום מספר. קורא מסך אומר "אין נתון" ולא מדלג על הקו.
function NoData() {
  return <span role="img" aria-label="אין נתון" className="text-slate-600">—</span>;
}

// תשואה, או פער מהממוצע (signed: עם פלוס או מינוס).
function Return({ value, signed = false }) {
  return value == null ? <NoData /> : <span dir="ltr" className="tabular-nums">{pct(value, signed)}</span>;
}

function PeerRow({ fund, rank, sortKey, avg }) {
  const value = fund.returns[sortKey];
  const gap = value != null && avg != null ? value - avg : null;
  return (
    <li className={`px-4 py-3 flex items-center gap-3 ${fund.isOwned ? 'bg-mine-soft shadow-[inset_-4px_0_0_var(--color-mine)]' : ''}`}>
      <span className={`w-6 h-6 flex-shrink-0 inline-flex items-center justify-center rounded-full text-sm font-bold tabular-nums ${rank === 1 ? 'bg-amber-400 text-slate-900' : 'text-slate-600'}`}>{rank}</span>
      <div className="flex-1 min-w-0">
        <div className="text-sm font-bold text-slate-900 text-balance">{fundName(fund)}</div>
        {fund.isOwned && <MineTag className="mt-1" />}
      </div>
      <div className="flex-shrink-0 text-end">
        <div className="text-sm font-semibold text-slate-900"><Return value={value} /></div>
        {gap != null && <div className={`text-xs font-medium tabular-nums ${gapColor(gap)}`}><Return value={gap} signed /><span className="sr-only"> מהממוצע</span></div>}
      </div>
    </li>
  );
}

// מסך הפתיחה לתיק ריק: מה האפליקציה עושה ומה הצעד הראשון.
const WELCOME_STEPS = [
  { title: 'הוספת הקופות שלך', text: 'קרן השתלמות, גמל, גמל להשקעה, חיסכון לכל ילד ופנסיה, מכל החברות.' },
  { title: 'הדירוג של כל קופה', text: 'מובילה, בממוצע או בפיגור מול ממוצע הקטגוריה ב-12 החודשים האחרונים.' },
  { title: 'השוואה לעומק', text: 'מול הקופות של 12 החברות המרכזיות באותו מסלול השקעה, וגם מאז ההצטרפות.' },
];

function EmptyWelcome({ onAdd }) {
  return (
    <div className="px-6 py-12 sm:py-16 text-center">
      <div className="w-14 h-14 rounded-2xl bg-slate-900 text-amber-400 flex items-center justify-center mx-auto shadow-md"><Layers className="w-7 h-7" /></div>
      <h3 className="mt-5 text-xl font-extrabold text-slate-900">ברוכים הבאים לגמלע Wise</h3>
      <p className="mt-2 text-sm text-slate-600 max-w-xl mx-auto">
        כאן אפשר לראות איך כל קופה שלך עומדת מול הקופות באותו מסלול.
      </p>
      <ol className="mt-8 grid gap-3 sm:grid-cols-3 max-w-3xl mx-auto text-right">
        {WELCOME_STEPS.map((s, i) => (
          <li key={s.title} className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <span className="inline-flex w-6 h-6 items-center justify-center rounded-full bg-amber-100 text-amber-800 text-xs font-extrabold">{i + 1}</span>
            <p className="mt-2 text-sm font-bold text-slate-900">{s.title}</p>
            <p className="mt-1 text-xs text-slate-600 leading-relaxed">{s.text}</p>
          </li>
        ))}
      </ol>
      <Button variant="primary" onClick={onAdd} className="mt-8">
        <Plus className="w-4 h-4" /><span>הוספת קופה ראשונה</span>
      </Button>
      {LOCAL_MODE && (
        <p className="mt-4 text-xs text-slate-600">הנתונים הרשמיים מגמל-נט ופנסיה-נט. התיק נשמר רק במחשב שלך.</p>
      )}
    </div>
  );
}

// הסימן הפנימי של CheckCircle2 ו-AlertCircle, בלי העיגול ומוגדל לגודל של TrendingUp.
const innerIcon = (d, weight = 1) => ({ className, strokeWidth }) => (
  <svg viewBox="6.5 6.5 11 11" className={className} fill="none" stroke="currentColor"
    strokeWidth={strokeWidth * weight * 11 / 24} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);
const CheckMark = innerIcon('m9 12 2 2 4-4');
const AlertMark = innerIcon('M12 8.4v4.2M12 15.4h.01', 1.4);

// מעל הממוצע, סביבו או מתחתיו. אותם צבעי מצב כמו בפירוט ובעמוד הבית, בלי רקע.
const KPI_ICONS = {
  top: [TrendingUp, 'text-status-top'],
  avg: [CheckMark, 'text-status-avg'],
  lag: [AlertMark, 'text-status-lag'],
};

function KpiCard({ status, value, title, note, active, onClick }) {
  const [Icon, color] = KPI_ICONS[status];
  return (
    <button type="button" onClick={onClick} aria-pressed={active}
      className={`w-full bg-white p-3 md:p-4 rounded-xl border shadow-sm flex items-center justify-center md:justify-between text-center md:text-right transition cursor-pointer ${active ? 'border-slate-900 ring-1 ring-slate-900' : 'border-slate-200 hover:border-slate-300'}`}>
      <div>
        <span className="text-xs font-medium text-slate-600 block">{title}</span>
        <span className="mt-1 text-2xl font-extrabold text-slate-900 block">{value}</span>
        {/* בנייד רק הכותרת והמספר, כדי שהקופה הראשונה תיראה בלי גלילה */}
        <span className="sr-only md:not-sr-only">
          <span className="block text-xs text-slate-600 mt-1">{note}</span>
          <span className={`block text-xs font-semibold mt-1 ${active ? 'text-slate-900' : 'text-slate-600'}`}>
            {active ? 'הצגת כל הקופות' : 'סינון הרשימה'}
          </span>
        </span>
      </div>
      <Icon className={`hidden md:block w-6 h-6 flex-shrink-0 ${color}`} strokeWidth={1.75} aria-hidden="true" />
    </button>
  );
}
