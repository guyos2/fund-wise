// מדידת שימוש באתר (PostHog, שרתים באיחוד האירופי). פועלת רק כשהוגדר VITE_POSTHOG_KEY בבנייה,
// ולכן כבויה בגרסה שמותקנת במחשב ובפיתוח.
// נשלחים צפיות בדפים, האירועים של track(), והקלטות מסך של האפליקציה שבהן כל הטקסט מוסתר כבר בדפדפן.
// לא לצרף לאירוע שם או מספר קופה, מייל או תשואות.
// כל שינוי במה שנשלח מחייב עדכון ב-Privacy.jsx.
import { cleanEvent, maskAttribute } from './logic';

const KEY = import.meta.env.VITE_POSTHOG_KEY;

let client = null; // Promise ל-PostHog, או ל-null אם הטעינה נחסמה

// ההקלטה עצמה פועלת רק אם היא דלוקה גם בהגדרות הפרויקט ב-PostHog, ולכן אפשר לכבות אותה שם בלי פריסה.
// מה שמוגדר כאן גובר על ההגדרות שם, כדי שלחיצה בממשק לא תחשוף טקסט, הודעות קונסול או כתובות של בקשות.
const RECORDING = {
  disable_session_recording: false,
  advanced_disable_flags: false, // בלי זה ההגדרות לא נטענות וההקלטה לא מתחילה
  enable_recording_console_log: false,
  session_recording: {
    maskAllInputs: true,
    maskTextSelector: '*',
    maskAttributeFn: maskAttribute,
    maskCapturedNetworkRequestFn: cleanEvent, // גם כתובת הדף שבהקלטה עוברת כאן
    recordHeaders: false,
    recordBody: false,
    captureCanvas: { recordCanvas: false },
  },
};

// הקוד שמקליט נארז עם האתר, כי ה-CSP לא מתיר סקריפטים מבחוץ. אם הוא לא נטען, המדידה ממשיכה בלעדיו.
const loadRecorder = () => Promise.all([
  import('posthog-js/dist/extension-bundles'), import('posthog-js/dist/posthog-recorder'),
]).then(([{ SessionReplayExtensions }]) => ({ ...RECORDING, extensionClasses: SessionReplayExtensions })).catch(() => ({}));

export function startAnalytics({ recordScreen = false } = {}) {
  if (!KEY || client) return;
  // גרסת slim: בלי איסוף לחיצות, סקרים או טעינת סקריפטים מבחוץ.
  client = Promise.all([
    import('posthog-js/dist/module.slim.no-external'), recordScreen ? loadRecorder() : {},
  ]).then(([{ default: posthog }, recording]) => {
    posthog.init(KEY, {
      api_host: 'https://eu.i.posthog.com',
      // בלי עוגיות: המזהה של מבקר נמחק כשסוגרים את הכרטיסייה, אבל שורד את המעבר ל-Google וחזרה.
      persistence: 'sessionStorage',
      person_profiles: 'identified_only',
      respect_dnt: true,
      autocapture: false,
      capture_performance: false,
      disable_session_recording: true,
      advanced_disable_flags: true,
      before_send: cleanEvent,
      ...recording,
    });
    return posthog;
  }).catch(() => null);
}

// חוסם פרסומות או תקלה במדידה לא אמורים להשפיע על האפליקציה.
const run = (action) => { client?.then((posthog) => posthog && action(posthog)).catch(() => {}); };

export const track = (event, properties) => run((p) => p.capture(event, properties));
// המזהה האקראי של החשבון, כדי לזהות משתמש שחוזר. בלי מייל או שם.
export const identifyUser = (userId) => run((p) => p.identify(userId));
export const forgetUser = () => run((p) => p.reset());
