import React, { useState } from 'react';
import { Loader2, Mail, ArrowRight } from 'lucide-react';
import { supabase, EMAIL_LOGIN } from './supabase';

export default function Login({ onBack }) {
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [stage, setStage] = useState('email'); // email | otp
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [err, setErr] = useState(null);

  const google = async () => {
    setErr(null);
    const { error } = await supabase.auth.signInWithOAuth({
      provider: 'google',
      options: { redirectTo: `${window.location.origin}/` },
    });
    if (error) setErr(error.message);
  };

  const sendCode = async (e) => {
    e.preventDefault();
    setBusy(true); setErr(null); setMsg(null);
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { shouldCreateUser: true, emailRedirectTo: `${window.location.origin}/` },
    });
    setBusy(false);
    if (error) setErr(error.message);
    else { setStage('otp'); setMsg(`שלחנו קוד למייל ${email.trim()}`); }
  };

  const verify = async (e) => {
    e.preventDefault();
    setBusy(true); setErr(null);
    const { error } = await supabase.auth.verifyOtp({
      email: email.trim(), token: otp.trim(), type: 'email',
    });
    setBusy(false);
    if (error) setErr(error.message);
    // בהצלחה — onAuthStateChange ב-App יטען את האפליקציה.
  };

  return (
    <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4 font-sans" dir="rtl">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xl w-full max-w-sm p-7">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-10 h-10 rounded-xl bg-slate-900 flex items-center justify-center text-amber-400 font-black text-lg">ג</div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">גמלע Wise</h1>
            <p className="text-xs text-slate-500">מעקב קופות גמל וקרנות השתלמות</p>
          </div>
        </div>
        <h2 className="text-base font-bold text-slate-800 mt-5 mb-4">התחברות לחשבון</h2>

        <button onClick={google}
          className="w-full flex items-center justify-center gap-2 border border-slate-300 rounded-lg py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition cursor-pointer">
          <svg className="w-4 h-4" viewBox="0 0 48 48"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.6 30.2 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.8 6.1C12.2 13.6 17.6 9.5 24 9.5z"/><path fill="#4285F4" d="M46.1 24.6c0-1.6-.1-3.1-.4-4.6H24v9.1h12.4c-.5 2.9-2.1 5.3-4.6 7l7.1 5.5c4.1-3.8 6.4-9.4 6.4-16z"/><path fill="#FBBC05" d="M10.4 28.3c-.5-1.4-.7-2.9-.7-4.3s.3-3 .7-4.3l-7.8-6.1C.9 16.9 0 20.3 0 24s.9 7.1 2.6 10.4l7.8-6.1z"/><path fill="#34A853" d="M24 48c6.2 0 11.5-2 15.3-5.5l-7.1-5.5c-2 1.3-4.6 2.1-8.2 2.1-6.4 0-11.8-4.1-13.6-9.8l-7.8 6.1C6.5 42.6 14.6 48 24 48z"/></svg>
          התחבר עם Google
        </button>

        {EMAIL_LOGIN && (<>
        <div className="flex items-center gap-3 my-4 text-xs text-slate-400">
          <div className="flex-1 h-px bg-slate-200" /> או <div className="flex-1 h-px bg-slate-200" />
        </div>

        {stage === 'email' ? (
          <form onSubmit={sendCode} className="space-y-2.5">
            <label className="text-xs font-semibold text-slate-600 flex items-center gap-1.5"><Mail className="w-3.5 h-3.5" /> התחברות עם מייל (קוד חד-פעמי)</label>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full border border-slate-300 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:border-slate-500" />
            <button type="submit" disabled={busy}
              className="w-full flex items-center justify-center gap-1.5 bg-slate-900 text-amber-400 rounded-lg py-2.5 text-sm font-bold hover:bg-slate-800 transition cursor-pointer disabled:opacity-60">
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <>שלח לי קוד <ArrowRight className="w-4 h-4" /></>}
            </button>
          </form>
        ) : (
          <form onSubmit={verify} className="space-y-2.5">
            <label className="text-xs font-semibold text-slate-600">הזן את הקוד מהמייל</label>
            <input inputMode="numeric" required value={otp} onChange={(e) => setOtp(e.target.value)}
              placeholder="● ● ● ● ● ●" autoFocus
              className="w-full border border-slate-300 rounded-lg px-3 py-2.5 text-center tracking-[0.4em] text-lg font-bold focus:outline-none focus:border-slate-500" />
            <button type="submit" disabled={busy}
              className="w-full flex items-center justify-center gap-1.5 bg-slate-900 text-amber-400 rounded-lg py-2.5 text-sm font-bold hover:bg-slate-800 transition cursor-pointer disabled:opacity-60">
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : 'התחבר'}
            </button>
            <button type="button" onClick={() => { setStage('email'); setOtp(''); setMsg(null); }}
              className="w-full text-xs text-slate-500 hover:text-slate-700 cursor-pointer">← שנה כתובת מייל</button>
          </form>
        )}
        </>)}

        {msg && <p className="text-xs text-emerald-600 mt-3">{msg}</p>}
        {err && <p className="text-xs text-rose-600 mt-3">{err}</p>}
        <p className="text-[11px] text-slate-500 mt-4 leading-relaxed">
          בהתחברות נשמרים אצלנו כתובת המייל והקופות שתוסיפו.{' '}
          <a href="/privacy" className="underline hover:text-slate-700">מדיניות פרטיות</a>
        </p>
        {onBack && (
          <button type="button" onClick={onBack}
            className="w-full text-xs text-slate-500 hover:text-slate-700 cursor-pointer mt-4">→ חזרה לעמוד הבית</button>
        )}
      </div>
    </div>
  );
}
