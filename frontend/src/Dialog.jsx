import React, { useEffect, useRef } from 'react';

// ההתנהגות של כל חלון ותפריט: Escape סוגר, Tab נשאר בפנים, והפוקוס חוזר לכפתור שפתח.
// כשחלון פתוח מעל חלון, רק העליון מגיב.
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
const isVisible = (el) => el.getClientRects().length > 0;
const open = []; // לפי סדר הפתיחה

function onKeyDown(e) {
  // ההשוואה קיימת פעמיים (מובייל ודסקטופ) ואחת מהן מוסתרת ב-CSS, לכן מחפשים את העליון שנראה.
  const top = [...open].reverse().find((d) => d.ref.current && isVisible(d.ref.current));
  if (!top) return;
  if (e.key === 'Escape') { e.preventDefault(); top.close(); return; }
  if (e.key !== 'Tab') return;
  const box = top.ref.current;
  const items = [...box.querySelectorAll(FOCUSABLE)].filter(isVisible);
  const active = document.activeElement;
  const edge = e.shiftKey ? items[0] : items[items.length - 1];
  if (items.length && box.contains(active) && active !== edge && !(e.shiftKey && active === box)) return;
  e.preventDefault();
  (e.shiftKey ? items[items.length - 1] : items[0])?.focus();
}

// מחזיר ref לתיבה של החלון. הפוקוס עובר אל [data-autofocus] אם יש, ואחרת אל התיבה עצמה (tabIndex={-1}).
export function useDialog(isOpen, onClose) {
  const ref = useRef(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    if (!isOpen) return undefined;
    const opener = document.activeElement;
    const entry = { ref, close: () => closeRef.current() };
    if (!open.length) document.addEventListener('keydown', onKeyDown);
    open.push(entry);
    (ref.current?.querySelector('[data-autofocus]') || ref.current)?.focus({ preventScroll: true });
    return () => {
      open.splice(open.indexOf(entry), 1);
      if (!open.length) document.removeEventListener('keydown', onKeyDown);
      opener?.focus?.({ preventScroll: true });
    };
  }, [isOpen]);
  return ref;
}

// חלון במרכז המסך. נסגר גם בלחיצה על הרקע, אבל רק אם היא התחילה שם:
// סימון טקסט בשדה ששוחרר מחוץ לחלון לא סוגר אותו.
export default function Dialog({ label, onClose, className = '', children }) {
  const ref = useDialog(true, onClose);
  const pressed = useRef(false);
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm"
      onMouseDown={(e) => { pressed.current = e.target === e.currentTarget; }}
      onClick={(e) => { if (pressed.current && e.target === e.currentTarget) onClose(); }}>
      <div ref={ref} role="dialog" aria-modal="true" aria-label={label} tabIndex={-1}
        className={`bg-white rounded-2xl border border-slate-200 shadow-2xl w-full outline-none ${className}`}>
        {children}
      </div>
    </div>
  );
}
