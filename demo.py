"""Runnable demo for Case Study No. 12: Spelling Suggestion Ranker."""

from __future__ import annotations

import argparse
import time

from src.datasets import CURATED_CAMPUS_ENTRIES, generate_campus_directory
from src.edit_distance import OperationStats
from src.ranker import APPROACHES, CampusDictionary, rank_suggestions


def show_curated_examples() -> None:
    d = CampusDictionary.from_names(CURATED_CAMPUS_ENTRIES)
    print(f"=== 1. Curated Campus Directory Demo (N={len(d)}) ===")
    samples = [
        ("micheal johnson", 1),
        ("snhea shrama", 2),
        ("jon smith", 1),
        ("katherine lee", 1),
        ("katreena lee", 2),
    ]
    for query, k in samples:
        lev = rank_suggestions(query, d, approach="bucket_banded_dp", max_dist=k, top_k=3)
        osa = rank_suggestions(query, d, approach="bucket_banded_osa", max_dist=k, top_k=3)
        print(f"\nQuery: {query!r} (max_dist={k})")
        print("  Levenshtein:", [(s.display_name, f"d={s.distance}", f"freq={s.frequency}") for s in lev])
        print("  OSA (swaps):", [(s.display_name, f"d={s.distance}", f"freq={s.frequency}") for s in osa])


def show_speed_comparison(n: int = 5000, k: int = 2) -> None:
    d = generate_campus_directory(n, seed=42)
    query = "micheal johnson"
    print(f"\n=== 2. Strategy Comparison on N={len(d):,} Entries (query={query!r}, k={k}) ===")
    print(f"{'Approach':<20} {'Time (ms)':>10} {'DP Calls':>10} {'DP Cells':>12} {'Top Match'}")
    print("-" * 74)
    for app in APPROACHES:
        stats = OperationStats()
        t0 = time.perf_counter()
        res = rank_suggestions(query, d, approach=app, max_dist=k, top_k=3, stats=stats)
        ms = (time.perf_counter() - t0) * 1000.0
        top = f"{res[0].display_name} (d={res[0].distance})" if res else "[]"
        print(f"{app:<20} {ms:>10.2f} {stats.dp_calls:>10} {stats.dp_cells_evaluated:>12,} {top}")


def interactive_loop(n: int, k: int) -> None:
    d = generate_campus_directory(n, seed=42)
    print(f"\nInteractive Campus Directory Search (N={len(d):,}, k={k}, type 'quit' to exit)")
    while True:
        try:
            q = input("Search name> ").strip()
        except EOFError:
            break
        if not q or q.lower() in ("quit", "exit"):
            break
        t0 = time.perf_counter()
        res = rank_suggestions(q, d, approach="bucket_banded_osa", max_dist=k, top_k=5)
        ms = (time.perf_counter() - t0) * 1000.0
        if not res:
            print(f"  No matches within edit distance {k} ({ms:.2f} ms)")
        else:
            for idx, s in enumerate(res, 1):
                print(f"  {idx}. {s.display_name}  (dist={s.distance}, freq={s.frequency})")
            print(f"  [{ms:.2f} ms]")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Case Study No. 12 Spelling Ranker demo.")
    parser.add_argument("--interactive", action="store_true", help="Start interactive search prompt.")
    parser.add_argument("--size", type=int, default=5000, help="Dictionary size for speed comparison.")
    parser.add_argument("--k", type=int, default=2, help="Edit distance threshold k.")
    args = parser.parse_args()

    show_curated_examples()
    show_speed_comparison(n=args.size, k=args.k)
    if args.interactive:
        interactive_loop(n=args.size, k=args.k)


if __name__ == "__main__":
    main()
