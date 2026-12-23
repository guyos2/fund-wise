"""נקודת כניסה ל-Vercel Serverless Function — חושפת את אפליקציית FastAPI.

Vercel מזהה אוטומטית אובייקט ASGI בשם `app` ומריץ אותו כפונקציה. כל הבקשות
ל-/api/* מנותבות לכאן דרך ה-rewrite ב-vercel.json, וה-app עצמו מגדיר את הנתיבים
עם קידומת /api (למשל /api/meta) כך שהנתיב המקורי מותאם ישירות ללא שינוי.
"""
import os
import sys

# ודא שתיקיית השורש (עם cma_api, config, returns, peer_ranking, storage) ב-sys.path.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app  # noqa: E402,F401
