import React, { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { api } from './api';
import { useDialog } from './Dialog';

const RAW = 'https://raw.githubusercontent.com/guyos2/fund-wise/main/docs';
const SYSTEMS = {
  mac: { label: 'Mac', app: 'Terminal', command: `curl -fsSL ${RAW}/install.sh | bash` },
  windows: { label: 'Windows', app: 'PowerShell', command: `irm ${RAW}/install.ps1 | iex` },
  linux: { label: 'Linux', app: 'Terminal', command: `curl -fsSL ${RAW}/install.sh | bash` },
};
const detectSystem = () => {
  const ua = navigator.userAgent;
  if (/Windows/i.test(ua)) return 'windows';
  return /Linux/i.test(ua) ? 'linux' : 'mac';
};
const PANEL_WIDTH = 430;

// סימון קטן ליד שם האפליקציה כשיש גרסה חדשה; הפאנל עם ההוראות נפתח רק בלחיצה.
export default function UpdateNotice() {
  const [info, setInfo] = useState(null);
  const [pos, setPos] = useState(null); // {top, left, width} או null (סגור)
  const [system, setSystem] = useState(detectSystem);
  const [copied, setCopied] = useState(false);
  const btnRef = useRef(null);
  const cmdRef = useRef(null);
  const boxRef = useDialog(!!pos, () => setPos(null));

  useEffect(() => { api.updateInfo().then(setInfo).catch(() => {}); }, []);

  useEffect(() => {
    if (!pos) return undefined;
    const close = () => setPos(null);
    window.addEventListener('resize', close);
    return () => window.removeEventListener('resize', close);
  }, [pos]);

  if (!info?.update) return null;

  const toggle = () => {
    if (pos) { setPos(null); return; }
    const r = btnRef.current.getBoundingClientRect();
    const width = Math.min(PANEL_WIDTH, document.documentElement.clientWidth - 32);
    setCopied(false);
    setPos({ top: r.bottom + 8, left: Math.max(16, r.right - width), width });
  };

  const { app, command } = SYSTEMS[system];
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
    } catch { // הדפדפן חסם העתקה: מסמנים את הפקודה להעתקה ידנית
      window.getSelection().selectAllChildren(cmdRef.current);
    }
  };

  return (
    <>
      <button ref={btnRef} onClick={toggle} aria-expanded={!!pos} aria-haspopup="dialog"
        className={`tap-area inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 hover:text-slate-800 px-2 py-0.5 rounded-full border whitespace-nowrap transition cursor-pointer ${pos ? 'bg-slate-100 border-slate-300' : 'bg-white border-slate-200 hover:border-slate-300'}`}>
        <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />גרסה חדשה
      </button>
      {pos && (
        <>
          <div className="fixed inset-0 z-[55]" onClick={() => setPos(null)} />
          <div ref={boxRef} role="dialog" aria-label="גרסה חדשה זמינה" tabIndex={-1} style={pos}
            className="outline-none fixed z-[56] bg-white border border-slate-200 rounded-2xl shadow-2xl p-4 text-xs leading-relaxed text-slate-700">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">גרסה חדשה: {info.update.version}</h2>
              <button onClick={() => setPos(null)} aria-label="סגירה" className="tap inline-flex items-center justify-center max-md:-my-2 max-md:-ml-2 text-slate-600 hover:text-slate-900 cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            {info.update.notes.length > 0 && (
              <ul className="mt-1.5 pr-4 list-disc text-slate-600 max-h-32 overflow-y-auto">
                {info.update.notes.map((text) => <li key={text}>{text}</li>)}
              </ul>
            )}
            <div className="flex gap-1.5 mt-3 mb-2.5">
              {Object.entries(SYSTEMS).map(([key, s]) => (
                <button key={key} onClick={() => { setSystem(key); setCopied(false); }} aria-pressed={system === key}
                  className={`tap px-3 py-1 rounded-lg font-bold transition cursor-pointer ${system === key ? 'bg-slate-900 text-amber-400' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>{s.label}</button>
              ))}
            </div>
            <p>צריך לפתוח את <strong>{app}</strong>, להדביק את הפקודה וללחוץ Enter:</p>
            <div dir="ltr" className="flex items-center gap-2 my-2 bg-slate-50 border border-slate-200 rounded-lg p-1.5 pl-2.5">
              <code ref={cmdRef} title={command} className="flex-1 min-w-0 truncate font-mono text-[11px]">{command}</code>
              <button dir="rtl" onClick={copy}
                className="tap bg-slate-900 hover:bg-slate-800 text-amber-400 font-bold px-3 py-1 rounded-lg whitespace-nowrap transition cursor-pointer">{copied ? 'הועתק' : 'העתקה'}</button>
            </div>
            <p>האפליקציה תיפתח מחדש. התיק שלך נשמר.</p>
            <p className="mt-2.5 pt-2 border-t border-slate-100 text-[11px] text-slate-600">הגרסה המותקנת: {info.version}</p>
          </div>
        </>
      )}
    </>
  );
}
