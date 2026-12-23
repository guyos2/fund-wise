"""הגדרות גלובליות: מקורות הנתונים ובחירת backend האחסון.

הכל מרוכז כאן כדי שמעבר לענן יהיה שינוי של משתנה סביבה אחד (STORAGE_BACKEND)
בלי לגעת בשאר הקוד.
"""
import os

# --- data.gov.il CKAN API ---
CKAN_BASE = "https://data.gov.il/api/3/action"

# שני datasets, כל אחד עם ה-resource של "2024-היום" (אומת חי 21.10.2026).
# מפתח ה-dataset ("gemel"/"pensia") הוא מה שנשמר ב-DB בעמודה dataset.
DATASETS = {
    "gemel": {
        "label": "גמל / השתלמות / פיצויים",
        "resource_id": "a30dcbea-a1d2-482c-ae29-8f781f5025fb",
        # מפתח קבוצת ההשוואה: אותו סוג מוצר + אותו מסלול השקעה מדויק.
        "peer_keys": ("FUND_CLASSIFICATION", "SPECIALIZATION", "SUB_SPECIALIZATION"),
    },
    "pensia": {
        "label": "פנסיה",
        "resource_id": "6d47d6b5-cb08-488b-b333-f1e717b1e1bd",
        # בפנסיה אין שדה מסלול — המסלול בשם הקרן. משווים לפי סיווג הקרן בלבד (גס יותר).
        "peer_keys": ("FUND_CLASSIFICATION",),
    },
}

# תתי-סוגי מוצר שהמשתמש בוחר בזמן הוספה -> לאיזה dataset הם שייכים.
PRODUCT_TYPES = {
    "קרן השתלמות": "gemel",
    "קופת גמל": "gemel",
    "קופת פיצויים": "gemel",
    "קרן פנסיה": "pensia",
}

# שדות התשואה שמוצגים ומדורגים, לפי סדר תצוגה.
YIELD_FIELDS = {
    "MONTHLY_YIELD": "חודשי",
    "YEAR_TO_DATE_YIELD": "מתחילת השנה",
    "YIELD_TRAILING_3_YRS": "3 שנים (מצטבר)",
    "YIELD_TRAILING_5_YRS": "5 שנים (מצטבר)",
}

# החלון שמשמש לדגל underperform (תשואה ארוכת-טווח = העיקר).
PRIMARY_YIELD_FIELD = "YIELD_TRAILING_3_YRS"

# --- בחירת backend אחסון ---
# "local" = SQLite מקומי (ברירת מחדל). "supabase" = ענן (עתידי).
STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local")
# ברירת המחדל מעוגנת לתיקיית הפרויקט (לא לתיקייה שממנה הורץ השרת), כדי שהתיק
# יימצא תמיד באותו מקום בלי קשר לאופן ההרצה. FUNDS_DB_PATH דורס.
LOCAL_DB_PATH = (os.environ.get("FUNDS_DB_PATH")
                 or os.path.join(os.path.dirname(os.path.abspath(__file__)), "funds.db"))

# --- מצב אימות ---
# "local"    = הרצה מקומית למשתמש יחיד, בלי התחברות ובלי Supabase (ברירת מחדל כשאין SUPABASE_URL).
# "supabase" = התחברות דרך Supabase Auth (Google / OTP) — לפריסה רב-משתמשית.
AUTH_MODE = (os.environ.get("AUTH_MODE")
             or ("supabase" if os.environ.get("SUPABASE_URL") else "local")).lower()
# במצב local: שם הפרופיל ב-SQLite שאליו נשמרים התיקים (נוצר אוטומטית אם אינו קיים).
LOCAL_USER_NAME = os.environ.get("FUNDS_LOCAL_USER", "local")
