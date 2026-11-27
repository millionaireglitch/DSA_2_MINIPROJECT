"""Qualitative probes for metric limitations, tie-breaking, and failure modes."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.datasets import CURATED_CAMPUS_ENTRIES
from src.edit_distance import levenshtein_full_dp, osa_full_dp
from src.ranker import CampusDictionary, rank_suggestions


def run_probes() -> None:
    d = CampusDictionary.from_names(CURATED_CAMPUS_ENTRIES)

    probes = [
        ("Adjacent transposition (1 swap)", "micheal johnson", "michael johnson", 1),
        ("Double transposition", "snhea shrama", "sneha sharma", 2),
        ("Phonetic / vowel-cluster typo", "katreena lee", "katherine lee", 2),
        ("Keyboard-adjacent multi-char typo", "sbehq shatmq", "sneha sharma", 2),
        ("Token order swap (Last First)", "sharma sneha", "sneha sharma", 2),
        ("Nickname / abbreviation", "mike johnson", "michael johnson", 2),
        ("Tie-breaking with frequency", "jon smith", "john smith / joan smith", 1),
    ]

    print("=== Qualitative Probes on Curated Campus Directory (N=20) ===")
    for label, query, expected, k in probes:
        lev = rank_suggestions(query, d, approach="bucket_banded_dp", max_dist=k, top_k=3)
        osa = rank_suggestions(query, d, approach="bucket_banded_osa", max_dist=k, top_k=3)
        lev_str = [(s.display_name, s.distance, s.frequency) for s in lev]
        osa_str = [(s.display_name, s.distance, s.frequency) for s in osa]
        print(f"\n[{label}] query={query!r}, expected={expected!r}, k={k}")
        print(f"  Levenshtein: {lev_str}")
        print(f"  OSA:         {osa_str}")

    # Direct distance breakdown for phonetic/token swap
    print("\n=== Exact Distances for Uncaptured Mistakes ===")
    pairs = [
        ("katreena lee", "katherine lee"),
        ("sharma sneha", "sneha sharma"),
        ("mike johnson", "michael johnson"),
        ("phineas", "fineas"),
    ]
    for a, b in pairs:
        print(f"  {a!r} <-> {b!r}: Lev={levenshtein_full_dp(a, b)}, OSA={osa_full_dp(a, b)}")


if __name__ == "__main__":
    run_probes()
