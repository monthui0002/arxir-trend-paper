"""Ranking strategies for arXiv papers."""

from __future__ import annotations

import math
from datetime import datetime, timezone

from models.paper import Paper

NOVELTY_KEYWORDS = {
    "agentic",
    "multimodal",
    "retrieval",
    "alignment",
    "benchmark",
    "reasoning",
    "diffusion",
    "foundation",
    "graph",
    "rlhf",
}

POPULARITY_KEYWORDS = {
    "llm": 1.0,
    "large language": 1.0,
    "transformer": 0.8,
    "multimodal": 0.9,
    "diffusion": 0.8,
    "vision": 0.6,
    "agent": 0.9,
    "reasoning": 0.7,
    "benchmark": 0.5,
    "open-source": 0.6,
}


class RankingService:
    """Applies ranking methods and returns top papers."""

    def rank(self, papers: list[Paper], strategy: str, top_n: int = 5) -> list[Paper]:
        """Rank papers based on strategy and return top_n items."""
        if not papers:
            return []

        strategy = strategy.lower().strip()
        if strategy == "latest":
            ranked = sorted(papers, key=lambda p: p.published, reverse=True)
        elif strategy == "impact":
            ranked = self._rank_by_impact(papers)
        elif strategy == "popularity":
            ranked = self._rank_by_popularity(papers)
        elif strategy == "hybrid":
            ranked = self._rank_hybrid(papers)
        else:
            raise ValueError(f"Unsupported ranking strategy: {strategy}")

        return ranked[: max(1, top_n)]

    def _rank_by_impact(self, papers: list[Paper]) -> list[Paper]:
        for paper in papers:
            abstract_words = len(paper.abstract.split())
            abstract_score = min(abstract_words / 350.0, 1.0)
            author_score = min(len(paper.authors) / 8.0, 1.0)
            novelty_score = self._keyword_novelty_score(f"{paper.title} {paper.abstract}")
            paper.scores["impact"] = round(
                0.45 * abstract_score + 0.30 * author_score + 0.25 * novelty_score,
                4,
            )
        return sorted(papers, key=lambda p: p.scores.get("impact", 0.0), reverse=True)

    def _rank_by_popularity(self, papers: list[Paper]) -> list[Paper]:
        for paper in papers:
            title = paper.title.lower()
            keyword_score = sum(weight for keyword, weight in POPULARITY_KEYWORDS.items() if keyword in title)
            keyword_score = min(keyword_score / 2.5, 1.0)
            authors_score = min(math.log2(len(paper.authors) + 1) / 3.0, 1.0)
            paper.scores["popularity"] = round(0.7 * keyword_score + 0.3 * authors_score, 4)
        return sorted(papers, key=lambda p: p.scores.get("popularity", 0.0), reverse=True)

    def _rank_hybrid(self, papers: list[Paper]) -> list[Paper]:
        self._rank_by_impact(papers)
        self._rank_by_popularity(papers)

        now = datetime.now(timezone.utc)
        for paper in papers:
            age_days = max((now - paper.published.replace(tzinfo=timezone.utc)).days, 0)
            recency_score = max(1.0 - (age_days / 30.0), 0.0)
            paper.scores["hybrid"] = round(
                0.4 * paper.scores.get("impact", 0.0)
                + 0.35 * paper.scores.get("popularity", 0.0)
                + 0.25 * recency_score,
                4,
            )

        return sorted(papers, key=lambda p: p.scores.get("hybrid", 0.0), reverse=True)

    @staticmethod
    def _keyword_novelty_score(text: str) -> float:
        lowered = text.lower()
        count = sum(1 for keyword in NOVELTY_KEYWORDS if keyword in lowered)
        return min(count / 4.0, 1.0)
