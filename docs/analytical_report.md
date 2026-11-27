# Analytical Report: Spelling Suggestion Ranker
**Case Study No. 12 — Edit Distance & String Algorithms**

---

## 1. Executive Summary

This report presents an empirical and theoretical investigation of five candidate-retrieval and edit-distance ranking strategies for a campus directory spelling suggestion ranker:
1. `full_dp` — Exhaustive rolling-1D Levenshtein DP over all $N$ entries.
2. `length_filter_dp` — $O(1)$ length-difference pruning ($||q|-|w|| \le k$) before full Levenshtein DP.
3. `banded_dp` — Length-difference pruning combined with diagonal-banded DP ($|i-j| \le k$) and early row abort.
4. `bucket_banded_dp` — Length-bucketed hash index (`buckets[|q|-k .. |q|+k]`) paired with banded Levenshtein DP.
5. `bucket_banded_osa` — Length-bucketed hash index paired with banded Optimal String Alignment (unit-cost adjacent transpositions).

**Headline Findings:**
- At $N = 20{,}000$ entries and threshold $k = 2$, `bucket_banded_dp` reduces median query latency from **964.84 ms** (`full_dp`) to **35.44 ms** (**27.22× speedup**) and slashes evaluated DP cells by **98.1%** (from **3,815,610** to **71,862** cells/query), while preserving 100% output equivalence to `full_dp`.
- Extending the metric to adjacent transpositions (`bucket_banded_osa`) raises latency modestly to **45.50 ms** (**21.20×** faster than `full_dp`), while boosting 1-edit transposition Top-1 accuracy from **0.0%** (Levenshtein at $k=1$) to **100.0%**.
- Peak per-query auxiliary memory remains constant at **0.83–1.04 KB** across all five approaches, confirming $O(\min(m, n))$ rolling-array space, with a total indexed dictionary footprint of **5.55 MB** (`5,686.4 KB`) at $N = 20{,}000$.
- Under adversarial uniform-length and shared-prefix workloads (`uniform_prefix6`), `bucket_banded_dp` degrades nearly **10×** (from **17.01 ms** to **167.98 ms** at $N=10{,}000$), establishing clear bounds and safeguards needed for production deployment.

---

## 2. Experimental Methodology & Environment

- **Platform:** `macOS-27.0.1-arm64-arm-64bit` (`arm64`), `Python 3.9.6`.
- **Reproducibility:** All synthetic campus directories, adversarial workloads, and misspelled query sets use deterministic seeds (`seed=42`, `77`, `99`, `123`). Full runner: [`benchmarks/run_benchmarks.py`](../benchmarks/run_benchmarks.py).
- **Timing Protocol:** 1 warm-up pass followed by 5 timed repetitions per configuration using `time.perf_counter()`, reported as **median ms/query** and **IQR** ($Q_3 - Q_1$). Instrumentation (`OperationStats`) and memory tracing (`tracemalloc`) are executed in separate passes so they do not distort timing measurements.
- **Validation Gate:** Prior to benchmarking, 13 unit and property test suites ([`tests/test_spelling_ranker.py`](../tests/test_spelling_ranker.py)) verified hand-worked DP matrices (`kitten`→`sitting`, `ab`→`ba`, `ca`→`abc`), 5,000 randomized differential checks (`banded` vs `full` for both Levenshtein and OSA), boundary inputs, and cross-approach output equality.

![Full DP vs Banded DP Diagram](../benchmarks/charts/diagram_dp_band.svg)

---

## 3. Experiment 1: Scalability Across Dictionary Size ($N$)

We evaluated all five approaches across $N \in \{100, 500, 1000, 2500, 5000, 10000, 20000\}$ at $k = 2$ using five representative campus queries (`"snhea"`, `"jon smth"`, `"micheal johnson"`, `"katherine chaturvdi"`, `"siddharth subramnian"`).

| $N$ | Approach | Median (ms) | IQR (ms) | DP Calls / Query | DP Cells / Query | Early Aborts | Peak Query RAM (KB) | Speedup vs `full_dp` |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 100 | `full_dp` | 4.64 | 0.05 | 100.0 | 18,103.4 | 0.0 | 0.89 | 1.00× |
| 100 | `bucket_banded_dp` | 0.19 | 0.00 | 23.6 | 390.4 | 22.4 | 0.88 | 24.56× |
| 1,000 | `full_dp` | 46.58 | 0.11 | 1,000.0 | 182,119.4 | 0.0 | 0.89 | 1.00× |
| 1,000 | `length_filter_dp` | 12.96 | 0.06 | 233.4 | 51,860.8 | 0.0 | 0.89 | 3.59× |
| 1,000 | `banded_dp` | 1.90 | 0.01 | 233.4 | 3,429.0 | 231.8 | 0.83 | 24.48× |
| 1,000 | `bucket_banded_dp` | 1.66 | 0.01 | 233.4 | 3,429.0 | 231.8 | 0.88 | 28.08× |
| 1,000 | `bucket_banded_osa` | 2.02 | 0.01 | 233.4 | 3,437.0 | 231.8 | 1.04 | 23.02× |
| 5,000 | `full_dp` | 235.92 | 0.07 | 5,000.0 | 930,965.0 | 0.0 | 0.89 | 1.00× |
| 5,000 | `bucket_banded_dp` | 8.41 | 0.02 | 1,191.4 | 17,427.0 | 1,188.6 | 0.88 | 28.06× |
| 10,000 | `full_dp` | 475.63 | 0.21 | 10,000.0 | 1,876,335.0 | 0.0 | 0.89 | 1.00× |
| 10,000 | `length_filter_dp` | 139.24 | 0.23 | 2,406.2 | 556,395.8 | 0.0 | 0.89 | 3.42× |
| 10,000 | `banded_dp` | 19.35 | 0.07 | 2,406.2 | 34,991.0 | 2,402.2 | 0.83 | 24.58× |
| 10,000 | `bucket_banded_dp` | 17.15 | 0.13 | 2,406.2 | 34,991.0 | 2,402.2 | 0.88 | 27.74× |
| 10,000 | `bucket_banded_osa` | 20.82 | 0.12 | 2,406.2 | 35,043.8 | 2,402.2 | 1.04 | 22.85× |
| 20,000 | `full_dp` | 964.84 | 3.99 | 20,000.0 | 3,815,609.8 | 0.0 | 0.89 | 1.00× |
| 20,000 | `length_filter_dp` | 287.76 | 0.59 | 4,922.6 | 1,155,712.2 | 0.0 | 0.89 | 3.35× |
| 20,000 | `banded_dp` | 39.88 | 0.20 | 4,922.6 | 71,861.8 | 4,917.4 | 0.83 | 24.19× |
| 20,000 | `bucket_banded_dp` | 35.44 | 0.20 | 4,922.6 | 71,861.8 | 4,917.4 | 0.88 | 27.22× |
| 20,000 | `bucket_banded_osa` | 45.50 | 1.25 | 4,922.6 | 71,949.6 | 4,917.4 | 1.04 | 21.20× |

*(Full per-size CSV: [`benchmarks/results/exp1_scalability.csv`](../benchmarks/results/exp1_scalability.csv). At $N=20{,}000$, dictionary build took **107.84 ms** with **5,686.4 KB** resident memory.)*

![Query Latency vs Dictionary Size N](../benchmarks/charts/chart1_scalability_n.svg)

**Interpretation:**
All five curves scale linearly in $N$ ($\Theta(N)$) on a fixed query distribution, but with vastly different slope constants. Length filtering removes ~75.4% of candidates (`15,077.4 / 20,000`), yielding a ~3.35× speedup. Banding + early abort eliminates **93.8% of the remaining DP cells** (`71,861.8` vs `1,155,712.2`) because **99.9%** of length-compatible candidates (`4,917.4 / 4,922.6`) abort within the first few rows. Length bucketing adds another ~11–13% improvement over flat `banded_dp` (`35.44 ms` vs `39.88 ms` at $N=20{,}000$) by never iterating over the 15,077 pruned entries.

---

## 4. Experiment 2: Threshold Sensitivity ($k$)

We fixed $N = 10{,}000$ and varied $k \in \{0, 1, 2, 3, 4, 5, 8\}$ to observe how threshold widening erodes pruning gains.

| $k$ | `full_dp` (ms) | `length_filter_dp` (ms) | `banded_dp` (ms) | `bucket_banded_dp` (ms) | `bucket_banded_osa` (ms) | Candidates Passing Length (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 476.76 | 30.26 | 2.87 | **0.27** | **0.15** | 4.97% |
| 1 | 473.06 | 83.21 | 8.80 | **6.22** | 7.23 | 14.43% |
| 2 | 474.53 | 138.79 | 19.46 | **17.18** | 21.19 | 24.06% |
| 3 | 474.90 | 184.52 | 37.73 | **34.91** | 42.94 | 31.91% |
| 4 | 475.09 | 228.71 | 62.25 | **61.06** | 77.02 | 39.59% |
| 5 | 475.02 | 275.78 | 102.94 | **102.33** | 130.67 | 48.86% |
| 8 | 477.28 | 361.30 | **245.58** | 247.18 | 318.90 | 66.29% |

![Threshold Sensitivity k](../benchmarks/charts/chart2_threshold_k.svg)

**Interpretation & Surprising Crossover:**
- At $k = 0$, `bucket_banded_dp` (`0.27 ms`) is **1,770×** faster than `full_dp` (`476.76 ms`) because it inspects only bucket `buckets[|q|]` and short-circuits on `a == b` with zero DP calls.
- As $k$ rises from $1$ to $8$, two compounding degradations occur: (a) the length window $[m-k, m+k]$ widens from `14.4%` to `66.3%` of the dictionary, and (b) the diagonal band width $2k+1$ grows from $3$ to $17$ (exceeding typical word lengths!) while early row abort is delayed to row $k+1$.
- **Observed Anomaly at $k=8$:** `banded_dp` (`245.58 ms`) slightly edges out `bucket_banded_dp` (`247.18 ms`). When `66.3%` of entries pass length filtering across 17 length buckets, iterating 17 separate Python lists incurs slightly more dispatch overhead than one contiguous scan over `entries`. Thus length bucketing is strictly beneficial for practical typo thresholds ($k \le 4$) and neutral/negligible above $k \ge 5$.

---

## 5. Experiment 3: String Length Scaling ($L$)

We fixed $N = 1{,}000$ entries of uniform length $L \in \{5, 10, 20, 40, 80, 120\}$ at $k = 2$ (so length pruning passes 100% of entries, isolating DP complexity wrt $L$).

| $L$ | `full_dp` (ms) | `full_dp` Cells | `bucket_banded_dp` (ms) | `bucket_banded_dp` Cells | `bucket_banded_osa` (ms) | Speedup (`bucket_banded_dp` vs `full_dp`) |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 7.68 | 25,000 | 5.96 | 12,835.4 | 7.20 | 1.29× |
| 10 | 25.97 | 100,000 | 6.35 | 13,165.2 | 7.68 | 4.09× |
| 20 | 96.28 | 400,000 | 6.76 | 13,276.2 | 8.17 | 14.24× |
| 40 | 370.99 | 1,600,000 | 7.51 | 13,203.2 | 8.97 | 49.38× |
| 80 | 1,458.11 | 6,400,000 | 9.28 | 13,403.2 | 10.97 | 157.17× |
| 120 | 3,247.16 | 14,400,000 | 10.95 | 13,480.2 | 12.89 | **296.54×** |

![String Length Scaling L](../benchmarks/charts/chart3_length_scaling.svg)

**Theoretical Complexity vs. Measured Performance:**
- `full_dp` follows the theoretical $\Theta(L^2)$ curve almost perfectly: doubling $L$ from $40 \to 80$ quadruples DP cells (`1.6M` $\to$ `6.4M`) and increases runtime by `3.93×` (`371 ms` $\to$ `1,458 ms`).
- **Measured vs. Worst-Case Theory for Banded DP:** Worst-case theory predicts $O(k \cdot L)$ cells when candidates match. However, on random non-matching strings (`999.4 / 1,000` calls), early row abort fires around row $3$ regardless of $L$, keeping evaluated cells nearly constant (`12,835` at $L=5$ vs `13,480` at $L=120$)! The small runtime climb from `5.96 ms` to `10.95 ms` comes primarily from `curr = [inf] * (n + 1)` array initialization ($O(L)$ per DP call), **not** from DP cell loops.

---

## 6. Experiment 4: Adversarial Workloads ($N = 10{,}000$, $k = 2$)

To expose failure modes of length-based pruning and early abort, we compared the realistic campus distribution against two adversarial $N = 10{,}000$ dictionaries of uniform length $L = 12$:

| Workload | `full_dp` (ms) | `length_filter_dp` (ms) | `banded_dp` (ms) | `bucket_banded_dp` (ms) | `bucket_banded_osa` (ms) | DP Calls | DP Cells (`bucket_banded_dp`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `realistic_campus` | 474.48 | 138.05 | 19.36 | **17.01** | 20.83 | 2,406.2 | 34,991.0 |
| `uniform_len12` (0% len pruned) | 364.17 | 364.82 | **63.95** | 63.96 | 77.76 | 10,000.0 | 131,636.0 |
| `uniform_prefix6` (0% len pruned + shared prefix) | 366.10 | 367.69 | **167.48** | 167.98 | 215.25 | 10,000.0 | 432,107.2 |

![Adversarial Workloads](../benchmarks/charts/chart4_adversarial_workloads.svg)

**Key Takeaway:**
1. On `uniform_len12`, **100% of dictionary entries pass length filtering**, causing `length_filter_dp` (`364.82 ms`) to tie/slightly underperform `full_dp` (`364.17 ms`). Banded DP still delivers a **5.69×** speedup via early row abort (`9,999 / 10,000` aborts).
2. On `uniform_prefix6` (e.g., a campus directory flooded with entries sharing a 6-char surname/department prefix), early row abort is blocked for the first 6 rows, inflating DP cells **12.3×** (`432,107` vs `34,991`) and raising `bucket_banded_osa` latency to **215.25 ms** (nearly half of `full_dp`).

---

## 7. Experiment 5: Ranking Quality & Tie-Breaking Evaluation

We evaluated **250 deliberately misspelled queries** (50 per category) on a 2,000-entry campus directory:

| Config | Insertion Top-1 | Deletion Top-1 | Substitution Top-1 | Transposition Top-1 | 2-Edit Top-1 | 2-Edit Top-3 | 2-Edit MRR |
|---|---:|---:|---:|---:|---:|---:|---:|
| `levenshtein_k1` (`freq=True`) | 100.0% | 100.0% | 100.0% | **0.0%** | 0.0% | 0.0% | 0.000 |
| `osa_k1` (`freq=True`) | 100.0% | 100.0% | 100.0% | **100.0%** | 0.0% | 0.0% | 0.000 |
| `levenshtein_k2` (`freq=True`) | 100.0% | 100.0% | 100.0% | 100.0% | 94.0% | 96.0% | 0.954 |
| `osa_k2` (`freq=True`) | 100.0% | 100.0% | 100.0% | 100.0% | 94.0% | 96.0% | 0.954 |
| `osa_k2_nofreq` (`freq=False`) | 100.0% | 100.0% | 100.0% | 100.0% | **96.0%** | **98.0%** | **0.970** |

![Ranking Accuracy by Category](../benchmarks/charts/chart5_ranking_accuracy.svg)

**Surprising Finding — Popularity Overshadowing in Tie-Breaking:**
Notice that `osa_k2_nofreq` (`use_frequency=False`) outperformed `osa_k2` (`use_frequency=True`) on 2-edit queries (**96.0%** vs **94.0%** Top-1; **98.0%** vs **96.0%** Top-3). Why? When a 2-edit corruption lands at edit distance $d=2$ from both the true target and a second, higher-frequency directory entry (especially among shorter 6–8 char names), raw descending `-frequency` lets the popular bystander outrank the true target, whereas `first_char_mismatch` and `abs_len_diff` alone preserved the true target in one extra case! In a real campus search, raw search count should therefore be damped (e.g., $\log(1 + f)$ or capped as a gentle tie-breaker) so common names do not eclipse less common students.

---

## 8. Multi-Criteria Comparison Matrix

| Criterion | `full_dp` | `length_filter_dp` | `banded_dp` | `bucket_banded_dp` | `bucket_banded_osa` |
|---|---|---|---|---|---|
| **Correctness (Exactness)** | Exact Levenshtein | Exact Levenshtein | Exact Levenshtein ($\le k$) | Exact Levenshtein ($\le k$) | Exact OSA ($\le k$; handles swaps) |
| **Runtime ($N=20\text{k}, k=2$)** | 964.84 ms | 287.76 ms (3.35×) | 39.88 ms (24.2×) | **35.44 ms (27.2×)** | 45.50 ms (21.2×) |
| **Auxiliary Query RAM** | 0.89 KB ($O(\min(m,n))$) | 0.89 KB | 0.83 KB | 0.88 KB | 1.04 KB |
| **Edge-Case Behavior** | Always evaluates all $N$ | Degrades to `full_dp` on uniform length | Fails gracefully; handles $k=0$ fast | Needs $O(k)$ bucket lookups | Violates triangle inequality on `"ca"→"abc"` |
| **Implementation Effort** | Low (~25 LOC) | Low (~30 LOC) | Moderate (~55 LOC) | Moderate (~75 LOC) | Moderate-High (~85 LOC) |
| **Scalability** | Poor ($>1$s past 20k) | Poor on uniform length | Good up to ~20k | Best up to ~50k ($k\le 3$) | Best accuracy-speed balance ($k\le 3$) |
| **Workload Suitability** | Tiny $N<200$ or unbounded $k$ | Varied lengths, simple code | Unindexed streams | Interactive campus search ($k\le 3$) | **Recommended** interactive name search |

---

## 9. Scenario-Specific Analysis, Limitations & Safeguards

### 9.1 Mistakes Not Captured Well by Unit-Cost Edit Distance
Our qualitative probes ([`benchmarks/qualitative_probes.py`](../benchmarks/qualitative_probes.py)) on the curated 20-name campus directory demonstrate four real typo classes where unit-cost Levenshtein/OSA underperforms:
1. **Phonetic / Vowel-Cluster Errors:** `"katreena lee"` $\leftrightarrow$ `"katherine lee"` has `Lev = 4, OSA = 4` (exceeds $k=2$, returns `[]`).
2. **Token-Order Swaps (`Last First` vs `First Last`):** `"sharma sneha"` $\leftrightarrow$ `"sneha sharma"` has `Lev = 8, OSA = 8` — catastrophic for whole-string edit distance, requiring token-set or token-sorted matching.
3. **Nicknames & Initialisms:** `"mike johnson"` $\leftrightarrow$ `"michael johnson"` has `Lev = 4, OSA = 4`.
4. **Multi-Character Keyboard-Adjacent Typos:** `"sbehq shatmq"` $\leftrightarrow$ `"sneha sharma"` exceeds $k=2$ when every slip has full unit cost $1.0$ instead of weighted QWERTY proximity.

Meanwhile, for adjacent transpositions (`"micheal johnson"` at $k=1$, `"snhea shrama"` at $k=2$), ordinary Levenshtein returns `[]` whereas `bucket_banded_osa` retrieves the exact target at rank #1.

### 9.2 Failure Modes & Required Safeguards
- **Threshold Inflation ($k \ge 5$) & Uniform-Length/Prefix Flooding:** Experiment 2 and Experiment 4 prove that both large $k$ and shared-prefix uniform-length dictionaries erode banding and bucketing gains toward $O(N \cdot m \cdot n)$.
  - **Safeguard 1 (Adaptive Threshold):** Cap $k \le \min(k_{\max}, \lfloor |q| / 3 \rfloor)$ so short 3-letter names like `"jon"` do not match half the directory at $k=2$.
  - **Safeguard 2 (Character-Histogram Lower Bound):** Before running banded DP inside a bucket, an $O(|\Sigma|)$ bitmask or $L_1$ character-count lower bound ($\frac{1}{2}\sum_c |\text{cnt}_q(c) - \text{cnt}_w(c)| \le k$) rejects shared-prefix non-matches in $O(1)$ without DP loops.
  - **Safeguard 3 (Token-Level Index for Multi-Word Names):** Index individual name tokens alongside full strings so `"sharma sneha"` matches `"sneha sharma"` cleanly.

### 9.3 Model Assumptions & Limitations
1. Uniform edit costs treat phonetically plausible swaps (`c`↔`k`) identically to implausible ones (`q`↔`z`).
2. In-memory length buckets scale linearly in $N_{\text{cand}}$; for university-wide or national directories ($N \ge 10^6$), pure-Python per-candidate DP would exceed 100 ms and should be replaced by a **SymSpell deletion index** or **character $q$-gram inverted index** followed by `bucket_banded_osa` re-ranking on the top ~100 candidates.
3. OSA enforces the no-re-edited-substring constraint (`osa("ca", "abc") = 3` vs true Damerau-Levenshtein `2`), making it unsuitable for metric trees (e.g., BK-trees) that require the triangle inequality.

---

## 10. Final Recommendation

For a **campus directory spelling suggestion ranker** ($N \approx 1{,}000\text{–}30{,}000$ entries, interactive latency budget $< 50\text{ ms}$, realistic human typos):

> **Adopt `bucket_banded_osa` (Length-Bucketed Index + Diagonal-Banded Optimal String Alignment with Early Row Abort) with $k = 2$ (and adaptive cap $k \le \lfloor |q|/3 \rfloor$ for short names) and damped frequency tie-breaking.**

**Evidence Summary:**
- **Speed:** Delivers **20.8 ms** at $N=10{,}000$ (**22.85×** faster than `full_dp`) and **45.5 ms** at $N=20{,}000$ (**21.20×** faster), using only **1.04 KB** per-query auxiliary memory.
- **Accuracy:** Captures adjacent character swaps at cost 1 (**100%** Top-1 on transpositions even at $k=1$, rescuing multi-transposition queries like `"snhea shrama"` where Levenshtein fails completely at $k=2$).
- **Risk Mitigation:** Pairing `bucket_banded_osa` with an adaptive short-query $k$ cap and a token-level / $q$-gram pre-filter addresses both the `uniform_prefix6` adversarial slowdown and `Last First` token reversals without sacrificing OSA's simplicity.
