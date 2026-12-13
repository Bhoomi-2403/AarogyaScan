"""Configuration loader for Aarogya Scan."""

import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def detect_tesseract_cmd() -> str:
    """Resolve Tesseract binary from env, PATH, or common Windows install locations."""
    env_cmd = os.getenv("TESSERACT_CMD", "").strip()
    if env_cmd and Path(env_cmd).exists():
        return env_cmd

    path_cmd = shutil.which("tesseract")
    if path_cmd:
        return path_cmd

    common_windows_paths = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR" / "tesseract.exe",
    ]
    for candidate in common_windows_paths:
        if candidate.exists():
            return str(candidate)

    return ""


class Config:
    """Application settings loaded from environment with local-first defaults."""

    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or os.getenv("SECRET_KEY") or "aarogya-scan-local-dev-key"
    DEBUG = os.getenv("FLASK_DEBUG", "True").strip().lower() in {"1", "true", "yes", "on"}
    PORT = int(os.getenv("PORT", "5000"))

    # Storage paths
    DATABASE_PATH = str(BASE_DIR / os.getenv("DATABASE_PATH", "aarogya_scan.db"))
    UPLOAD_ROOT = BASE_DIR / "static" / "uploads"
    ORIGINAL_UPLOAD_FOLDER = str(UPLOAD_ROOT / "original")
    PROCESSED_UPLOAD_FOLDER = str(UPLOAD_ROOT / "processed")

    # Upload limits
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "10")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}

    # AI / OCR configuration
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()
    TESSERACT_CMD = detect_tesseract_cmd()

    # Verification thresholds
    CONFIDENCE_REVIEW_THRESHOLD = 80
    FUZZY_MATCH_THRESHOLD = 72

    # Optional SMTP email settings for password reset
    MAIL_SERVER = os.getenv("MAIL_SERVER", "").strip()
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587") or 587)
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "").strip()
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "").strip()
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "").strip()
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").strip().lower() in {"1", "true", "yes", "on"}
    PASSWORD_RESET_MAX_AGE = int(os.getenv("PASSWORD_RESET_MAX_AGE", "3600") or 3600)

    MEDICAL_DISCLAIMER = (
        "Aarogya Scan is strictly an informational digitization aid and may contain OCR or AI errors. "
        "It does not provide medical advice, diagnosis, or treatment. Always verify every medicine, "
        "strength, and dosage against the physical prescription with a licensed doctor or pharmacist."
    )

    @classmethod
    def ensure_directories(cls) -> None:
        """Create required upload directories if they do not exist."""
        Path(cls.ORIGINAL_UPLOAD_FOLDER).mkdir(parents=True, exist_ok=True)
        Path(cls.PROCESSED_UPLOAD_FOLDER).mkdir(parents=True, exist_ok=True)
