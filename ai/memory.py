"""Rolling transcript context and deduplicated technical glossary memory."""

from __future__ import annotations

import re
import unicodedata
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List


def normalize_term(term: str) -> str:
    """Normalize term for case-insensitive, accent-insensitive deduplication."""
    cleaned = unicodedata.normalize("NFKD", term.strip().lower())
    cleaned = "".join(ch for ch in cleaned if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned).strip()
    return cleaned


@dataclass
class TermExplanation:
    term: str
    category: str
    summary: str
    context: str


class MeetingMemory:
    """Maintains recent transcript lines and avoids explaining the same term twice."""

    def __init__(self, max_transcript_lines: int = 12) -> None:
        self._transcript_lines: Deque[str] = deque(maxlen=max_transcript_lines)
        self._seen_terms: Dict[str, TermExplanation] = {}

    def add_transcript(self, text: str) -> None:
        cleaned = text.strip()
        if cleaned:
            self._transcript_lines.append(cleaned)

    def get_recent_context(self) -> str:
        return "\n".join(self._transcript_lines)

    def get_seen_term_names(self) -> List[str]:
        return [item.term for item in self._seen_terms.values()]

    def filter_and_remember(
        self, candidates: List[TermExplanation]
    ) -> List[TermExplanation]:
        """Keep only terms not yet explained and record them."""
        new_terms: List[TermExplanation] = []
        for item in candidates:
            key = normalize_term(item.term)
            if not key or key in self._seen_terms:
                continue
            self._seen_terms[key] = item
            new_terms.append(item)
        return new_terms

    def clear(self) -> None:
        self._transcript_lines.clear()
        self._seen_terms.clear()
