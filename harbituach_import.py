"""ייבוא מוצרים מדוח 'הר הביטוח' (קובץ Excel שהמשתמש מפיק בעצמו).

הדוח מכיל: שם הגוף המוסדי, סוג מוצר (+סטטוס פעיל/לא פעיל), ופרטי קשר.
הוא *לא* מכיל את המסלול או את מספר הקופה (FUND_ID) — לכן הייבוא מזהה אוטומטית
את החברה + סוג המוצר + הסטטוס, ומצמצם לבחירת המסלול הסופית ע"י המשתמש.

מודול טהור (בלי Streamlit). מקבל נתיב או אובייקט דמוי-קובץ (BytesIO מ-file_uploader).
"""
import re
from dataclasses import dataclass
from typing import List, Optional

from openpyxl import load_workbook

import config

# כותרות הצפויות בדוח הר הביטוח.
_COL_INSTITUTION = "שם הגוף המוסדי"
_COL_PRODUCT = "סוג מוצר"


@dataclass
class ImportedProduct:
    institution: str              # שם הגוף כפי שמופיע בדוח
    product_type_raw: str         # סוג מוצר גולמי מהדוח
    active: bool
    dataset: Optional[str]        # "gemel"/"pensia" או None אם לא נעקב (ביטוח וכו')
    product_type: Optional[str]   # הסוג הקנוני שלנו (מפתח ב-config.PRODUCT_TYPES)
    matched_company: Optional[str]  # MANAGING_CORPORATION שהותאם, או None
    trackable: bool               # האם ניתן להוסיף לכלי (סוג נעקב + פעיל)
    reason: str                   # הסבר קצר כשלא trackable


def _norm(name: str) -> str:
    """נרמול שם חברה להשוואה: הסרת גרשיים, 'בע\"מ', ורווחים כפולים."""
    if not name:
        return ""
    s = name.replace("”", '"').replace("’", "'").replace("''", '"')
    s = re.sub(r'בע"?מ', "", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" .-")


def is_active(product_type_raw: str) -> bool:
    """פעיל אלא אם מופיע 'לא פעיל'."""
    return "לא פעיל" not in (product_type_raw or "")


def classify_product_type(product_type_raw: str):
    """ממפה 'סוג מוצר' גולמי -> (dataset, canonical_type) או (None, None).

    למשל 'קרן השתלמות - פעילה' -> ('gemel', 'קרן השתלמות').
    ביטוחים ומוצרים אחרים -> (None, None).
    """
    base = (product_type_raw or "").split(" - ")[0].strip()
    for canonical, dataset in config.PRODUCT_TYPES.items():
        if base.startswith(canonical):
            return dataset, canonical
    return None, None


def match_company(institution: str, companies: List[str]) -> Optional[str]:
    """מתאים שם גוף מהדוח ל-MANAGING_CORPORATION בנתונים (נרמול + הכלה)."""
    target = _norm(institution)
    if not target:
        return None
    norm_map = {_norm(c): c for c in companies}
    if target in norm_map:                       # התאמה מדויקת (אחרי נרמול)
        return norm_map[target]
    for norm_name, original in norm_map.items():  # fallback: הכלה הדדית
        if norm_name and (norm_name in target or target in norm_name):
            return original
    return None


def parse_excel(file) -> List[dict]:
    """קורא את גיליון הדוח ומחזיר [{'institution':..., 'product_type_raw':...}].

    מאתר את שורת הכותרות דינמית (מתעלם מכותרת/לוגו מעל הטבלה).
    """
    wb = load_workbook(file, read_only=True, data_only=True)
    ws = wb.active
    rows = [[("" if c is None else str(c).strip()) for c in r]
            for r in ws.iter_rows(values_only=True)]

    header_idx = col_inst = col_prod = None
    for i, row in enumerate(rows):
        if _COL_INSTITUTION in row and _COL_PRODUCT in row:
            header_idx = i
            col_inst = row.index(_COL_INSTITUTION)
            col_prod = row.index(_COL_PRODUCT)
            break
    if header_idx is None:
        raise ValueError(
            f"לא נמצאו הכותרות '{_COL_INSTITUTION}' ו-'{_COL_PRODUCT}' בקובץ. "
            "ודא שזהו דוח הר הביטוח בפורמט Excel."
        )

    out = []
    for row in rows[header_idx + 1:]:
        inst = row[col_inst] if col_inst < len(row) else ""
        prod = row[col_prod] if col_prod < len(row) else ""
        if inst or prod:
            out.append({"institution": inst, "product_type_raw": prod})
    return out


def build_suggestions(file, companies_by_dataset: dict) -> List[ImportedProduct]:
    """הזרימה המלאה: קורא Excel -> מסווג -> מתאים חברה.

    companies_by_dataset: {"gemel": [MANAGING_CORPORATION...], "pensia": [...]}
    """
    suggestions = []
    for raw in parse_excel(file):
        inst = raw["institution"]
        ptype = raw["product_type_raw"]
        active = is_active(ptype)
        dataset, canonical = classify_product_type(ptype)

        if dataset is None:
            suggestions.append(ImportedProduct(
                inst, ptype, active, None, None, None, False, "מוצר שאינו נעקב (ביטוח/אחר)"))
            continue
        if not active:
            suggestions.append(ImportedProduct(
                inst, ptype, False, dataset, canonical, None, False, "מוצר לא פעיל"))
            continue

        matched = match_company(inst, companies_by_dataset.get(dataset, []))
        suggestions.append(ImportedProduct(
            inst, ptype, True, dataset, canonical, matched, True,
            "" if matched else "החברה לא נמצאה בנתונים — בחר ידנית"))
    return suggestions
