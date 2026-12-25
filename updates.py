"""בדיקה אם יש גרסה חדשה של ההתקנה המקומית, לפי ה-Release האחרון ב-GitHub.

קריאה של מידע ציבורי בלבד, לכל היותר פעם ביום: לא נשלח שום מידע על התיק.
"""
import os
import re
import time
from typing import List, Optional

import requests

URL = (os.environ.get("GEMELWISE_UPDATE_URL")
       or "https://api.github.com/repos/guyos2/fund-wise/releases/latest")
PACKAGE = "gemelwise.zip"   # בלי החבילה עדיין אין מה להתקין
CHECK_EVERY = 24 * 3600
RETRY_AFTER = 3600          # אחרי כישלון (אין אינטרנט וכו')
MAX_NOTES = 6
_TIMEOUT = 6

_cache = {"until": 0.0, "release": None}


def parse_version(text) -> Optional[tuple]:
    """"v1.2.3" / "1.2.3" -> (1, 2, 3). כל צורה אחרת (כמו בנייה מקומית) -> None."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(text or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def note_lines(body) -> List[str]:
    """תיאור ה-Release כשורות טקסט פשוטות: בלי כותרות, סימני Markdown וקישור ההשוואה של GitHub."""
    out = []
    for line in str(body or "").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "<!--", "**Full Changelog**")):
            continue
        out.append(re.sub(r"^[-*]\s+", "", line).replace("**", "").replace("`", ""))
    return out[:MAX_NOTES]


def _latest_release() -> Optional[dict]:
    now = time.time()
    if now >= _cache["until"]:
        try:
            resp = requests.get(URL, timeout=_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            _cache["release"] = data if isinstance(data, dict) else None
            has_package = any(a.get("name") == PACKAGE for a in (_cache["release"] or {}).get("assets") or [])
            if not has_package:
                _cache["release"] = None  # ה-Release נוצר והחבילה עוד נבנית: בודקים שוב בקרוב
            _cache["until"] = now + (CHECK_EVERY if has_package else RETRY_AFTER)
        except (requests.RequestException, ValueError, AttributeError, TypeError):
            _cache.update(release=None, until=now + RETRY_AFTER)
    return _cache["release"]


def available(installed: str) -> Optional[dict]:
    """{"version", "notes"} אם פורסמה גרסה חדשה מהמותקנת, אחרת None (גם כשלא ניתן לבדוק)."""
    current = parse_version(installed)
    if current is None:
        return None
    release = _latest_release()
    latest = parse_version(release.get("tag_name")) if release else None
    if latest is None or latest <= current:
        return None
    return {"version": ".".join(map(str, latest)), "notes": note_lines(release.get("body"))}
