"""בחירת backend האחסון לפי config.STORAGE_BACKEND."""
import config
from storage.base import Storage


def get_storage() -> Storage:
    if config.STORAGE_BACKEND == "local":
        from storage.local_store import LocalStore
        return LocalStore(config.LOCAL_DB_PATH)
    if config.STORAGE_BACKEND == "supabase":
        import os
        from storage.supabase_store import SupabaseStore
        return SupabaseStore(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    raise ValueError(f"STORAGE_BACKEND לא מוכר: {config.STORAGE_BACKEND!r}")
