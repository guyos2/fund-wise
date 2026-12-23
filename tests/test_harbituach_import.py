"""בדיקות ל-harbituach_import על קובץ Excel סינתטי התואם את מבנה דוח הר הביטוח."""
import os
import sys
from io import BytesIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import Workbook

import harbituach_import as hb


def _sample_workbook() -> BytesIO:
    """מדמה את הקובץ שהמשתמש שיתף (עם שורת כותרת-על מעל הטבלה)."""
    wb = Workbook()
    ws = wb.active
    ws.append(["דוח הר הביטוח", "", "", "", "", ""])  # כותרת-על, לא שורת העמודות
    ws.append(["שם הגוף המוסדי", "סוג מוצר", "טלפון", "פקס", 'דוא"ל (מייל)', "כתובת משלוח דואר"])
    ws.append(['הפניקס חברה לביטוח בע"מ', "ביטוח למקרה מוות (ללא חיסכון)", "03", "", "a@b", "x"])
    ws.append(['הפניקס פנסיה וגמל בע"מ', "קרן השתלמות - פעילה", "03", "", "a@b", "x"])
    ws.append(['הראל פנסיה וגמל בע"מ', "קופת גמל - פעילה", "03", "", "a@b", "x"])
    ws.append(['מגדל מקפת קרנות פנסיה וקופות גמל בע"מ', "קרן פנסיה - פעילה", "03", "", "a@b", "x"])
    ws.append(['כלל חברה לביטוח בע"מ', "ביטוח חיים עם חסכון - לא פעיל", "03", "", "a@b", "x"])
    ws.append(['מיטב גמל ופנסיה בע"מ', "קופת גמל - לא פעילה", "03", "", "a@b", "x"])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


_COMPANIES = {
    "gemel": ['הפניקס פנסיה וגמל בע"מ', 'הראל פנסיה וגמל בע"מ', 'מיטב גמל ופנסיה בע"מ'],
    "pensia": ['מגדל מקפת קרנות פנסיה וקופות גמל בע"מ', 'מנורה מבטחים פנסיה וגמל בע"מ'],
}


def test_parse_skips_header_and_reads_rows():
    rows = hb.parse_excel(_sample_workbook())
    assert len(rows) == 6  # 6 שורות נתונים, בלי כותרת-העל וכותרת העמודות
    assert rows[0]["institution"] == 'הפניקס חברה לביטוח בע"מ'


def test_classify():
    assert hb.classify_product_type("קרן השתלמות - פעילה") == ("gemel", "קרן השתלמות")
    assert hb.classify_product_type("קופת גמל - פעילה") == ("gemel", "קופת גמל")
    assert hb.classify_product_type("קרן פנסיה - פעילה") == ("pensia", "קרן פנסיה")
    assert hb.classify_product_type("ביטוח למקרה מוות (ללא חיסכון)") == (None, None)


def test_active_flag():
    assert hb.is_active("קרן השתלמות - פעילה") is True
    assert hb.is_active("ביטוח חיים עם חסכון - לא פעיל") is False


def test_company_matching_exact():
    assert hb.match_company('הראל פנסיה וגמל בע"מ', _COMPANIES["gemel"]) == 'הראל פנסיה וגמל בע"מ'


def test_build_suggestions_end_to_end():
    sugg = hb.build_suggestions(_sample_workbook(), _COMPANIES)
    trackable = [s for s in sugg if s.trackable]
    skipped = [s for s in sugg if not s.trackable]

    # 3 נעקבים פעילים: השתלמות(הפניקס), גמל(הראל), פנסיה(מגדל)
    assert len(trackable) == 3
    by_type = {s.product_type for s in trackable}
    assert by_type == {"קרן השתלמות", "קופת גמל", "קרן פנסיה"}
    assert all(s.matched_company for s in trackable), "כל שלושת החברות אמורות להתאים"

    # 3 שנדלגו: שני ביטוחים + אחד לא-פעיל
    assert len(skipped) == 3
    print("trackable:", [(s.institution, s.product_type, s.matched_company) for s in trackable])
    print("skipped:", [(s.institution, s.reason) for s in skipped])


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    print("כל בדיקות הייבוא עברו ✅")
