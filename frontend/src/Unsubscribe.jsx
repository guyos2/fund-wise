import React, { useEffect, useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { api } from './api';
import posthog from './posthog.js';
import { Button, ErrorNotice } from './ui';

// הקישור שבתחתית כל מייל: ‎/unsubscribe?token=...‎, בלי כניסה לחשבון.
// ההסרה רק בלחיצה: תוכנות מייל פותחות קישורים לבד, ופתיחה לא אמורה לשנות דבר.
const TOKEN = new URLSearchParams(window.location.search).get('token');
const BAD_LINK = 'הקישור לא תקין. אפשר להסיר גם בתחתית המסך, אחרי הכניסה לחשבון.';

export default function Unsubscribe() {
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(TOKEN ? null : BAD_LINK);
  useEffect(() => { document.title = 'הסרה מהודעות במייל · גמלע Wise'; }, []);

  const remove = async () => {
    setBusy(true); setErr(null);
    try {
      await api.unsubscribe(TOKEN);
      posthog.capture('email_unsubscribed');
      setDone(true);
    }
    catch (e) { setErr(e.status === 404 ? BAD_LINK : 'ההסרה נכשלה. אפשר לנסות שוב בעוד רגע.'); }
    finally { setBusy(false); }
  };

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 font-sans py-10 px-4" dir="rtl">
      <main className="max-w-md mx-auto bg-white rounded-2xl border border-slate-200 p-6 sm:p-10">
        <a href="/" className="tap inline-flex items-center gap-1 text-sm text-slate-600 hover:text-slate-900"><ArrowRight className="w-4 h-4" aria-hidden="true" />חזרה לגמלע Wise</a>
        <h1 className="mt-4 text-3xl font-black text-slate-900">הסרה מהודעות במייל</h1>
        {done ? (
          <p role="status" className="mt-3 text-base text-slate-700">ההסרה בוצעה. לא יישלחו אליך יותר תזכורות או תוכן שיווקי.</p>
        ) : (<>
          <p className="mt-3 text-base text-slate-700">לא יישלחו אליך יותר תזכורות או תוכן שיווקי. החשבון והתיק יישארו כמו שהם.</p>
          <ErrorNotice className="mt-4">{err}</ErrorNotice>
          {TOKEN && <Button variant="primary" busy={busy} onClick={remove} className="w-full mt-5">הסרה</Button>}
        </>)}
      </main>
    </div>
  );
}
