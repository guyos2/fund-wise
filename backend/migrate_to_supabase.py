"""מיגרציה חד-פעמית: מעתיק את הקופות מ-SQLite המקומי (funds.db) לחשבון Supabase של המשתמש.

להרצה אחרי שהתחברת פעם אחת (כדי שחשבון ה-Auth שלך קיים):
    .venv/bin/python backend/migrate_to_supabase.py you@email.com

מעתיק את הקופות של הפרופיל המקומי עם הכי הרבה קופות (התיק של גיא, 14 קופות).
"""
import os
import sqlite3
import sys

from dotenv import load_dotenv
from supabase import create_client

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
load_dotenv(os.path.join(HERE, ".env"))


def _find_uid(client, email: str) -> str:
    email = email.strip().lower()
    page = 1
    while True:
        users = client.auth.admin.list_users(page=page, per_page=200)
        users = users if isinstance(users, list) else getattr(users, "users", [])
        if not users:
            break
        for u in users:
            if (getattr(u, "email", "") or "").lower() == email:
                return u.id
        page += 1
    raise SystemExit(f"לא נמצא משתמש עם המייל {email}. התחבר קודם באפליקציה, ואז הרץ שוב.")


def main(email: str):
    client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    uid = _find_uid(client, email)
    print(f"משתמש יעד: {email} → {uid}")

    db = os.path.join(ROOT, "funds.db")
    conn = sqlite3.connect(db)
    rows = conn.execute(
        "SELECT dataset, fund_id, nickname, join_date FROM user_products "
        "WHERE user_id = (SELECT user_id FROM user_products GROUP BY user_id "
        "ORDER BY COUNT(*) DESC LIMIT 1) ORDER BY created_at"
    ).fetchall()
    print(f"נמצאו {len(rows)} קופות מקומיות להעברה.")

    added = skipped = 0
    for ds, fid, nick, jd in rows:
        existing = (client.table("user_products").select("id")
                    .eq("user_id", uid).eq("dataset", ds).eq("fund_id", str(fid)).execute())
        if existing.data:
            skipped += 1
            continue
        client.table("user_products").insert({
            "user_id": uid, "dataset": ds, "fund_id": str(fid),
            "nickname": nick, "join_date": jd,
        }).execute()
        added += 1
        print(f"  + {nick}")
    print(f"\nסיום: נוספו {added}, דולגו {skipped} (כבר קיימות).")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("שימוש: python backend/migrate_to_supabase.py you@email.com")
    main(sys.argv[1])
