# Case Study No. 12 — Spelling Suggestion Ranker
**Topic:** Edit Distance & String Algorithms (Algorithmic Investigation)

## Repository Structure
- [Algorithm Design Document](docs/algorithm_design.md) — Formal problem definition, I/O specification, pseudocode, correctness proofs, complexity analysis, and data-structure justification.
- [Source Code](src/)
  - [src/edit_distance.py](src/edit_distance.py) — Full DP, length-filtered, banded Levenshtein DP (with early row abort), and banded Optimal String Alignment (OSA) implementations.
  - [src/ranker.py](src/ranker.py) — `CampusDictionary`, normalization, length-bucketed indexing, and deterministic top-$k$ ranking.
  - [src/datasets.py](src/datasets.py) — Reproducible campus directory generators, adversarial workloads, and categorized misspelling generators.
- [Reproducible Test Suite](tests/test_spelling_ranker.py) — Hand-worked matrix checks, 5,000+ differential property tests, boundary/adversarial tests, and ranking verification.
- [Benchmark Package](benchmarks/)
  - [benchmarks/run_benchmarks.py](benchmarks/run_benchmarks.py) — Reproducible timing, DP operation count, memory (`tracemalloc`), adversarial, and accuracy experiments.
  - [benchmarks/charts.py](benchmarks/charts.py) — Pure-Python labelled SVG chart and diagram generator.
  - [benchmarks/results/](benchmarks/results/) — Structured JSON and CSV benchmark outputs.
  - [benchmarks/charts/](benchmarks/charts/) — Labelled SVG figures and DP band diagram.
- [Analytical Report](docs/analytical_report.md) — Empirical results tables, chart interpretations, theoretical vs. measured analysis, failure modes, and final recommendation.
- [4-Slide Presentation](presentation/slides.html) — Interactive 4-slide presentation summarizing the investigation with direct hyperlinks to all deliverables.

## Reproduction Commands
```bash
# 1. Run all unit, property, and boundary tests
python3 -m unittest discover -s tests -v

# 2. Run the full benchmark suite and regenerate SVG charts
python3 benchmarks/run_benchmarks.py
```
