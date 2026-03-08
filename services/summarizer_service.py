"""LLM summarizer service for arXiv papers."""

from __future__ import annotations

import logging

from openai import OpenAI

from models.paper import Paper

logger = logging.getLogger(__name__)


class SummarizerService:
    """Uses OpenAI API to create concise developer-oriented summaries."""

    def __init__(self, api_key: str, model: str) -> None:
        self.client = OpenAI(api_key=api_key) if api_key else None
        self.model = model

    def summarize(self, paper: Paper) -> str:
        """Generate a two-sentence summary for software engineers."""
        if self.client is None:
            return self._fallback_summary(paper)

        prompt = (
            "Summarize this research paper for software engineers in 2 concise sentences. "
            "Focus on practical relevance and key technical contribution.\n\n"
            f"Title: {paper.title}\n"
            f"Abstract: {paper.abstract}"
        )

        try:
            response = self.client.responses.create(
                model=self.model,
                input=prompt,
                temperature=0.2,
                max_output_tokens=120,
            )
            summary = response.output_text.strip()
            return summary or self._fallback_summary(paper)
        except Exception:
            logger.exception("OpenAI summarization failed for paper: %s", paper.title)
            return self._fallback_summary(paper)

    @staticmethod
    def _fallback_summary(paper: Paper) -> str:
        words = paper.abstract.split()
        snippet = " ".join(words[:45]).strip()
        return f"{snippet}..."
