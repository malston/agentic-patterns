"""Three ways to pick the sources a run reads.

TopK suits an open corpus. ClosedSet suits a fixed bundle where every item
must be read, because a top-k search can drop the one item that matters.
TimeWindow suits logs and events.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from agentic_patterns.core.contracts import Source


def _words(text: str) -> set[str]:
    return {w.strip(".,;:!?()\"'").lower() for w in text.split() if len(w) > 2}


@dataclass
class TopK:
    """Keyword overlap stand-in for a vector store. Replace with a real one."""

    corpus: list[Source]
    k: int = 4

    def select(self, query: str) -> list[Source]:
        q = _words(query)
        scored = [(len(q & _words(s.text)), s) for s in self.corpus]
        scored = [x for x in scored if x[0] > 0]
        scored.sort(key=lambda x: (-x[0], x[1].id))
        return [s for _, s in scored[: self.k]]


@dataclass
class ClosedSet:
    corpus: list[Source]

    def select(self, query: str = "") -> list[Source]:
        return list(self.corpus)


@dataclass
class TimeWindow:
    corpus: list[Source]
    start: datetime
    end: datetime

    def select(self, query: str = "") -> list[Source]:
        start, end = _utc(self.start), _utc(self.end)
        hits = [s for s in self.corpus if s.timestamp and start <= _utc(s.timestamp) <= end]
        return sorted(hits, key=lambda s: _utc(s.timestamp))


def _utc(t: datetime) -> datetime:
    """Compare in UTC. A time with no timezone is taken as UTC, so a request
    parsed from JSON ("...Z") and naive log times can be compared."""
    return t.replace(tzinfo=UTC) if t.tzinfo is None else t.astimezone(UTC)
