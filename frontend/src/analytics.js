// מדידת שימוש באתר (PostHog, שרתים באיחוד האירופי). פועלת רק כשהוגדר VITE_POSTHOG_KEY בבנייה,
// ולכן כבויה בגרסה שמותקנת במחשב ובפיתוח.
// נשלחים רק צפיות בדפים והאירועים של track(). לא לצרף לאירוע שם או מספר קופה, מייל או תשואות.
// כל שינוי במה שנשלח מחייב עדכון ב-Privacy.jsx.
import { cleanEvent } from './logic';

const KEY = import.meta.env.VITE_POSTHOG_KEY;

let client = null; // Promise ל-PostHog, או ל-null אם הטעינה נחסמה

export function startAnalytics() {
  if (!KEY || client) return;
  // גרסת slim: בלי איסוף לחיצות, הקלטות מסך, סקרים או טעינת סקריפטים מבחוץ.
  client = import('posthog-js/dist/module.slim.no-external').then(({ default: posthog }) => {
    posthog.init(KEY, {
      api_host: 'https://eu.i.posthog.com',
      // בלי עוגיות: המזהה של מבקר נמחק כשסוגרים את הכרטיסייה, אבל שורד את המעבר ל-Google וחזרה.
      persistence: 'sessionStorage',
      person_profiles: 'identified_only',
      respect_dnt: true,
      autocapture: false,
      disable_session_recording: true,
      advanced_disable_flags: true,
      before_send: cleanEvent,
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
