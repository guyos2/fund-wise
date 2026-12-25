"""מימוש אחסון מעל Supabase (Postgres) — לטבלת public.user_products עם RLS.

ה-backend ניגש עם ה-service_role key (עוקף RLS), ולכן **מסנן תמיד לפי user_id** בעצמו;
ה-RLS הוא הגנת-עומק נוספת (ולגישה ישירה עתידית מה-frontend). user_id = ה-uid של Supabase Auth.
"""
from typing import List, Tuple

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
        """מוחק את המשתמש מ-Supabase Auth. user_products ו-email_prefs נמחקות איתו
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
