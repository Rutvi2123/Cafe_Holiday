import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)

class Config:
    SECRET_KEY = os.getenv("CAFE_SECRET_KEY", "dev-only-change-this-before-deployment")
    DATABASE = os.getenv("CAFE_DATABASE", str(INSTANCE_DIR / "cafe.db"))
    GST_RATE = float(os.getenv("CAFE_GST_RATE", "0.05"))
    CURRENCY = "₹"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set CAFE_COOKIE_SECURE=1 when deployed behind HTTPS.
    SESSION_COOKIE_SECURE = os.getenv("CAFE_COOKIE_SECURE", "0") == "1"
