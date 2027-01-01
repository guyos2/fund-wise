import React from 'react';
import { Check, Loader2, X } from 'lucide-react';

// הרכיבים הקטנים שחוזרים בכל המסכים. הצבעים, הגדלים והפינות מוגדרים ב-index.css.

// הגבהים: sm (36, בשורת טבלה ובסרגלים, ובנייד 44), md ‏(44) ו-lg ‏(52, בדף הכניסה).
// row: כפתור שחוזר בכל שורה ברשימה. בנייד הוא נראה קטן יותר (32), ושטח הלחיצה נשאר 44.
const SIZES = {
  row: 'tap-area h-9 px-3 text-sm max-md:h-8 max-md:px-2 max-md:text-xs rounded-lg',
  sm: 'tap h-9 px-3 text-sm rounded-lg',
  md: 'h-11 px-4 text-sm rounded-lg',
  lg: 'h-13 px-5 text-base rounded-xl',
};
const VARIANTS = {
  primary: 'bg-slate-900 text-amber-400 hover:bg-slate-800',
  secondary: 'bg-white text-slate-700 border border-line-strong hover:bg-slate-50 hover:border-slate-900',
  danger: 'bg-status-lag text-white hover:bg-rose-800',
};

// busy: הכפתור מושבת, והטקסט נשאר לצד אייקון מסתובב.
export function Button({ variant = 'secondary', size = 'md', busy = false, disabled, className = '', children, ...props }) {
  return (
    <button type="button" disabled={busy || disabled} {...props}
      className={`inline-flex items-center justify-center gap-1.5 font-bold whitespace-nowrap transition cursor-pointer disabled:opacity-60 disabled:cursor-default ${SIZES[size]} ${VARIANTS[variant]} ${className}`}>
      {busy && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}{children}
    </button>
  );
}

export function CloseButton({ onClick, className = '' }) {
  return (
    <button type="button" onClick={onClick} aria-label="סגירה"
      className={`tap inline-flex items-center justify-center flex-shrink-0 w-9 h-9 -my-1 -me-1 text-slate-600 hover:text-slate-900 hover:bg-slate-200/60 rounded-lg transition cursor-pointer ${className}`}><X className="w-5 h-5" /></button>
  );
}

// בחירה אחת מתוך כמה: תקופה בהשוואה, סוג קופה בחיפוש. הנבחר מסומן גם בווי, לא רק בצבע.
export function FilterChip({ selected, onClick, children }) {
  return (
    <button type="button" onClick={onClick} aria-pressed={selected}
      className={`h-9 max-md:h-11 px-3 inline-flex items-center gap-1 flex-shrink-0 whitespace-nowrap rounded-full text-sm font-bold transition cursor-pointer ${selected ? 'bg-slate-900 text-amber-400' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
      {selected && <Check className="w-4 h-4" aria-hidden="true" />}{children}
    </button>
  );
}

// הגדרה שנשמרת מיד: טקסט בצד אחד ומתג בצד השני. כל השורה לחיצה.
// saved: וי ליד המתג אחרי השמירה. המקום שלו שמור תמיד, כדי שהשורה לא תזוז.
export function Switch({ checked, saved, onChange, children }) {
  return (
    <label className="tap py-1.5 flex items-center justify-between gap-3 text-sm text-slate-700 cursor-pointer">
      <span className="flex-1">{children}</span>
      <Check aria-hidden="true" className={`w-4 h-4 flex-shrink-0 text-slate-900 transition-opacity ${saved ? '' : 'opacity-0'}`} />
      <span className="relative inline-flex flex-shrink-0">
        <input type="checkbox" role="switch" checked={checked} onChange={(e) => onChange(e.target.checked)}
          className="peer appearance-none w-10 h-6 rounded-full border border-line-strong bg-white checked:bg-slate-900 checked:border-slate-900 transition cursor-pointer" />
        <span aria-hidden="true" className="absolute top-1 right-1 w-4 h-4 rounded-full bg-line-strong peer-checked:bg-amber-400 peer-checked:-translate-x-4 transition pointer-events-none" />
      </span>
    </label>
  );
}

export function MineTag({ className = '' }) {
  return <span className={`inline-block whitespace-nowrap text-xs bg-mine text-white font-bold px-2 py-0.5 rounded-full ${className}`}>הקופה שלי</span>;
}

// שגיאה בתוך המסך, ליד מה שלא הצליח.
export function ErrorNotice({ children, className = '' }) {
  if (!children) return null;
  return <p role="alert" className={`rounded-lg bg-status-lag-soft text-status-lag text-sm font-semibold px-3 py-2 ${className}`}>{children}</p>;
}
