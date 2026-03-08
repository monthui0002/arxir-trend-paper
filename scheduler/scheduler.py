"""Daily scheduler for automatic paper reports."""

from __future__ import annotations

import logging
from datetime import time

from telegram.ext import Application, ContextTypes

from services.arxiv_service import ArxivService
from services.ranking_service import RankingService
from services.summarizer_service import SummarizerService

logger = logging.getLogger(__name__)


class DailyReportScheduler:
    """Scheduler that posts daily top-paper reports using Telegram JobQueue."""

    def __init__(
        self,
        application: Application,
        arxiv_service: ArxivService,
        ranking_service: RankingService,
        summarizer_service: SummarizerService,
        chat_id: str,
        category: str,
        ranking: str,
        top_n: int,
        max_results: int,
        schedule_time_utc: str,
    ) -> None:
        self.application = application
        self.arxiv_service = arxiv_service
        self.ranking_service = ranking_service
        self.summarizer_service = summarizer_service
        self.chat_id = chat_id
        self.category = category
        self.ranking = ranking
        self.top_n = top_n
        self.max_results = max_results
        self.schedule_time_utc = schedule_time_utc

    def start(self) -> None:
        """Register daily job in the Telegram job queue."""
        if self.application.job_queue is None:
            logger.warning("JobQueue is unavailable; scheduler disabled")
            return

        hour, minute = self._parse_time(self.schedule_time_utc)
        self.application.job_queue.run_daily(
            callback=self._send_daily_report,
            time=time(hour=hour, minute=minute),
            name="daily_arxiv_report",
        )
        logger.info("Daily scheduler registered for %02d:%02d UTC", hour, minute)

    @staticmethod
    def _parse_time(raw: str) -> tuple[int, int]:
        try:
            hour_str, minute_str = raw.split(":", maxsplit=1)
            hour, minute = int(hour_str), int(minute_str)
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                raise ValueError("time out of range")
            return hour, minute
        except Exception:
            logger.warning("Invalid SCHEDULE_TIME_UTC=%s. Falling back to 08:00", raw)
            return 8, 0

    async def _send_daily_report(self, context: ContextTypes.DEFAULT_TYPE) -> None:
        try:
            papers = self.arxiv_service.fetch_papers(self.category, max_results=self.max_results)
            top_papers = self.ranking_service.rank(papers, strategy=self.ranking, top_n=self.top_n)
            if not top_papers:
                await context.bot.send_message(
                    chat_id=self.chat_id,
                    text=f"No papers found today for {self.category}.",
                )
                return

            await context.bot.send_message(
                chat_id=self.chat_id,
                text=f"Daily arXiv report ({self.category}, {self.ranking})",
            )
            for paper in top_papers:
                summary = self.summarizer_service.summarize(paper)
                text = (
                    f"📄 {paper.title}\n"
                    f"🧠 {summary}\n"
                    f"👨 {paper.authors_text}\n"
                    f"📅 {paper.published.date().isoformat()}\n"
                    f"🔗 {paper.link}"
                )
                await context.bot.send_message(chat_id=self.chat_id, text=text)
        except Exception:
            logger.exception("Daily report failed")
