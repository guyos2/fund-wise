"""חיפוש קופות להוספה לתיק: התאמה לפי מילים, ודירוג שמעלה קודם את החברות והמסלולים המרכזיים.

מודול טהור (בלי רשת ובלי FastAPI). מקבל זוגות (dataset, FundQuote).
"""
import re
from typing import Iterable, List, Optional, Sequence, Tuple

from models import FundQuote

_QUOTES = re.compile(r"[\"'`´”“’‘״׳]")
_SP500 = re.compile(r"\bs\s*(?:&|1;|n)?\s*p\s*-?\s*(?=500|\b)")  # בפנסיה-נט ה-& מגיע משובש: "s1;p"
_SPLIT = re.compile(r"[\s\-–,.()·/]+")

# מילים שלא מבחינות בין קופות, ולכן לא נדרשות להתאמה (אלא אם זה כל מה שהוקלד).
# המסלולים לפי גיל נקראים בכל חברה אחרת ("לבני 50 ומטה", "גילאי 50 ומטה"), והמספר מספיק.
_FILLER = {"קרן", "קרנות", "קופה", "קופת", "קופות", "מסלול", "של", "לכל",
           "גיל", "לגיל", "גילאי", "לגילאי", "גילאים", "בני", "לבני"}
# שמות החברות מכילים את סוגי המוצר ("הראל פנסיה וגמל"), כך שבלי הניקוי
# "הראל פנסיה" היה מתאים גם לכל קופות הגמל של הראל.
_CORP_GENERIC = re.compile(r"^[ול]?(?:ה?פנסיה|ה?גמל|ה?השתלמות|קופות|קרנות|קרן|ניהול|חברה|מנהלת|בעמ)$")

_TYPE_ORDER = ["קרן השתלמות", "קופת גמל", "גמל להשקעה", "קרן פנסיה"]

# דרגות מסלול: המסלולים שרוב החוסכים נמצאים בהם קודם.
_GENERAL, _AGE, _SP, _STOCKS, _OTHER, _NICHE = range(6)
_NICHE_MARKERS = ("קצבה", "זכאים", "מחלה", "תקציבית", "מרכזית לפיצויים", "מטרה אחרת",
                  "ניהול אישי")
_NOT_PURE_STOCKS = ("אגח", "סחיר", "עוקב", "%", "ללא מניות")
_AGE_TRACK = re.compile(r"(?:50|60) ?(?:ומטה|ומעלה|עד|-)|עד (?:גיל )?50|50 ?- ?60")


def normalize(text: str) -> str:
    s = _QUOTES.sub("", (text or "").lower())
    s = _SP500.sub("s&p ", s)
    return re.sub(r"\s+", " ", s.replace("חיסכון", "חסכון")).strip()


def _words(text: str) -> List[str]:
    return [w for w in _SPLIT.split(text) if w]


def _has_word(word: str, words: Iterable[str]) -> bool:
    """מילה שלמה, עם או בלי תחילית ה/ל ("פניקס" = "הפניקס", אבל "מור" != "למורים")."""
    return any(w in (word, "ה" + word, "ל" + word) for w in words)


def _query_tokens(query: str) -> List[str]:
    tokens = _words(normalize(query))
    return [t for t in tokens if t not in _FILLER] or tokens


def name_words(name: str) -> List[str]:
    """המילים שמבחינות בין קופות, בלי תלות בסדר: שני ניסוחים של אותו שם יוצאים שווים."""
    return sorted(_query_tokens(name))


def is_main_company(corp: str, main_companies: Sequence[str]) -> bool:
    words = _words(normalize(corp))
    return any(all(_has_word(w, words) for w in _words(normalize(c))) for c in main_companies)


def track_rank(q: FundQuote) -> int:
    """כמה המסלול מרכזי (נמוך = מרכזי), לפי ההתמחות המשנית (ובהיעדרה לפי השם)."""
    name = normalize(q.fund_name)
    if any(m in f"{name} {normalize(q.classification)}" for m in _NICHE_MARKERS):
        return _NICHE
    if "ילד" in name:  # מסלולי חיסכון לילד מסווגים במקור בצורה לא אחידה בין החברות
        return _OTHER
    sub = normalize(str(q.peer_key[-1] or "")) if len(q.peer_key) > 1 else ""
    track = sub or name
    if _has_word("כללי", _words(track)):
        return _GENERAL
    if _AGE_TRACK.search(track):
        return _AGE
    if "s&p" in track:
        return _SP
    if "מניות" in track and not any(m in f"{track} {name}" for m in _NOT_PURE_STOCKS):
        return _STOCKS
    return _OTHER


def search(items: Iterable[Tuple[str, FundQuote]], query: str, type_of, *,
           main_companies: Sequence[str], type_filter: str = "הכל",
           limit: Optional[int] = 50) -> List[Tuple[str, FundQuote]]:
    """כל מילה בחיפוש חייבת להופיע, בכל סדר. type_of(classification, dataset) -> שם סוג המוצר.

    סדר התוצאות: קוד קופה מדויק, מילים שלמות לפני חלקיות, חברות מרכזיות,
    מסלולים מרכזיים, ואז סוג מוצר ושם.
    """
    tokens = _query_tokens(query)
    hits = []
    for dataset, q in items:
        ptype = type_of(q.classification, dataset)
        if type_filter != "הכל" and ptype != type_filter:
            continue
        corp = " ".join(w for w in _words(normalize(q.managing_corp)) if not _CORP_GENERIC.match(w))
        text = " ".join([normalize(q.fund_name), corp, normalize(ptype),
                         *(normalize(str(k)) for k in q.peer_key if k)])
        code_match = len(tokens) == 1 and tokens[0] in q.fund_id
        if not code_match and not all(t in text for t in tokens):
            continue
        words = _words(text)
        key = (
            not (code_match and tokens[0] == q.fund_id),
            sum(not _has_word(t, words) for t in tokens),
            not is_main_company(q.managing_corp, main_companies),
            track_rank(q),
            _TYPE_ORDER.index(ptype) if ptype in _TYPE_ORDER else len(_TYPE_ORDER),
            "כלליות" in q.classification,  # פנסיה משלימה אחרי המקיפה
            q.fund_name,
        )
        hits.append((key, dataset, q))
    hits.sort(key=lambda h: h[0])
    return [(dataset, q) for _, dataset, q in hits[:limit]]
