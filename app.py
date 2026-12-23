"""מעקב קרנות פנסיוניות — Streamlit UI.

מריצים עם:  streamlit run app.py
"""
from datetime import datetime
from typing import List, Optional

import altair as alt
import pandas as pd
import streamlit as st

import cma_api
import compare_panel
import config
import harbituach_import
import peer_ranking
import returns
from models import FundQuote, UserProduct
from storage import get_storage

st.set_page_config(page_title="מעקב קרנות", page_icon="📊", layout="centered")

# --- מערכת עיצוב (ניטרלי/מקצועי — slate + emerald/amber/rose, בהשראת mockup שהמשתמש סיפק) ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700;800;900&display=swap');
:root{
  --bg:#f8fafc; --card:#ffffff; --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; --track:#f1f5f9;
  --green:#059669; --green-ink:#064e3b; --green-sub:#047857; --green-bg:#ecfdf5; --green-line:#a7f3d0; --green-dot:#10b981;
  --amber:#d97706; --amber-ink:#78350f; --amber-sub:#b45309; --amber-bg:#fffbeb; --amber-line:#fde68a; --amber-dot:#f59e0b;
  --red:#e11d48; --red-ink:#881337; --red-sub:#be123c; --red-bg:#fff1f2; --red-line:#fecdd3; --red-dot:#f43f5e;
  --shadow:0 1px 2px rgba(15,23,42,.05);
}
.stApp{ direction:rtl; background:var(--bg); }
.block-container{ max-width:1100px; padding-top:1.4rem; }
#MainMenu, footer, header[data-testid="stHeader"]{ visibility:hidden; height:0; }
.stApp, .stApp p, .stApp div, .stApp span, .stApp label, .stApp input, .stApp button{
  font-family:"Heebo","Assistant",-apple-system,"Segoe UI",sans-serif; }

h1, h2, h3{ color:var(--ink); letter-spacing:-.01em; }

/* -- נאבבר עליון -- */
.navbar{ display:flex; align-items:center; justify-content:space-between; gap:1rem; flex-wrap:wrap;
  background:var(--card); border:1px solid var(--line); border-radius:16px; padding:.8rem 1.1rem;
  margin-bottom:1.3rem; box-shadow:var(--shadow); }
.navbar .brand{ display:flex; align-items:center; gap:.7rem; }
.navbar .logo{ width:40px; height:40px; border-radius:12px; background:var(--ink); color:#fff;
  display:flex; align-items:center; justify-content:center; font-weight:800; font-size:1.1rem; flex:none; }
.navbar .name-row{ display:flex; align-items:center; gap:.5rem; }
.navbar .name{ font-weight:800; font-size:1.02rem; color:var(--ink); }
.navbar .tag{ font-size:.66rem; font-weight:700; color:var(--muted); background:var(--track);
  padding:.15rem .55rem; border-radius:999px; border:1px solid var(--line); }
.navbar .sub{ font-size:.74rem; color:var(--muted); margin-top:.1rem; }

/* -- טאבים עליונים (עמודי האפליקציה) — פילים עדינים על רקע אפרפר
   (זהו סוג react-aria: role=tablist / data-testid=stTab, לא data-baseweb) -- */
div[data-testid="stTabs"] div[role="tablist"]{ gap:.2rem; background:var(--track); padding:.3rem;
  border-radius:12px; border:1px solid var(--line); display:inline-flex; }
div[data-testid="stTabs"] [data-testid="stTab"]{ border-radius:9px; padding:.4rem 1rem;
  font-weight:600; color:var(--muted); }
div[data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"]{ background:var(--card) !important;
  color:var(--ink) !important; box-shadow:var(--shadow); }
div[data-testid="stTabs"] [data-testid="stTab"] .react-aria-SelectionIndicator{ display:none; }

/* -- טאבים מקוננים (תתי-ניווט הדשבורד הפנימי) — קו תחתון, לא פילים -- */
div[data-testid="stTabs"] div[data-testid="stTabs"] div[role="tablist"]{ background:transparent !important;
  padding:0 !important; border:none !important; border-bottom:1px solid var(--line) !important; border-radius:0 !important;
  gap:1.6rem; }
div[data-testid="stTabs"] div[data-testid="stTabs"] [data-testid="stTab"]{
  padding:0 0 .7rem !important; border-radius:0 !important; border-bottom:2px solid transparent; color:var(--muted); }
div[data-testid="stTabs"] div[data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"]{
  background:transparent !important; color:var(--ink) !important; border-bottom:2px solid var(--ink) !important;
  box-shadow:none !important; font-weight:700; }

/* -- כפתורים ושדות קלט -- */
.stButton>button, .stDownloadButton>button{ border-radius:11px; font-weight:600; border:1px solid var(--line);
  box-shadow:none; transition:transform .1s ease, border-color .1s ease; }
.stButton>button:hover{ border-color:#cbd5e1; }
.stButton>button[kind="primary"]{ background:var(--ink); border-color:var(--ink); color:#fff; }
div[data-testid="stTextInput"] input, div[data-testid="stSelectbox"] .react-aria-ComboBox,
div[data-testid="stFileUploaderDropzone"]{ border-radius:10px !important; }

.db-head{ display:flex; align-items:baseline; justify-content:space-between; flex-wrap:wrap; gap:.4rem; margin-bottom:.2rem; }
.fresh{ font-size:.75rem; color:var(--muted); }

/* -- פס אופק זמן -- */
.horizon-head{ display:flex; align-items:flex-start; justify-content:space-between; gap:1rem; flex-wrap:wrap;
  padding-bottom:1rem; margin-bottom:1.2rem; border-bottom:1px solid var(--line); }
.horizon-head .eyebrow{ font-size:.66rem; font-weight:800; color:#94a3b8; text-transform:uppercase; letter-spacing:.05em; }
.horizon-head .desc{ font-size:.83rem; color:var(--muted); font-weight:500; margin-top:.15rem; }

/* -- כרטיסי KPI: ספירה גדולה + צ'יפ אחוז דהוי (כמו ה-mockup) -- */
.kpi-row{ display:flex; gap:.85rem; margin:0 0 1.5rem; flex-wrap:wrap; }
.kpi{ flex:1 1 220px; border-radius:16px; padding:1rem 1.1rem; border:1px solid; display:flex;
  align-items:center; justify-content:space-between; gap:.6rem; }
.kpi.r{ background:var(--red-bg); border-color:var(--red-line); }
.kpi.y{ background:var(--amber-bg); border-color:var(--amber-line); }
.kpi.g{ background:var(--green-bg); border-color:var(--green-line); }
.kpi .lbl{ display:flex; align-items:center; gap:.4rem; font-size:.72rem; font-weight:700; margin-bottom:.3rem; }
.kpi.r .lbl{ color:var(--red-ink); } .kpi.y .lbl{ color:var(--amber-ink); } .kpi.g .lbl{ color:var(--green-ink); }
.kpi .dot{ width:9px; height:9px; border-radius:999px; flex:none; }
.kpi.r .dot{ background:var(--red-dot); } .kpi.y .dot{ background:var(--amber-dot); } .kpi.g .dot{ background:var(--green-dot); }
.kpi .big{ font-size:1.45rem; font-weight:900; letter-spacing:-.01em; }
.kpi.r .big{ color:var(--red-ink); } .kpi.y .big{ color:var(--amber-ink); } .kpi.g .big{ color:var(--green-ink); }
.kpi .cap{ font-size:.71rem; font-weight:600; margin-top:.3rem; display:block; }
.kpi.r .cap{ color:var(--red-sub); } .kpi.y .cap{ color:var(--amber-sub); } .kpi.g .cap{ color:var(--green-sub); }
.kpi .pctchip{ font-size:1.25rem; font-weight:900; padding:.5rem .7rem; border-radius:12px; flex:none; }
.kpi.r .pctchip{ color:var(--red); background:rgba(244,63,94,.12); }
.kpi.y .pctchip{ color:var(--amber); background:rgba(245,158,11,.12); }
.kpi.g .pctchip{ color:var(--green); background:rgba(16,185,129,.12); }

/* -- בחירת אופק זמן + טוגל כרטיסים/טבלה (st.segmented_control -> data-testid=stButtonGroup) -- */
div[data-testid="stButtonGroup"] div[role="radiogroup"]{ background:var(--track); padding:.25rem;
  border-radius:11px; border:1px solid var(--line); gap:.2rem; display:inline-flex; }
button[data-variant="segmented_control"]{ border-radius:8px !important; font-weight:700 !important;
  border:1px solid transparent !important; background:transparent !important; color:var(--muted) !important;
  box-shadow:none !important; font-size:.78rem !important; }
button[data-variant="segmented_control"][aria-checked="true"]{ background:var(--card) !important;
  border-color:var(--line) !important; color:var(--ink) !important; box-shadow:var(--shadow) !important; }

/* -- טבלת תיק אינטראקטיבית (st.columns מעוצב כטבלה — ראה .row-mark/.head-mark למטה) -- */
.cellc{ text-align:center; font-size:.82rem; font-weight:700; }
.pname{ font-weight:700; color:var(--ink); font-size:.83rem; }
.psub{ font-size:.67rem; color:#94a3b8; margin-top:.1rem; font-weight:600; }
.rankchip{ font-weight:700; color:var(--ink); background:var(--track); padding:.2rem .5rem; border-radius:8px; font-size:.68rem; white-space:nowrap; }
.pos{ color:var(--green); font-weight:700; }
.neg{ color:var(--red); font-weight:700; }
.mut{ color:#9aa1ad; }
.pill{ font-size:.64rem; font-weight:700; padding:.25rem .6rem; border-radius:999px; white-space:nowrap; border:1px solid; }
.pill.g{ color:var(--green-sub); background:var(--green-bg); border-color:var(--green-line); }
.pill.y{ color:var(--amber-sub); background:var(--amber-bg); border-color:var(--amber-line); }
.pill.r{ color:var(--red-sub); background:var(--red-bg); border-color:var(--red-line); }
.pill.u{ color:var(--muted); background:var(--track); border-color:var(--line); }

/* -- טבלת השוואה לקרנות מובילות (פופאובר/אקורדיון) — אותו עיצוב כמו טבלת התיק -- */
.cmp-wrap{ overflow-x:auto; border-radius:14px; border:1px solid var(--line); }
.cmptable{ width:100%; border-collapse:separate; border-spacing:0; background:var(--card); font-size:.78rem; }
.cmptable th{ background:var(--track); color:var(--muted); font-weight:700; font-size:.64rem; padding:.6rem .5rem;
  text-align:center; border-bottom:1px solid var(--line); white-space:nowrap; }
.cmptable td{ padding:.55rem .5rem; text-align:center; border-bottom:1px solid var(--line); white-space:nowrap; }
.cmptable th:nth-child(2), .cmptable td:nth-child(2){ text-align:right; }
.cmptable tbody tr:last-child td{ border-bottom:none; }
.cmptable tbody tr:hover td{ background:#f8fafc; }
.cmptable tr.minerow td{ background:#f1f5f9; font-weight:700; color:var(--ink); }
.cmptable tr.avgrow td{ background:#fffbeb; font-weight:700; color:#78350f; border-top:2px solid #fde68a; }
.cmp-name{ font-weight:700; color:var(--ink); }

.card{ background:var(--card); border:1px solid var(--line); border-radius:14px;
  padding:1rem 1.1rem; position:relative; overflow:hidden; }
.card::before{ content:""; position:absolute; inset-inline-start:0; top:0; bottom:0; width:4px; }
.card.g::before{ background:var(--green-dot); } .card.y::before{ background:var(--amber-dot); }
.card.r::before{ background:var(--red-dot); } .card.u::before{ background:var(--muted); }
.card .top{ display:flex; justify-content:space-between; align-items:flex-start; gap:.6rem; }
.card .name{ font-weight:700; color:var(--ink); font-size:1rem; }
.card .sub{ color:var(--muted); font-size:.76rem; margin-top:.2rem; line-height:1.3; }
.tag{ font-size:.68rem; font-weight:700; padding:.25rem .6rem; border-radius:999px; white-space:nowrap; border:1px solid; }
.tag.g{ color:var(--green-sub); background:var(--green-bg); border-color:var(--green-line); }
.tag.y{ color:var(--amber-sub); background:var(--amber-bg); border-color:var(--amber-line); }
.tag.r{ color:var(--red-sub); background:var(--red-bg); border-color:var(--red-line); }
.tag.u{ color:var(--muted); background:var(--track); border-color:var(--line); }

.hero{ display:flex; align-items:center; gap:.9rem; margin:.8rem 0 .15rem; }
.hero .val{ font-size:1.4rem; font-weight:800; color:var(--ink); min-width:82px; line-height:1.05; }
.hero .val small{ display:block; font-size:.66rem; color:var(--muted); font-weight:500; margin-top:.15rem; }
.hero .bw{ flex:1; }
.bar{ height:7px; background:var(--track); border-radius:999px; overflow:hidden; }
.bar>span{ display:block; height:100%; border-radius:999px; }
.card.g .bar>span{ background:var(--green-dot); } .card.y .bar>span{ background:var(--amber-dot); }
.card.r .bar>span{ background:var(--red-dot); }
.hero .pct{ font-size:.75rem; color:var(--muted); margin-top:.3rem; display:block; }

.meta{ display:flex; flex-wrap:wrap; gap:.3rem .85rem; font-size:.76rem; color:var(--muted);
  border-top:1px dashed var(--line); padding-top:.55rem; margin-top:.6rem; }
.meta b{ color:var(--ink); font-weight:700; }

div[data-testid="stVerticalBlockBorderWrapper"]:has(.card){ margin-bottom:.7rem; }
.stExpander{ border:none !important; box-shadow:none !important; background:transparent !important; }
.stExpander summary{ font-size:.8rem !important; font-weight:600; color:var(--ink) !important;
  padding:.3rem .2rem !important; }
div[data-testid="stDataFrame"]{ border-radius:12px; overflow:hidden; border:1px solid var(--line); }

/* -- באנר תובנות (כהה) -- */
.insight-banner{ background:var(--ink); color:#fff; border-radius:16px; padding:1.1rem 1.3rem; margin-bottom:1.1rem; }
.insight-banner .t{ display:flex; align-items:center; gap:.5rem; font-weight:800; margin-bottom:.4rem; font-size:.95rem; }
.insight-banner p{ font-size:.82rem; color:#cbd5e1; line-height:1.55; margin:0; }

/* -- שורת פעולה בטבלת תיק אינטראקטיבית (st.columns מעוצב כטבלה) -- */
div[data-testid="stHorizontalBlock"]:has(.row-mark){ border-bottom:1px solid var(--line); align-items:center;
  padding:.35rem 0; }
div[data-testid="stHorizontalBlock"]:has(.row-mark):hover{ background:#f8fafc; }
div[data-testid="stHorizontalBlock"]:has(.head-mark){ border-bottom:1px solid var(--line); background:var(--track);
  border-radius:12px 12px 0 0; padding:.55rem 0; }
div[data-testid="stHorizontalBlock"]:has(.row-mark) .stButton>button{ padding:.25rem .5rem !important;
  min-height:0 !important; height:auto !important; font-size:.95rem !important; line-height:1.2 !important;
  min-width:34px !important; }
div[data-testid="stHorizontalBlock"]:has(.row-mark) .stButton{ width:auto !important; }
div[data-testid="stHorizontalBlock"]:has(.row-mark) .stMarkdownEllipsis{ overflow:visible !important;
  text-overflow:clip !important; white-space:nowrap !important; }
div[data-testid="stHorizontalBlock"]:has(.row-mark) [data-testid="stMarkdownContainer"] p{
  overflow:visible !important; text-overflow:clip !important; }

@media (max-width:640px){
  .hero{ flex-direction:column; align-items:stretch; gap:.4rem; }
  .hero .val{ min-width:0; }
  .kpi{ flex:1 1 100%; }
  .navbar{ flex-direction:column; align-items:stretch; }
}
</style>
""", unsafe_allow_html=True)

_FLAG_EMOJI = {"green": "🟢", "yellow": "🟡", "red": "🔴", "unknown": "⚪"}
_FLAG_CSS = {"green": "g", "yellow": "y", "red": "r", "unknown": "u"}
_FLAG_LABEL = {"green": "תשואה עודפת", "yellow": "ממוצע",
               "red": "חלש", "unknown": "אין דירוג"}
_FLAG_ORDER = {"red": 0, "yellow": 1, "green": 2, "unknown": 3}

_HORIZON_FIELD = {
    "שנה אחרונה (YTD)": "YEAR_TO_DATE_YIELD",
    "3 שנים": "YIELD_TRAILING_3_YRS",
    "5 שנים": "YIELD_TRAILING_5_YRS",
}
_FIELD_SHORT_LABEL = {
    "YEAR_TO_DATE_YIELD": "מתחילת השנה",
    "YIELD_TRAILING_3_YRS": "3 שנים",
    "YIELD_TRAILING_5_YRS": "5 שנים",
}
_KPI_META = {
    "red": {"cls": "r", "label": "תשואה חלשה (Underperforming)", "cap": "מפגרים משמעותית מול המתחרים"},
    "yellow": {"cls": "y", "label": "תשואה ממוצעת (Average)", "cap": "ביצועים צמודים לממוצע השוק"},
    "green": {"cls": "g", "label": "תשואה עודפת (Top Tier)", "cap": "מובילים ב-30% העליונים בקטגוריה"},
}


# ---------- שכבת גישה לנתונים עם caching ----------
@st.cache_resource
def storage():
    return get_storage()


@st.cache_data(ttl=6 * 3600)
def latest_period(dataset: str) -> str:
    return cma_api.latest_period(dataset)


@st.cache_data(ttl=6 * 3600)
def data_updated_at(dataset: str) -> Optional[datetime]:
    return cma_api.data_updated_at(dataset)


@st.cache_data(ttl=6 * 3600)
def period_quotes(dataset: str, period: str) -> List[FundQuote]:
    return [cma_api.to_quote(r, dataset) for r in cma_api.fetch_period_records(dataset, period)]


@st.cache_data(ttl=6 * 3600)
def catalog(dataset: str, period: str) -> List[dict]:
    return cma_api.build_catalog(dataset, period)


@st.cache_data(ttl=6 * 3600)
def fund_history(dataset: str, fund_id: str) -> List[dict]:
    return cma_api.fetch_fund_history(dataset, fund_id)


def _trailing_for(dataset: str, fund_id: str) -> dict:
    """תשואות 4 חודשים ושנתיים (מחושבות מהיסטוריה) — לעמודות שאין להן שדה ישיר בגמל-נט."""
    hist = fund_history(dataset, fund_id)
    return {"TRAIL_4M": returns.trailing_return(hist, 4),
            "TRAIL_24M": returns.trailing_return(hist, 24)}


@st.dialog("השוואת קטגוריה", width="large")
def _comparison_dialog():
    """סייד-פאנל השוואה מול הקרנות בקטגוריה (מחליף את ה-drawer מה-mockup — Streamlit לא תומך
    ב-drawer נשלף, אז זו חלונית רחבה)."""
    ctx = st.session_state.get("cmp_ctx")
    if not ctx:
        return
    quotes = period_quotes(ctx["dataset"], latest_period(ctx["dataset"]))
    t = next((q for q in quotes if q.fund_id == ctx["fund_id"]), None)
    if t is None:
        st.warning("לא נמצאו נתונים עדכניים לקופה זו.")
        return
    p = UserProduct(id=ctx["pid"], user_id=0, dataset=ctx["dataset"],
                    fund_id=ctx["fund_id"], nickname=ctx["nickname"])
    compare_panel.render(p, t, quotes, ctx["primary_field"], key_prefix="tbl",
                         trailing_fn=lambda fid: _trailing_for(ctx["dataset"], fid))


# ---------- בחירת פרופיל (ריבוי משתמשים) ----------
def select_profile() -> Optional[int]:
    """כותרת עליונה מלאה (מותג + בחירת פרופיל + יצירת פרופיל + כפתור הוספה) — בלי סרגל צד."""
    users = storage().list_users()
    labels = {uid: name for uid, name in users}
    ids = list(labels.keys())

    remembered = st.session_state.get("profile_id")
    default_idx = ids.index(remembered) if remembered in ids else (len(ids) - 1 if ids else 0)

    nav_brand, nav_profile, nav_new, nav_add = st.columns([2.5, 1.3, .5, 1.15])
    with nav_brand:
        st.markdown(
            '<div class="navbar"><div class="brand">'
            '<div class="logo">ק</div>'
            '<div><div class="name-row"><span class="name">מעקב קרנות פנסיוניות</span>'
            '<span class="tag">מעקב תשואות</span></div>'
            '<div class="sub">ניתוח ביצועים ומתחרים בקטגוריה</div></div>'
            '</div></div>',
            unsafe_allow_html=True,
        )

    choice = None
    with nav_profile:
        st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
        if ids:
            choice = st.selectbox("פרופיל", ids, format_func=lambda i: labels[i], index=default_idx,
                                  label_visibility="collapsed", key="profile_select")
            st.session_state["profile_id"] = choice
        else:
            st.caption("אין פרופילים עדיין")

    with nav_new:
        st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
        with st.popover("➕", help="צור פרופיל חדש", use_container_width=True):
            name = st.text_input("שם המשתמש החדש", key="new_profile_name")
            if st.button("צור פרופיל", key="create_profile_btn", disabled=not name.strip()):
                uid = storage().create_user(name)
                st.session_state["profile_id"] = uid
                st.rerun()

    with nav_add:
        st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
        in_settings = st.session_state.get("view") == "settings"
        label = "← חזרה לדשבורד" if in_settings else "⚙️ ניהול קופות"
        if st.button(label, type="primary", use_container_width=True, key="toggle_view"):
            st.session_state["view"] = "dashboard" if in_settings else "settings"
            st.rerun()

    return choice


# ---------- דשבורד ----------
def _pct_txt(v, fmt="{:+.2f}%"):
    return "—" if v is None else fmt.format(v)


def _resolve(product: UserProduct, primary_field: str = config.PRIMARY_YIELD_FIELD):
    """מחזיר (target_quote, rankings, flag) או (None, None, None) אם לא נמצא.

    primary_field קובע לפי איזה חלון תשואה מחושב הדגל (ירוק/צהוב/אדום) — אופק הזמן שנבחר.
    """
    quotes = period_quotes(product.dataset, latest_period(product.dataset))
    target = next((q for q in quotes if q.fund_id == product.fund_id), None)
    if target is None:
        return None, None, None
    rankings = peer_ranking.rank_product(quotes, target)
    return target, rankings, peer_ranking.performance_flag(rankings, primary_field)


def _freshness_text(datasets_used: set) -> str:
    parts = []
    for ds in sorted(datasets_used):
        period = latest_period(ds)
        updated = data_updated_at(ds)
        ago = f" · עודכן לפני {(datetime.now() - updated).days} ימים" if updated else ""
        parts.append(f"נתונים ל-{period[4:]}/{period[:4]}{ago}")
    return " · ".join(dict.fromkeys(parts))  # ללא כפילויות אם אותו חודש


_TABLE_COLS = {
    "MONTHLY_YIELD": "חודש 1",
    "YEAR_TO_DATE_YIELD": "מתחילת שנה",
    "YIELD_TRAILING_3_YRS": "3 שנים",
    "YIELD_TRAILING_5_YRS": "5 שנים",
}
_PEER_TIME_COLS = ["חודש 1", "4 חודשים", "מתחילת שנה", "שנתיים", "3 שנים", "5 שנים"]
_PEER_SORT_OPTIONS = ["קרן"] + _PEER_TIME_COLS + ["דמי ניהול", "שארפ"]

# רק החברות הגדולות/המרכזיות בשוק — טבלאות ההשוואה מצומצמות אליהן בלבד (לבקשת המשתמש),
# התאמה לפי הכלה בשם התאגיד המנהל (השמות בדאטה מלאים, למשל "כלל פנסיה וגמל בע"מ").
_MAJOR_COMPANIES = ["כלל", "מנורה", "מגדל", "הפניקס", "מיטב", "הראל", "מור", "אנליסט",
                    "ילין לפידות", "אלטשולר שחם", "איילון"]


def _is_major_company(name: str) -> bool:
    return any(c in name for c in _MAJOR_COMPANIES)


def _peer_table_df(quotes: List[FundQuote], target: FundQuote, dataset: str, primary_field: str,
                   sort_col: Optional[str] = None, ascending: bool = False, limit: int = 10):
    """DataFrame של הקרנות המובילות מבין החברות הגדולות בקבוצת ההשוואה, עם אותם טווחי זמן כמו
    טבלת התיק בעמוד הבית (חודש/4 חודשים/מתחילת שנה/שנתיים/3/5 שנים). ניתן למיין לפי כל עמודה.
    שורת "ממוצע קבוצה" בתחתית מחושבת על קבוצת החברות הגדולות (לפני הגבלת limit).
    """
    sort_col = sort_col or _TABLE_COLS[primary_field]
    full_group = peer_ranking.peer_group(quotes, target)
    group = [q for q in full_group if _is_major_company(q.managing_corp)] or full_group
    rows = []
    for q in group:
        hist = fund_history(dataset, q.fund_id)
        rows.append({
            "קרן": q.fund_name, "חברה מנהלת": q.managing_corp,
            "חודש 1": q.yields.get("MONTHLY_YIELD"),
            "4 חודשים": returns.trailing_return(hist, 4),
            "מתחילת שנה": q.yields.get("YEAR_TO_DATE_YIELD"),
            "שנתיים": returns.trailing_return(hist, 24),
            "3 שנים": q.yields.get("YIELD_TRAILING_3_YRS"),
            "5 שנים": q.yields.get("YIELD_TRAILING_5_YRS"),
            "דמי ניהול": q.management_fee,
            "שארפ": q.sharpe,
            "_mine": q.fund_id == target.fund_id,
            "_avg": False,
        })
    df = pd.DataFrame(rows)
    numeric_cols = _PEER_TIME_COLS + ["דמי ניהול", "שארפ"]
    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")

    avg_row = {"#": "", "קרן": "ממוצע קבוצה", "חברה מנהלת": "", "_mine": False, "_avg": True}
    for col in numeric_cols:
        avg_row[col] = df[col].mean(skipna=True)

    df = df.sort_values(sort_col, ascending=ascending, na_position="last").reset_index(drop=True)
    df.insert(0, "#", range(1, len(df) + 1))
    df = df.head(limit)
    return pd.concat([df, pd.DataFrame([avg_row])], ignore_index=True)


def _peer_comparison_html(df: pd.DataFrame, sort_col: str) -> str:
    """טבלת HTML בעיצוב זהה לטבלת 'התיק שלי' בעמוד הבית (לא st.dataframe)."""
    cols = ["#", "קרן", "חברה מנהלת"] + _PEER_TIME_COLS + ["דמי ניהול", "שארפ"]
    head = "".join(f'<th>{c}{" ▾" if c == sort_col else ""}</th>' for c in cols)

    rows_html = []
    for _, row in df.iterrows():
        row_cls = "avgrow" if row["_avg"] else ("minerow" if row["_mine"] else "")
        cells = [f'<td>{row["#"]}</td>',
                f'<td class="cmp-name">{row["קרן"]}</td>',
                f'<td>{row["חברה מנהלת"] or "—"}</td>']
        for label in _PEER_TIME_COLS:
            v = row[label]
            if pd.isna(v):
                cells.append('<td class="mut">—</td>')
            elif label == sort_col:
                sign = "pos" if v > 0 else ("neg" if v < 0 else "")
                cells.append(f'<td><span class="{sign}">{v:+.2f}%</span></td>')
            else:
                cells.append(f'<td>{v:+.2f}%</td>')
        fee, sharpe = row["דמי ניהול"], row["שארפ"]
        cells.append(f'<td>{"—" if pd.isna(fee) else f"{fee:.2f}%"}</td>')
        cells.append(f'<td>{"—" if pd.isna(sharpe) else f"{sharpe:.2f}"}</td>')
        rows_html.append(f'<tr class="{row_cls}">{"".join(cells)}</tr>')

    return (
        '<div class="cmp-wrap"><table class="cmptable">'
        f'<thead><tr>{head}</tr></thead><tbody>{"".join(rows_html)}</tbody>'
        '</table></div>'
    )


def _render_peer_comparison(p: UserProduct, t: FundQuote, quotes: List[FundQuote],
                            primary_field: str, key_prefix: str):
    """בלוק השוואה מול הקרנות המובילות בקטגוריה (חברות גדולות בלבד): בחירת מיון + טבלה.
    משותף לתצוגת הטבלה והכרטיסים."""
    full_group = peer_ranking.peer_group(quotes, t)
    major_count = sum(1 for q in full_group if _is_major_company(q.managing_corp)) or len(full_group)
    default_sort = _TABLE_COLS[primary_field]

    sc1, sc2 = st.columns([3, 1.3])
    sort_col = sc1.selectbox("מיין לפי", _PEER_SORT_OPTIONS, index=_PEER_SORT_OPTIONS.index(default_sort),
                             key=f"{key_prefix}_sortcol_{p.id}", label_visibility="collapsed",
                             help="מיין את טבלת ההשוואה לפי עמודה")
    ascending = sc2.toggle("⬆️ עולה", value=False, key=f"{key_prefix}_sortdir_{p.id}")

    df = _peer_table_df(quotes, t, p.dataset, primary_field, sort_col=sort_col, ascending=ascending)
    shown = int((~df["_avg"]).sum())
    st.caption(f"{p.nickname} — {shown} מתוך {major_count} החברות הגדולות בקטגוריה")
    st.html(_peer_comparison_html(df, sort_col))


def _card_html(product: UserProduct, target: FundQuote, rankings, flag: str, primary_field: str) -> str:
    cl = _FLAG_CSS[flag]
    rp = rankings[primary_field]
    label = _FIELD_SHORT_LABEL[primary_field]
    pct = rp.percentile
    bar = f'<div class="bar"><span style="width:{pct:.0f}%"></span></div>' if pct is not None else ""
    pct_line = (f"אחוזון {pct:.0f} · מקום {rp.rank}/{rp.group_size} · חציון {_pct_txt(rp.median)}"
                if pct is not None else f"קבוצת השוואה: {rp.group_size} קרנות")
    ry = rankings["YEAR_TO_DATE_YIELD"].value
    rm = rankings["MONTHLY_YIELD"].value
    meta = [f"YTD <b>{_pct_txt(ry)}</b>", f"חודשי <b>{_pct_txt(rm)}</b>"]
    if target.management_fee is not None:
        meta.append(f"דמי ניהול <b>{target.management_fee:.2f}%</b>")
    if target.sharpe is not None:
        meta.append(f"שארפ <b>{target.sharpe:.2f}</b>")
    return (
        f'<div class="card {cl}">'
        f'<div class="top"><div><div class="name">{product.nickname}</div>'
        f'<div class="sub">{target.fund_name} · {target.managing_corp}</div></div>'
        f'<div class="tag {cl}">{_FLAG_LABEL[flag]}</div></div>'
        f'<div class="hero"><div class="val">{_pct_txt(rp.value, "{:+.1f}%")}<small>{label}</small></div>'
        f'<div class="bw">{bar}<span class="pct">{pct_line}</span></div></div>'
        f'<div class="meta">{"".join(f"<span>{m}</span>" for m in meta)}</div>'
        f'</div>'
    )


def _kpi_html(counts: dict, rated_total: int) -> str:
    cards = []
    for flag in ("green", "yellow", "red"):
        meta = _KPI_META[flag]
        n = counts[flag]
        pct = round(100 * n / rated_total) if rated_total else 0
        cards.append(
            f'<div class="kpi {meta["cls"]}">'
            f'<div><div class="lbl"><span class="dot"></span>{meta["label"]}</div>'
            f'<div class="big">{n} מוצרים</div>'
            f'<span class="cap">{meta["cap"]}</span></div>'
            f'<div class="pctchip">{pct}%</div>'
            f'</div>'
        )
    return f'<div class="kpi-row">{"".join(cards)}</div>'


def _sig_cell(v: Optional[float]) -> str:
    """תא תשואה עם צבע לפי סימן (ירוק/אדום), או מקף אפור אם חסר. ממורכז לעקביות עם שאר העמודות."""
    inner = '<span class="mut">—</span>' if v is None else f'<span class="{"pos" if v > 0 else ("neg" if v < 0 else "")}">{v:+.2f}%</span>'
    return f'<div class="cellc">{inner}</div>'


_PTABLE_WIDTHS = [2.8, 1.1, 1.3, 1.1, 1.1, 1.6]
# אינדקס עמודה -> שדה התשואה שממיין אותה (כל עמודות הזמן ניתנות למיון בלחיצה).
_PTABLE_SORT_COLS = {1: "MONTHLY_YIELD", 2: "YEAR_TO_DATE_YIELD",
                     3: "YIELD_TRAILING_3_YRS", 4: "YIELD_TRAILING_5_YRS"}


def _inject_pf_css():
    st.markdown("""
<style>
/* שחזור פונט האייקונים של Streamlit — ה-override הגלובלי ל-Heebo שבר את הליגטורות
   (לכן הופיע הטקסט הגולמי "expand_more" במקום אייקון). */
span[data-testid="stIconMaterial"]{ font-family:'Material Symbols Rounded' !important; }
/* יישור הטבלה המרכזית לימין (RTL): ערכים וכותרות */
div[data-testid="stHorizontalBlock"]:has(.row-mark) .cellc,
div[data-testid="stHorizontalBlock"]:has(.head-mark) .cellc{ text-align:right !important; }
/* כותרות עמודות הזמן = כפתורי מיון: שם מלא קריא ללא חיתוך, יישור לימין, אינדיקציית מיון (↕) */
div[data-testid="stHorizontalBlock"]:has(.head-mark) .stButton>button{ background:transparent !important;
  border:none !important; box-shadow:none !important; color:var(--muted) !important; font-size:.72rem !important;
  font-weight:800 !important; padding:.25rem .35rem !important; min-height:0 !important; width:100% !important;
  overflow:visible !important; justify-content:flex-start !important; text-align:right !important; }
div[data-testid="stHorizontalBlock"]:has(.head-mark) .stButton>button div,
div[data-testid="stHorizontalBlock"]:has(.head-mark) .stButton>button p,
div[data-testid="stHorizontalBlock"]:has(.head-mark) .stButton>button span{ overflow:visible !important;
  text-overflow:clip !important; white-space:nowrap !important; max-width:none !important; }
div[data-testid="stHorizontalBlock"]:has(.head-mark) .stButton>button:hover{ color:var(--ink) !important;
  background:var(--track) !important; border-radius:7px !important; }
/* כפתור ההשוואה בשורה: ממלא את העמודה */
div[data-testid="stHorizontalBlock"]:has(.row-mark) [data-testid="stPopover"] button{ width:100% !important; }
</style>
""", unsafe_allow_html=True)


def _ensure_compare_state(products: List[UserProduct]):
    valid = {p.id for p in products}
    if "compare_ids" not in st.session_state:
        st.session_state["compare_ids"] = set(p.id for p in products[:4])
    else:
        st.session_state["compare_ids"] &= valid


def _pf_head(col, label):
    col.markdown(f'<div class="cellc" style="font-size:.66rem;font-weight:800;color:var(--muted)">{label}</div>',
                 unsafe_allow_html=True)


def _portfolio_table(resolved, primary_field: str):
    """טבלת תיק אינטראקטיבית: כותרות עמודות הזמן ניתנות למיון בלחיצה.
    העמודה שעליה ממיינים קובעת את חלון הזמן לדירוג/אלפא/סטטוס/KPI."""
    _inject_pf_css()
    asc = st.session_state.get("pf_sort_asc", False)
    with st.container(border=True):
        h = st.columns(_PTABLE_WIDTHS)
        h[0].markdown('<span class="head-mark"></span>'
                      '<div class="cellc" style="font-size:.72rem;font-weight:800;color:var(--muted)">שם הקופה</div>',
                      unsafe_allow_html=True)
        for idx, field in _PTABLE_SORT_COLS.items():
            arrow = ("▾" if not asc else "▴") if field == primary_field else "↕"
            if h[idx].button(f"{_TABLE_COLS[field]} {arrow}", key=f"pfsort_{field}", width="stretch",
                             help="לחץ למיון הטבלה לפי עמודה זו"):
                if field == primary_field:
                    st.session_state["pf_sort_asc"] = not asc
                else:
                    st.session_state["pf_sort_field"] = field
                    st.session_state["pf_sort_asc"] = False
                st.rerun()
        _pf_head(h[5], "השוואה")

        for p, t, r, flag in resolved:
            c = st.columns(_PTABLE_WIDTHS)
            c[0].markdown(
                f'<span class="row-mark"></span><div class="pname">{p.nickname}</div>'
                f'<div class="psub">{config.DATASETS[p.dataset]["label"]}</div>',
                unsafe_allow_html=True)
            c[1].markdown(_sig_cell(r["MONTHLY_YIELD"].value), unsafe_allow_html=True)
            c[2].markdown(_sig_cell(r["YEAR_TO_DATE_YIELD"].value), unsafe_allow_html=True)
            c[3].markdown(_sig_cell(r["YIELD_TRAILING_3_YRS"].value), unsafe_allow_html=True)
            c[4].markdown(_sig_cell(r["YIELD_TRAILING_5_YRS"].value), unsafe_allow_html=True)
            if c[5].button("📊 השוואה", key=f"cmp_{p.id}", width="stretch",
                           help="פתח סייד-פאנל השוואה מול הקרנות בקטגוריה"):
                st.session_state["cmp_ctx"] = {
                    "pid": p.id, "dataset": p.dataset, "fund_id": p.fund_id,
                    "nickname": p.nickname, "primary_field": primary_field}
                _comparison_dialog()


def _portfolio_tab(resolved, missing, primary_field: str):
    if not resolved and not missing:
        return

    asc = st.session_state.get("pf_sort_asc", False)
    _present = [it for it in resolved if it[2][primary_field].value is not None]
    _absent = [it for it in resolved if it[2][primary_field].value is None]
    _present.sort(key=lambda it: it[2][primary_field].value, reverse=not asc)
    resolved = _present + _absent

    view = st.segmented_control("תצוגה", ["📋 טבלה", "🗂️ כרטיסים"], default="📋 טבלה",
                                key="portfolio_view", label_visibility="collapsed")
    view = view or "📋 טבלה"

    if view == "🗂️ כרטיסים":
        for p, t, r, f in resolved:
            st.html(_card_html(p, t, r, f, primary_field))
            quotes = period_quotes(p.dataset, latest_period(p.dataset))
            with st.expander("📊 השוואה מול הקרנות בקטגוריה"):
                compare_panel.render(p, t, quotes, primary_field, key_prefix="crd",
                                     trailing_fn=lambda fid, ds=p.dataset: _trailing_for(ds, fid))
            st.markdown('<div style="height:.7rem"></div>', unsafe_allow_html=True)
    else:
        _portfolio_table(resolved, primary_field)
        st.caption("לחץ על כותרת עמודה (↕) כדי למיין · 🔍 השוואה פותח השוואה מול הקרנות המובילות בקטגוריה · "
                   "הוספה/הסרה/שינוי שם — דרך '⚙️ ניהול קופות'.")

    for item in missing:
        p = item[0]
        st.warning(f"**{p.nickname}** — לא נמצאו נתונים לקוד {p.fund_id} בחודש האחרון.")


# ---------- השוואה מעמיקה ראש בראש ----------
def head_to_head_tab(products: List[UserProduct]):
    if not products:
        st.info("אין עדיין מוצרים במעקב. עבור ל'ניהול מוצרים' כדי להתחיל.")
        return

    st.caption("בחר עד 5 מוצרים להשוואה על גבי גרף דינמי (בסיס 100). הבחירה משותפת עם לשונית 'התיק שלי'.")
    options = {p.id: p.nickname for p in products}
    ids = list(options.keys())
    # מקור האמת לבחירה הוא compare_ids (משותף עם כפתורי ה-✓/➕ בטבלת התיק) — נטען אותו
    # ל-state של הוידג'ט הזה לפני היצירה כדי לשמור סנכרון דו-כיווני.
    st.session_state["h2h_chips"] = [i for i in st.session_state.get("compare_ids", set()) if i in options]
    selected_ids = st.segmented_control("מוצרים להשוואה", ids, selection_mode="multi",
                                        format_func=lambda i: options[i], key="h2h_chips",
                                        label_visibility="collapsed")
    selected_ids = selected_ids or []
    if len(selected_ids) > 5:
        st.warning("עד 5 מוצרים להשוואה בו-זמנית — מוצגים חמשת הראשונים שנבחרו.")
        selected_ids = selected_ids[:5]
    st.session_state["compare_ids"] = set(selected_ids)
    if not selected_ids:
        st.info("בחר לפחות מוצר אחד.")
        return

    chart_rows, skipped_names = [], []
    for pid in selected_ids:
        p = next(x for x in products if x.id == pid)
        hist = fund_history(p.dataset, p.fund_id)
        series = returns.index_series(hist)
        if not series:
            skipped_names.append(p.nickname)
            continue
        for period, idx in series:
            chart_rows.append({"תקופה": period, "מדד": idx, "מוצר": p.nickname})

    if not chart_rows:
        st.warning("אין מספיק היסטוריה להצגת גרף עבור המוצרים שנבחרו.")
        return

    df = pd.DataFrame(chart_rows)
    df["תאריך"] = pd.to_datetime(df["תקופה"], format="%Y%m")

    chart = (
        alt.Chart(df)
        .mark_line(point=alt.OverlayMarkDef(size=40), strokeWidth=2.5)
        .encode(
            x=alt.X("תאריך:T", title=None),
            y=alt.Y("מדד:Q", title="מדד תשואה מצטברת (בסיס 100)", scale=alt.Scale(zero=False)),
            color=alt.Color("מוצר:N", title=None,
                            scale=alt.Scale(range=["#1e3a8a", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899"])),
            tooltip=[alt.Tooltip("מוצר:N"), alt.Tooltip("תקופה:N"), alt.Tooltip("מדד:Q", format=".1f")],
        )
        .properties(height=380)
        .configure_legend(orient="bottom", direction="horizontal", labelFontSize=12, symbolType="stroke")
        .configure_axis(grid=True, gridColor="#eceef7", domain=False)
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, use_container_width=True)

    if skipped_names:
        st.caption(f"אין מספיק נתונים היסטוריים עבור: {', '.join(skipped_names)}")


# ---------- חיפוש וגילוי מוצרים ----------
def discovery_tab():
    st.caption("חפש וגלה קרנות מובילות בכל קטגוריה, מדורגות מול קבוצת ההשוואה שלהן.")
    ds_keys = list(config.DATASETS.keys())
    ds_label = st.radio("סוג מוצר", [config.DATASETS[k]["label"] for k in ds_keys],
                        horizontal=True, key="discover_ds")
    dataset = next(k for k in ds_keys if config.DATASETS[k]["label"] == ds_label)

    with st.spinner("טוען קטלוג..."):
        quotes = period_quotes(dataset, latest_period(dataset))

    c1, c2 = st.columns([2, 1])
    search = c1.text_input("חיפוש לפי שם קרן", "", key="discover_search")
    companies = sorted({q.managing_corp for q in quotes})
    company = c2.selectbox("חברה מנהלת", ["כל החברות"] + companies, key="discover_company")

    filtered = quotes
    if company != "כל החברות":
        filtered = [q for q in filtered if q.managing_corp == company]
    if search.strip():
        filtered = [q for q in filtered if search.strip() in q.fund_name]

    st.caption(f"{len(filtered)} קרנות מתוך {len(quotes)}")
    if not filtered:
        st.info("לא נמצאו קרנות תואמות.")
        return

    rows = []
    for q in filtered:
        rank = peer_ranking.rank_product(quotes, q)
        r3 = rank["YIELD_TRAILING_3_YRS"]
        rows.append({
            "קרן": q.fund_name, "חברה מנהלת": q.managing_corp,
            "חודשי": q.yields.get("MONTHLY_YIELD"),
            "מתחילת שנה": q.yields.get("YEAR_TO_DATE_YIELD"),
            "3 שנים": q.yields.get("YIELD_TRAILING_3_YRS"),
            "5 שנים": q.yields.get("YIELD_TRAILING_5_YRS"),
            "דמי ניהול": q.management_fee,
            "מיקום בקטגוריה": f"{r3.rank}/{r3.group_size}" if r3.rank else "—",
        })
    df = pd.DataFrame(rows)
    numeric_cols = ["חודשי", "מתחילת שנה", "3 שנים", "5 שנים", "דמי ניהול"]
    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
    df = df.sort_values("3 שנים", ascending=False, na_position="last").reset_index(drop=True)

    fmt = {c: (lambda v: "—" if pd.isna(v) else f"{v:+.2f}%") for c in ["חודשי", "מתחילת שנה", "3 שנים", "5 שנים"]}
    fmt["דמי ניהול"] = lambda v: "—" if pd.isna(v) else f"{v:.2f}%"
    styler = df.style.format(fmt, na_rep="—").hide(axis="index")
    st.dataframe(styler, use_container_width=True, hide_index=True, height=420)


# ---------- תובנות אלפא ----------
def alpha_insights_tab(resolved):
    if not resolved:
        st.info("אין עדיין מספיק נתונים לחישוב אלפא. הוסף מוצרים בלשונית 'ניהול מוצרים'.")
        return

    green_n = sum(1 for _, _, _, flag in resolved if flag == "green")
    red_n = sum(1 for _, _, _, flag in resolved if flag == "red")
    st.markdown(
        '<div class="insight-banner"><div class="t">✨ תובנות אלפא לתיק המעקב האישי</div>'
        f'<p>המערכת זיהתה {red_n} מוצרים במעקב שמפגרים משמעותית מול חציון הקטגוריה שלהם, '
        f'לצד {green_n} מוצרים מובילים בקטגוריה שלהם, לפי אופק הזמן שנבחר למעלה.</p></div>',
        unsafe_allow_html=True,
    )

    st.caption("אלפא = עודף (או גירעון) התשואה של המוצר שלך מול חציון קבוצת ההשוואה שלו, באותו חלון זמן.")

    table_rows, chart_rows = [], []
    for p, t, r, flag in resolved:
        ytd, y3 = r["YEAR_TO_DATE_YIELD"], r["YIELD_TRAILING_3_YRS"]
        a_ytd = (ytd.value - ytd.median) if ytd.value is not None and ytd.median is not None else None
        a_3y = (y3.value - y3.median) if y3.value is not None and y3.median is not None else None
        table_rows.append({"מוצר": p.nickname, "אלפא YTD": a_ytd, "אלפא 3 שנים": a_3y})
        if a_ytd is not None:
            chart_rows.append({"product": p.nickname, "window": "אלפא YTD", "alpha": a_ytd})
        if a_3y is not None:
            chart_rows.append({"product": p.nickname, "window": "אלפא 3 שנים", "alpha": a_3y})

    if not chart_rows:
        st.info("אין מספיק נתונים להצגת תרשים.")
        return

    chart_df = pd.DataFrame(chart_rows)
    chart = (
        alt.Chart(chart_df)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            y=alt.Y("product:N", title=None,
                   sort=alt.EncodingSortField(field="alpha", op="sum", order="descending")),
            x=alt.X("alpha:Q", title="עודף/גירעון תשואה מול הקטגוריה (נק' %)"),
            color=alt.condition("datum.alpha >= 0", alt.value("#059669"), alt.value("#e11d48")),
            row=alt.Row("window:N", title=None, header=alt.Header(labelFontWeight="bold")),
            tooltip=[alt.Tooltip("product:N", title="מוצר"), alt.Tooltip("window:N", title="חלון"),
                     alt.Tooltip("alpha:Q", title="אלפא", format="+.2f")],
        )
        .properties(height=28 * len(table_rows) + 20)
        .resolve_scale(y="independent")
    )
    st.altair_chart(chart, use_container_width=True)

    df = pd.DataFrame(table_rows)
    valid3 = df.dropna(subset=["אלפא 3 שנים"])
    if not valid3.empty:
        best = valid3.loc[valid3["אלפא 3 שנים"].idxmax()]
        worst = valid3.loc[valid3["אלפא 3 שנים"].idxmin()]
        c1, c2 = st.columns(2)
        c1.success(f"🏆 המוביל ב-3 שנים: **{best['מוצר']}** ({best['אלפא 3 שנים']:+.1f} נק' מול הקטגוריה)")
        if worst["מוצר"] != best["מוצר"]:
            c2.error(f"⚠️ הפער הגדול ביותר: **{worst['מוצר']}** ({worst['אלפא 3 שנים']:+.1f} נק' מול הקטגוריה)")


# ---------- דשבורד (אורקסטרציה) ----------
def dashboard(user_id: int):
    _inject_pf_css()
    products = storage().get_user_products(user_id)
    if not products:
        st.info("עדיין לא הוספת קופות. לחץ על '⚙️ ניהול קופות' למעלה כדי להוסיף קופה או לייבא מהר הביטוח.")
        return

    _ensure_compare_state(products)

    # חלון הזמן הפעיל נקבע לפי העמודה שעליה ממיינים בטבלת התיק (לחיצה על כותרת עמודה).
    primary_field = st.session_state.get("pf_sort_field", "YEAR_TO_DATE_YIELD")
    if primary_field not in _TABLE_COLS:
        primary_field = "YEAR_TO_DATE_YIELD"

    resolved, missing = [], []
    for p in products:
        target, rankings, flag = _resolve(p, primary_field)
        (missing if target is None else resolved).append((p, target, rankings, flag))

    counts = {"green": 0, "yellow": 0, "red": 0, "unknown": 0}
    for _, _, _, flag in resolved:
        counts[flag] += 1
    rated_total = counts["green"] + counts["yellow"] + counts["red"]

    fresh = _freshness_text({p.dataset for p in products})
    st.caption(fresh)
    st.html(_kpi_html(counts, rated_total))

    tab_mine, tab_h2h, tab_discover, tab_alpha = st.tabs([
        f"🥧 התיק שלי ({len(products)} מוצרים)",
        "📊 השוואה מעמיקה ראש בראש",
        "🔍 חיפוש וגילוי מוצרים",
        "🏅 תובנות אלפא",
    ])
    with tab_mine:
        _portfolio_tab(resolved, missing, primary_field)
    with tab_h2h:
        head_to_head_tab(products)
    with tab_discover:
        discovery_tab()
    with tab_alpha:
        alpha_insights_tab(resolved)


# ---------- ניהול מוצרים ----------
def manage_products(user_id: int):
    st.subheader("הוספת מוצר")
    product_type = st.selectbox("סוג מוצר", list(config.PRODUCT_TYPES.keys()))
    dataset = config.PRODUCT_TYPES[product_type]
    period = latest_period(dataset)

    with st.spinner("טוען קטלוג קרנות..."):
        cat = catalog(dataset, period)

    companies = sorted({c["managing_corp"] for c in cat})
    company = st.selectbox("יצרן / חברה מנהלת", companies)
    funds = [c for c in cat if c["managing_corp"] == company]

    def fmt_fund(c):
        return f"{c['fund_name']}  ·  מסלול: {c['track']}"

    fund = st.selectbox("קרן / מסלול", funds, format_func=fmt_fund)
    nickname = st.text_input("כינוי (איך תזהה אותה בדשבורד)", value=fund["fund_name"] if fund else "")

    if st.button("הוסף מוצר", disabled=not (fund and nickname.strip())):
        storage().add_product(user_id, dataset, fund["fund_id"], nickname)
        st.success(f"נוסף: {nickname}")
        st.rerun()

    st.divider()
    st.subheader("הקופות במעקב")
    products = storage().get_user_products(user_id)
    if not products:
        st.caption("עדיין אין קופות במעקב. הוסף קופה למעלה, או ייבא מדוח הר הביטוח.")
    for p in products:
        c1, c2, c3 = st.columns([5, 1, 1])
        new_name = c1.text_input(
            f"{config.DATASETS[p.dataset]['label']} · קוד {p.fund_id}",
            value=p.nickname, key=f"rename_{p.id}")
        unchanged = (not new_name.strip()) or (new_name == p.nickname)
        if c2.button("💾 שמור שם", key=f"save_{p.id}", disabled=unchanged, use_container_width=True):
            storage().rename_product(p.id, new_name)
            st.toast("השם עודכן", icon="✏️")
            st.rerun()
        if c3.button("🗑️ הסר", key=f"mgr_del_{p.id}", use_container_width=True):
            storage().remove_product(p.id)
            st.session_state.get("compare_ids", set()).discard(p.id)
            st.rerun()


# ---------- ייבוא מהר הביטוח ----------
def import_tab(user_id: int):
    st.subheader("ייבוא מדוח הר הביטוח")
    st.caption("הפק את דוח הר הביטוח (gov.il), ייצא ל-Excel והעלה כאן. "
               "נזהה אוטומטית את החברות וסוגי המוצר; תשלים רק את המסלול לכל מוצר.")
    uploaded = st.file_uploader("קובץ Excel של הר הביטוח", type=["xlsx"])
    if not uploaded:
        return

    # רשימת החברות בכל dataset לצורך התאמה.
    companies_by_dataset = {}
    for ds in config.DATASETS:
        cat = catalog(ds, latest_period(ds))
        companies_by_dataset[ds] = sorted({c["managing_corp"] for c in cat})

    try:
        suggestions = harbituach_import.build_suggestions(uploaded, companies_by_dataset)
    except ValueError as e:
        st.error(str(e))
        return

    trackable = [s for s in suggestions if s.trackable]
    skipped = [s for s in suggestions if not s.trackable]

    if not trackable:
        st.warning("לא נמצאו מוצרים נעקבים (השתלמות/גמל/פנסיה) פעילים בקובץ.")
    else:
        st.write(f"נמצאו **{len(trackable)}** מוצרים נעקבים. בחר מסלול לכל אחד וסמן לייבוא:")

    choices = []
    for i, s in enumerate(trackable):
        with st.container(border=True):
            ds_label = config.DATASETS[s.dataset]["label"]
            st.markdown(f"**{s.institution}** — {s.product_type} ({ds_label})")

            cat = catalog(s.dataset, latest_period(s.dataset))
            if s.matched_company:
                funds = [c for c in cat if c["managing_corp"] == s.matched_company]
            else:
                st.caption("⚠ החברה לא זוהתה אוטומטית — בחר מכל הרשימה.")
                funds = cat

            include = st.checkbox("לייבא", value=bool(s.matched_company), key=f"imp_inc_{i}")
            fund = st.selectbox("מסלול / קרן", funds,
                                format_func=lambda c: f"{c['fund_name']} · מסלול: {c['track']}",
                                key=f"imp_fund_{i}", disabled=not include)
            nickname = st.text_input("כינוי", value=f"{s.product_type} {s.institution.split()[0]}",
                                     key=f"imp_nick_{i}", disabled=not include)
            if include and fund:
                choices.append((s.dataset, fund["fund_id"], nickname))

    if skipped:
        with st.expander(f"דילגנו על {len(skipped)} שורות (ביטוח / לא פעיל)"):
            for s in skipped:
                st.caption(f"• {s.institution} — {s.product_type_raw} → {s.reason}")

    if choices and st.button(f"ייבא {len(choices)} מוצרים"):
        for ds, fund_id, nick in choices:
            storage().add_product(user_id, ds, fund_id, nick)
        st.success(f"יובאו {len(choices)} מוצרים. חזור לדשבורד כדי לראות אותם.")
        st.rerun()


# ---------- הגדרות פרופיל ----------
def settings_page(user_id: int):
    _inject_pf_css()
    st.markdown(
        '<div class="horizon-head"><div><div class="eyebrow">הגדרות פרופיל</div>'
        '<div class="desc">הוספה, הסרה ושינוי שם של הקופות במעקב · ייבוא מדוח הר הביטוח</div></div></div>',
        unsafe_allow_html=True,
    )
    t_manage, t_import = st.tabs(["קופות במעקב", "ייבוא מהר הביטוח"])
    with t_manage:
        manage_products(user_id)
    with t_import:
        import_tab(user_id)


# ---------- main ----------
user_id = select_profile()
if user_id is None:
    st.info("צור פרופיל (➕ ליד בחירת הפרופיל למעלה) כדי להתחיל.")
    st.stop()

if st.session_state.get("view") == "settings":
    settings_page(user_id)
else:
    dashboard(user_id)
