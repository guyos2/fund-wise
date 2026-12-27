import React, { useEffect } from 'react';

// מדיניות הפרטיות של גרסת הענן. כל שינוי במה שנשמר (supabase/*.sql) או בספקים מחייב עדכון כאן.
const CONTACT = import.meta.env.VITE_CONTACT_EMAIL;

const SECTIONS = [
  ['מה נשמר', [
    'כתובת המייל שלך, ובכניסה עם Google גם השם ותמונת הפרופיל ש-Google מעבירה.',
    'הקופות שהוספת, השם שבחרת להן וחודש ההצטרפות, אם הוספת אותו.',
    'מועדי כניסה, ורישומים טכניים (כמו כתובת IP) אצל ספקי האחסון.',
  ]],
  ['מה לא נשמר', [
    'תעודת זהות, סכומים, מספרי חשבון או סיסמאות. אנחנו לא מבקשים אותם.',
  ]],
  ['למה זה משמש', [
    'כדי לאפשר לך כניסה לחשבון ולהציג את התיק שלך. אנחנו לא שולחים דיוור, לא מוכרים את המידע ולא מעבירים אותו לסוכנים או לחברות מנהלות.',
    'אין חובה בחוק למסור את המידע. בלי כתובת מייל אי אפשר לפתוח חשבון, אבל אפשר להשתמש בגרסה שמותקנת במחשב.',
  ]],
  ['מי מעבד את המידע', [
    'Supabase (מסד הנתונים והכניסה, בשרתים בשוודיה), Vercel (אירוח האתר), Google (כניסה וגופנים) ו-Resend (שליחת קישורי כניסה במייל). חלקן פועלות גם מחוץ לישראל.',
    'למפעיל האתר יש גישה טכנית למסד הנתונים, לצורך תחזוקה.',
  ]],
  ['הזכויות שלך', [
    'אפשר לראות את כל מה ששמרת בתוך האפליקציה, לתקן אותו ולמחוק כל קופה.',
    'מחיקת החשבון נמצאת בתחתית המסך אחרי הכניסה. היא מוחקת מיד את החשבון והתיק ממסד הנתונים. רישומים טכניים וגיבויים אצל הספקים נמחקים לפי לוחות הזמנים שלהם.',
  ]],
];

export default function Privacy() {
  useEffect(() => { document.title = 'מדיניות פרטיות · גמלע Wise'; }, []);
  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 font-sans py-10 px-4" dir="rtl">
      <main className="max-w-2xl mx-auto bg-white rounded-2xl border border-slate-200 p-6 sm:p-10">
        <a href="/" className="tap inline-flex items-center text-sm text-slate-600 hover:text-slate-900">→ חזרה לגמלע Wise</a>
        <h1 className="mt-4 text-2xl font-black text-slate-900">מדיניות פרטיות</h1>
        <p className="mt-2 text-sm text-slate-600">חלה על החשבון אונליין. בגרסה שמותקנת במחשב התיק נשמר רק אצלך. עודכן בדצמבר 2026.</p>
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
