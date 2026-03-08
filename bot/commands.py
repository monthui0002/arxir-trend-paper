"""Telegram command handlers and inline keyboard interactions."""

from __future__ import annotations

import logging
from datetime import timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from config.settings import SUPPORTED_CATEGORIES, SUPPORTED_RANKINGS
from services.arxiv_service import ArxivService
from services.ranking_service import RankingService
from services.summarizer_service import SummarizerService

logger = logging.getLogger(__name__)

CATEGORY_CALLBACK_PREFIX = "cat:"
RANKING_CALLBACK_PREFIX = "rank:"


class BotCommands:
    """Collection of command and callback handlers."""

    def __init__(
        self,
        arxiv_service: ArxivService,
        ranking_service: RankingService,
        summarizer_service: SummarizerService,
        default_top_n: int,
        arxiv_max_results: int,
    ) -> None:
        self.arxiv_service = arxiv_service
        self.ranking_service = ranking_service
        self.summarizer_service = summarizer_service
        self.default_top_n = default_top_n
        self.arxiv_max_results = arxiv_max_results

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Start command help text."""
        text = (
            "Use /papers <category> <ranking> [top_n]\n"
            "Examples:\n"
            "/papers cs.AI latest\n"
            "/papers cs.LG impact\n"
            "/papers cs.CV popularity\n"
            "\nOr use /menu for inline options."
        )
        await update.effective_message.reply_text(text)

    async def menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Display category selector keyboard."""
        keyboard = [
            [InlineKeyboardButton(label, callback_data=f"{CATEGORY_CALLBACK_PREFIX}{cat}")]
            for label, cat in SUPPORTED_CATEGORIES.items()
        ]
        await update.effective_message.reply_text(
            "Choose category:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    async def papers(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /papers command with explicit args."""
        args = context.args
        if len(args) < 2:
            await update.effective_message.reply_text(
                "Usage: /papers <category> <ranking> [top_n]\nTry /menu for guided selection."
            )
            return

        category = args[0].strip()
        ranking = args[1].strip().lower()
        top_n = self.default_top_n
        if len(args) >= 3:
            try:
                top_n = max(1, int(args[2]))
            except ValueError:
                await update.effective_message.reply_text("top_n must be an integer.")
                return

        await self._send_ranked_papers(update, context, category, ranking, top_n=top_n)

    async def callback_router(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Route inline keyboard callbacks for category and ranking selection."""
        query = update.callback_query
        if query is None:
            return

        await query.answer()
        data = query.data or ""

        if data.startswith(CATEGORY_CALLBACK_PREFIX):
            category = data.replace(CATEGORY_CALLBACK_PREFIX, "", 1)
            context.user_data["selected_category"] = category
            keyboard = [
                [InlineKeyboardButton(rank.title(), callback_data=f"{RANKING_CALLBACK_PREFIX}{rank}")]
                for rank in sorted(SUPPORTED_RANKINGS)
            ]
            await query.edit_message_text(
                text=f"Category: {category}\nChoose ranking:",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
            return

        if data.startswith(RANKING_CALLBACK_PREFIX):
            ranking = data.replace(RANKING_CALLBACK_PREFIX, "", 1)
            category = context.user_data.get("selected_category")
            if not category:
                await query.edit_message_text("Please choose category first using /menu")
                return

            await query.edit_message_text(f"Fetching papers for {category} with {ranking} ranking...")
            await self._send_ranked_papers(update, context, category, ranking, top_n=self.default_top_n)

    async def _send_ranked_papers(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        category: str,
        ranking: str,
        top_n: int,
    ) -> None:
        """Fetch, rank, summarize and send papers to chat."""
        message = update.effective_message
        if message is None:
            return

        if ranking not in SUPPORTED_RANKINGS:
            await message.reply_text(f"Invalid ranking. Choose one of: {', '.join(sorted(SUPPORTED_RANKINGS))}")
            return

        try:
            papers = self.arxiv_service.fetch_papers(category=category, max_results=self.arxiv_max_results)
        except Exception as exc:
            logger.exception("arXiv fetch failed")
            await message.reply_text(f"Failed to fetch papers from arXiv: {exc}")
            return

        if not papers:
            await message.reply_text("No papers found for this category.")
            return

        try:
            top_papers = self.ranking_service.rank(papers=papers, strategy=ranking, top_n=top_n)
        except Exception as exc:
            logger.exception("Ranking failed")
            await message.reply_text(f"Failed to rank papers: {exc}")
            return

        await message.reply_text(
            f"Found {len(papers)} papers in {category}. Sending top {len(top_papers)} ({ranking})."
        )

        for paper in top_papers:
            summary = self.summarizer_service.summarize(paper)
            published = paper.published.astimezone(timezone.utc).strftime("%Y-%m-%d")
            text = (
                f"📄 {paper.title}\n"
                f"🧠 {summary}\n"
                f"👨 {paper.authors_text}\n"
                f"📅 {published}\n"
                f"🔗 {paper.link}"
            )
            try:
                await message.reply_text(text)
            except Exception:
                logger.exception("Failed to send Telegram message for paper: %s", paper.title)
                await message.reply_text("Failed to send one of the paper messages due to Telegram error.")

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Global telegram error handler."""
        logger.exception("Unhandled Telegram error", exc_info=context.error)
