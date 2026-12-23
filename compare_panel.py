"""פאנל השוואת קטגוריה (סייד-פאנל) — טבלה אינטראקטיבית הניתנת למיון בלחיצה על כותרת.

לפי הספציפיקציה של המשתמש:
- 6 עמודות זמן: חודש · 4 חודשים · שנה YTD · שנתיים · 3 שנים · 5 שנים.
- לחיצה על כותרת עמודה ממיינת מהגבוה לנמוך; לחיצה נוספת הופכת לסדר עולה. העמודה הפעילה מודגשת.
- 🥇 למובילת הקטגוריה בעמודה הפעילה. שורת "הקופה שלי" מודגשת + שורת "ממוצע לקבוצה" בתחתית.
- סרגל הנחיה שמראה לפי מה ממוין. פילטרים: הצג הכל / רק מובילות / מול הקופה שלי + חיפוש.

מודול עצמאי. 4-חודשים ושנתיים אינם שדות ישירים בגמל-נט — הם מחושבים דרך trailing_fn
(callback מ-app.py שמשתמש ב-cma_api.fetch_fund_history + returns.trailing_return).
המיון משתמש ב-on_click callbacks (ללא st.rerun) כדי לעבוד גם בתוך st.dialog.
"""
from typing import Callable, Dict, List, Optional

import streamlit as st

import peer_ranking
from models import FundQuote, UserProduct

_MAJOR = ["כלל", "מנורה", "מגדל", "הפניקס", "מיטב", "הראל", "מור", "אנליסט",
          "ילין לפידות", "אלטשולר שחם", "איילון"]
_HEB_MONTHS = {1: "ינואר", 2: "פברואר", 3: "מרץ", 4: "אפריל", 5: "מאי", 6: "יוני",
               7: "יולי", 8: "אוגוסט", 9: "ספטמבר", 10: "אוקטובר", 11: "נובמבר", 12: "דצמבר"}
_WIDTHS = [0.45, 2.3, 1, 1, 1, 1, 1, 1]


def _is_major(name: str) -> bool:
    return any(c in name for c in _MAJOR)


def _mean(values) -> Optional[float]:
    nums = [v for v in values if v is not None]
    return sum(nums) / len(nums) if nums else None


def _fields(period: str):
    """(field, label) לפי סדר התצוגה; שם החודש דינמי לפי תקופת הדיווח."""
    month = "חודש"
    if period and len(period) >= 6 and period[:6].isdigit():
        month = _HEB_MONTHS.get(int(period[4:6]), "חודש")
    return [
        ("MONTHLY_YIELD", month),
        ("TRAIL_4M", "4 חודשים"),
        ("YEAR_TO_DATE_YIELD", "שנה YTD"),
        ("TRAIL_24M", "שנתיים"),
        ("YIELD_TRAILING_3_YRS", "3 שנים"),
        ("YIELD_TRAILING_5_YRS", "5 שנים"),
    ]


def _inject_css():
    st.markdown("""
<style>
.cmp-head{ display:flex; justify-content:space-between; align-items:flex-start; gap:1rem; margin-bottom:.2rem; }
.cmp-badge{ font-size:.66rem; font-weight:800; color:#1e40af; background:#dbeafe;
  padding:.2rem .6rem; border-radius:999px; }
.cmp-cat{ font-size:.75rem; color:var(--muted); font-weight:600; margin-right:.5rem; }
.cmp-fname{ font-weight:800; font-size:1.25rem; color:var(--ink); margin-top:.35rem; }
.cmp-fmeta{ font-size:.75rem; color:var(--muted); margin-top:.1rem; }
.cmp-guide{ display:flex; justify-content:space-between; align-items:center; gap:.8rem; flex-wrap:wrap;
  background:#eff6ff; border:1px solid #dbeafe; border-radius:10px; padding:.5rem .8rem; margin:.7rem 0 1rem;
  font-size:.76rem; color:#1e3a8a; }
.cmp-sortchip{ font-size:.7rem; font-weight:800; color:#1e40af; background:#fff; border:1px solid #dbeafe;
  padding:.2rem .6rem; border-radius:999px; white-space:nowrap; }
.mine-badge{ display:inline-block; margin-right:.4rem; font-size:.6rem; font-weight:800; color:#fff;
  background:#2563eb; padding:.12rem .45rem; border-radius:5px; vertical-align:middle; }
.cellc.act{ background:#fffbeb; border-radius:6px; }
.cellc.act span{ font-weight:900; }
.cellc.b{ font-weight:800; }

.cmp-h, .cmp-r{ display:none; }
div[data-testid="stHorizontalBlock"]:has(.cmp-h){ background:var(--track); border:1px solid var(--line);
  border-radius:10px 10px 0 0; align-items:center; }
div[data-testid="stHorizontalBlock"]:has(.cmp-h) .stButton>button{ background:transparent !important;
  border:none !important; box-shadow:none !important; color:var(--muted) !important; font-size:.66rem !important;
  font-weight:800 !important; padding:.45rem .15rem !important; min-height:0 !important; width:100% !important;
  overflow:visible !important; white-space:nowrap !important; }
div[data-testid="stHorizontalBlock"]:has(.cmp-h) .stButton>button div,
div[data-testid="stHorizontalBlock"]:has(.cmp-h) .stButton>button p,
div[data-testid="stHorizontalBlock"]:has(.cmp-h) .stButton>button span{ overflow:visible !important;
  text-overflow:clip !important; white-space:nowrap !important; max-width:none !important; }
div[data-testid="stHorizontalBlock"]:has(.cmp-h) .stButton>button:hover{ color:var(--ink) !important; }
div[data-testid="stHorizontalBlock"]:has(.cmp-r){ border-bottom:1px solid var(--line); align-items:center;
  padding:.3rem 0; border-left:1px solid var(--line); border-right:1px solid var(--line); }
div[data-testid="stHorizontalBlock"]:has(.cmp-r):hover{ background:#f8fafc; }
div[data-testid="stHorizontalBlock"]:has(.cmp-mine){ background:#eff6ff !important; box-shadow:inset 3px 0 0 #2563eb; }
div[data-testid="stHorizontalBlock"]:has(.cmp-avg){ background:#fffbeb !important; border-top:2px solid #fcd34d;
  border-radius:0 0 10px 10px; }
</style>
""", unsafe_allow_html=True)


def _cell(v: Optional[float], active: bool = False, bold: bool = False) -> str:
    if v is None:
        inner = '<span class="mut">—</span>'
    else:
        sign = "pos" if v > 0 else ("neg" if v < 0 else "")
        inner = f'<span class="{sign}">{v:+.2f}%</span>'
    cls = "cellc act" if active else "cellc"
    if bold:
        cls += " b"
    return f'<div class="{cls}">{inner}</div>'


def _apply_sort(skey: str, akey: str, field: str):
    """on_click callback — רץ לפני ה-rerun, לכן המיון מתעדכן בלי st.rerun (עובד בתוך st.dialog)."""
    if st.session_state.get(skey) == field:
        st.session_state[akey] = not st.session_state.get(akey, False)
    else:
        st.session_state[skey] = field
        st.session_state[akey] = False


def render(p: UserProduct, t: FundQuote, quotes: List[FundQuote], primary_field: str,
           key_prefix: str, trailing_fn: Optional[Callable[[str], Dict[str, Optional[float]]]] = None):
    _inject_css()
    period = str(t.report_period)
    fields = _fields(period)
    labels = dict(fields)

    full = peer_ranking.peer_group(quotes, t)
    group = [q for q in full if _is_major(q.managing_corp)] or full
    n = len(group)

    # ערכי כל העמודות לכל קופה (כולל 4-חודשים/שנתיים המחושבים דרך trailing_fn).
    vals: Dict[str, Dict[str, Optional[float]]] = {}
    for q in group:
        d = dict(q.yields)
        tr = trailing_fn(q.fund_id) if trailing_fn else {}
        d["TRAIL_4M"] = tr.get("TRAIL_4M")
        d["TRAIL_24M"] = tr.get("TRAIL_24M")
        vals[q.fund_id] = d

    # מצב מיון; ברירת מחדל = אופק הזמן שנבחר בדשבורד.
    skey, akey = f"{key_prefix}_sf_{p.id}", f"{key_prefix}_sa_{p.id}"
    sort_f = st.session_state.get(skey, primary_field)
    if sort_f not in labels:
        sort_f = primary_field if primary_field in labels else "YEAR_TO_DATE_YIELD"
    ascending = st.session_state.get(akey, False)

    present = [vals[q.fund_id].get(sort_f) for q in group if vals[q.fund_id].get(sort_f) is not None]

    def rank_of(v):
        return None if v is None else sum(1 for x in present if x > v) + 1

    avg = {f: _mean([vals[q.fund_id].get(f) for q in group]) for f, _ in fields}

    # --- כותרת הפאנל ---
    track = " · ".join(str(x) for x in t.peer_key[1:] if x) or t.classification
    sort_dir = "יורד ▼" if not ascending else "עולה ▲"
    st.html(
        f'<div class="cmp-head"><div>'
        f'<span class="cmp-badge">{config_label(p.dataset)}</span>'
        f'<span class="cmp-cat">קטגוריה: {t.classification} · {track} ({n} קופות בקבוצה)</span>'
        f'<div class="cmp-fname">{t.fund_name}</div>'
        f'<div class="cmp-fmeta">חברה מנהלת: {t.managing_corp} · קוד אוצר: {t.fund_id}</div>'
        f'</div></div>'
        f'<div class="cmp-guide"><span>לחץ על כותרת כל עמודת זמן כדי למיין '
        f'<b>מהתשואה הגבוהה לנמוכה</b>.</span>'
        f'<span class="cmp-sortchip">מיון לפי: {labels[sort_f]} ({sort_dir})</span></div>'
    )

    # --- פילטרים + חיפוש ---
    fc1, fc2 = st.columns([2.3, 1.4])
    filt_opts = [f"הצג הכל ({n})", "רק מובילות", "מול הקופה שלי"]
    with fc1:
        flt = st.segmented_control("תצוגה", filt_opts, default=filt_opts[0],
                                   key=f"{key_prefix}_flt_{p.id}", label_visibility="collapsed")
    with fc2:
        search = st.text_input("חיפוש", key=f"{key_prefix}_srch_{p.id}",
                               label_visibility="collapsed", placeholder="סינון מתחרה…")
    flt = flt or filt_opts[0]

    # --- מיון שורות (None בסוף) + פילטר/חיפוש ---
    have = [q for q in group if vals[q.fund_id].get(sort_f) is not None]
    nohave = [q for q in group if vals[q.fund_id].get(sort_f) is None]
    have.sort(key=lambda q: vals[q.fund_id][sort_f], reverse=not ascending)
    rows = have + nohave
    if flt == "רק מובילות":
        rows = [q for q in rows if q.fund_id == t.fund_id or
                (vals[q.fund_id].get(sort_f) is not None and avg[sort_f] is not None
                 and vals[q.fund_id][sort_f] >= avg[sort_f])]
    elif flt == "מול הקופה שלי":
        rows = [q for q in rows if q.fund_id == t.fund_id]
    s = search.strip()
    if s:
        rows = [q for q in rows if s in q.fund_name or s in q.managing_corp]

    # --- כותרת טבלה (כל עמודת זמן = כפתור מיון) ---
    h = st.columns(_WIDTHS)
    h[0].markdown('<span class="cmp-h"></span><div class="cellc" '
                  'style="font-size:.64rem;font-weight:800;color:var(--muted)">#</div>',
                  unsafe_allow_html=True)
    h[1].markdown('<div class="pname" style="font-size:.64rem;color:var(--muted)">שם הקופה</div>',
                  unsafe_allow_html=True)
    for i, (f, lab) in enumerate(fields):
        arrow = ("▾" if not ascending else "▴") if f == sort_f else "↕"
        h[2 + i].button(f"{lab} {arrow}", key=f"{key_prefix}_hd_{p.id}_{f}", width="stretch",
                        on_click=_apply_sort, args=(skey, akey, f))

    # --- שורות ---
    for q in rows:
        r = rank_of(vals[q.fund_id].get(sort_f))
        mine = q.fund_id == t.fund_id
        c = st.columns(_WIDTHS)
        mark = '<span class="cmp-r cmp-mine"></span>' if mine else '<span class="cmp-r"></span>'
        medal = "🥇" if r == 1 else (str(r) if r else "—")
        c[0].markdown(f'{mark}<div class="cellc" style="font-weight:800">{medal}</div>',
                      unsafe_allow_html=True)
        badge = '<span class="mine-badge">הקופה שלי</span>' if mine else ""
        c[1].markdown(f'<div class="pname">{q.fund_name}{badge}</div>'
                      f'<div class="psub">{q.managing_corp}</div>', unsafe_allow_html=True)
        for i, (f, lab) in enumerate(fields):
            c[2 + i].markdown(_cell(vals[q.fund_id].get(f), active=(f == sort_f)),
                              unsafe_allow_html=True)

    # --- שורת ממוצע קבוצה (Benchmark) ---
    c = st.columns(_WIDTHS)
    c[0].markdown('<span class="cmp-r cmp-avg"></span><div class="cellc">Ø</div>', unsafe_allow_html=True)
    c[1].markdown('<div class="pname">תשואה ממוצעת לקבוצה (Benchmark)</div>', unsafe_allow_html=True)
    for i, (f, lab) in enumerate(fields):
        c[2 + i].markdown(_cell(avg[f], active=(f == sort_f), bold=True), unsafe_allow_html=True)

    st.caption(f"קבוצת השוואה: {n} קופות מהחברות המרכזיות בקטגוריה · נתוני תשואות רשמיים מגמל-נט")


def config_label(dataset: str) -> str:
    import config
    return config.DATASETS.get(dataset, {}).get("label", dataset)
