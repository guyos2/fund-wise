"""קריאת רשימת קופות שהודבקה (מאדם או מאג'נט) והתאמה שלה לקופות אמיתיות.

כל שורה היא קופה: מספר קופה, שם, או שניהם, ואפשר להוסיף חודש הצטרפות. כמה מספרים יכולים
להופיע בשורה אחת. מודול טהור (בלי רשת ובלי FastAPI). הוא לא מנחש: כשיש כמה אפשרויות
מוחזרות כולן, והמשתמש בוחר.
"""
import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

import fund_search
from models import FundQuote

MAX_ENTRIES = 100
MAX_OPTIONS = 8

_BULLET = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+")
# 01/2020, 15/01/2020, 2020-01, 2020-01-15 או 202001. חודש שלא קיים (13/2020) נתפס בכוונה,
# כדי שאפשר יהיה להגיד שהוא לא תקין ולא להתעלם ממנו.
_DATE = (r"(?<![\d./-])(?:(?:\d{1,2}[/.-])?(?P<m1>\d{1,2})[/.-](?P<y1>(?:19|20)\d{2})"
         r"|(?P<y2>(?:19|20)\d{2})[/.-](?P<m2>\d{1,2})(?:[/.-]\d{1,2})?"
         r"|(?P<y3>(?:19|20)\d{2})(?P<m3>0[1-9]|1[0-2]))(?!\d|[./-]\d)")
_DATE_RE = re.compile(_DATE)
_TOKEN = re.compile(_DATE + r"|(?:(?P<ds>gemel|pensia)[-:])?(?<!\d)(?P<id>\d{1,10})(?!\d)", re.I)
_SEPARATORS = re.compile(r"[\s,;:|.\-–]*")
_DATE_LABELS = re.compile(r"(?<!\S)(?:מ?תאריך|מ?חודש|מועד|הצטרפות|הצטרפתי|מאז|מ-?)(?!\S)")
_ID_LABELS = re.compile(r"(?<!\S)(?:קוד|מספר|מס|קופה)(?!\S)")
_AMOUNT = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?\s*(?:₪|ש\"ח|ש״ח)?|\d+(?:\.\d+)?\s*(?:₪|ש\"ח|ש״ח)")
_PUNCT = re.compile(r"[()\[\]|;:,'׳]")

Item = Tuple[str, FundQuote]


@dataclass
class Entry:
    text: str                        # כמו שהודבק, להצגה
    query: str = ""                  # השם לחיפוש. ריק כשהשורה היא מספר בלבד
    fund_id: Optional[str] = None
    dataset: Optional[str] = None
    month: Optional[str] = None      # YYYYMM, עוד לא נבדק שזה חודש אמיתי


def _month(m) -> Optional[str]:
    for i in "123":
        if m[f"y{i}"]:
            return f"{m[f'y{i}']}{int(m[f'm{i}']):02d}"
    return None


def _numbers_only(line: str) -> Optional[List[Entry]]:
    """שורה של מספרי קופות וחודשים בלבד. חודש שייך לקופה שלפניו."""
    if not _SEPARATORS.fullmatch(_TOKEN.sub("", line)):
        return None
    out, early = [], None
    for m in _TOKEN.finditer(line):
        month = _month(m)
        if month is None:
            out.append(Entry(m["id"], fund_id=m["id"], dataset=m["ds"] and m["ds"].lower(), month=early))
            early = None
        elif out and out[-1].month is None:
            out[-1].month = month
            out[-1].text = f"{out[-1].text} {m[0]}"
        else:
            early = month
    return out or None


def parse(text: str) -> List[Entry]:
    out = []
    for raw in text.splitlines():
        line = _BULLET.sub("", raw).strip()
        if not line:
            continue
        numbers = _numbers_only(line)
        if numbers:
            out.extend(numbers)
            continue
        date = _DATE_RE.search(line)
        query = line
        if date:
            query = _DATE_LABELS.sub(" ", line[:date.start()] + " " + line[date.end():])
        out.append(Entry(line, query=_clean(_AMOUNT.sub(" ", query)), month=_month(date) if date else None))
    return out


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", _PUNCT.sub(" ", text)).strip(" -–")


def by_id(items: Sequence[Item], fund_id: str, dataset: Optional[str] = None) -> List[Item]:
    """מספר קופה מזהה אותה גם בלי לציין אם היא בגמל או בפנסיה. אם יום אחד מספר יופיע
    בשני המאגרים, יחזרו שתי הקופות."""
    return [(ds, q) for ds, q in items if q.fund_id == fund_id and dataset in (None, ds)]


def match(entry: Entry, items: Sequence[Item], search: Callable[[str], List[Item]]) -> Tuple[str, List[Item]]:
    """('found', [קופה]) / ('choose', אפשרויות) / ('missing', []).
    search(query) מחזיר את כל ההתאמות, הטובה ראשונה."""
    if entry.fund_id:
        return _verdict(by_id(items, entry.fund_id, entry.dataset))
    hits = search(entry.query) if entry.query else []
    if hits:
        return _verdict(_prefer_exact(hits, entry.query))
    # שם ומספר באותה שורה ("154 הראל השתלמות כללי"): המספר קובע רק אם השם מתאים לו.
    suggested = []
    for number in re.findall(r"(?<![\d.])\d{1,10}(?![\d.%])", entry.query):
        rest = _clean(_ID_LABELS.sub(" ", re.sub(rf"(?<!\d){number}(?!\d)", " ", entry.query, count=1)))
        named = search(rest) if rest else []
        funds = by_id(items, number)
        agreed = [f for f in funds if not rest or f in named]
        if agreed:
            return _verdict(agreed)
        if funds or len(number) >= 5:  # מספר ארוך שאינו קופה הוא כנראה מספר חשבון
            suggested += [h for h in funds + _prefer_exact(named, rest) if h not in suggested]
    if len(suggested) == 1:
        return "choose", suggested  # השם והמספר לא מסתדרים יחד, ולכן צריך אישור
    return _verdict(suggested)


def _prefer_exact(hits: List[Item], name: str) -> List[Item]:
    """קופה אחת ששמה הוא בדיוק המילים שנכתבו קודמת לקופות ששמן ארוך יותר."""
    words = fund_search.name_words(name)
    exact = [h for h in hits if fund_search.name_words(_clean(h[1].fund_name)) == words]
    return exact if len(exact) == 1 else hits


def _verdict(hits: List[Item]) -> Tuple[str, List[Item]]:
    return ("found" if len(hits) == 1 else "choose" if hits else "missing"), hits
