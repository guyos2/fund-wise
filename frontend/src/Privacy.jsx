import React from 'react';

// מדיניות הפרטיות של גרסת הענן. כל שינוי במה שנשמר (supabase/*.sql) או בספקים מחייב עדכון כאן.
const CONTACT = import.meta.env.VITE_CONTACT_EMAIL;

const SECTIONS = [
  ['מה נשמר', [
    'כתובת המייל שלכם, ובהתחברות עם Google גם השם ותמונת הפרופיל ש-Google מעבירה.',
    'הקופות שהוספתם, השם שנתתם להן וחודש ההצטרפות, אם מילאתם.',
    'אם ביקשתם תזכורת חודשית במייל, ומתי נשלחה האחרונה.',
    'מועדי התחברות, ורישומים טכניים (כמו כתובת IP) אצל ספקי האחסון.',
  ]],
  ['מה לא נשמר', [
    'תעודת זהות, סכומים, מספרי חשבון או סיסמאות. אנחנו לא מבקשים אותם.',
  ]],
  ['למה זה משמש', [
    'כדי להציג לכם את התיק שלכם, ולשלוח תזכורת אם ביקשתם. אנחנו לא מוכרים את המידע ולא מעבירים אותו לסוכנים או לחברות מנהלות.',
    'אין חובה בחוק למסור את המידע. בלי כתובת מייל אי אפשר לפתוח חשבון, אבל אפשר להשתמש בגרסה שמותקנת במחשב.',
  ]],
  ['מי מעבד את המידע', [
    'Supabase (מסד הנתונים וההתחברות, בשרתים בשוודיה), Vercel (אירוח האתר), Google (התחברות וגופנים) ו-Resend (שליחת מיילים). חלקן פועלות גם מחוץ לישראל.',
    'למפעיל האתר יש גישה טכנית למסד הנתונים, לצורך תחזוקה.',
  ]],
  ['הזכויות שלכם', [
    'אפשר לראות את כל מה ששמרתם בתוך האפליקציה, לתקן אותו ולמחוק כל קופה.',
    'מחיקת החשבון נמצאת בתחתית המסך אחרי ההתחברות. היא מוחקת מיד את החשבון, התיק והעדפות הדיוור ממסד הנתונים. רישומים טכניים וגיבויים אצל הספקים נמחקים לפי לוחות הזמנים שלהם.',
  ]],
];

export default function Privacy() {
  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 font-sans py-10 px-4" dir="rtl">
      <main className="max-w-2xl mx-auto bg-white rounded-2xl border border-slate-200 p-6 sm:p-10">
        <a href="/" className="text-sm text-slate-500 hover:text-slate-800">→ חזרה לגמלע Wise</a>
        <h1 className="mt-4 text-2xl font-black text-slate-900">מדיניות פרטיות</h1>
        <p className="mt-2 text-sm text-slate-600">חלה על החשבון אונליין. בגרסה שמותקנת במחשב התיק נשמר רק אצלכם. עודכן בדצמבר 2026.</p>
        {SECTIONS.map(([title, items]) => (
          <section key={title} className="mt-7">
            <h2 className="font-bold text-slate-900">{title}</h2>
            <ul className="mt-2 list-disc pr-5 space-y-1.5 text-sm leading-relaxed text-slate-700">
              {items.map((t) => <li key={t}>{t}</li>)}
            </ul>
          </section>
        ))}
        {CONTACT && (
          <section className="mt-7">
            <h2 className="font-bold text-slate-900">פניות</h2>
            <p className="mt-2 text-sm"><a href={`mailto:${CONTACT}`} className="underline" dir="ltr">{CONTACT}</a></p>
          </section>
        )}
      </main>
    </div>
  );
}
