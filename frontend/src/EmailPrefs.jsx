import React, { useCallback, useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { api } from './api';
import Dialog from './Dialog';
import posthog from './posthog.js';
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
    try {
      const saved = await api.saveEmailPrefs({ reminders: true, marketing: true });
      posthog.capture('email_preferences_saved', { reminders: true, marketing: true, source: 'prompt' });
      onDone(saved);
    } catch { setErr(SAVE_FAILED); setBusy(false); }
  };
  const decline = () => {
    if (busy) return;
    const none = { reminders: false, marketing: false };
    api.saveEmailPrefs(none)
      .then(() => posthog.capture('email_preferences_saved', { ...none, source: 'prompt' }))
      .catch(() => {}); // אם לא נשמר, השאלה תופיע שוב בכניסה הבאה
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
      <p className="mt-3 text-xs text-slate-600">אפשר להסיר בכל עת, בקישור שבכל מייל או בתחתית המסך.</p>
    </Dialog>
  );
}

// שינוי הבחירה בכל זמן, מתחתית המסך.
export default function EmailPrefs({ onSaved, onClose }) {
  const [prefs, setPrefs] = useState(undefined); // undefined=טוען
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);

  const load = useCallback(() => {
    setErr(null);
    api.emailPrefs().then((p) => setPrefs(p || { reminders: false, marketing: false }))
      .catch(() => setErr('הטעינה נכשלה. אפשר לנסות שוב בעוד רגע.'));
  }, []);
  useEffect(load, [load]);

  const save = async () => {
    setBusy(true); setErr(null);
    try {
      const saved = await api.saveEmailPrefs(prefs);
      posthog.capture('email_preferences_saved', { reminders: prefs.reminders, marketing: prefs.marketing, source: 'settings' });
      onSaved(saved); onClose();
    } catch { setErr(SAVE_FAILED); setBusy(false); }
  };

  return (
    <Dialog label="הודעות במייל" onClose={onClose} className="max-w-sm p-5">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-base font-bold text-slate-900">הודעות במייל</h3>
        <CloseButton onClick={onClose} />
      </div>
      {prefs ? (<>
        <div className="mt-2">
          <Choice checked={prefs.reminders} onChange={(v) => setPrefs({ ...prefs, reminders: v })}>תזכורת לבדוק את הקופות מדי פעם</Choice>
          <Choice checked={prefs.marketing} onChange={(v) => setPrefs({ ...prefs, marketing: v })}>תוכן שיווקי</Choice>
        </div>
        <div className="flex gap-2 mt-4">
          <Button variant="primary" busy={busy} onClick={save} className="flex-1">שמירה</Button>
          <Button onClick={onClose}>ביטול</Button>
        </div>
      </>) : !err && (
        <div role="status" aria-label="טעינה" className="py-8 flex justify-center text-slate-400"><Loader2 className="w-6 h-6 animate-spin" /></div>
      )}
      <ErrorNotice className="mt-3">{err}</ErrorNotice>
      {!prefs && err && <Button onClick={load} className="w-full mt-3">ניסיון נוסף</Button>}
    </Dialog>
  );
}
