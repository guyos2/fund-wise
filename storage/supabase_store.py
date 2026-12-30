"""מימוש אחסון מעל Supabase (Postgres) — לטבלת public.user_products עם RLS.

ה-backend ניגש עם ה-service_role key (עוקף RLS), ולכן **מסנן תמיד לפי user_id** בעצמו;
ה-RLS הוא הגנת-עומק נוספת (ולגישה ישירה עתידית מה-frontend). user_id = ה-uid של Supabase Auth.
"""
from typing import List, Optional, Tuple

from supabase import create_client

from models import UserProduct
from storage.base import Storage


class SupabaseStore(Storage):
    def __init__(self, url: str, service_key: str):
        self.client = create_client(url, service_key)

    # --- משתמשים מגיעים מ-Supabase Auth, לא מנוהלים כאן ---
    def list_users(self) -> List[Tuple[int, str]]:
        return []

    def create_user(self, display_name: str) -> int:
        raise NotImplementedError("משתמשים מנוהלים ע\"י Supabase Auth")

    def delete_user(self, user_id: str) -> None:
        """מוחק את המשתמש מ-Supabase Auth. user_products,‏ agent_keys ו-email_prefs נמחקות איתו
        (on delete cascade)."""
        self.client.auth.admin.delete_user(user_id)

    # --- מוצרי משתמש ---
    def get_user_products(self, user_id: str) -> List[UserProduct]:
        res = (self.client.table("user_products").select("*")
               .eq("user_id", user_id).order("created_at").execute())
        return [UserProduct(id=r["id"], user_id=r["user_id"], dataset=r["dataset"],
                            fund_id=str(r["fund_id"]), nickname=r["nickname"],
                            join_date=r.get("join_date"))
                for r in res.data]

    def add_product(self, user_id: str, dataset: str, fund_id: str, nickname: str,
                    join_date: str = None) -> str:
        res = self.client.table("user_products").insert({
            "user_id": user_id, "dataset": dataset, "fund_id": str(fund_id),
            "nickname": nickname.strip(), "join_date": join_date or None,
        }).execute()
        return res.data[0]["id"]

    def remove_product(self, product_id: str) -> None:
        self.client.table("user_products").delete().eq("id", product_id).execute()

    def rename_product(self, product_id: str, nickname: str) -> None:
        self.client.table("user_products").update(
            {"nickname": nickname.strip()}).eq("id", product_id).execute()

    def set_join_date(self, product_id: str, join_date: str) -> None:
        self.client.table("user_products").update(
            {"join_date": join_date or None}).eq("id", product_id).execute()

    # --- מפתח אישי לאייג׳נט (גרסת הענן בלבד). כאן מגיע רק ה-hash, אף פעם לא המפתח עצמו ---
    def save_agent_key(self, user_id: str, key_hash: str, created_at: str, expires_at: str) -> None:
        """שומר מפתח חדש. user_id הוא המפתח הראשי, ולכן הוא מחליף את הקודם."""
        self.client.table("agent_keys").upsert({
            "user_id": user_id, "key_hash": key_hash, "created_at": created_at,
            "expires_at": expires_at, "last_used_at": None,
        }).execute()

    def get_agent_key(self, user_id: str) -> Optional[dict]:
        return self._agent_key("user_id", user_id)

    def find_agent_key(self, key_hash: str) -> Optional[dict]:
        return self._agent_key("key_hash", key_hash)

    def _agent_key(self, column: str, value: str) -> Optional[dict]:
        rows = self.client.table("agent_keys").select("*").eq(column, value).limit(1).execute().data
        return rows[0] if rows else None

    def touch_agent_key(self, key_hash: str, used_at: str) -> None:
        self.client.table("agent_keys").update({"last_used_at": used_at}).eq("key_hash", key_hash).execute()

    def delete_agent_key(self, user_id: str) -> None:
        self.client.table("agent_keys").delete().eq("user_id", user_id).execute()

    # --- הסכמה להודעות במייל (גרסת הענן בלבד) ---
    def get_email_prefs(self, user_id: str) -> Optional[dict]:
        return self._email_prefs("user_id", user_id)

    def find_email_prefs(self, token: str) -> Optional[dict]:
        return self._email_prefs("unsubscribe_token", token)

    def _email_prefs(self, column: str, value: str) -> Optional[dict]:
        rows = self.client.table("email_prefs").select("*").eq(column, value).limit(1).execute().data
        return rows[0] if rows else None

    def save_email_prefs(self, row: dict) -> None:
        self.client.table("email_prefs").upsert(row).execute()
