"""מבני נתונים משותפים לכל השכבות."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class UserProduct:
    """מוצר שהמשתמש מעקב אחריו (שורה בטבלת user_products)."""
    id: Optional[int]
    user_id: int
    dataset: str          # "gemel" / "pensia"
    fund_id: str          # FUND_ID במקור הנתונים
    nickname: str         # כינוי חופשי שהמשתמש נתן
    join_date: Optional[str] = None  # YYYYMM — מועד הצטרפות, לחישוב תשואה מאז ההצטרפות


@dataclass
class FundQuote:
    """תמונת מצב של קרן אחת לחודש דיווח מסוים (שורה אחת מ-CKAN)."""
    fund_id: str
    fund_name: str
    managing_corp: str
    report_period: str    # YYYYMM
    classification: str
    peer_key: tuple       # (סיווג, התמחות ראשית, משנית) מ-tracks.py -> מגדיר את קבוצת ההשוואה
    yields: dict          # field -> float|None
    management_fee: Optional[float]
    sharpe: Optional[float]
    std: Optional[float]
    open_to_public: bool = True  # False: קופה לעובדי מפעל או סקטור מסוים (TARGET_POPULATION)


@dataclass
class PeerRanking:
    """דירוג מוצר אחד מול קבוצת ההשוואה שלו, לחלון זמן אחד."""
    field: str            # שדה התשואה
    value: Optional[float]  # התשואה של המוצר שלך
    rank: Optional[int]     # מקום (1 = הכי טוב)
    group_size: int         # כמה קרנות בקבוצה (עם ערך תקף)
    percentile: Optional[float]  # 0-100, גבוה = טוב
    median: Optional[float]      # חציון הקבוצה
