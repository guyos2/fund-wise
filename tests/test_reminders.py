"""בדיקות ל-backend/reminders.py — בחירת האצווה היומית + רינדור המייל (טהור, ללא רשת)."""
import os
import sys
from datetime import datetime, timezone

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import reminders  # noqa: E402

NOW = datetime(2026, 3, 15, 9, 0, tzinfo=timezone.utc)


def _p(uid, reminder=True, last=None):
    return {"user_id": uid, "monthly_reminder": reminder, "last_sent_at": last,
            "unsubscribe_token": f"tok-{uid}"}


# ---------------------------------------------------------------- is_due ----
def test_due_when_never_sent():
    assert reminders.is_due(_p("a", last=None), NOW) is True


def test_not_due_when_opted_out():
    assert reminders.is_due(_p("a", reminder=False, last=None), NOW) is False


def test_due_when_sent_last_month():
    assert reminders.is_due(_p("a", last="2026-02-20T10:00:00Z"), NOW) is True


def test_not_due_when_already_sent_this_month():
    assert reminders.is_due(_p("a", last="2026-03-02T10:00:00Z"), NOW) is False


# ------------------------------------------------------------ select_batch ----
def test_batch_respects_limit_and_skips_done():
    prefs = [
        _p("new1", last=None),
        _p("old", last="2026-01-01T00:00:00Z"),
        _p("done", last="2026-03-10T00:00:00Z"),   # כבר קיבל החודש
        _p("off", reminder=False),                  # לא רשום
        _p("new2", last=None),
    ]
    batch = reminders.select_batch(prefs, NOW, limit=2)
    ids = [p["user_id"] for p in batch]
    assert "done" not in ids and "off" not in ids
    assert len(ids) == 2


def test_batch_orders_oldest_first():
    prefs = [_p("recent", last="2026-02-28T00:00:00Z"),
             _p("ancient", last="2026-01-01T00:00:00Z"),
             _p("never", last=None)]
    ids = [p["user_id"] for p in reminders.select_batch(prefs, NOW, limit=10)]
    assert ids[0] == "never"            # None נחשב הכי ישן
    assert ids.index("ancient") < ids.index("recent")


def test_batch_deterministic_tiebreak():
    prefs = [_p("b", last=None), _p("a", last=None), _p("c", last=None)]
    ids = [p["user_id"] for p in reminders.select_batch(prefs, NOW, limit=10)]
    assert ids == ["a", "b", "c"]


# --------------------------------------------------------------- rendering ----
def test_subject_and_summary():
    counts = {"top": 3, "avg": 2, "lag": 1}
    assert reminders.summary_line(counts) == "3 מובילות · 2 במעקב · 1 בפיגור"
    assert reminders.subject_line(counts).startswith("התיק שלך החודש:")


def test_email_html_contains_counts_and_links():
    html = reminders.email_html({"top": 3, "avg": 2, "lag": 1},
                                "https://app.example", "https://app.example/unsubscribe?token=t")
    assert ">3<" in html and ">2<" in html and ">1<" in html
    assert "https://app.example/unsubscribe?token=t" in html
    assert 'href="https://app.example"' in html
    assert 'dir="rtl"' in html
