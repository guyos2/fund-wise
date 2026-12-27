import React, { useEffect, useState } from 'react';
import { ArrowLeft, Loader2, MailCheck } from 'lucide-react';
import { supabase, EMAIL_LOGIN } from './supabase';
import LogoMark from './LogoMark';
import Wordmark from './Wordmark';

// דף הכניסה. הצבעים, הכפתורים והכותרות תואמים לעמוד הבית (docs/index.html).

const RESEND_WAIT = 60; // Supabase לא שולח קישור נוסף לאותה כתובת לפני שעברה דקה
const REDIRECT = `${window.location.origin}/app`;
const BTN = 'w-full inline-flex items-center justify-center gap-2 rounded-xl px-5 py-3.5 text-base font-extrabold transition cursor-pointer disabled:opacity-60 disabled:cursor-wait';
const BTN_PRIMARY = `${BTN} bg-slate-900 text-amber-400 hover:bg-slate-800 shadow-[0_8px_20px_-8px_rgba(15,23,42,.5)]`;
const BTN_GHOST = `${BTN} bg-white text-slate-900 border border-slate-200 hover:border-slate-300`;
const LINK = 'font-semibold underline hover:text-slate-900 cursor-pointer disabled:no-underline disabled:cursor-default';

function errorText(error) {
  if (error.status === 429) return 'נשלחו יותר מדי קישורים. אפשר לנסות שוב בעוד כמה דקות.';
  if (error.code === 'email_address_invalid' || error.code === 'validation_failed') return 'כתובת המייל לא תקינה.';
  return 'משהו השתבש. אפשר לנסות שוב בעוד רגע.';
}

function GoogleIcon() {
  return (
    <svg className="w-[18px] h-[18px]" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.6 30.2 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.8 6.1C12.2 13.6 17.6 9.5 24 9.5z"/><path fill="#4285F4" d="M46.1 24.6c0-1.6-.1-3.1-.4-4.6H24v9.1h12.4c-.5 2.9-2.1 5.3-4.6 7l7.1 5.5c4.1-3.8 6.4-9.4 6.4-16z"/><path fill="#FBBC05" d="M10.4 28.3c-.5-1.4-.7-2.9-.7-4.3s.3-3 .7-4.3l-7.8-6.1C.9 16.9 0 20.3 0 24s.9 7.1 2.6 10.4l7.8-6.1z"/><path fill="#34A853" d="M24 48c6.2 0 11.5-2 15.3-5.5l-7.1-5.5c-2 1.3-4.6 2.1-8.2 2.1-6.4 0-11.8-4.1-13.6-9.8l-7.8 6.1C6.5 42.6 14.6 48 24 48z"/></svg>
  );
}

export default function Login({ linkError }) {
  const [email, setEmail] = useState('');
  const [sentTo, setSentTo] = useState(null);
  const [wait, setWait] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(linkError || null);

  useEffect(() => {
    if (wait <= 0) return undefined;
    const t = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(t);
  }, [wait]);

  useEffect(() => { document.title = 'כניסה · גמלע Wise'; }, []);

  const google = async () => {
    setErr(null);
    const { error } = await supabase.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: REDIRECT } });
    if (error) setErr(errorText(error));
  };

  const sendLink = async (e) => {
    e?.preventDefault();
    const to = email.trim();
    setBusy(true); setErr(null);
    const { error } = await supabase.auth.signInWithOtp({ email: to, options: { emailRedirectTo: REDIRECT } });
    setBusy(false);
    if (error) { setErr(errorText(error)); return; }
    setSentTo(to);
    setWait(RESEND_WAIT);
  };

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 font-sans flex flex-col" dir="rtl">
      <header className="w-full max-w-[1040px] mx-auto px-5 py-[18px] flex items-center justify-between">
        <a href="/" className="tap flex items-center gap-2.5 text-lg font-extrabold">
          <span className="w-9 h-9 rounded-[10px] bg-gradient-to-b from-slate-800 to-slate-900"><LogoMark /></span>
          <span><Wordmark /></span>
        </a>
        <a href="/" className="tap inline-flex items-center text-sm font-semibold text-slate-700 hover:text-slate-900">לעמוד הבית ←</a>
      </header>

      <main className="flex-1 w-full max-w-[440px] mx-auto px-5 pt-8 sm:pt-14 pb-16">
        <div className="bg-white border border-slate-200 rounded-[18px] p-6 sm:p-9 shadow-[0_24px_48px_-24px_rgba(15,23,42,.25)]">
          {sentTo ? (
            <div role="status">
              <span className="w-12 h-12 rounded-[14px] bg-slate-900 text-amber-400 grid place-items-center"><MailCheck className="w-6 h-6" /></span>
              <h1 className="mt-5 text-[30px] leading-tight font-black tracking-tight">הקישור בדרך אליך</h1>
              <p className="mt-3 text-[17px] leading-relaxed text-slate-700">
                שלחנו קישור כניסה אל <bdi className="inline-block max-w-full font-bold text-slate-900 break-words">{sentTo}</bdi>. לחיצה עליו פותחת את התיק.
              </p>
              <p className="mt-6 pt-5 border-t border-slate-200 text-sm text-slate-600 leading-relaxed">
                לא הגיע? כדאי לבדוק בספאם, או{' '}
                <button type="button" onClick={() => sendLink()} disabled={busy || wait > 0} className={LINK}>
                  {wait > 0 ? `לנסות שוב בעוד ${wait} שניות` : 'לנסות שוב'}
                </button>
                {' · '}
                <button type="button" onClick={() => { setSentTo(null); setErr(null); }} className={LINK}>כתובת אחרת</button>
              </p>
            </div>
          ) : (<>
            <h1 className="text-[34px] leading-tight font-black tracking-tight">כניסה לחשבון</h1>
            {EMAIL_LOGIN && <p className="mt-2 text-[17px] leading-relaxed text-slate-700">בלי סיסמה.</p>}
            {EMAIL_LOGIN && (<>
              <form onSubmit={sendLink} className="mt-7">
                <label htmlFor="email" className="block text-sm font-bold text-slate-700 mb-1.5">כתובת מייל</label>
                <input id="email" type="email" required autoComplete="email" dir="ltr" value={email}
                  onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com"
                  className="field w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-base text-left placeholder:text-slate-600" />
                <button type="submit" disabled={busy} className={`${BTN_PRIMARY} mt-3`}>
                  {busy ? <Loader2 className="w-5 h-5 animate-spin" /> : <>שלחו לי קישור כניסה <ArrowLeft className="w-[18px] h-[18px]" /></>}
                </button>
              </form>
              <div className="flex items-center gap-3 my-5 text-[13px] text-slate-600">
                <span className="flex-1 h-px bg-slate-200" />או<span className="flex-1 h-px bg-slate-200" />
              </div>
            </>)}
            <button type="button" onClick={google} className={EMAIL_LOGIN ? BTN_GHOST : `${BTN_GHOST} mt-7`}>
              <GoogleIcon /> כניסה עם Google
            </button>
          </>)}
          {err && <p role="alert" className="mt-4 rounded-xl bg-rose-100 text-rose-700 text-sm font-semibold px-4 py-3">{err}</p>}
        </div>

        <p className="mt-5 px-1 text-[13px] leading-relaxed text-slate-600">
          הכניסה לאתר מהווה אישור של{' '}
          <a href="/terms" className="underline hover:text-slate-900">תנאי השימוש</a> ושל{' '}
          <a href="/privacy" className="underline hover:text-slate-900">מדיניות הפרטיות</a>.
        </p>
        <p className="mt-2 px-1 text-[13px] text-slate-600">
          אפשר גם בלי חשבון: <a href="/#install" className="underline hover:text-slate-900">התקנה במחשב</a>
        </p>
      </main>
    </div>
  );
}
