import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
load_dotenv(BASE_DIR / ".env")


def _parse_admin_ids(raw: str) -> tuple[int, ...]:
    ids = []
    for part in (raw or "").split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    return tuple(ids)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_ids: tuple[int, ...]
    kaspi_phone: str
    kaspi_recipient: str
    price_kzt: int
    webapp_url: str
    book_token_secret: str
    gemini_api_key: str
    gemini_model: str
    groq_api_key: str
    groq_model: str
    ai_free_daily_limit: int
    ai_paid_daily_limit: int
    port: int
    db_path: Path
    media_dir: Path
    kb_path: Path


def load_settings() -> Settings:
    kb_candidates = [
        PROJECT_ROOT / "shared" / "knowledge_base.json",
        BASE_DIR / "data" / "knowledge_base.json",
    ]
    kb_path = next((p for p in kb_candidates if p.exists()), kb_candidates[0])

    return Settings(
        bot_token=os.getenv("BOT_TOKEN", "").strip(),
        admin_ids=_parse_admin_ids(os.getenv("ADMIN_IDS", "")),
        kaspi_phone=os.getenv("KASPI_PHONE", "+7 700 000 00 00").strip(),
        kaspi_recipient=os.getenv("KASPI_RECIPIENT", "NutriLife").strip(),
        price_kzt=int(os.getenv("PRICE_KZT", "4990")),
        webapp_url=os.getenv("WEBAPP_URL", "").strip().rstrip("/"),
        book_token_secret=os.getenv("BOOK_TOKEN_SECRET", "").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip(),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
        ai_free_daily_limit=int(os.getenv("AI_FREE_DAILY_LIMIT", "5")),
        ai_paid_daily_limit=int(os.getenv("AI_PAID_DAILY_LIMIT", "25")),
        port=int(os.getenv("PORT", "8080")),
        db_path=BASE_DIR / "data" / "nutrilife.db",
        media_dir=BASE_DIR / "media",
        kb_path=kb_path,
    )
