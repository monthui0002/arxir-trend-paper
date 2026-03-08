"""Service to query arXiv papers with optional caching."""

from __future__ import annotations

import logging

import arxiv

from models.paper import Paper
from services.cache_service import CacheBackend, dumps_json, loads_json

logger = logging.getLogger(__name__)


class ArxivService:
    """Fetches paper metadata from arXiv API."""

    def __init__(self, cache: CacheBackend, cache_ttl_seconds: int = 1800) -> None:
        self.cache = cache
        self.cache_ttl_seconds = cache_ttl_seconds

    def fetch_papers(self, category: str, max_results: int = 50) -> list[Paper]:
        """Fetch papers by category from arXiv and return parsed models."""
        if max_results < 50:
            max_results = 50

        cache_key = f"arxiv:{category}:{max_results}"
        cached = self.cache.get(cache_key)
        if cached:
            logger.info("Cache hit for %s", cache_key)
            payload = loads_json(cached)
            return [Paper.from_dict(item) for item in payload]

        try:
            logger.info("Querying arXiv category=%s max_results=%s", category, max_results)
            search = arxiv.Search(
                query=f"cat:{category}",
                max_results=max_results,
                sort_by=arxiv.SortCriterion.SubmittedDate,
            )
            results = list(search.results())
        except Exception as exc:
            logger.exception("Failed to query arXiv")
            raise RuntimeError(f"arXiv API request failed: {exc}") from exc

        papers = [
            Paper(
                title=result.title.strip().replace("\n", " "),
                authors=[author.name for author in result.authors],
                abstract=result.summary.strip().replace("\n", " "),
                published=result.published,
                link=result.entry_id,
            )
            for result in results
        ]

        try:
            self.cache.set(
                cache_key,
                dumps_json([paper.to_dict() for paper in papers]),
                ttl_seconds=self.cache_ttl_seconds,
            )
        except Exception:
            logger.exception("Failed to write papers to cache")

        return papers
