"""Candidate dictionary data structures and spelling suggestion ranker.

Supports five comparable retrieval & ranking strategies:
1. full_dp           -- Full Levenshtein DP over every dictionary entry.
2. length_filter_dp  -- Length-difference pruning + full Levenshtein DP.
3. banded_dp         -- Length-difference pruning + diagonal-banded Levenshtein DP.
4. bucket_banded_dp  -- Length-bucketed index + banded Levenshtein DP.
5. bucket_banded_osa -- Length-bucketed index + banded Optimal String Alignment DP.
"""

from __future__ import annotations

import heapq
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from src.edit_distance import (
    OperationStats,
    levenshtein_banded_dp,
    levenshtein_full_dp,
    osa_banded_dp,
)

APPROACHES = (
    "full_dp",
    "length_filter_dp",
    "banded_dp",
    "bucket_banded_dp",
    "bucket_banded_osa",
)


def normalize_name(text: str) -> str:
    """Normalize a campus directory name for canonical comparison.

    Collapses consecutive whitespace into a single ASCII space and lowercases.
    """
    return " ".join(text.strip().split()).lower()


@dataclass(frozen=True)
class DictionaryEntry:
    """A single normalized entry in the campus directory."""

    display_name: str
    normalized: str
    length: int
    frequency: int = 1


@dataclass(frozen=True)
class Suggestion:
    """A ranked spelling suggestion returned for a query."""

    display_name: str
    normalized: str
    distance: int
    frequency: int
    length_diff: int


class CampusDictionary:
    """Indexed campus name dictionary supporting flat scans and length buckets."""

    def __init__(
        self,
        entries: Sequence[DictionaryEntry],
        deduplicate: bool = True,
    ) -> None:
        if deduplicate:
            merged: Dict[str, DictionaryEntry] = {}
            for entry in entries:
                if not entry.normalized:
                    continue
                existing = merged.get(entry.normalized)
                if existing is None:
                    merged[entry.normalized] = entry
                else:
                    merged[entry.normalized] = DictionaryEntry(
                        display_name=(
                            existing.display_name
                            if existing.frequency >= entry.frequency
                            else entry.display_name
                        ),
                        normalized=entry.normalized,
                        length=entry.length,
                        frequency=existing.frequency + entry.frequency,
                    )
            self.entries: List[DictionaryEntry] = list(merged.values())
        else:
            self.entries = [e for e in entries if e.normalized]

        self.buckets: Dict[int, List[DictionaryEntry]] = defaultdict(list)
        for entry in self.entries:
            self.buckets[entry.length].append(entry)

        self.min_length: int = min((e.length for e in self.entries), default=0)
        self.max_length: int = max((e.length for e in self.entries), default=0)

    @classmethod
    def from_names(
        cls,
        names: Iterable[str | Tuple[str, int]],
        deduplicate: bool = True,
    ) -> "CampusDictionary":
        """Build a CampusDictionary from raw names or (name, frequency) tuples."""
        entries: List[DictionaryEntry] = []
        for item in names:
            if isinstance(item, tuple):
                raw_name, freq = item
            else:
                raw_name, freq = item, 1
            norm = normalize_name(raw_name)
            if not norm:
                continue
            entries.append(
                DictionaryEntry(
                    display_name=" ".join(raw_name.strip().split()),
                    normalized=norm,
                    length=len(norm),
                    frequency=max(1, int(freq)),
                )
            )
        return cls(entries, deduplicate=deduplicate)

    def __len__(self) -> int:
        return len(self.entries)


def _rank_key(
    query: str,
    entry: DictionaryEntry,
    distance: int,
    use_frequency: bool,
) -> Tuple[int, int, int, int, str]:
    """Deterministic ranking key for sorting/selecting top-r candidates."""
    first_mismatch = 0 if (query and entry.normalized and query[0] == entry.normalized[0]) else 1
    freq_key = -entry.frequency if use_frequency else 0
    return (
        distance,
        freq_key,
        first_mismatch,
        abs(len(query) - entry.length),
        entry.normalized,
    )


def _append_match(
    matches: List[Tuple[Tuple[int, int, int, int, str], Suggestion]],
    query: str,
    q_len: int,
    entry: DictionaryEntry,
    dist: int,
    use_frequency: bool,
) -> None:
    """Append a candidate match with its deterministic ranking key."""
    matches.append(
        (
            _rank_key(query, entry, dist, use_frequency),
            Suggestion(
                display_name=entry.display_name,
                normalized=entry.normalized,
                distance=dist,
                frequency=entry.frequency,
                length_diff=abs(q_len - entry.length),
            ),
        )
    )


def rank_suggestions(
    query: str,
    dictionary: CampusDictionary,
    *,
    approach: str = "bucket_banded_osa",
    max_dist: int = 2,
    top_k: int = 5,
    use_frequency: bool = True,
    stats: Optional[OperationStats] = None,
) -> List[Suggestion]:
    """Return up to top_k ranked spelling suggestions within edit distance <= max_dist."""
    if approach not in APPROACHES:
        raise ValueError(f"Unknown approach {approach!r}; expected one of {APPROACHES}")
    if top_k <= 0 or max_dist < 0 or len(dictionary) == 0:
        return []

    q = normalize_name(query)
    if not q:
        return []

    q_len = len(q)
    matches: List[Tuple[Tuple[int, int, int, int, str], Suggestion]] = []

    if approach == "full_dp":
        for entry in dictionary.entries:
            dist = levenshtein_full_dp(q, entry.normalized, stats=stats)
            if dist <= max_dist:
                _append_match(matches, q, q_len, entry, dist, use_frequency)

    elif approach == "length_filter_dp":
        for entry in dictionary.entries:
            if abs(q_len - entry.length) > max_dist:
                if stats is not None:
                    stats.length_pruned += 1
                continue
            dist = levenshtein_full_dp(q, entry.normalized, stats=stats)
            if dist <= max_dist:
                _append_match(matches, q, q_len, entry, dist, use_frequency)

    elif approach == "banded_dp":
        for entry in dictionary.entries:
            dist = levenshtein_banded_dp(q, entry.normalized, max_dist, stats=stats)
            if dist is not None:
                _append_match(matches, q, q_len, entry, dist, use_frequency)

    elif approach in ("bucket_banded_dp", "bucket_banded_osa"):
        lo_len = max(1, q_len - max_dist)
        hi_len = q_len + max_dist
        dist_fn = levenshtein_banded_dp if approach == "bucket_banded_dp" else osa_banded_dp
        buckets = dictionary.buckets
        for length in range(lo_len, hi_len + 1):
            bucket = buckets.get(length)
            if not bucket:
                continue
            for entry in bucket:
                dist = dist_fn(q, entry.normalized, max_dist, stats=stats)
                if dist is not None:
                    _append_match(matches, q, q_len, entry, dist, use_frequency)

    if len(matches) <= top_k:
        matches.sort(key=lambda item: item[0])
        return [item[1] for item in matches]

    return [item[1] for item in heapq.nsmallest(top_k, matches, key=lambda item: item[0])]
