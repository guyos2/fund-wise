import React, { useCallback, useEffect, useState } from 'react';
import { Bot, Copy, Loader2 } from 'lucide-react';
import { api } from './api';
import Dialog from './Dialog';
import posthog from './posthog.js';
import { Button, CloseButton, ErrorNotice } from './ui';

// חיבור אייג׳נט: יצירה, החלפה וביטול של המפתח האישי. המפתח מוצג פעם אחת, מיד אחרי היצירה.

const date = (iso) => new Date(iso).toLocaleDateString('he-IL', { day: 'numeric', month: 'long', year: 'numeric' });

// מה שמדביקים לאייג׳נט: איפה ההוראות, מה המפתח, ולאן מותר לשלוח אותו.
const agentText = (key) => [
  "זה מפתח לתיק שלי בגמלע Wise. צריך לקרוא קודם את ההוראות:",
  `${window.location.origin}/llms.txt`,
  `המפתח סודי, ואפשר לשלוח אותו רק אל ${window.location.origin}`,
  key,
].join('\n');

const CONFIRM = {
  replace: { text: 'המפתח הקיים יפסיק לעבוד מיד, וצריך יהיה לתת לאייג׳נט את המפתח החדש.', action: 'החלפת המפתח' },
  revoke: { text: 'האייג׳נט יפסיק לראות את התיק ולשנות אותו. אפשר ליצור מפתח חדש בכל עת.', action: 'ביטול המפתח' },
};

export default function AgentKey({ onClose }) {
  const [info, setInfo] = useState(undefined); // undefined=טוען, null=אין מפתח
  const [newKey, setNewKey] = useState(null);
  const [confirming, setConfirming] = useState(null); // 'replace' | 'revoke'
  const [copied, setCopied] = useState(null); // 'text' | 'key' | 'failed'
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);

  const load = useCallback(() => {
    setErr(null);
    api.agentKey().then(setInfo).catch(() => setErr('הטעינה נכשלה. אפשר לנסות שוב בעוד רגע.'));
  }, []);
  useEffect(load, [load]);

  const run = async (action) => {
    setBusy(true); setErr(null);
    try { await action(); setConfirming(null); }
    catch { setErr('הפעולה נכשלה. אפשר לנסות שוב בעוד רגע.'); }
    finally { setBusy(false); }
  };
  const create = () => run(async () => {
    const { key, ...created } = await api.createAgentKey();
    posthog.capture('agent_key_created', { replaced: Boolean(info) });
    setInfo(created); setNewKey(key); setCopied(null);
  });
  const revoke = () => run(async () => {
    await api.deleteAgentKey();
    posthog.capture('agent_key_revoked');
    setInfo(null); setNewKey(null);
  });

  const copy = async (text, what) => {
    try {
      await navigator.clipboard.writeText(text);
      posthog.capture('agent_key_copied', { with_instructions: what === 'text' });
      setCopied(what);
    } catch { setCopied('failed'); }
  };

  return (
    <Dialog label="חיבור אייג׳נט" onClose={onClose} className="max-w-md p-5 max-h-[90vh] overflow-y-auto">
      <div className="flex items-center justify-between gap-3">
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900"><Bot className="w-5 h-5 text-slate-600" aria-hidden="true" />חיבור אייג׳נט</h3>
        <CloseButton onClick={onClose} />
      </div>
      <p className="mt-2 text-sm text-slate-600 leading-relaxed">
        מפתח אישי מאפשר לאייג׳נט AI לראות את התיק שלך ולשנות אותו, בלי להיכנס לחשבון. הוא לא יכול למחוק את החשבון.
      </p>

      {info === undefined ? !err && (
        <div role="status" aria-label="טעינה" className="py-8 flex justify-center text-slate-400"><Loader2 className="w-6 h-6 animate-spin" /></div>
      ) : confirming ? (
        <div className="mt-4">
          <p className="text-sm font-semibold text-slate-900">{CONFIRM[confirming].text}</p>
          <div className="flex gap-2 mt-4">
            <Button variant="danger" busy={busy} onClick={confirming === 'revoke' ? revoke : create} className="flex-1">{CONFIRM[confirming].action}</Button>
            <Button disabled={busy} onClick={() => { setConfirming(null); setErr(null); }}>חזרה</Button>
          </div>
        </div>
      ) : newKey ? (
        <div className="mt-4">
          <p className="text-sm font-bold text-slate-900">המפתח מוצג רק עכשיו. צריך להעתיק אותו לפני שסוגרים את החלון.</p>
          <code dir="ltr" aria-label="המפתח" className="ph-no-capture block mt-2 p-3 rounded-lg bg-slate-100 border border-slate-200 text-sm text-slate-900 break-all select-all">{newKey}</code>
          <div className="flex flex-wrap gap-2 mt-3">
            <Button variant="primary" onClick={() => copy(agentText(newKey), 'text')} className="flex-1"><Copy className="w-4 h-4" aria-hidden="true" />{copied === 'text' ? 'הועתק ✓' : "העתקה עם הוראות לאייג׳נט"}</Button>
            <Button onClick={() => copy(newKey, 'key')}>{copied === 'key' ? 'הועתק ✓' : 'רק המפתח'}</Button>
          </div>
          <p role="status" className="sr-only">{(copied === 'text' || copied === 'key') && 'הועתק'}</p>
          {copied === 'failed' && <ErrorNotice className="mt-3">ההעתקה נכשלה. אפשר לסמן את המפתח ולהעתיק ידנית.</ErrorNotice>}
          <p className="mt-3 text-sm text-slate-600 leading-relaxed">מי שמחזיק במפתח יכול לראות ולשנות את התיק. לא כדאי לשתף אותו, ואם הוא הגיע למישהו אחר צריך לבטל אותו כאן.</p>
        </div>
      ) : info ? (
        <div className="mt-4">
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
            <dt className="text-slate-600">נוצר</dt><dd className="font-semibold text-slate-900">{date(info.createdAt)}</dd>
            <dt className="text-slate-600">{info.expired ? 'פג תוקף' : 'בתוקף עד'}</dt><dd className={`font-semibold ${info.expired ? 'text-status-lag' : 'text-slate-900'}`}>{date(info.expiresAt)}</dd>
            <dt className="text-slate-600">שימוש אחרון</dt><dd className="font-semibold text-slate-900">{info.lastUsedAt ? date(info.lastUsedAt) : 'עוד לא היה'}</dd>
          </dl>
          <div className="flex flex-wrap gap-2 mt-4">
            <Button onClick={() => setConfirming('replace')} className="flex-1">החלפת המפתח</Button>
            <Button onClick={() => setConfirming('revoke')} className="flex-1">ביטול המפתח</Button>
          </div>
        </div>
      ) : (
        <Button variant="primary" busy={busy} onClick={create} className="w-full mt-4">יצירת מפתח</Button>
      )}

      <ErrorNotice className="mt-3">{err}</ErrorNotice>
      {info === undefined && err && <Button onClick={load} className="w-full mt-3">ניסיון נוסף</Button>}
    </Dialog>
  );
}
