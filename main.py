"""Main entrypoint for the arXiv Telegram bot."""

from __future__ import annotations

import logging

from bot.commands import BotCommands
from bot.telegram_bot import build_application
from config.settings import Settings
from scheduler.scheduler import DailyReportScheduler
from services.arxiv_service import ArxivService
from services.cache_service import make_cache
from services.ranking_service import RankingService
from services.summarizer_service import SummarizerService


def configure_logging(level: str) -> None:
    """Configure global logging format and level."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def main() -> None:
    """Application bootstrap."""
    settings = Settings()
    configure_logging(settings.log_level)

    if not settings.has_telegram:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN environment variable")

    cache = make_cache(settings.redis_url)
    arxiv_service = ArxivService(cache=cache, cache_ttl_seconds=settings.cache_ttl_seconds)
    ranking_service = RankingService()
    summarizer_service = SummarizerService(api_key=settings.openai_api_key, model=settings.openai_model)

    commands = BotCommands(
        arxiv_service=arxiv_service,
        ranking_service=ranking_service,
        summarizer_service=summarizer_service,
        default_top_n=settings.default_top_n,
        arxiv_max_results=settings.arxiv_max_results,
    )
    application = build_application(settings.telegram_bot_token, commands)

    if settings.enable_scheduler:
        if not settings.telegram_daily_chat_id:
            logging.getLogger(__name__).warning(
                "ENABLE_SCHEDULER=true but TELEGRAM_DAILY_CHAT_ID is missing; scheduler disabled"
            )
        else:
            scheduler = DailyReportScheduler(
                application=application,
                arxiv_service=arxiv_service,
                ranking_service=ranking_service,
                summarizer_service=summarizer_service,
                chat_id=settings.telegram_daily_chat_id,
                category=settings.schedule_category,
                ranking=settings.schedule_ranking,
                top_n=settings.default_top_n,
                max_results=settings.arxiv_max_results,
                schedule_time_utc=settings.schedule_time_utc,
            )
            scheduler.start()

    application.run_polling()


if __name__ == "__main__":
    main()
