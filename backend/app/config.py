"""Settings loaded from backend/.env (never commit that file)."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

# Which AI to use: "gemini", "groq", or "mock" (no key needed, for building the UI).
AI_PROVIDER = os.getenv("AI_PROVIDER", "mock").strip().lower()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
# The Help page helper only explains the site and the care plan, so a smaller, faster and
# cheaper model is enough. Care plans keep GROQ_MODEL, where accuracy matters most.
GROQ_CHAT_MODEL = os.getenv("GROQ_CHAT_MODEL", "openai/gpt-oss-20b").strip()

# Gemini's free tier lets Google review what is sent, so it is for local research runs only.
# Real patient text must go to Groq (contractually no training, Zero Data Retention turned on).
ALLOW_FREE_GEMINI = os.getenv("ALLOW_FREE_GEMINI", "").strip().lower() in ("1", "true", "yes")

# The API reference pages (/api/docs) are for local development only.
SHOW_API_DOCS = os.getenv("SHOW_API_DOCS", "").strip().lower() in ("1", "true", "yes")

# Comma-separated list of websites allowed to call the API (the frontend dev server by default).
# A trailing "/" would never match the browser's Origin header, so it is removed.
ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]

MAX_INPUT_CHARS = int(os.getenv("MAX_INPUT_CHARS", "8000"))

# Protects the free AI quota when testers share the link.
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))

FRONTEND_DIST = BACKEND_DIR.parent / "frontend" / "dist"
