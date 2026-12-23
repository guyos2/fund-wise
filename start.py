"""מפעיל את גמלע Wise במחשב המקומי: שרת אחד (FastAPI) שמגיש גם את הממשק, ופותח דפדפן.

    python start.py          # מפעיל ברקע (אם עוד לא רץ) ופותח את האפליקציה בדפדפן
    python start.py stop     # עוצר את השרת
    python start.py serve    # מריץ בחלון הנוכחי (לדיבוג), Ctrl+C לעצירה

התיק נשמר בתיקיית נתונים נפרדת מקוד האפליקציה, כך שעדכון או התקנה מחדש לא מוחקים אותו:
  macOS:   ~/Library/Application Support/GemelWise
  Windows: %LOCALAPPDATA%\\GemelWise
  Linux:   ~/.local/share/gemelwise
בהתקנה (install.sh / install.ps1) הקוד יושב ב-<תיקיית הנתונים>/app, ולכן אם start.py
נמצא בתיקייה בשם app ולידה הסמן .gemelwise — תיקיית האב היא תיקיית הנתונים.
GEMELWISE_DATA דורס את המיקום, GEMELWISE_PORT את הפורט (ברירת מחדל 8765).
הודעות הטרמינל באנגלית: Terminal ב-Mac וה-console ב-Windows הופכים טקסט עברי.

ספרייה סטנדרטית בלבד — רץ עם ה-Python של ה-venv שההתקנה יצרה.
"""
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
import webbrowser

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("GEMELWISE_PORT", "8765"))
# רק 127.0.0.1: במצב local אין התחברות, אסור שהשרת יהיה נגיש מהרשת.
HOST = "127.0.0.1"
URL = f"http://{HOST}:{PORT}/"
IS_WIN = sys.platform == "win32"


def data_dir() -> str:
    parent = os.path.dirname(APP_DIR)
    if os.environ.get("GEMELWISE_DATA"):
        d = os.environ["GEMELWISE_DATA"]
    elif os.path.basename(APP_DIR) == "app" and os.path.exists(os.path.join(parent, ".gemelwise")):
        d = parent
    elif IS_WIN:
        d = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "GemelWise")
    elif sys.platform == "darwin":
        d = os.path.expanduser("~/Library/Application Support/GemelWise")
    else:
        d = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"),
                         "gemelwise")
    os.makedirs(d, exist_ok=True)
    return d


DATA = data_dir()
PID_FILE = os.path.join(DATA, "server.pid")
LOG_FILE = os.path.join(DATA, "server.log")


def app_version() -> str:
    try:
        with open(os.path.join(APP_DIR, "VERSION"), encoding="utf-8") as f:
            return f.read().strip() or "dev"
    except OSError:
        return "dev"


def health(port: int = PORT):
    """מחזיר את תשובת /api/health אם האפליקציה שלנו רצה על הפורט, אחרת None."""
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/health", timeout=1.5) as r:
            body = json.loads(r.read().decode("utf-8"))
        return body if body.get("app") == "gemelwise" else None
    except Exception:
        return None


def server_env() -> dict:
    env = dict(os.environ)
    env.update({
        "AUTH_MODE": "local",
        "STORAGE_BACKEND": "local",
        "DATA_SOURCE": "live",
        "FUNDS_SERVE_UI": "1",
        "FUNDS_DB_PATH": os.environ.get("FUNDS_DB_PATH") or os.path.join(DATA, "funds.db"),
        "PYTHONIOENCODING": "utf-8",
    })
    # מצב local אסור ב-Vercel (ה-backend יסרב לעלות) — לא רלוונטי למחשב אישי.
    env.pop("VERCEL", None)
    return env


def server_cmd(python: str) -> list:
    return [python, "-m", "uvicorn", "backend.main:app",
            "--host", HOST, "--port", str(PORT), "--log-level", "warning"]


def alert(msg: str) -> None:
    """הודעת שגיאה גם כשהופעל מקיצור דרך (בלי טרמינל)."""
    try:
        print(msg, file=sys.stderr)
    except Exception:
        pass  # pythonw: אין stderr
    try:
        if sys.platform == "darwin":
            subprocess.run(["osascript", "-e",
                            f'display alert "גמלע Wise" message {json.dumps(msg)} as critical'],
                           timeout=120)
        elif IS_WIN:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, msg, "גמלע Wise", 0x10)
    except Exception:
        pass


def start_background() -> bool:
    python = sys.executable
    if IS_WIN:
        # pythonw = בלי חלון קונסולה שנשאר פתוח
        w = os.path.join(os.path.dirname(python), "pythonw.exe")
        if os.path.exists(w):
            python = w
    log = open(LOG_FILE, "a", encoding="utf-8")
    log.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} start v{app_version()} ---\n")
    log.flush()
    kwargs = dict(cwd=APP_DIR, env=server_env(), stdout=log, stderr=log, stdin=subprocess.DEVNULL)
    if IS_WIN:
        kwargs["creationflags"] = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                                   | getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        kwargs["start_new_session"] = True  # ממשיך לרוץ אחרי שהחלון/הקיצור נסגר
    proc = subprocess.Popen(server_cmd(python), **kwargs)
    with open(PID_FILE, "w") as f:
        json.dump({"pid": proc.pid, "port": PORT}, f)
    for _ in range(80):  # עד ~20 שניות לעלייה
        if health():
            return True
        if proc.poll() is not None:
            return False
        time.sleep(0.25)
    return False


def stop() -> None:
    # הורגים רק אם השרת שלנו עדיין עונה על הפורט שנרשם — כדי לא לפגוע בתהליך אחר
    # שקיבל את אותו pid אחרי אתחול.
    try:
        with open(PID_FILE) as f:
            rec = json.load(f)
        pid, port = int(rec["pid"]), int(rec["port"])
    except (OSError, ValueError, KeyError, TypeError):
        pid, port = None, PORT
    if pid and health(port):
        try:
            if IS_WIN:
                # ב-venv של Windows ה-python.exe הוא launcher שמריץ את המפרש האמיתי כתהליך בן —
                # /T עוצר את כל העץ.
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            else:
                os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(40):
            if not health(port):
                break
            time.sleep(0.25)
    try:
        os.remove(PID_FILE)
    except OSError:
        pass


def open_app() -> int:
    running = health()
    if running and running.get("version") != app_version():
        stop()  # רצה גרסה ישנה (אחרי עדכון) — מפעילים מחדש עם החדשה
        running = None
    if not running and not start_background():
        alert(f"האפליקציה לא הצליחה לעלות על פורט {PORT}.\nפרטים בקובץ:\n{LOG_FILE}")
        return 1
    if os.environ.get("GEMELWISE_NO_BROWSER") != "1":
        webbrowser.open(URL)
    if sys.stdout:
        print(f"GemelWise is running at {URL}")
    return 0


def serve() -> int:
    print(f"GemelWise is running at {URL}  (Ctrl+C to stop)")
    return subprocess.call(server_cmd(sys.executable), cwd=APP_DIR, env=server_env())


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "open"
    if cmd == "stop":
        stop()
        sys.exit(0)
    if cmd == "serve":
        sys.exit(serve())
    sys.exit(open_app())
