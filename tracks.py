"""מסלול ההשקעה של כל קופה, לפי ההתמחויות הרשמיות של גמל-נט ופנסיה-נט.

המסלול קובע את קבוצת ההשוואה: מניות מול מניות, S&P 500 מול S&P 500, עד 50 מול עד 50.

- גמל: ההתמחות מגיעה בנתונים (SPECIALIZATION / SUB_SPECIALIZATION). מתקנים רק מקרים שבהם
  אותו מסלול בדיוק רשום תחת שתי התמחויות שונות, ומפרידים שני סוגים שגמל-נט לא מבחין בהם:
  קופות בניהול אישי (IRA), ואג"ח עם מניות (עד 25%), שהוא מסלול נפרד ברשימת מסלולי ההשקעה
  של רשות שוק ההון.
- פנסיה: הקובץ ב-data.gov.il לא כולל את ההתמחות, אף שהיא קיימת באתר פנסיה-נט
  (pensyanet.cma.gov.il, "התמחות ראשית/משנית"). שמות הקרנות אחידים, ולכן היא נגזרת מהשם.
"""
import re
from typing import Tuple

Track = Tuple[str, str]  # (התמחות ראשית, התמחות משנית)

ACTIVE = "מתמחים בניהול אקטיבי"
TRADABLE = "מתמחים באפיקי השקעה סחירים"
INDEX = "עוקבי מדדים"
AGES = "מדרגות"
HALACHA = "הלכתי"
PENSIONERS = "מקבלי קצבה"
CHILD = 'מודל חכ"מ אחר'
PERSONAL: Track = ("ניהול אישי", "ניהול אישי (IRA)")
UNKNOWN: Track = ("ללא סיווג", "ללא סיווג")

_QUOTES = re.compile(r"[\"'`´”“’‘״׳]")

# הסדר חשוב: הביטוי הראשון שמתאים קובע ("עוקב מדדי מניות" לפני "מניות").
_PENSION_RULES = [(re.compile(p), t) for p, t in [
    (r"זכאים", (PENSIONERS, "קצבה לזכאים קיימים")),
    (r"הלכה.*קצבה קיימים", (PENSIONERS, "הלכה למקבלי קצבה קיימים")),
    (r"הלכה.*קצבה", (PENSIONERS, "הלכה למקבלי קצבה")),
    (r"עוקב מדדים.*קצבה", (PENSIONERS, "עוקב מדדים למקבלי קצבה")),
    (r"קצבה קיימים", (PENSIONERS, "מקבלי קצבה קיימים")),
    (r"קצבה", (PENSIONERS, "בסיסי למקבלי קצבה")),
    (r"שריעה|איסלאמית", (HALACHA, "הלכה איסלאמית")),
    (r"הלכה", (HALACHA, "הלכה יהודית")),
    (r"קיימות", ("קיימות", "קיימות")),
    (r"50 ?(?:-|עד) ?60", (AGES, "50-60")),
    (r"50 ומטה|עד (?:גיל )?50", (AGES, "עד 50")),
    (r"60 ומעלה", (AGES, "60 ומעלה")),
    (r"s ?(?:&|1;) ?p", (INDEX, "עוקב מדד s&p 500")),  # ה-& מגיע משובש בקובץ: "S1;P500"
    (r"עוקב מדדי אגח", (INDEX, 'עוקב מדדי אג"ח')),
    (r"עוקב מדדי מניות", (INDEX, "עוקב מדדי מניות")),
    (r"עוקב מדדים", (INDEX, "עוקב מדדים - גמיש")),
    (r"אגח סחיר", (TRADABLE, 'אג"ח סחיר')),
    (r"מניות סחיר", (TRADABLE, "מניות סחיר")),
    (r"משולב סחיר", (TRADABLE, "משולב סחיר")),
    (r"אשראי ואגח", (ACTIVE, 'אשראי ואג"ח')),
    (r"אגח ממשלות", (ACTIVE, 'אג"ח ממשלות')),
    (r"כספי|שקלי", (ACTIVE, "כספי (שקלי)")),
    (r"מניות", (ACTIVE, "מניות")),
    (r"\bכללי\b", ("כללי", "כללי")),  # לא "כללית", שהוא סוג הקרן
]]

_CHILD_RISK = [(re.compile(p), s) for p, s in [
    (r"סיכון מועט", "חיסכון לילד -חוסכים המעדיפים סיכון מועט"),
    (r"סיכון בינוני", "חיסכון לילד -חוסכים המעדיפים סיכון בינוני"),
    (r"סיכון (?:מוגבר|גבוה)", "חיסכון לילד -חוסכים המעדיפים סיכון גבוה"),
]]


_PERSONAL = re.compile(r"בניהול אישי|\bira\b")

_BONDS_WITH_STOCKS = re.compile(r"עד 25 ?(?:%|אחוז)")

_SP500 = re.compile(r"\bs(?:&|1;)p(?: ?500)?(?!\w)", re.IGNORECASE)


def fix_sp500(text: str) -> str:
    """כתיב אחיד לתצוגה. בפנסיה-נט ה-& מגיע משובש: "S1;P500", "s1;p"."""
    return _SP500.sub("S&P 500", text or "")


def _norm(name: str) -> str:
    return re.sub(r"\s+", " ", _QUOTES.sub("", (name or "").lower())).strip()


def pension_track(fund_name: str) -> Track:
    name = _norm(fund_name)
    return next((track for rx, track in _PENSION_RULES if rx.search(name)), UNKNOWN)


def gemel_track(fund_name: str, main: str, sub: str) -> Track:
    name = _norm(fund_name)
    # ב-IRA כל חוסך משקיע בעצמו, ורוב הקופות מדווחות 0% קבוע. במקור הן רשומות "כללי / כללי",
    # וכך הורידו את הממוצע של המסלול הכללי.
    if _PERSONAL.search(name):
        return PERSONAL
    # חלק מהחברות רשומות תחת "מניות / מניות" במקום "מתמחים בניהול אקטיבי / מניות".
    if (main, sub) == ("מניות", "מניות"):
        main = ACTIVE
    elif sub == "עוקב מדדים גמיש":
        main, sub = INDEX, "עוקב מדדים - גמיש"
    if "אג\"ח" in (sub or "") and _BONDS_WITH_STOCKS.search(name):
        return main, f"{sub} עם מניות (עד 25%)"
    # חיסכון לכל ילד: יש חברות שרשומות תחת כללי/מניות במקום לפי רמת הסיכון.
    if "ילד" in name:
        for rx, child_sub in _CHILD_RISK:
            if rx.search(name):
                return CHILD, child_sub
    return main, sub


def peer_key(record: dict, dataset: str) -> tuple:
    """מפתח קבוצת ההשוואה של רשומת CKAN: (סיווג, התמחות ראשית, התמחות משנית)."""
    name = record.get("FUND_NAME") or ""
    track = (pension_track(name) if dataset == "pensia" else
             gemel_track(name, record.get("SPECIALIZATION"), record.get("SUB_SPECIALIZATION")))
    return (record.get("FUND_CLASSIFICATION"), *track)
