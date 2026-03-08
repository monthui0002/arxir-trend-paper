"""Application settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(slots=True)
class Settings:
    """Runtime settings for the Telegram arXiv bot."""

    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_daily_chat_id: str | None = os.getenv("TELEGRAM_DAILY_CHAT_ID")

    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    arxiv_max_results: int = int(os.getenv("ARXIV_MAX_RESULTS", "50"))
    default_top_n: int = int(os.getenv("DEFAULT_TOP_N", "5"))

    cache_ttl_seconds: int = int(os.getenv("CACHE_TTL_SECONDS", "1800"))
    redis_url: str | None = os.getenv("REDIS_URL")

    enable_scheduler: bool = os.getenv("ENABLE_SCHEDULER", "false").lower() == "true"
    schedule_time_utc: str = os.getenv("SCHEDULE_TIME_UTC", "08:00")
    schedule_category: str = os.getenv("SCHEDULE_CATEGORY", "cs.AI")
    schedule_ranking: str = os.getenv("SCHEDULE_RANKING", "hybrid")

    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def has_openai(self) -> bool:
        """Whether OpenAI API integration is configured."""
        return bool(self.openai_api_key)

    @property
    def has_telegram(self) -> bool:
        """Whether Telegram bot token is configured."""
        return bool(self.telegram_bot_token)


SUPPORTED_CATEGORIES: dict[str, str] = {
    "AI": "cs.AI",
    "Machine Learning": "cs.LG",
    "Computer Vision": "cs.CV",
    "NLP": "cs.CL",
    "Software Engineering": "cs.SE",
}

SUPPORTED_RANKINGS: set[str] = {"latest", "impact", "popularity", "hybrid"}
