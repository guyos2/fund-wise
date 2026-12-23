"""גישת שרת (service_role) לטבלת email_prefs — עוקף RLS. מופרד ממודלי האחסון של
user_products כי אלו העדפות דיוור, לא מוצרים. נבדק דרך monkeypatch ב-tests (כמו datasource).
"""
import datasource  # מנצל את אותו _client() עם service_role


def get_prefs(user_id: str) -> dict:
    """ההעדפות של המשתמש. ברירת מחדל (אין שורה) = לא רשום."""
    res = (datasource._client().table("email_prefs")
           .select("monthly_reminder").eq("user_id", user_id).execute())
    if res.data:
        return {"monthly_reminder": bool(res.data[0]["monthly_reminder"])}
    return {"monthly_reminder": False}


def set_reminder(user_id: str, enabled: bool) -> None:
    """upsert של הדגל (שומר unsubscribe_token קיים אם יש)."""
    datasource._client().table("email_prefs").upsert(
        {"user_id": user_id, "monthly_reminder": bool(enabled)},
        on_conflict="user_id",
    ).execute()


def unsubscribe_by_token(token: str) -> bool:
    """מכבה את הדגל לפי unsubscribe_token (לינק ההסרה במייל, בלי לוגין).
    מחזיר True אם נמצאה שורה."""
    res = (datasource._client().table("email_prefs")
           .update({"monthly_reminder": False})
           .eq("unsubscribe_token", token).execute())
    return bool(res.data)


def due_prefs() -> list:
    """כל הרשומים לתזכורת (האצווה היומית נבחרת מתוכם ב-reminders.select_batch)."""
    res = (datasource._client().table("email_prefs")
           .select("user_id, unsubscribe_token, last_sent_at, monthly_reminder")
           .eq("monthly_reminder", True).execute())
    return res.data or []


def mark_sent(user_id: str, when_iso: str) -> None:
    datasource._client().table("email_prefs").update(
        {"last_sent_at": when_iso}).eq("user_id", user_id).execute()
