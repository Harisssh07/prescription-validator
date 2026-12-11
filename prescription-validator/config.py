import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    # Fallback to local SQLite if DATABASE_URL is missing so app never crashes on startup
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or "sqlite:///prescription_local.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,  # Prevents stale MySQL / TiDB Cloud connection drops
        "pool_recycle": 280,
    }
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB limit to protect free quota
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf"}
