"""Reproducible validation and property test suite for Case Study No. 12."""

from __future__ import annotations

import random
import unittest

from src.datasets import CURATED_CAMPUS_ENTRIES, generate_campus_directory
from src.edit_distance import (
    OperationStats,
    levenshtein_banded_dp,
    levenshtein_full_dp,
    levenshtein_full_dp_matrix,
    osa_banded_dp,
    osa_full_dp,
)
from src.ranker import CampusDictionary, rank_suggestions


class HandWorkedEditDistanceTests(unittest.TestCase):
    """Verify exact distances and DP tables on hand-worked textbook and campus examples."""

    def test_hand_worked_kitten_sitting_matrix(self) -> None:
        dp = levenshtein_full_dp_matrix("kitten", "sitting")
        expected_matrix = [
            [0, 1, 2, 3, 4, 5, 6, 7],  # ""
            [1, 1, 2, 3, 4, 5, 6, 7],  # "k"
            [2, 2, 1, 2, 3, 4, 5, 6],  # "ki"
            [3, 3, 2, 1, 2, 3, 4, 5],  # "kit"
            [4, 4, 3, 2, 1, 2, 3, 4],  # "kitt"
            [5, 5, 4, 3, 2, 2, 3, 4],  # "kitte"
            [6, 6, 5, 4, 3, 3, 2, 3],  # "kitten"
        ]
        self.assertEqual(dp, expected_matrix)
        self.assertEqual(dp[6][7], 3)
        self.assertEqual(levenshtein_full_dp("kitten", "sitting"), 3)

    def test_hand_worked_standard_pairs(self) -> None:
        cases = [
            ("", "", 0),
            ("", "sneha", 5),
            ("sneha", "", 5),
            ("saturday", "sunday", 3),
            ("flaw", "lawn", 2),
            ("jon", "john", 1),
            ("sara", "sarah", 1),
            ("katherine", "catherine", 1),
            ("abcdef", "uvwxyz", 6),
        ]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(levenshtein_full_dp(a, b), expected)
                self.assertEqual(levenshtein_full_dp(b, a), expected)

    def test_transposition_levenshtein_vs_osa(self) -> None:
        # Adjacent swap 'ab' -> 'ba' costs 2 in Levenshtein, 1 in OSA.
        self.assertEqual(levenshtein_full_dp("ab", "ba"), 2)
        self.assertEqual(osa_full_dp("ab", "ba"), 1)

        # Campus name transposition: 'micheal' -> 'michael' (swap ea <-> ae)
        self.assertEqual(levenshtein_full_dp("micheal", "michael"), 2)
        self.assertEqual(osa_full_dp("micheal", "michael"), 1)

        # Two non-overlapping transpositions: 'snhea shrama' -> 'sneha sharma'
        self.assertEqual(levenshtein_full_dp("snhea shrama", "sneha sharma"), 4)
        self.assertEqual(osa_full_dp("snhea shrama", "sneha sharma"), 2)

    def test_osa_triangle_inequality_adversarial_case(self) -> None:
        # Classic adversarial example: OSA forbids editing the same substring twice.
        # True Damerau-Levenshtein("ca", "abc") = 2, whereas OSA("ca", "abc") = 3.
        self.assertEqual(osa_full_dp("ca", "abc"), 3)
        self.assertEqual(osa_banded_dp("ca", "abc", 2), None)
        self.assertEqual(osa_banded_dp("ca", "abc", 3), 3)


class DifferentialBandedEquivalenceTests(unittest.TestCase):
    """Verify banded thresholded DP matches full DP exhaustively across random/dense inputs."""

    def test_levenshtein_banded_matches_full_exhaustively(self) -> None:
        rng = random.Random(2026)
        alphabet = "abc"  # Small alphabet maximizes overlapping optimal paths.
        for _ in range(2500):
            m = rng.randint(0, 18)
            n = rng.randint(0, 18)
            a = "".join(rng.choice(alphabet) for _ in range(m))
            b = "".join(rng.choice(alphabet) for _ in range(n))
            exact = levenshtein_full_dp(a, b)
            for k in (0, 1, 2, 3, 5):
                banded = levenshtein_banded_dp(a, b, k)
                expected = exact if exact <= k else None
                self.assertEqual(
                    banded,
                    expected,
                    f"Mismatch for a={a!r}, b={b!r}, k={k}: banded={banded}, exact={exact}",
                )

    def test_osa_banded_matches_full_exhaustively(self) -> None:
        rng = random.Random(2027)
        alphabet = "abcd"
        for _ in range(2500):
            m = rng.randint(0, 18)
            n = rng.randint(0, 18)
            a = "".join(rng.choice(alphabet) for _ in range(m))
            b = "".join(rng.choice(alphabet) for _ in range(n))
            exact = osa_full_dp(a, b)
            for k in (0, 1, 2, 3, 5):
                banded = osa_banded_dp(a, b, k)
                expected = exact if exact <= k else None
                self.assertEqual(
                    banded,
                    expected,
                    f"OSA mismatch for a={a!r}, b={b!r}, k={k}: banded={banded}, exact={exact}",
                )

    def test_negative_threshold_and_long_strings(self) -> None:
        self.assertIsNone(levenshtein_banded_dp("abc", "abc", -1))
        self.assertIsNone(osa_banded_dp("abc", "abc", -1))

        long_a = "siddharth " * 15  # 150 chars
        long_b = long_a[:40] + "x" + long_a[41:110] + long_a[111:]  # 1 sub + 1 del = 2 edits
        self.assertEqual(levenshtein_full_dp(long_a, long_b), 2)
        self.assertEqual(levenshtein_banded_dp(long_a, long_b, 2), 2)
        self.assertIsNone(levenshtein_banded_dp(long_a, long_b, 1))
        self.assertEqual(osa_banded_dp(long_a, long_b, 2), 2)


class RankerAndBoundaryTests(unittest.TestCase):
    """Validate dictionary handling, tie-breaking, equivalence across approaches, and edge cases."""

    def setUp(self) -> None:
        self.curated = CampusDictionary.from_names(CURATED_CAMPUS_ENTRIES)

    def test_empty_inputs_and_unreachable_threshold(self) -> None:
        empty_dict = CampusDictionary.from_names([])
        self.assertEqual(rank_suggestions("sneha", empty_dict), [])
        self.assertEqual(rank_suggestions("", self.curated), [])
        self.assertEqual(rank_suggestions("   ", self.curated), [])
        self.assertEqual(rank_suggestions("sneha", self.curated, top_k=0), [])
        self.assertEqual(rank_suggestions("zzzzzzzzzz", self.curated, max_dist=2), [])

    def test_duplicate_merging(self) -> None:
        dup_dict = CampusDictionary.from_names(
            [("John Smith", 10), ("  john   smith ", 25), ("Joan Smith", 15)],
            deduplicate=True,
        )
        self.assertEqual(len(dup_dict), 2)
        res = rank_suggestions("john smith", dup_dict, max_dist=1)
        self.assertEqual(res[0].normalized, "john smith")
        self.assertEqual(res[0].frequency, 35)

    def test_tie_breaking_policy(self) -> None:
        # Query "jon" is distance 1 from both "john" (freq 200) and "joan" (freq 30).
        tie_dict = CampusDictionary.from_names([("Joan", 30), ("John", 200), ("Jone", 30)])
        with_freq = rank_suggestions("jon", tie_dict, max_dist=1, use_frequency=True)
        self.assertEqual([s.normalized for s in with_freq], ["john", "joan", "jone"])

        # Without frequency, ties at same distance/first-char/len-diff fall back lexicographically.
        no_freq = rank_suggestions("jon", tie_dict, max_dist=1, use_frequency=False)
        self.assertEqual([s.normalized for s in no_freq], ["joan", "john", "jone"])

    def test_levenshtein_approaches_produce_identical_rankings(self) -> None:
        synth = generate_campus_directory(500, seed=7)
        queries = ["sneha shrama", "micheal johnson", "sara kahn", "jon smth", "aarv patl"]
        lev_approaches = ("full_dp", "length_filter_dp", "banded_dp", "bucket_banded_dp")
        for q in queries:
            for k in (1, 2, 3):
                baseline = rank_suggestions(q, synth, approach="full_dp", max_dist=k, top_k=5)
                for app in lev_approaches[1:]:
                    got = rank_suggestions(q, synth, approach=app, max_dist=k, top_k=5)
                    self.assertEqual(got, baseline, f"Mismatch for q={q!r}, k={k}, app={app}")

    def test_osa_rescues_multi_transposition_at_tight_threshold(self) -> None:
        # "snhea shrama" has Levenshtein distance 4 to "sneha sharma", so max_dist=2 misses it
        # under ordinary Levenshtein, whereas OSA finds it at distance 2.
        lev_res = rank_suggestions(
            "snhea shrama", self.curated, approach="bucket_banded_dp", max_dist=2, top_k=3
        )
        osa_res = rank_suggestions(
            "snhea shrama", self.curated, approach="bucket_banded_osa", max_dist=2, top_k=3
        )
        self.assertEqual(lev_res, [])
        self.assertEqual(osa_res[0].normalized, "sneha sharma")
        self.assertEqual(osa_res[0].distance, 2)

    def test_operation_stats_reflect_pruning(self) -> None:
        synth = generate_campus_directory(400, seed=11)
        stats_full = OperationStats()
        stats_bucket = OperationStats()
        rank_suggestions("sneha shrama", synth, approach="full_dp", max_dist=2, stats=stats_full)
        rank_suggestions(
            "sneha shrama", synth, approach="bucket_banded_dp", max_dist=2, stats=stats_bucket
        )
        self.assertEqual(stats_full.dp_calls, len(synth))
        self.assertLess(stats_bucket.dp_calls, stats_full.dp_calls)
        self.assertLess(stats_bucket.dp_cells_evaluated, stats_full.dp_cells_evaluated)


if __name__ == "__main__":
    unittest.main(verbosity=2)
