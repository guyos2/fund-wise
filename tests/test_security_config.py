"""הגדרות אבטחה שנמצאות בשני מקומות וחייבות להישאר תואמות."""
import base64
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _headers():
    rules = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))["headers"]
    return {h["key"]: h["value"] for h in next(r for r in rules if r["source"] == "/(.*)")["headers"]}


def _csp():
    return {name: values for name, *values in (d.split() for d in _headers()["Content-Security-Policy"].split(";"))}


def test_csp_allows_exactly_the_home_page_scripts():
    """שינוי בסקריפט שב-docs/index.html מחייב לעדכן את ה-hash ב-vercel.json, אחרת הדפדפן יחסום אותו."""
    scripts = re.findall(r"<script>(.*?)</script>", (ROOT / "docs/index.html").read_text(encoding="utf-8"), re.S)
    hashes = {f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in scripts}
    assert set(_csp()["script-src"]) == {"'self'"} | hashes


def test_fund_limit_is_the_same_in_the_database():
    limit = re.search(r"^MAX_FUNDS = (\d+)$", (ROOT / "backend/main.py").read_text(encoding="utf-8"), re.M).group(1)
    sql = (ROOT / "supabase/schema.sql").read_text(encoding="utf-8")
    assert f"where user_id = new.user_id) >= {limit} then" in sql


def test_csp_allows_the_analytics_host():
    code = (ROOT / "frontend/src/analytics.js").read_text(encoding="utf-8")
    host = re.search(r"api_host: '([^']+)'", code).group(1)
    assert host in _csp()["connect-src"]
    # משם נטענות ההגדרות שמפעילות את הקלטות המסך.
    assert host.replace("eu.", "eu-assets.") in _csp()["connect-src"]


def test_screen_recordings_hide_all_text():
    code = (ROOT / "frontend/src/analytics.js").read_text(encoding="utf-8")
    for setting in ("maskAllInputs: true", "maskTextSelector: '*'", "maskAttributeFn: maskAttribute",
                    "enable_recording_console_log: false", "capture_performance: false"):
        assert setting in code


def test_local_package_is_built_without_analytics():
    assert 'VITE_POSTHOG_KEY=""' in (ROOT / "tools/build_package.py").read_text(encoding="utf-8")
