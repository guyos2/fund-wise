import posthog from 'posthog-js';

const token = import.meta.env.VITE_POSTHOG_PROJECT_TOKEN;
const host = import.meta.env.VITE_POSTHOG_HOST;

if (token && host) {
  posthog.init(token, {
    api_host: host,
    defaults: '2026-08-30',
    capture_exceptions: true,
    // נשלחות רק שורות שנכתבו במפורש עם posthog.logger.
    logs: { serviceName: 'funds-web', environment: import.meta.env.MODE },
    // קישורי כניסה והסרה מהדיוור נושאים אסימונים בכתובת; הם לא נשלחים ל-PostHog.
    mask_personal_data_properties: true,
    custom_personal_data_properties: ['token', 'token_hash', 'code'],
  });
} else if (import.meta.env.DEV) {
  const missing = token ? 'VITE_POSTHOG_HOST' : 'VITE_POSTHOG_PROJECT_TOKEN';
  console.error(new Error(`${missing} variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once ${missing} is configured`));
}

export default posthog;
