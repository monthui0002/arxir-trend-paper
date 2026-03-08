"""Data model for arXiv papers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime


@dataclass(slots=True)
class Paper:
    """Represents a paper fetched from arXiv."""

    title: str
    authors: list[str]
    abstract: str
    published: datetime
    link: str
    scores: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Serialize for cache storage."""
        data = asdict(self)
        data["published"] = self.published.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Paper":
        """Deserialize from cache storage."""
        payload = dict(data)
        payload["published"] = datetime.fromisoformat(payload["published"])
        return cls(**payload)

    @property
    def authors_text(self) -> str:
        """Short author list for display."""
        if len(self.authors) <= 6:
            return ", ".join(self.authors)
        return ", ".join(self.authors[:6]) + f" (+{len(self.authors) - 6} more)"
