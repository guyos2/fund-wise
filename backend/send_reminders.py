"""שליחת התזכורת החודשית — רץ ב-GitHub Action יומי (לא חודשי).

בכל הרצה שולף עד 100 משתמשים ש"מגיע להם החודש ועוד לא נשלח להם", מחשב את סיכום ה-tiles
של התיק שלהם, ושולח דרך Resend. אידמפוטנטי: הרצה חוזרת באותו חודש מדלגת על מי שכבר קיבל.
תוך ceil(משתמשים/100) ימים כולם מכוסים — ככה "100 אחרים בכל יום".

ENV נדרש:  SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, RESEND_API_KEY
ENV אופציונלי:
  REMINDER_FROM        כתובת השולח (ברירת מחדל onboarding@resend.dev — מצב בדיקות של Resend)
  APP_URL              קישור הכפתור "כניסה לצפייה בתיק" (ברירת מחדל האתר ב-Vercel)
  UNSUBSCRIBE_BASE     בסיס לינק ההסרה (ברירת מחדל APP_URL) → {base}/unsubscribe?token=...
  REMINDER_TEST_TO     אם מוגדר — כל המיילים נשלחים לכתובת הזו (מצב בדיקות: resend.dev שולח רק אליך)
  DAILY_LIMIT          תקרת אצווה (ברירת מחדל 100 — מגבלת ה-free של Resend)

דגלים:  --dry-run  (לא שולח, לא מסמן — מדפיס את האצווה)   --no-mark  (שולח בלי לעדכן last_sent_at)
"""
import argparse
import os
import sys
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

import datasource  # noqa: E402
import kpi  # noqa: E402
import prefs  # noqa: E402
import reminders  # noqa: E402
from main import build_watchlist  # noqa: E402  (מייבא את אותה לוגיקה כמו ה-endpoint)

RESEND_API = "https://api.resend.com/emails"
APP_URL = (os.environ.get("APP_URL") or "https://funds-yt1u.vercel.app").rstrip("/")
UNSUB_BASE = (os.environ.get("UNSUBSCRIBE_BASE") or APP_URL).rstrip("/")
FROM = os.environ.get("REMINDER_FROM") or "onboarding@resend.dev"  # משתנה GitHub לא מוגדר מגיע ריק
TEST_TO = os.environ.get("REMINDER_TEST_TO")
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "100"))


def _user_email(uid: str):
    """כתובת המייל מ-Supabase Auth (service_role admin API)."""
    try:
        res = datasource._client().auth.admin.get_user_by_id(uid)
        return getattr(getattr(res, "user", None), "email", None)
    except Exception as e:
        print(f"  ⚠ לא הצלחתי לאחזר מייל ל-{uid}: {e}")
        return None


def _send(to: str, subject: str, html: str, unsub_url: str) -> bool:
    key = os.environ["RESEND_API_KEY"]
    payload = {
        "from": FROM, "to": [to], "subject": subject, "html": html,
        "headers": {
            "List-Unsubscribe": f"<{unsub_url}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        },
    }
    r = requests.post(RESEND_API, json=payload,
                      headers={"Authorization": f"Bearer {key}"}, timeout=20)
    if r.status_code >= 300:
        print(f"  ✗ Resend {r.status_code}: {r.text[:200]}")
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-mark", action="store_true")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    batch = reminders.select_batch(prefs.due_prefs(), now, limit=DAILY_LIMIT)
    print(f"נמצאו {len(batch)} משתמשים לאצווה היומית (תקרה {DAILY_LIMIT}).")

    sent = skipped = 0
    for p in batch:
        uid = p["user_id"]
        counts = kpi.kpi_counts(build_watchlist(uid))
        if counts["top"] + counts["avg"] + counts["lag"] == 0:
            print(f"  · {uid}: תיק ריק — דילוג")
            skipped += 1
            continue
        email = TEST_TO or _user_email(uid)
        if not email:
            skipped += 1
            continue
        unsub_url = f"{UNSUB_BASE}/api/unsubscribe?token={p['unsubscribe_token']}"
        subject = reminders.subject_line(counts)
        html = reminders.email_html(counts, APP_URL, unsub_url)
        if args.dry_run:
            print(f"  [dry] {email}: {subject}")
            continue
        if _send(email, subject, html, unsub_url):
            sent += 1
            if not args.no_mark:
                prefs.mark_sent(uid, now.isoformat())
        else:
            skipped += 1

    print(f"סיום: נשלחו {sent}, דולגו {skipped}.")


if __name__ == "__main__":
    main()
