"""Reproducible benchmark suite for Case Study No. 12: Spelling Suggestion Ranker."""

from __future__ import annotations

import csv
import json
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks.charts import (
    render_dp_band_diagram,
    render_grouped_bar_chart,
    render_line_chart,
)
from src.datasets import (
    generate_campus_directory,
    generate_misspelled_queries,
    generate_uniform_length_directory,
)
from src.edit_distance import OperationStats
from src.ranker import APPROACHES, CampusDictionary, DictionaryEntry, rank_suggestions

RESULTS_DIR = ROOT / "benchmarks" / "results"
CHARTS_DIR = ROOT / "benchmarks" / "charts"

STANDARD_QUERIES = [
    "snhea",              # len 5
    "jon smth",           # len 8
    "micheal johnson",    # len 15
    "katherine chaturvdi",# len 19
    "siddharth subramnian",# len 20
]


def _percentile(sorted_vals: Sequence[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = (len(sorted_vals) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def measure_approach(
    dictionary: CampusDictionary,
    queries: Sequence[str],
    approach: str,
    max_dist: int,
    repeats: int = 5,
) -> Dict[str, Any]:
    """Measure timing (median/IQR ms per query), exact DP operation stats, and peak query RAM."""
    # Warm-up and equivalence / stats collection pass
    stats = OperationStats()
    outputs = []
    for q in queries:
        outputs.append(
            rank_suggestions(q, dictionary, approach=approach, max_dist=max_dist, top_k=5, stats=stats)
        )

    # Timed passes (stats=None so instrumentation does not perturb timing)
    per_query_ms: List[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for q in queries:
            rank_suggestions(q, dictionary, approach=approach, max_dist=max_dist, top_k=5)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0 / len(queries)
        per_query_ms.append(elapsed_ms)

    per_query_ms.sort()
    median_ms = statistics.median(per_query_ms)
    iqr_ms = _percentile(per_query_ms, 0.75) - _percentile(per_query_ms, 0.25)

    # Peak auxiliary memory for a representative query (measured outside timing loop)
    tracemalloc.start()
    rank_suggestions(queries[-1], dictionary, approach=approach, max_dist=max_dist, top_k=5)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    n_q = len(queries)
    return {
        "median_ms": round(median_ms, 4),
        "iqr_ms": round(iqr_ms, 4),
        "min_ms": round(per_query_ms[0], 4),
        "max_ms": round(per_query_ms[-1], 4),
        "dp_calls_per_query": round(stats.dp_calls / n_q, 2),
        "dp_cells_per_query": round(stats.dp_cells_evaluated / n_q, 2),
        "length_pruned_per_query": round(stats.length_pruned / n_q, 2),
        "early_aborts_per_query": round(stats.early_aborts / n_q, 2),
        "peak_query_kb": round(peak_bytes / 1024.0, 2),
        "outputs": outputs,
    }


def experiment_1_scalability() -> List[Dict[str, Any]]:
    """Scale dictionary size N from 100 to 20,000 at k=2."""
    sizes = [100, 500, 1000, 2500, 5000, 10000, 20000]
    rows: List[Dict[str, Any]] = []

    for n in sizes:
        d = generate_campus_directory(n, seed=42)
        baseline_outputs = None
        for app in APPROACHES:
            res = measure_approach(d, STANDARD_QUERIES, app, max_dist=2, repeats=5)
            outputs = res.pop("outputs")
            if app == "full_dp":
                baseline_outputs = outputs
            elif app != "bucket_banded_osa":
                assert outputs == baseline_outputs, f"Correctness mismatch at N={n}, app={app}"
            rows.append(
                {
                    "experiment": "scalability_N",
                    "N": n,
                    "k": 2,
                    "approach": app,
                    **res,
                }
            )
    return rows


def experiment_2_threshold_sensitivity() -> List[Dict[str, Any]]:
    """Vary threshold k in {0, 1, 2, 3, 4, 5, 8} at fixed N=10,000."""
    d = generate_campus_directory(10000, seed=42)
    thresholds = [0, 1, 2, 3, 4, 5, 8]
    rows: List[Dict[str, Any]] = []

    for k in thresholds:
        baseline_outputs = None
        for app in APPROACHES:
            res = measure_approach(d, STANDARD_QUERIES, app, max_dist=k, repeats=5)
            outputs = res.pop("outputs")
            if app == "full_dp":
                baseline_outputs = outputs
            elif app != "bucket_banded_osa":
                assert outputs == baseline_outputs, f"Correctness mismatch at k={k}, app={app}"
            rows.append(
                {
                    "experiment": "threshold_k",
                    "N": 10000,
                    "k": k,
                    "approach": app,
                    **res,
                }
            )
    return rows


def experiment_3_string_length_scaling() -> List[Dict[str, Any]]:
    """Vary string length L in {5, 10, 20, 40, 80, 120} at fixed N=1,000, k=2."""
    lengths = [5, 10, 20, 40, 80, 120]
    rows: List[Dict[str, Any]] = []

    for length in lengths:
        d = generate_uniform_length_directory(1000, length=length, shared_prefix="", seed=77)
        rng = random.Random(77 + length)
        # Create 5 queries of length L: 3 near-matches (1-2 edits) and 2 random non-matches
        sample_entries = [e.normalized for e in d.entries[:3]]
        queries = []
        for s in sample_entries:
            idx = length // 2
            queries.append(s[:idx] + ("z" if s[idx] != "z" else "a") + s[idx + 1 :])
        for _ in range(2):
            queries.append("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(length)))

        for app in APPROACHES:
            res = measure_approach(d, queries, app, max_dist=2, repeats=5)
            res.pop("outputs")
            rows.append(
                {
                    "experiment": "length_scaling_L",
                    "N": 1000,
                    "L": length,
                    "k": 2,
                    "approach": app,
                    **res,
                }
            )
    return rows


def experiment_4_adversarial_workloads() -> List[Dict[str, Any]]:
    """Compare realistic vs uniform-length vs uniform+shared-prefix dictionaries at N=10,000, k=2."""
    workloads: List[Tuple[str, CampusDictionary, List[str]]] = []

    d_real = generate_campus_directory(10000, seed=42)
    workloads.append(("realistic_campus", d_real, STANDARD_QUERIES))

    d_unif = generate_uniform_length_directory(10000, length=12, shared_prefix="", seed=123)
    q_unif = [d_unif.entries[i].normalized[:6] + "x" + d_unif.entries[i].normalized[7:] for i in range(5)]
    workloads.append(("uniform_len12", d_unif, q_unif))

    d_pref = generate_uniform_length_directory(10000, length=12, shared_prefix="sharma", seed=123)
    q_pref = [d_pref.entries[i].normalized[:8] + "x" + d_pref.entries[i].normalized[9:] for i in range(5)]
    workloads.append(("uniform_prefix6", d_pref, q_pref))

    rows: List[Dict[str, Any]] = []
    for w_name, d, queries in workloads:
        for app in APPROACHES:
            res = measure_approach(d, queries, app, max_dist=2, repeats=5)
            res.pop("outputs")
            rows.append(
                {
                    "experiment": "adversarial_workloads",
                    "workload": w_name,
                    "N": 10000,
                    "k": 2,
                    "approach": app,
                    **res,
                }
            )
    return rows


def experiment_5_ranking_quality() -> List[Dict[str, Any]]:
    """Evaluate Top-1, Top-3, and MRR across misspelling categories (N=2,000, 250 queries)."""
    d = generate_campus_directory(2000, seed=42)
    cases = generate_misspelled_queries(d, per_category=50, seed=99)
    categories = ["insertion", "deletion", "substitution", "transposition", "two_edit"]

    rows: List[Dict[str, Any]] = []
    configs = [
        ("levenshtein_k1", "bucket_banded_dp", 1, True),
        ("osa_k1", "bucket_banded_osa", 1, True),
        ("levenshtein_k2", "bucket_banded_dp", 2, True),
        ("osa_k2", "bucket_banded_osa", 2, True),
        ("osa_k2_nofreq", "bucket_banded_osa", 2, False),
    ]

    for cfg_name, approach, max_dist, use_freq in configs:
        for cat in categories:
            cat_cases = [c for c in cases if c.category == cat]
            top1 = 0
            top3 = 0
            mrr_sum = 0.0
            for c in cat_cases:
                res = rank_suggestions(
                    c.query,
                    d,
                    approach=approach,
                    max_dist=max_dist,
                    top_k=5,
                    use_frequency=use_freq,
                )
                norms = [s.normalized for s in res]
                if norms and norms[0] == c.target:
                    top1 += 1
                if c.target in norms[:3]:
                    top3 += 1
                if c.target in norms:
                    rank = norms.index(c.target) + 1
                    mrr_sum += 1.0 / rank

            total = len(cat_cases)
            rows.append(
                {
                    "config": cfg_name,
                    "approach": approach,
                    "k": max_dist,
                    "use_frequency": use_freq,
                    "category": cat,
                    "queries": total,
                    "top1_pct": round(100.0 * top1 / total, 1),
                    "top3_pct": round(100.0 * top3 / total, 1),
                    "mrr": round(mrr_sum / total, 3),
                }
            )
    return rows


def measure_dictionary_memory() -> List[Dict[str, Any]]:
    """Measure dictionary build time and memory footprint at N=20,000."""
    names = [(f"Student {i}", (i % 100) + 1) for i in range(20000)]
    tracemalloc.start()
    t0 = time.perf_counter()
    d = CampusDictionary.from_names(names, deduplicate=True)
    build_ms = (time.perf_counter() - t0) * 1000.0
    curr_b, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Flat entries only (without bucket index)
    flat_entries = [
        DictionaryEntry(display_name=e.display_name, normalized=e.normalized, length=e.length, frequency=e.frequency)
        for e in d.entries
    ]
    return [
        {
            "N": len(flat_entries),
            "unique_lengths": len(d.buckets),
            "build_ms": round(build_ms, 2),
            "total_index_kb": round(curr_b / 1024.0, 1),
            "peak_build_kb": round(peak_b / 1024.0, 1),
        }
    ]


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def generate_charts(summary: Dict[str, Any]) -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    # Chart 1: Scalability across N (log-log or log-y)
    exp1 = summary["exp1_scalability"]
    ns = sorted({r["N"] for r in exp1})
    series_1: Dict[str, List[float]] = {app: [] for app in APPROACHES}
    for n in ns:
        for app in APPROACHES:
            row = next(r for r in exp1 if r["N"] == n and r["approach"] == app)
            series_1[app].append(row["median_ms"])

    (CHARTS_DIR / "chart1_scalability_n.svg").write_text(
        render_line_chart(
            title="Experiment 1: Query Latency vs. Dictionary Size N (k = 2)",
            subtitle="Median runtime per query across 5 campus queries × 5 repeats (log-y scale)",
            x_label="Dictionary Size N (entries)",
            y_label="Median Runtime (ms / query)",
            x_values=ns,
            series=series_1,
            log_x=False,
            log_y=True,
        ),
        encoding="utf-8",
    )

    # Chart 2: Threshold sensitivity k
    exp2 = summary["exp2_threshold_k"]
    ks = sorted({r["k"] for r in exp2})
    series_2: Dict[str, List[float]] = {app: [] for app in APPROACHES}
    for k in ks:
        for app in APPROACHES:
            row = next(r for r in exp2 if r["k"] == k and r["approach"] == app)
            series_2[app].append(row["median_ms"])

    (CHARTS_DIR / "chart2_threshold_k.svg").write_text(
        render_line_chart(
            title="Experiment 2: Threshold Sensitivity at N = 10,000",
            subtitle="As threshold k increases, pruning weakens and banded DP converges toward full DP",
            x_label="Edit Distance Threshold k",
            y_label="Median Runtime (ms / query)",
            x_values=ks,
            series=series_2,
            log_x=False,
            log_y=False,
        ),
        encoding="utf-8",
    )

    # Chart 3: String length scaling (DP cells evaluated)
    exp3 = summary["exp3_length_scaling"]
    ls = sorted({r["L"] for r in exp3})
    series_3: Dict[str, List[float]] = {app: [] for app in APPROACHES}
    for length in ls:
        for app in APPROACHES:
            row = next(r for r in exp3 if r["L"] == length and r["approach"] == app)
            series_3[app].append(row["dp_cells_per_query"] / 1000.0)

    (CHARTS_DIR / "chart3_length_scaling.svg").write_text(
        render_line_chart(
            title="Experiment 3: DP Cells Evaluated vs. String Length L (N = 1,000, k = 2)",
            subtitle="Full DP grows quadratically O(L²) while banded DP grows at most linearly O(k·L)",
            x_label="String Length L (characters)",
            y_label="DP Cells Evaluated (thousands / query)",
            x_values=ls,
            series=series_3,
            log_x=False,
            log_y=True,
        ),
        encoding="utf-8",
    )

    # Chart 4a: Adversarial workloads grouped bar chart
    exp4 = summary["exp4_adversarial"]
    workloads = ["realistic_campus", "uniform_len12", "uniform_prefix6"]
    workload_labels = ["Realistic Campus", "Uniform Len=12 (0% Len Pruned)", "Uniform + Prefix-6"]
    series_4: Dict[str, List[float]] = {app: [] for app in APPROACHES}
    for w in workloads:
        for app in APPROACHES:
            row = next(r for r in exp4 if r["workload"] == w and r["approach"] == app)
            series_4[app].append(row["median_ms"])

    (CHARTS_DIR / "chart4_adversarial_workloads.svg").write_text(
        render_grouped_bar_chart(
            title="Experiment 4: Realistic vs. Adversarial Dictionaries (N = 10,000, k = 2)",
            subtitle="Uniform-length entries defeat length filtering/bucketing; shared prefix delays early abort",
            y_label="Median Runtime (ms / query)",
            groups=workload_labels,
            series=series_4,
        ),
        encoding="utf-8",
    )

    # Chart 5: Ranking quality Top-1 accuracy (Levenshtein k=1, OSA k=1, Levenshtein k=2, OSA k=2)
    exp5 = summary["exp5_ranking_quality"]
    cats = ["insertion", "deletion", "substitution", "transposition", "two_edit"]
    cat_labels = ["Insertion", "Deletion", "Substitution", "Transposition", "2-Edit"]
    cfgs = ["levenshtein_k1", "osa_k1", "levenshtein_k2", "osa_k2"]
    cfg_labels = {
        "levenshtein_k1": "Levenshtein (k=1)",
        "osa_k1": "OSA Transposition (k=1)",
        "levenshtein_k2": "Levenshtein (k=2)",
        "osa_k2": "OSA Transposition (k=2)",
    }
    series_5: Dict[str, List[float]] = {}
    for c_key in cfgs:
        series_5[cfg_labels[c_key]] = [
            next(r for r in exp5 if r["config"] == c_key and r["category"] == cat)["top1_pct"]
            for cat in cats
        ]

    (CHARTS_DIR / "chart5_ranking_accuracy.svg").write_text(
        render_grouped_bar_chart(
            title="Experiment 5: Top-1 Ranking Accuracy by Error Category (N = 2,000)",
            subtitle="250 misspelled queries (50/category); OSA captures transpositions at k=1 where Levenshtein fails",
            y_label="Top-1 Accuracy (%)",
            groups=cat_labels,
            series=series_5,
            y_max_override=105.0,
            unit_suffix="%",
        ),
        encoding="utf-8",
    )

    # Diagram: DP matrix band visualization
    (CHARTS_DIR / "diagram_dp_band.svg").write_text(render_dp_band_diagram(), encoding="utf-8")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    print("Running Case Study No. 12 Benchmarks...")

    t_start = time.perf_counter()
    exp1 = experiment_1_scalability()
    print("  [1/5] Scalability N complete.")
    exp2 = experiment_2_threshold_sensitivity()
    print("  [2/5] Threshold sensitivity k complete.")
    exp3 = experiment_3_string_length_scaling()
    print("  [3/5] String length scaling L complete.")
    exp4 = experiment_4_adversarial_workloads()
    print("  [4/5] Adversarial workloads complete.")
    exp5 = experiment_5_ranking_quality()
    print("  [5/5] Ranking quality evaluation complete.")
    mem = measure_dictionary_memory()

    summary = {
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "total_benchmark_seconds": round(time.perf_counter() - t_start, 2),
        },
        "dictionary_memory_20k": mem[0],
        "exp1_scalability": exp1,
        "exp2_threshold_k": exp2,
        "exp3_length_scaling": exp3,
        "exp4_adversarial": exp4,
        "exp5_ranking_quality": exp5,
    }

    (RESULTS_DIR / "benchmark_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    _write_csv(RESULTS_DIR / "exp1_scalability.csv", exp1)
    _write_csv(RESULTS_DIR / "exp2_threshold_k.csv", exp2)
    _write_csv(RESULTS_DIR / "exp3_length_scaling.csv", exp3)
    _write_csv(RESULTS_DIR / "exp4_adversarial.csv", exp4)
    _write_csv(RESULTS_DIR / "exp5_ranking_quality.csv", exp5)

    generate_charts(summary)
    print(f"Done in {summary['environment']['total_benchmark_seconds']}s. Results & charts saved.")


if __name__ == "__main__":
    main()
