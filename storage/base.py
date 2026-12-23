"""ממשק אחסון מופשט.

ה-UI וה-ranking מדברים רק מול הממשק הזה ולא יודעים אם מאחוריו SQLite מקומי או
Supabase בענן. מעבר לענן = מימוש חדש של אותו ממשק ב-supabase_store.py.
"""
from abc import ABC, abstractmethod
from typing import List, Tuple

from models import UserProduct


class Storage(ABC):
    # --- משתמשים (כעת פרופילים מקומיים; בענן יוחלף ב-auth) ---
    @abstractmethod
    def list_users(self) -> List[Tuple[int, str]]:
        """מחזיר [(user_id, display_name), ...]."""

    @abstractmethod
    def create_user(self, display_name: str) -> int:
        """יוצר משתמש ומחזיר את ה-id."""

    # --- מוצרי משתמש ---
    @abstractmethod
    def get_user_products(self, user_id: int) -> List[UserProduct]:
        ...

    @abstractmethod
    def add_product(self, user_id: int, dataset: str, fund_id: str, nickname: str,
                    join_date: str = None) -> int:
        ...

    @abstractmethod
    def remove_product(self, product_id: int) -> None:
        ...

    @abstractmethod
    def rename_product(self, product_id: int, nickname: str) -> None:
        ...

    @abstractmethod
    def set_join_date(self, product_id: int, join_date: str) -> None:
        ...
