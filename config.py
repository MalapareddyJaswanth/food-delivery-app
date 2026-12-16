import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)
class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "replace-this-secret-key-before-deployment")
    DATABASE = os.environ.get("DATABASE_PATH", str(INSTANCE_DIR / "food_delivery.db"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
