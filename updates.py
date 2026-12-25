"""בדיקה אם יש גרסה חדשה של ההתקנה המקומית.

whats_new.json מכיל שורה לכל שינוי שכדאי לספר עליו, עם id עולה. הקובץ נכנס לחבילת ההתקנה,
וגם מפורסם ליד ה-zip ב-release. אם בקובץ שפורסם יש id גבוה מזה שמותקן, יש מה לעדכן.
גרסה בלי שורה חדשה (תיקון קטן) לא מוצגת למשתמש.

הבדיקה היא הורדת קובץ ציבורי בלבד: לא נשלח שום מידע על המשתמש או על התיק.
"""
import json
import os
import time
from typing import List

import requests

URL = (os.environ.get("GEMELWISE_UPDATE_URL")
       or "https://github.com/guyos2/fund-wise/releases/latest/download/whats_new.json")
CHECK_EVERY = 24 * 3600
RETRY_AFTER = 3600      # אחרי כישלון (אין אינטרנט וכו')
_TIMEOUT = 6

_LOCAL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "whats_new.json")
_cache = {"until": 0.0, "entries": []}


def _valid(data) -> List[dict]:
    if not isinstance(data, list):
        return []
    return [e for e in data if isinstance(e, dict)
            and isinstance(e.get("id"), int) and isinstance(e.get("text"), str)]


def _installed_id() -> int:
    with open(_LOCAL_FILE, encoding="utf-8") as f:
        return max((e["id"] for e in _valid(json.load(f))), default=0)


def _published() -> List[dict]:
    now = time.time()
    if now >= _cache["until"]:
        try:
            resp = requests.get(URL, timeout=_TIMEOUT)
            resp.raise_for_status()
            _cache.update(entries=_valid(resp.json()), until=now + CHECK_EVERY)
        except (requests.RequestException, ValueError):
            _cache["until"] = now + RETRY_AFTER
    return _cache["entries"]


def new_changes() -> List[str]:
    """מה השתנה מאז הגרסה המותקנת (החדש ראשון). רשימה ריקה = אין מה לעדכן או שלא ניתן לבדוק."""
    try:
        installed = _installed_id()
    except (OSError, ValueError):
        return []
    newer = [e for e in _published() if e["id"] > installed]
    return [e["text"] for e in sorted(newer, key=lambda e: -e["id"])]
