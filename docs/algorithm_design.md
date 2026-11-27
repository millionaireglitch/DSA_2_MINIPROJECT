# Algorithm Design Document
**Case Study No. 12 — Spelling Suggestion Ranker (Edit Distance & String Algorithms)**

---

## 1. Problem Definition & Computational Model

A campus directory search receives user-typed name queries that frequently contain typographical errors (insertions, deletions, substitutions, and adjacent character transpositions) and must suggest the most likely matching directory entries within a bounded edit-distance tolerance.

Formally, given:
- A normalized query string $q \in \Sigma^*$ of length $m = |q|$
- A finite campus directory $D = \{(w_i, f_i)\}_{i=1}^{N}$, where $w_i \in \Sigma^+$ is a normalized directory name of length $n_i = |w_i|$ and $f_i \in \mathbb{Z}_{\ge 1}$ is its directory frequency/popularity weight
- A maximum edit-distance threshold $k \in \mathbb{Z}_{\ge 0}$
- A result limit $r \in \mathbb{Z}_{\ge 1}$

The objective is to return an ordered list of at most $r$ suggestions $S = [s_1, \dots, s_t]$ ($t \le r$) drawn from $D$ such that:
1. Every returned entry satisfies $d(q, w) \le k$ under the chosen edit-distance metric $d$.
2. Every returned entry is ranked strictly ahead of all unreturned entries in $D$ according to a deterministic total order combining edit distance and tie-breakers.

---

## 2. Explicit Input/Output Specification

### 2.1 Normalization & Input Format
- **Query input**: Raw string `query` (Unicode/ASCII text).
  - Normalized via `normalize_name(query)`: trims leading/trailing whitespace, collapses consecutive internal whitespace to a single ASCII space `" "`, and converts characters to lowercase.
  - Boundary case: if `normalize_name(query) == ""`, the ranker returns `[]` immediately.
- **Dictionary input**: Collection of `(display_name, frequency)` pairs (default `frequency = 1`).
  - Normalized entries with identical canonical strings are merged during dictionary construction (`deduplicate=True`), summing frequencies and retaining the higher-frequency display form.
  - Empty/whitespace-only entries are discarded.
- **Control parameters**:
  - `max_dist` ($k \ge 0$): integer edit budget (default $k = 2$). Negative $k$ yields `[]`.
  - `top_k` ($r \ge 1$): maximum suggestions returned (default $r = 5$). `top_k <= 0` yields `[]`.
  - `approach`: one of `full_dp`, `length_filter_dp`, `banded_dp`, `bucket_banded_dp`, `bucket_banded_osa`.

### 2.2 Output Format
A list of `Suggestion` records `(display_name, normalized, distance, frequency, length_diff)`, ordered by the deterministic ranking tuple:
$$\text{key}(q, w) = \big(d(q, w),\; -f_w,\; \mathbb{I}[q_0 \ne w_0],\; ||q| - |w||,\; w\big)$$
where:
1. $d(q, w)$: primary edit distance (ascending).
2. $-f_w$: directory frequency/popularity (descending; configurable via `use_frequency`).
3. $\mathbb{I}[q_0 \ne w_0]$: first-character mismatch indicator ($0$ if initial letters match, $1$ otherwise, reflecting lower typo rates on initial characters).
4. $||q| - |w||$: absolute length difference (prefers substitutions/transpositions over insertions/deletions at equal distance).
5. $w$: lexicographical tie-breaker guaranteeing total determinism independent of dictionary insertion order.

---

## 3. Cost Model, Assumptions, Constraints & Success Criteria

### 3.1 Edit Operation Cost Model
All primary algorithms use **uniform unit costs**:
- **Insertion**: cost $1$
- **Deletion**: cost $1$
- **Substitution**: cost $1$ (match = $0$)
- **Adjacent Transposition** (`ab` $\leftrightarrow$ `ba`, OSA variant only): cost $1$ (whereas ordinary Levenshtein charges $2$: one deletion + one insertion, or two substitutions).

### 3.2 Assumptions & Constraints
1. **Bounded typo assumption**: Genuine misspellings of a name typically lie within $k \in \{1, 2, 3\}$ edits; queries farther than $k$ edits from all entries return `[]` rather than noisy unrelated names.
2. **Case-insensitive whitespace-normalized matching**: `"Sneha  Sharma"` and `"sneha sharma"` refer to the same canonical name.
3. **In-memory dictionary**: Directory size $N \le 10^5$ fits cleanly in main memory (~5–15 MB).
4. **OSA substring restriction**: The OSA transposition extension assumes no substring is edited more than once; this trades the metric triangle inequality on contrived strings (e.g., `d("ca", "abc") = 3` in OSA vs `2` in full Damerau-Levenshtein) for simpler $O(k \cdot \min(m, n))$ DP without an alphabet last-seen table.

### 3.3 Success Criteria
- **Exactness**: `length_filter_dp`, `banded_dp`, and `bucket_banded_dp` must produce **100% bit-identical** ranked outputs to `full_dp` for every query and every $k \ge 0$; `osa_banded_dp` must match `osa_full_dp` whenever $d_{\text{OSA}} \le k$.
- **Scalability**: Sub-10 ms query latency on $N = 10{,}000$ campus names at $k = 2$ in pure Python.
- **Ranking quality**: High Top-1 and Top-3 recall across insertions, deletions, substitutions, and adjacent transpositions.

---

## 4. Algorithms & Pseudocode

### 4.1 Baseline: Full Dynamic Programming (`full_dp`)
Computes exact unit-cost Levenshtein distance against all $N$ entries using rolling 1D arrays of size $\min(m, n) + 1$:

```text
ALGORITHM LevenshteinFullDP(a, b)
  if a == b then return 0
  if |a| < |b| then swap(a, b)
  m <- |a|; n <- |b|
  if n == 0 then return m

  prev <- [0, 1, ..., n]
  curr <- array of size (n + 1)
  for i <- 1 to m do
    curr[0] <- i
    for j <- 1 to n do
      cost <- 0 if a[i-1] == b[j-1] else 1
      curr[j] <- min(
        prev[j-1] + cost,   // match / substitution
        prev[j] + 1,        // deletion from a
        curr[j-1] + 1       // insertion into a
      )
    swap(prev, curr)
  return prev[n]
```

### 4.2 Length-Filtered Full DP (`length_filter_dp`)
Before invoking `LevenshteinFullDP(q, w)`, check `abs(|q| - |w|) <= k`. Entries outside this length window are skipped in $O(1)$ time without allocating or running DP.

### 4.3 Thresholded Banded DP with Early Row Abort (`banded_dp`)
Restricts DP cell evaluation to the diagonal band $|i - j| \le k$ and aborts as soon as an entire row within the band exceeds $k$:

```text
ALGORITHM LevenshteinBandedDP(a, b, k)
  if k < 0 then return NONE
  if a == b then return 0
  if ||a| - |b|| > k then return NONE
  if k == 0 then return NONE
  if |a| < |b| then swap(a, b)
  m <- |a|; n <- |b|
  if n == 0 then return m

  INF <- k + 1
  prev <- [j if j <= k else INF for j in 0..n]
  curr <- [INF for j in 0..n]

  for i <- 1 to m do
    lo <- max(1, i - k)
    hi <- min(n, i + k)
    curr[lo - 1] <- i if lo == 1 else INF
    if hi < n then curr[hi + 1] <- INF

    row_min <- INF
    for j <- lo to hi do
      cost <- 0 if a[i-1] == b[j-1] else 1
      best <- min(prev[j-1] + cost, prev[j] + 1, curr[j-1] + 1)
      curr[j] <- best
      row_min <- min(row_min, best)

    if row_min > k then return NONE   // early row abort
    swap(prev, curr)

  return prev[n] if prev[n] <= k else NONE
```

### 4.4 Length-Bucketed Index + Banded OSA (`bucket_banded_dp` / `bucket_banded_osa`)
Rather than scanning all $N$ entries to check length differences, the dictionary pre-groups entries into hash buckets keyed by string length: `buckets[L] = [entries of length L]`. A query of length $m$ probes **only** buckets $L \in [\max(1, m-k), m+k]$.

Inside each bucket, `bucket_banded_osa` adds the adjacent transposition transition when $i > 1, j > 1$ and $a[i-1] == b[j-2]$ and $a[i-2] == b[j-1]$:
$$\text{curr}[j] \leftarrow \min(\text{curr}[j],\; \text{prev2}[j-2] + 1)$$

---

## 5. Correctness Reasoning

1. **Optimal Substructure (Full DP)**:
   Let $D[i, j]$ denote the minimum edit cost transforming prefix $a[0..i-1]$ into $b[0..j-1]$. Every valid edit script ends in one of four ways on the final characters: matching/substituting $a[i-1]$ with $b[j-1]$ ($D[i-1, j-1] + \mathbb{I}[a_{i-1} \ne b_{j-1}]$), deleting $a[i-1]$ ($D[i-1, j] + 1$), or inserting $b[j-1]$ ($D[i, j-1] + 1$). By induction on $i + j$, the recurrence yields the exact minimum distance.
2. **Length-Difference Lower Bound**:
   Each insertion changes $|a| - |b|$ by $-1$, each deletion changes it by $+1$, and substitutions/matches leave it unchanged ($0$). Reaching $(m, n)$ from $(0, 0)$ requires at least $|m - n|$ net insertions/deletions, so $d(a, b) \ge ||a| - |b||$. Thus pruning whenever $||a| - |b|| > k$ never discards a valid match with $d \le k$.
3. **Diagonal Band Invariant ($|i - j| \le k$)**:
   Similarly, at any intermediate prefix state $(i, j)$ along an optimal alignment path, the number of edits accumulated so far is at least $|i - j|$ (each insertion/deletion shifts $i - j$ by $\pm 1$ at cost $1$). Any path stepping outside $|i - j| > k$ must incur $> k$ edits before reaching that cell, and since all remaining edit costs are non-negative ($\ge 0$), its total cost at $(m, n)$ is strictly $> k$. Treating out-of-band cells as $\infty = k + 1$ preserves exactness for all distances $\le k$.
4. **Early Row Abort Monotonicity**:
   Every cell in row $i+1$ depends only on cells in row $i$ (plus $+0$ or $+1$) or cells to the left in row $i+1$ (plus $+1$). Therefore $\min_{j} D[i+1, j] \ge \min_{j} D[i, j]$. Once $\min_{j \in \text{band}} D[i, j] > k$, every cell in all subsequent rows—including $D[m, n]$—is guaranteed to be $> k$.
5. **Banded OSA Safety**:
   An adjacent transposition transitions from $(i-2, j-2)$ to $(i, j)$, preserving $(i - j)$ unchanged ($\Delta(i-j) = +2 - 2 = 0$), so transpositions never allow a path to leave and re-enter the band. Furthermore, inside the band, $D[i-1, j-1] \le D[i-2, j-2] + 1$ always holds by the substitution/match branch; hence if all cells in row $i-1$ inside the band exceed $k$, then every $D[i-2, j-2]$ inside the band exceeds $k - 1$, ensuring $D[i-2, j-2] + 1 > k$ as well. Thus early row abort remains exact for OSA.

---

## 6. Theoretical Complexity Analysis

Let $N$ be dictionary size, $L = \max(|q|, \bar{n})$ be typical string length, $k$ be threshold, and $N_{\text{cand}} \le N$ be the count of entries within length $[m-k, m+k]$.

| Approach | Time per Query (Worst Case) | Time per Query (Typical) | Auxiliary Query Space | Index Space |
|---|---|---|---|---|
| `full_dp` | $\Theta(N \cdot m \cdot \bar{n})$ | $\Theta(N \cdot m \cdot \bar{n})$ | $O(\min(m, n_{\max}))$ | $O(N \cdot \bar{n})$ |
| `length_filter_dp` | $O(N \cdot m \cdot \bar{n})$ | $O(N + N_{\text{cand}} \cdot m \cdot \bar{n})$ | $O(\min(m, n_{\max}))$ | $O(N \cdot \bar{n})$ |
| `banded_dp` | $O(N + N_{\text{cand}} \cdot k \cdot m)$ | $O(N + N_{\text{cand}} \cdot k \cdot \bar{r}_{\text{abort}})$ | $O(\min(m, n_{\max}))$ | $O(N \cdot \bar{n})$ |
| `bucket_banded_dp` | $O(k + N_{\text{cand}} \cdot k \cdot m)$ | $O(k + N_{\text{cand}} \cdot k \cdot \bar{r}_{\text{abort}})$ | $O(\min(m, n_{\max}))$ | $O(N \cdot \bar{n})$ |
| `bucket_banded_osa` | $O(k + N_{\text{cand}} \cdot k \cdot m)$ | $O(k + N_{\text{cand}} \cdot k \cdot \bar{r}_{\text{abort}})$ | $O(\min(m, n_{\max}))$ | $O(N \cdot \bar{n})$ |

*(Here $\bar{r}_{\text{abort}} \le m$ is the average row where early abort triggers; for unrelated candidates at $k=2$, $\bar{r}_{\text{abort}} \approx 3\text{--}5$ rows!)*

---

## 7. Justified Data Structure Choices

1. **Length-Bucketed Hash Map (`dict[int, list[DictionaryEntry]]`)**:
   - Chosen over a flat list scan because probing `buckets[m-k .. m+k]` takes $O(k)$ hash lookups instead of $O(N)$ linear scans and avoids touching length-incompatible entries entirely.
   - Chosen over a BK-tree or trie for this investigation because length bucketing requires zero metric-triangle assumptions (critical for OSA, which violates the triangle inequality) and carries minimal memory overhead (~1 pointer per entry).
2. **Rolling 1D Arrays (`prev`, `curr`, `prev2`)**:
   - Chosen over a 2D $(m+1) \times (n+1)$ matrix to reduce per-query DP memory from $O(mn)$ list-of-lists allocations to $O(\min(m, n))$ flat integers, improving cache locality and eliminating inner-row allocations.
3. **Bounded Selection (`heapq.nsmallest`)**:
   - Chosen over sorting all $M$ matches when $M > r$ ($O(M \log r)$ vs $O(M \log M)$), with fallback to `sort()` when $M \le r$.
4. **Frozen `DictionaryEntry` Dataclasses**:
   - Pre-stores `normalized` and `length` once at load time so query evaluation never re-normalizes or recomputes `len(w)` inside inner loops.
