import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRight, Loader2 } from 'lucide-react';
import { api } from './api';
import Dialog from './Dialog';
import { Button, CloseButton, ErrorNotice } from './ui';
import { initialPick, itemsToSave, listChange, ymSlash } from './logic';

// הוספת כמה קופות יחד: מדביקים רשימה (או מגיעים מקישור מוכן), רואים למה כל שורה הותאמה,
// ורק מה שמסומן נשמר. שום דבר לא נשמר לפני הלחיצה על ההוספה.

const countLabel = (n) => (n === 1 ? 'שמירת קופה אחת בתיק' : `שמירת ${n} קופות בתיק`);

// מה יקרה לקופה שנבחרה, במילים.
function changeText(fund, joinDate) {
  const month = joinDate && ymSlash(joinDate);
  switch (listChange(fund, joinDate)) {
    case 'add': return month ? `חודש הצטרפות: ${month}` : null;
    case 'date': return `כבר בתיק. יתווסף חודש הצטרפות: ${month}`;
    case 'replace': return `כבר בתיק עם חודש הצטרפות ${ymSlash(fund.joinDate)}. סימון יחליף אותו ב-${month}`;
    default: return 'כבר בתיק';
  }
}

function Row({ item, pick, onPick }) {
  const fund = item.options.find((o) => o.id === pick.fundId);
  const canSave = fund && listChange(fund, item.joinDate) !== 'none';
  const note = fund && changeText(fund, item.joinDate);
  return (
    <li className="py-3.5 flex items-start gap-3">
      <input type="checkbox" checked={Boolean(canSave && pick.checked)} disabled={!canSave}
        onChange={(e) => onPick({ ...pick, checked: e.target.checked })}
        aria-label={`לשמור: ${fund?.name || item.text}`} className="accent-slate-900 w-5 h-5 mt-0.5 flex-shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="text-xs text-slate-600 break-words">מהרשימה: <bdi>{item.text}</bdi></p>
        {item.status === 'choose' && (
          <select aria-label={`בחירת קופה עבור ${item.text}`} value={pick.fundId}
            onChange={(e) => {
              const chosen = item.options.find((o) => o.id === e.target.value);
              onPick({ fundId: e.target.value, checked: Boolean(chosen) && ['add', 'date'].includes(listChange(chosen, item.joinDate)) });
            }}
            className="field mt-1.5 h-11 w-full px-3 bg-white border border-slate-300 rounded-lg text-sm max-md:text-base text-slate-900">
            <option value="">צריך לבחור קופה</option>
            {item.options.map((o) => <option key={o.id} value={o.id}>{o.name} · {o.type} · {o.fund_id}</option>)}
          </select>
        )}
        {item.status === 'choose' && item.moreOptions && (
          <p className="mt-1 text-xs text-slate-600">יש עוד קופות מתאימות. שם מלא יותר או מספר קופה יצמצמו את הבחירה.</p>
        )}
        {item.status === 'missing' && <p className="mt-0.5 text-sm font-semibold text-status-lag">לא נמצאה קופה מתאימה</p>}
        {fund && (<>
          {item.status === 'found' && <p className="mt-0.5 text-sm font-bold text-slate-900">{fund.name}</p>}
          <p className="mt-0.5 text-xs text-slate-600">{fund.company} · {fund.type} · קוד {fund.fund_id}</p>
          {note && <p className="mt-0.5 text-xs font-semibold text-slate-700">{note}</p>}
        </>)}
        {item.invalidJoinDate && <p className="mt-0.5 text-xs font-semibold text-status-lag">חודש ההצטרפות לא תקין, ולכן לא יישמר</p>}
      </div>
    </li>
  );
}

export default function AddList({ initialText = '', onClose, onSaved }) {
  const [text, setText] = useState(initialText);
  const [matched, setMatched] = useState(null); // {items, skipped}
  const [picks, setPicks] = useState([]);
  const [busy, setBusy] = useState(Boolean(initialText));
  const [err, setErr] = useState(null);
  const request = useRef(0);

  const match = useCallback(async (value) => {
    const current = ++request.current;
    setBusy(true); setErr(null);
    try {
      const result = await api.matchList(value);
      if (current !== request.current) return;
      if (!result.items.length) { setErr('לא נמצאו קופות ברשימה.'); return; }
      setMatched(result);
      setPicks(result.items.map(initialPick));
    } catch {
      if (current === request.current) setErr('בדיקת הרשימה נכשלה. אפשר לנסות שוב בעוד רגע.');
    } finally { if (current === request.current) setBusy(false); }
  }, []);

  useEffect(() => { if (initialText) match(initialText); }, [initialText, match]);

  const toSave = matched ? itemsToSave(matched.items, picks) : [];

  const save = async () => {
    setBusy(true); setErr(null);
    try {
      const { results } = await api.addFunds(toSave);
      const failed = results.filter((r) => !['added', 'updated', 'already'].includes(r.status));
      await onSaved();
      if (failed.length) setErr(`לא נשמרו: ${failed.map((r) => r.fund_id).join(', ')}. שאר הקופות נשמרו.`);
      else onClose();
    } catch { setErr('השמירה לא הושלמה. אפשר ללחוץ שוב, וקופות שכבר נשמרו לא יוכפלו.'); } finally { setBusy(false); }
  };

  return (
    <Dialog label="הוספת רשימת קופות" onClose={onClose} className="max-w-2xl overflow-hidden flex flex-col max-h-[85vh]">
      <div className="p-5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
        <div>
          <h3 className="text-base font-bold text-slate-900">הוספת רשימת קופות</h3>
          <p className="text-xs text-slate-600">{matched ? 'שום דבר עוד לא נשמר. כדאי לבדוק שכל קופה זוהתה נכון' : 'מדביקים את הרשימה ובודקים אותה לפני השמירה'}</p>
        </div>
        <CloseButton onClick={onClose} />
      </div>

      {matched ? (<>
        <ul className="flex-1 overflow-y-auto px-5 divide-y divide-slate-100">
          {matched.items.map((item, i) => (
            <Row key={i} item={item} pick={picks[i]} onPick={(p) => setPicks((all) => all.map((x, k) => (k === i ? p : x)))} />
          ))}
          {matched.skipped > 0 && <li className="py-3.5 text-sm font-semibold text-status-lag">הרשימה ארוכה מדי, ו-{matched.skipped} השורות האחרונות לא נבדקו.</li>}
        </ul>
        <div className="p-5 border-t border-slate-200 space-y-3">
          <ErrorNotice>{err}</ErrorNotice>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button onClick={() => { setMatched(null); setErr(null); }} disabled={busy}><ArrowRight className="w-4 h-4" />עריכת הרשימה</Button>
            <Button variant="primary" onClick={save} busy={busy} disabled={!toSave.length}>
              {toSave.length ? countLabel(toSave.length) : 'לא נבחרו קופות'}
            </Button>
          </div>
        </div>
      </>) : busy && initialText && text === initialText ? (
        <div role="status" aria-label="הרשימה בבדיקה" className="p-16 flex justify-center text-slate-400"><Loader2 className="w-7 h-7 animate-spin" /></div>
      ) : (
        <form className="p-5 space-y-3" onSubmit={(e) => { e.preventDefault(); if (text.trim()) match(text); }}>
          <label htmlFor="fund-list" className="block text-sm font-bold text-slate-700">קופה בכל שורה: מספר או שם, ואפשר להוסיף חודש הצטרפות</label>
          <textarea id="fund-list" data-autofocus rows={8} maxLength={20000} value={text} onChange={(e) => setText(e.target.value)}
            placeholder={'154 01/2020\nמיטב השתלמות מניות'}
            className="field w-full p-3 bg-slate-50 border border-slate-300 rounded-lg text-sm max-md:text-base text-slate-900 placeholder-slate-600 focus:bg-white" />
          <ErrorNotice>{err}</ErrorNotice>
          <div className="flex justify-end">
            <Button type="submit" variant="primary" busy={busy} disabled={!text.trim()}>בדיקת הרשימה</Button>
          </div>
        </form>
      )}
    </Dialog>
  );
}
