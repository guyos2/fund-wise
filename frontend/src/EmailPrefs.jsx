import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { api } from './api';
import Dialog from './Dialog';
import { Button, CloseButton, ErrorNotice } from './ui';

// הסכמה להודעות במייל. אישור אחד לתזכורות ולתוכן שיווקי, ולכן השיווק חייב להיות כתוב במפורש
// בשאלה עצמה, לפני הכפתור. אחר כך אפשר להסיר כל אחד מהם בנפרד.
// שינוי בנוסח שמאשרים מחייב גם עדכון של EMAIL_CONSENT_VERSION ב-backend/main.py.

const SAVE_FAILED = 'השמירה נכשלה. אפשר לנסות שוב בעוד רגע.';

function Choice({ checked, onChange, children }) {
  return (
    <label className="tap flex items-center gap-2 py-1.5 text-sm text-slate-700 cursor-pointer">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="accent-slate-900 w-4 h-4 flex-shrink-0" />
      {children}
    </label>
  );
}

// השאלה החד-פעמית, אחרי שיש בתיק כמה קופות. סגירה נחשבת "לא תודה", כדי לא לשאול שוב ושוב.
export function EmailPrompt({ email, onDone }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);

  const accept = async () => {
    setBusy(true); setErr(null);
    try { onDone(await api.saveEmailPrefs({ reminders: true, marketing: true })); }
    catch { setErr(SAVE_FAILED); setBusy(false); }
  };
  const decline = () => {
    if (busy) return;
    const none = { reminders: false, marketing: false };
    api.saveEmailPrefs(none).catch(() => {}); // אם לא נשמר, השאלה תופיע שוב בכניסה הבאה
    onDone(none);
  };

  return (
    <Dialog label="תזכורת לבדוק את הקופות" onClose={decline} className="max-w-sm p-5 max-h-[90vh] overflow-y-auto">
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-base font-bold text-slate-900">שנתזכר אותך מדי פעם לבדוק את הקופות?</h3>
        <CloseButton onClick={decline} />
      </div>
      <p className="mt-2 text-sm text-slate-600 leading-relaxed">
        אחרי שהוספת את הקופות שלך, לא כדאי לשכוח לבדוק אותן. נשלח אל{' '}
        {email ? <bdi className="font-semibold text-slate-900 break-words">{email}</bdi> : 'המייל שלך'} תזכורות <strong className="text-slate-900">וגם תוכן שיווקי</strong>.
      </p>
      <ErrorNotice className="mt-3">{err}</ErrorNotice>
      <div className="flex gap-2 mt-4">
        <Button variant="primary" busy={busy} onClick={accept} className="flex-1">כן, אפשר לשלוח</Button>
        <Button disabled={busy} onClick={decline}>לא תודה</Button>
      </div>
      <p className="mt-3 text-xs text-slate-600">אפשר להסיר בכל עת, בקישור שבכל מייל או ב"החשבון שלי".</p>
    </Dialog>
  );
}

// שינוי הבחירה בכל זמן, בתוך "החשבון שלי". כל סימון נשמר מיד.
export default function EmailChoices({ onSaved }) {
  const [prefs, setPrefs] = useState(undefined); // undefined=טוען
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState(null);
  const queue = useRef(Promise.resolve()); // שמירה אחר שמירה, כדי שהסימון האחרון הוא שיישאר

  const load = useCallback(() => {
    setErr(null);
    return api.emailPrefs().then((p) => setPrefs(p || { reminders: false, marketing: false }))
      .catch(() => { setPrefs(undefined); setErr('הטעינה נכשלה. אפשר לנסות שוב בעוד רגע.'); });
  }, []);
  useEffect(() => { load(); }, [load]);

  const change = (choice) => {
    const next = { ...prefs, ...choice };
    setPrefs(next); setSaved(false); setErr(null);
    queue.current = queue.current.then(() => api.saveEmailPrefs(next))
      .then((p) => { onSaved(p); setSaved(true); })
      .catch(() => load().then(() => setErr((e) => e || SAVE_FAILED))); // חוזרים למה ששמור באמת
  };

  return (<>
    {prefs ? (
      <div className="mt-1">
        <Choice checked={prefs.reminders} onChange={(reminders) => change({ reminders })}>תזכורת לבדוק את הקופות מדי פעם</Choice>
        <Choice checked={prefs.marketing} onChange={(marketing) => change({ marketing })}>תוכן שיווקי</Choice>
      </div>
    ) : !err && (
      <div role="status" aria-label="טעינה" className="py-6 flex justify-center text-slate-400"><Loader2 className="w-6 h-6 animate-spin" /></div>
    )}
    <p role="status" className="min-h-4 text-xs text-slate-600">{saved && !err && 'הבחירה נשמרה.'}</p>
    <ErrorNotice className="mt-2">{err}</ErrorNotice>
    {!prefs && err && <Button onClick={load} className="w-full mt-3">ניסיון נוסף</Button>}
  </>);
}
