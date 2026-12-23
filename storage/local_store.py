"""מימוש אחסון מקומי מעל SQLite.

הסכימה זהה למה שיוקם ב-Supabase (עמודת user_id בכל שורה) כדי שהמעבר לענן יהיה
העתקת סכימה + הוספת RLS, בלי שינוי בלוגיקה.
"""
import sqlite3
import threading
from typing import List, Tuple

from models import UserProduct
from storage.base import Storage

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_products (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dataset    TEXT NOT NULL,
    fund_id    TEXT NOT NULL,
    nickname   TEXT NOT NULL,
    join_date  TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class LocalStore(Storage):
    def __init__(self, db_path: str):
        self._db_path = db_path
        # check_same_thread=False כי Streamlit עשוי לקרוא מ-threads שונים; מגנים ב-lock.
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(_SCHEMA)
            # מיגרציה לטבלאות קיימות שנוצרו לפני עמודת join_date.
            cols = [r[1] for r in self._conn.execute("PRAGMA table_info(user_products)")]
            if "join_date" not in cols:
                self._conn.execute("ALTER TABLE user_products ADD COLUMN join_date TEXT")
            self._conn.commit()

    def list_users(self) -> List[Tuple[int, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, display_name FROM users ORDER BY display_name"
            ).fetchall()
        return [(r[0], r[1]) for r in rows]

    def create_user(self, display_name: str) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO users (display_name) VALUES (?)", (display_name.strip(),)
            )
            self._conn.commit()
            return cur.lastrowid

    def get_user_products(self, user_id: int) -> List[UserProduct]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, user_id, dataset, fund_id, nickname, join_date "
                "FROM user_products WHERE user_id = ? ORDER BY created_at",
                (user_id,),
            ).fetchall()
        return [UserProduct(id=r[0], user_id=r[1], dataset=r[2], fund_id=r[3], nickname=r[4],
                            join_date=r[5])
                for r in rows]

    def add_product(self, user_id: int, dataset: str, fund_id: str, nickname: str,
                    join_date: str = None) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO user_products (user_id, dataset, fund_id, nickname, join_date) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, dataset, str(fund_id), nickname.strip(), join_date or None),
            )
            self._conn.commit()
            return cur.lastrowid

    def set_join_date(self, product_id: int, join_date: str) -> None:
        with self._lock:
            self._conn.execute("UPDATE user_products SET join_date = ? WHERE id = ?",
                               (join_date or None, product_id))
            self._conn.commit()

    def remove_product(self, product_id: int) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM user_products WHERE id = ?", (product_id,))
            self._conn.commit()

    def rename_product(self, product_id: int, nickname: str) -> None:
        with self._lock:
            self._conn.execute("UPDATE user_products SET nickname = ? WHERE id = ?",
                               (nickname.strip(), product_id))
            self._conn.commit()
