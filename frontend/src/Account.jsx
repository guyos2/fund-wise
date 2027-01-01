import React from 'react';
import { CircleUser, LogOut } from 'lucide-react';
import Dialog from './Dialog';
import EmailChoices from './EmailPrefs';
import { Button, CloseButton } from './ui';

// החשבון שלי: עם איזה מייל מחוברים, מה אושר לשלוח, התנתקות ומחיקת חשבון. רק בגרסת הענן.

export default function Account({ email, onEmailPrefs, onSignOut, onDelete, onClose }) {
  return (
    <Dialog label="החשבון שלי" onClose={onClose} className="max-w-sm p-5 max-h-[90vh] overflow-y-auto">
      <div className="flex items-center justify-between gap-3">
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900"><CircleUser className="w-5 h-5 text-slate-600" aria-hidden="true" />החשבון שלי</h3>
        <CloseButton onClick={onClose} />
      </div>
      <p className="mt-2 text-sm text-slate-600 break-words"><bdi>{email}</bdi></p>

      <section className="mt-4 pt-4 border-t border-slate-200">
        <h4 className="text-sm font-bold text-slate-900">הודעות במייל</h4>
        <EmailChoices onSaved={onEmailPrefs} />
      </section>

      <Button onClick={onSignOut} className="w-full mt-4"><LogOut className="w-4 h-4" aria-hidden="true" />התנתקות</Button>
      <p className="mt-8 text-center text-xs text-slate-600">
        <button type="button" onClick={onDelete} className="tap-area underline hover:text-status-lag cursor-pointer">מחיקת חשבון</button>
      </p>
    </Dialog>
  );
}
