"""Simple heuristics to reason about confidence and behaviour."""
from __future__ import annotations

from typing import Iterable, Sequence, Tuple


def confidence_from_scores(scores: Sequence[float]) -> float:
    if not scores:
        return 0.0
    top = scores[0]
    tail = scores[1:]
    avg_tail = sum(tail) / len(tail) if tail else 0.0
    raw = top - avg_tail
    return max(0.0, min(1.0, raw))


def should_search_web(confidence: float, threshold: float = 0.35) -> bool:
    return confidence < threshold


def diversify_sources(sources: Iterable[Tuple[str, float]], min_distance: float = 0.1) -> Iterable[Tuple[str, float]]:
    seen = set()
    for source_id, score in sources:
        domain = source_id.split("//")[-1].split("/")[0]
        if domain in seen:
            continue
        seen.add(domain)
        yield (source_id, score)
