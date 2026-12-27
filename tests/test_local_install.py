"""בדיקות להתקנה המקומית: /api/health, הגשת הממשק הבנוי מאותו שרת, ומיקום תיקיית
הנתונים ב-start.py. רצות בתהליך נפרד כי FUNDS_SERVE_UI נקרא בזמן ייבוא backend.main."""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run(code: str, env_extra: dict, cwd: str = ROOT) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("FUNDS_", "GEMELWISE_", "SUPABASE_")) and k not in ("AUTH_MODE", "VERCEL")}
    env.update(env_extra)
    return subprocess.run([sys.executable, "-c", code], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=60)


SERVE = """
import json, sys
sys.path.insert(0, '.')
from fastapi.testclient import TestClient
from backend.main import app
c = TestClient(app, base_url="http://127.0.0.1:8765")
idx = c.get('/')
h = c.get('/api/health')
print(json.dumps({'idx': idx.status_code, 'body': idx.text, 'health': h.json(),
                  'cache': idx.headers.get('cache-control')}))
"""


def _serve_env(tmp_path, ui_dir):
    return {"AUTH_MODE": "local", "STORAGE_BACKEND": "local",
            "FUNDS_DB_PATH": str(tmp_path / "f.db"), "FUNDS_SERVE_UI": "1", "FUNDS_UI_DIR": str(ui_dir)}


def test_serves_ui_and_api_from_one_server(tmp_path):
    ui = tmp_path / "dist"
    ui.mkdir()
    (ui / "index.html").write_text('<div id="root"></div>', encoding="utf-8")
    r = _run(SERVE, _serve_env(tmp_path, ui))
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["idx"] == 200 and 'id="root"' in out["body"]
    assert out["cache"] == "no-cache"   # אחרי עדכון הדפדפן לא יציג ממשק ישן
    # נתיבי /api/* קודמים ל-mount של הממשק
    assert out["health"]["app"] == "gemelwise"


def test_serve_ui_without_build_fails_loudly(tmp_path):
    r = _run(SERVE, _serve_env(tmp_path, tmp_path / "missing"))
    assert r.returncode != 0
    assert "FUNDS_SERVE_UI" in r.stderr


def test_ui_not_served_by_default(tmp_path):
    env = _serve_env(tmp_path, tmp_path)
    del env["FUNDS_SERVE_UI"]
    r = _run(SERVE, env)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout.strip().splitlines()[-1])["idx"] == 404


DATA = "import sys; sys.path.insert(0, '.'); import start; print(start.DATA)"


def test_start_uses_install_folder_when_marked(tmp_path):
    base = tmp_path / "GemelWise"
    app = base / "app"
    app.mkdir(parents=True)
    shutil.copy(os.path.join(ROOT, "start.py"), app / "start.py")
    (base / ".gemelwise").touch()
    r = _run(DATA, {"HOME": str(tmp_path / "home")}, cwd=str(app))
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == str(base)


def test_start_env_override_and_default(tmp_path):
    app = tmp_path / "app"           # בלי סמן: ברירת המחדל של המערכת
    app.mkdir()
    shutil.copy(os.path.join(ROOT, "start.py"), app / "start.py")
    home = tmp_path / "home"
    r = _run(DATA, {"HOME": str(home), "XDG_DATA_HOME": str(home / "xdg")}, cwd=str(app))
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().startswith(str(home))
    r = _run(DATA, {"HOME": str(home), "GEMELWISE_DATA": str(tmp_path / "custom")}, cwd=str(app))
    assert r.stdout.strip() == str(tmp_path / "custom")
