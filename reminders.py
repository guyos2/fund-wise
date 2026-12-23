"""לוגיקה טהורה לתזכורת החודשית: בחירת האצווה היומית + רינדור המייל.

ללא רשת וללא Supabase — כדי שתהיה נבדקת במלואה (`tests/test_reminders.py`).
השליחה בפועל וה-I/O נמצאים ב-`send_reminders.py`.
"""
from datetime import datetime, timezone
from typing import Optional


def _parse_ts(val) -> Optional[datetime]:
    """ISO מ-Supabase (עם 'Z' או offset) -> datetime מודע-tz. None נשאר None."""
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    s = str(val).replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def month_start(now: datetime) -> datetime:
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def is_due(pref: dict, now: datetime) -> bool:
    """מגיע למשתמש מייל החודש? רשום לתזכורת, ולא נשלח לו מתחילת החודש הנוכחי."""
    if not pref.get("monthly_reminder"):
        return False
    last = _parse_ts(pref.get("last_sent_at"))
    return last is None or last < month_start(now)


def select_batch(prefs, now: datetime, limit: int = 100):
    """עד `limit` משתמשים שמגיע להם החודש, הישנים-ביותר קודם (מי שלא נשלח לו מזמן).
    דטרמיניסטי: שובר שוויון לפי user_id. תוך ceil(N/limit) ימים כולם מכוסים."""
    due = [p for p in prefs if is_due(p, now)]
    due.sort(key=lambda p: (_parse_ts(p.get("last_sent_at")) or datetime.min.replace(tzinfo=timezone.utc),
                            str(p.get("user_id"))))
    return due[:limit]


def summary_line(counts: dict) -> str:
    return f"{counts['top']} מובילות · {counts['avg']} במעקב · {counts['lag']} בפיגור"


def subject_line(counts: dict) -> str:
    return f"התיק שלך החודש: {summary_line(counts)}"


_TILE = ('<td style="padding:0 6px;text-align:center">'
         '<div style="font-size:30px;font-weight:700;color:{color}">{n}</div>'
         '<div style="font-size:12px;color:#64748b">{label}</div></td>')


def email_html(counts: dict, app_url: str, unsubscribe_url: str) -> str:
    """HTML פשוט, RTL, inline-styles (שרידות במיילים). כולל כפתור כניסה ולינק הסרה."""
    tiles = (
        _TILE.format(color="#059669", n=counts["top"], label="מובילות") +
        _TILE.format(color="#475569", n=counts["avg"], label="במעקב") +
        _TILE.format(color="#e11d48", n=counts["lag"], label="בפיגור")
    )
    return f"""<!doctype html>
<html dir="rtl" lang="he"><body style="margin:0;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;padding:24px 0">
<tr><td align="center">
  <table role="presentation" width="440" cellpadding="0" cellspacing="0"
         style="background:#fff;border-radius:16px;overflow:hidden;max-width:440px;width:100%">
    <tr><td style="background:#0f172a;padding:20px 24px">
      <span style="color:#fbbf24;font-size:18px;font-weight:700">מעקב הקרנות שלך</span>
    </td></tr>
    <tr><td style="padding:24px 24px 8px;color:#0f172a;font-size:16px;font-weight:700">
      סטטוס התיק החודש
    </td></tr>
    <tr><td style="padding:8px 24px 20px">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{tiles}</tr></table>
    </td></tr>
    <tr><td align="center" style="padding:4px 24px 28px">
      <a href="{app_url}" style="display:inline-block;background:#0f172a;color:#fbbf24;
         text-decoration:none;font-weight:700;font-size:15px;padding:12px 28px;border-radius:10px">
        כניסה לצפייה בתיק
      </a>
    </td></tr>
    <tr><td style="padding:16px 24px;background:#f8fafc;border-top:1px solid #e2e8f0;
         font-size:12px;color:#94a3b8;text-align:center">
      נתוני גמל-נט · קיבלת מייל זה כי ביקשת תזכורת חודשית.<br>
      <a href="{unsubscribe_url}" style="color:#94a3b8">להסרה מרשימת התזכורות</a>
    </td></tr>
  </table>
</td></tr></table>
</body></html>"""
