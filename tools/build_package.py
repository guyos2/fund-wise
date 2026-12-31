"""בונה את חבילת ההתקנה המקומית: build/gemelwise.zip.

החבילה כוללת את קוד ה-backend, ממשק React בנוי מראש (מצב local, בלי Supabase),
start.py ו-requirements-local.txt — כל מה ש-install.sh / install.ps1 צריכים, בלי Node.

    python tools/build_package.py [VERSION]

דורש npm (רק בזמן הבנייה — ב-GitHub Actions או אצל המפתח, לא אצל המשתמש).
"""
import os
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
STAGE = os.path.join(OUT, "gemelwise")

FILES = [
    "start.py", "requirements-local.txt",
    "config.py", "models.py", "cma_api.py", "datasource.py", "fund_search.py", "peer_ranking.py",
    "returns.py", "tracks.py",
    "updates.py",
    "backend/__init__.py", "backend/main.py",
    "storage/__init__.py", "storage/base.py", "storage/local_store.py",
]


def version() -> str:
    if len(sys.argv) > 1:
        return sys.argv[1]
    try:
        sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        sha = "local"
    return f"{time.strftime('%Y.%m.%d')}-{sha}"


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(STAGE)

    # ממשק בנוי במצב local. משתני הסביבה דורסים frontend/.env של המפתח, כדי שמפתחות
    # Supabase לא ייכנסו לחבילה ציבורית בטעות, ושמדידת השימוש תישאר כבויה בה.
    env = dict(os.environ, VITE_AUTH_MODE="local", VITE_SUPABASE_URL="", VITE_SUPABASE_ANON_KEY="",
               VITE_POSTHOG_KEY="")
    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    subprocess.check_call([npm, "run", "build", "--", "--outDir", os.path.join(STAGE, "frontend", "dist"),
                           "--emptyOutDir"], cwd=os.path.join(ROOT, "frontend"), env=env)

    for rel in FILES:
        dst = os.path.join(STAGE, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), dst)
    shutil.copytree(os.path.join(ROOT, "tools", "icons"), os.path.join(STAGE, "icons"))
    ver = version()
    with open(os.path.join(STAGE, "VERSION"), "w", encoding="utf-8") as f:
        f.write(ver + "\n")

    zpath = os.path.join(OUT, "gemelwise.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, _, names in os.walk(STAGE):
            for n in names:
                full = os.path.join(dirpath, n)
                z.write(full, os.path.relpath(full, STAGE))
    print(f"✅ {zpath}  (גרסה {ver})")


if __name__ == "__main__":
    main()
