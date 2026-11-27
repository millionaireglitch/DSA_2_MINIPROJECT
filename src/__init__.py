"""Case Study No. 12: Spelling Suggestion Ranker package."""

from src.edit_distance import (
    OperationStats,
    levenshtein_banded_dp,
    levenshtein_full_dp,
    levenshtein_full_dp_matrix,
    osa_banded_dp,
    osa_full_dp,
)
from src.ranker import (
    APPROACHES,
    CampusDictionary,
    DictionaryEntry,
    Suggestion,
    normalize_name,
    rank_suggestions,
)

__all__ = [
    "APPROACHES",
    "CampusDictionary",
    "DictionaryEntry",
    "OperationStats",
    "Suggestion",
    "levenshtein_banded_dp",
    "levenshtein_full_dp",
    "levenshtein_full_dp_matrix",
    "normalize_name",
    "osa_banded_dp",
    "osa_full_dp",
    "rank_suggestions",
]
