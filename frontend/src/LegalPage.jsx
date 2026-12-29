import React, { useEffect } from 'react';
import { ArrowRight } from 'lucide-react';

// המבנה המשותף למדיניות הפרטיות ולתנאי השימוש: כותרת, פתיח וסעיפים.
const CONTACT = import.meta.env.VITE_CONTACT_EMAIL;

export default function LegalPage({ title, intro, sections }) {
  useEffect(() => { document.title = `${title} · גמלע Wise`; }, [title]);
  return (
    <div className="min-h-screen bg-slate-100 text-slate-800 font-sans py-10 px-4" dir="rtl">
      <main className="max-w-2xl mx-auto bg-white rounded-2xl border border-slate-200 p-6 sm:p-10">
        <a href="/" className="tap inline-flex items-center gap-1 text-sm text-slate-600 hover:text-slate-900"><ArrowRight className="w-4 h-4" aria-hidden="true" />חזרה לגמלע Wise</a>
        <h1 className="mt-4 text-4xl font-black text-slate-900">{title}</h1>
        <p className="mt-2 text-sm text-slate-600">{intro}</p>
        {sections.map(([heading, items]) => (
          <section key={heading} className="mt-7">
            <h2 className="text-lg font-bold text-slate-900">{heading}</h2>
            <ul className="mt-2 list-disc pr-5 space-y-1.5 text-base text-slate-700">
              {items.map((t) => <li key={t}>{t}</li>)}
            </ul>
          </section>
        ))}
        {CONTACT && (
          <section className="mt-7">
            <h2 className="text-lg font-bold text-slate-900">פניות</h2>
            <p className="mt-2 text-base"><a href={`mailto:${CONTACT}`} className="underline" dir="ltr">{CONTACT}</a></p>
          </section>
        )}
      </main>
    </div>
  );
}
