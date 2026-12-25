import React, { useState } from 'react';
import {
  ArrowLeft, Scale, CalendarClock, TrafficCone, Target, ShieldCheck,
  Layers, FileQuestion, HandCoins, LogIn, Search, LayoutDashboard,
} from 'lucide-react';
import Login from './Login';
import { EMAIL_LOGIN } from './supabase';

const LOCAL_INSTALL_URL = 'https://guyos2.github.io/fund-wise/#install';

// עמוד נחיתה למשתמש לא מחובר. ה-CTA פותח את מסך ההתחברות הקיים.

const TAGLINE = 'לדעת איפה הכסף שלך עומד.';

const PAINS = [
  {
    icon: FileQuestion,
    title: 'הדוח אומר "הרווחת 8%"',
    body: 'הוא לא אומר שקופות מקבילות הרוויחו 12%. בלי השוואה, מספר מוחלט לא אומר כלום.',
  },
  {
    icon: Layers,
    title: 'הכסף מפוזר',
    body: 'פנסיה בחברה אחת, השתלמות בשנייה, גמל ישן בשלישית. כל אפליקציה מראה רק את החלק שלה.',
  },
  {
    icon: HandCoins,
    title: 'מי שמייעץ, מרוויח מהמעבר',
    body: 'סוכנים ואתרי השוואה רבים חיים מעמלות ולידים. קשה לדעת אם ההמלצה באמת לטובתך.',
  },
];

const FEATURES = [
  {
    icon: Scale,
    title: 'השוואה הוגנת, לא טבלת ליגה',
    body: 'כל קופה מושווית רק לקופות מאותו סוג ומאותו מסלול השקעה אצל החברות הגדולות. רואים מקום ואחוזון בתוך הקבוצה.',
  },
  {
    icon: CalendarClock,
    title: 'מאז שהצטרפת',
    body: 'מזינים מתי הצטרפת, ורואים כמה הייתה מניבה כל קופה מתחרה מאותו יום בדיוק.',
  },
  {
    icon: TrafficCone,
    title: 'רמזור ברור',
    body: 'מוביל, בממוצע או בפיגור, לפי הפער מממוצע הקטגוריה ב-12 החודשים האחרונים. כשצריך לבדוק חלופות, זה קופץ לעין.',
  },
  {
    icon: Target,
    title: 'עקביות, לא מזל',
    body: 'בכמה מתוך 12 החודשים האחרונים הקופה ניצחה את הממוצע. ולצד זה מדד שארפ, דמי ניהול וחשיפות.',
  },
];

const STEPS = [
  { icon: LogIn, title: 'מתחברים', body: `עם Google${EMAIL_LOGIN ? ' או קוד למייל' : ''}. בלי תעודת זהות ובלי פרטי חשבון.` },
  { icon: Search, title: 'מוסיפים את הקופות', body: 'מחפשים לפי שם החברה, שם המסלול או קוד הקופה.' },
  { icon: LayoutDashboard, title: 'בודקים פעם בחודש', body: 'הדשבורד מתעדכן עם כל פרסום של רשות שוק ההון. דקה, וסיימת.' },
];

const FAQ = [
  { q: 'כמה זה עולה?', a: 'השימוש חינם.' },
  {
    q: 'מאיפה הנתונים?',
    a: 'מגמל-נט ומפנסיה-נט, מאגרי הנתונים הרשמיים של רשות שוק ההון, ביטוח וחיסכון. הנתונים מתפרסמים פעם בחודש, כשבועיים-שלושה אחרי סוף החודש.',
  },
  {
    q: 'צריך למסור פרטים אישיים?',
    a: 'רק כתובת מייל, להתחברות. את הקופות בוחרים מהרשימה, בלי תעודת זהות, בלי סכומים ובלי חיבור לחשבון בנק. אפשר למחוק את החשבון וכל מה שנשמר בו בכל רגע.',
  },
  {
    q: 'אפשר בלי חשבון?',
    a: 'כן. יש גרסה שמתקינים במחשב, בלי הרשמה, והתיק נשמר רק אצלכם. הקישור נמצא בראש העמוד.',
  },
  {
    q: 'זה ייעוץ השקעות?',
    a: 'לא. זה כלי מידע והשוואה. לפני החלטה על ניוד כדאי להתייעץ עם בעל רישיון.',
  },
];

// שורות להמחשה בלבד — בלי שמות חברות, כדי לא להציג נתונים בדויים על גוף אמיתי.
const DEMO = [
  { name: 'קרן השתלמות · מסלול מניות', rank: '2 מתוך 11', gap: '+1.8%', status: 'מוביל', cls: 'bg-emerald-100 text-emerald-700' },
  { name: 'קרן פנסיה · גילאי 50 ומטה', rank: '6 מתוך 11', gap: '+0.2%', status: 'בממוצע', cls: 'bg-amber-100 text-amber-700' },
  { name: 'קופת גמל · מסלול כללי', rank: '10 מתוך 11', gap: '−2.4%', status: 'בפיגור', cls: 'bg-rose-100 text-rose-700' },
];

function Logo({ dark = false }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="w-9 h-9 rounded-xl bg-slate-900 flex items-center justify-center text-amber-400 font-black text-lg ring-1 ring-amber-400/30">ג</div>
      <span className={`font-bold text-lg ${dark ? 'text-white' : 'text-slate-900'}`}>גמלע Wise</span>
    </div>
  );
}

function Cta({ onClick, children, light = false }) {
  return (
    <button onClick={onClick}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-6 py-3.5 text-base font-bold transition cursor-pointer shadow-lg ${
        light ? 'bg-amber-400 text-slate-900 hover:bg-amber-300' : 'bg-slate-900 text-amber-400 hover:bg-slate-800'}`}>
      {children} <ArrowLeft className="w-4 h-4" />
    </button>
  );
}

export default function Landing() {
  const [showLogin, setShowLogin] = useState(false);
  if (showLogin) return <Login onBack={() => setShowLogin(false)} />;
  const start = () => setShowLogin(true);

  return (
    <div className="min-h-screen bg-white text-slate-800 font-sans" dir="rtl">
      {/* Nav */}
      <header className="max-w-6xl mx-auto px-4 sm:px-6 py-5 flex items-center justify-between">
        <Logo />
        <button onClick={start} className="text-sm font-semibold text-slate-700 hover:text-slate-900 cursor-pointer">התחברות</button>
      </header>

      {/* Hero */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-16 sm:pt-14 sm:pb-24 grid lg:grid-cols-2 gap-12 items-center">
        <div>
          <p className="inline-block text-xs font-bold text-amber-700 bg-amber-50 border border-amber-200 rounded-full px-3 py-1 mb-5">
            {TAGLINE}
          </p>
          <h1 className="text-3xl sm:text-5xl font-black leading-tight text-slate-900">
            החברה המנהלת לא תספר לך שהמתחרה הרוויח יותר.
            <span className="block text-amber-500 mt-2">אנחנו כן.</span>
          </h1>
          <p className="mt-6 text-lg text-slate-600 leading-relaxed max-w-xl">
            קרנות ההשתלמות, קופות הגמל והפנסיה שלך, מול הקופות המקבילות בכל החברות הגדולות.
            מסך אחד, עדכון כל חודש, בלי למסור תעודת זהות.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Cta onClick={start}>בדוק את הקופות שלי</Cta>
            <a href="#how" className="text-sm font-semibold text-slate-600 hover:text-slate-900">איך זה עובד?</a>
          </div>
          <p className="mt-4 text-sm text-slate-600">
            מעדיפים שהתיק יישמר רק אצלכם?{' '}
            <a href={LOCAL_INSTALL_URL} className="font-semibold underline hover:text-slate-900">התקנה במחשב, בלי חשבון</a>
          </p>
          <p className="mt-5 text-xs text-slate-500 flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
            חינם · נתונים רשמיים של רשות שוק ההון · בלי סוכנים
          </p>
        </div>

        {/* Mock dashboard */}
        <div className="relative">
          <div className="absolute -inset-4 bg-gradient-to-br from-amber-100 via-white to-slate-100 rounded-3xl -z-10" />
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl p-5">
            <div className="flex items-center justify-between mb-4">
              <span className="font-bold text-slate-900">תיק המוצרים שלי</span>
              <span className="text-[11px] text-slate-400">דוגמה להמחשה</span>
            </div>
            <div className="space-y-2.5">
              {DEMO.map((r) => (
                <div key={r.name} className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-3">
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-slate-800 truncate">{r.name}</div>
                    <div className="text-xs text-slate-500 mt-0.5">מקום {r.rank} · פער מהממוצע <span dir="ltr">{r.gap}</span></div>
                  </div>
                  <span className={`shrink-0 text-xs font-bold rounded-full px-2.5 py-1 ${r.cls}`}>{r.status}</span>
                </div>
              ))}
            </div>
            <div className="mt-4 rounded-xl bg-slate-900 text-white px-4 py-3 flex items-center justify-between">
              <span className="text-xs text-slate-300">ניצחה את ממוצע הקטגוריה</span>
              <span className="text-sm font-bold text-amber-400">9 מתוך 12 חודשים</span>
            </div>
          </div>
        </div>
      </section>

      {/* Pains */}
      <section className="bg-slate-50 border-y border-slate-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-16 sm:py-20">
          <h2 className="text-2xl sm:text-3xl font-black text-slate-900 max-w-2xl">
            רוב החוסכים לא יודעים אם הכסף שלהם במקום טוב. וזה לא באשמתם.
          </h2>
          <div className="mt-10 grid md:grid-cols-3 gap-5">
            {PAINS.map(({ icon: Icon, title, body }) => (
              <div key={title} className="bg-white rounded-2xl border border-slate-200 p-6">
                <Icon className="w-6 h-6 text-rose-500" />
                <h3 className="mt-4 font-bold text-slate-900">{title}</h3>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{body}</p>
              </div>
            ))}
          </div>
          <p className="mt-10 text-base text-slate-700 max-w-3xl leading-relaxed border-r-4 border-amber-400 pr-4">
            בית ההשקעות שהוביל את העשור הקודם איבד מיליארדים בניודים אחרי כמה שנים של תשואות חלשות.
            מי שעקב, ראה את הפיגור מוקדם. מי שלא, גילה אותו בדוח השנתי.
          </p>
        </div>
      </section>

      {/* Features */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 py-16 sm:py-20">
        <h2 className="text-2xl sm:text-3xl font-black text-slate-900">לא עוד טבלת השוואה. מעקב אחרי הכסף שלך.</h2>
        <p className="mt-3 text-slate-600 max-w-2xl">
          אתרי השוואה עונים על "איזו קרן הכי טובה עכשיו". אנחנו עונים על "האם שלי עדיין בסדר".
        </p>
        <div className="mt-10 grid sm:grid-cols-2 gap-5">
          {FEATURES.map(({ icon: Icon, title, body }) => (
            <div key={title} className="rounded-2xl border border-slate-200 p-6 hover:border-amber-300 hover:shadow-md transition">
              <div className="w-11 h-11 rounded-xl bg-amber-50 flex items-center justify-center">
                <Icon className="w-5 h-5 text-amber-600" />
              </div>
              <h3 className="mt-4 text-lg font-bold text-slate-900">{title}</h3>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">{body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="bg-slate-900 text-white">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-16 sm:py-20">
          <h2 className="text-2xl sm:text-3xl font-black">שלושה צעדים, שתי דקות</h2>
          <div className="mt-10 grid md:grid-cols-3 gap-8">
            {STEPS.map(({ icon: Icon, title, body }, i) => (
              <div key={title}>
                <div className="flex items-center gap-3">
                  <span className="w-8 h-8 rounded-full bg-amber-400 text-slate-900 font-black flex items-center justify-center text-sm">{i + 1}</span>
                  <Icon className="w-5 h-5 text-amber-400" />
                </div>
                <h3 className="mt-4 text-lg font-bold">{title}</h3>
                <p className="mt-2 text-sm text-slate-300 leading-relaxed">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Trust + FAQ */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 py-16 sm:py-20 grid lg:grid-cols-2 gap-12">
        <div>
          <ShieldCheck className="w-8 h-8 text-emerald-600" />
          <h2 className="mt-4 text-2xl sm:text-3xl font-black text-slate-900">בלי אינטרס. רק נתונים.</h2>
          <p className="mt-4 text-slate-600 leading-relaxed">
            אנחנו לא סוכנים, לא מקבלים עמלות על ניוד ולא מוכרים את הפרטים שלך.
            כל המספרים מגיעים ישירות מהמאגרים הרשמיים של רשות שוק ההון, ומוצגים כמו שהם.
          </p>
        </div>
        <div className="divide-y divide-slate-200 border-y border-slate-200">
          {FAQ.map(({ q, a }) => (
            <details key={q} className="group py-4">
              <summary className="cursor-pointer list-none flex items-center justify-between font-semibold text-slate-900">
                {q}
                <span className="text-slate-400 group-open:rotate-45 transition text-xl leading-none">+</span>
              </summary>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">{a}</p>
            </details>
          ))}
        </div>
      </section>

      {/* Final CTA */}
      <section className="px-4 sm:px-6 pb-16">
        <div className="max-w-4xl mx-auto bg-slate-900 rounded-3xl px-6 py-12 sm:p-14 text-center">
          <h2 className="text-2xl sm:text-4xl font-black text-white">כמה זמן עבר מאז שבדקת?</h2>
          <p className="mt-4 text-slate-300">הכסף שלך עובד 30 שנה. שווה לבדוק אותו דקה בחודש.</p>
          <div className="mt-8"><Cta onClick={start} light>בדוק את הקופות שלי, חינם</Cta></div>
        </div>
      </section>

      <footer className="border-t border-slate-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row gap-4 sm:items-center sm:justify-between">
          <Logo />
          <p className="text-xs text-slate-500 max-w-xl leading-relaxed">
            המידע באתר מבוסס על נתוני גמל-נט ופנסיה-נט של רשות שוק ההון, ביטוח וחיסכון, ואינו מהווה ייעוץ השקעות או ייעוץ פנסיוני.
            תשואות עבר אינן מבטיחות תשואות בעתיד.{' '}
            <a href="/privacy" className="underline hover:text-slate-700">מדיניות פרטיות</a>
          </p>
        </div>
      </footer>
    </div>
  );
}
