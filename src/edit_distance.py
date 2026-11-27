"""Edit distance algorithms for Case Study No. 12: Spelling Suggestion Ranker.

Implements:
1. Full Dynamic Programming Levenshtein distance (matrix and space-optimized 1D rolling).
2. Thresholded Banded Levenshtein distance (Ukkonen-style diagonal band + early row abort).
3. Full Optimal String Alignment (OSA / Restricted Damerau-Levenshtein with adjacent
   transpositions of unit cost).
4. Thresholded Banded Optimal String Alignment (diagonal band + early row abort).

Cost model (uniform unit costs):
- Insertion:     1
- Deletion:      1
- Substitution:  1
- Transposition: 1 (only in OSA variants; Levenshtein treats a swap as cost 2)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class OperationStats:
    """Operation counters collected during edit-distance evaluations."""

    dp_calls: int = 0
    dp_cells_evaluated: int = 0
    length_pruned: int = 0
    early_aborts: int = 0

    def reset(self) -> None:
        self.dp_calls = 0
        self.dp_cells_evaluated = 0
        self.length_pruned = 0
        self.early_aborts = 0


def levenshtein_full_dp_matrix(a: str, b: str) -> List[List[int]]:
    """Return the full (m+1) x (n+1) Levenshtein DP matrix for hand-worked checks."""
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        ai = a[i - 1]
        row = dp[i]
        prev = dp[i - 1]
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            sub = prev[j - 1] + cost
            delete = prev[j] + 1
            insert = row[j - 1] + 1
            row[j] = sub if sub <= delete and sub <= insert else (delete if delete <= insert else insert)
    return dp


def levenshtein_full_dp(a: str, b: str, stats: Optional[OperationStats] = None) -> int:
    """Compute exact unit-cost Levenshtein distance using O(min(m, n)) auxiliary space."""
    if a == b:
        return 0
    m, n = len(a), len(b)
    if m < n:
        a, b = b, a
        m, n = n, m
    if n == 0:
        return m

    if stats is not None:
        stats.dp_calls += 1
        stats.dp_cells_evaluated += m * n

    prev = list(range(n + 1))
    curr = [0] * (n + 1)

    for i in range(1, m + 1):
        ai = a[i - 1]
        curr[0] = i
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            sub = prev[j - 1] + cost
            delete = prev[j] + 1
            insert = curr[j - 1] + 1
            best = sub if sub < delete else delete
            if insert < best:
                best = insert
            curr[j] = best
        prev, curr = curr, prev

    return prev[n]


def levenshtein_banded_dp(
    a: str,
    b: str,
    max_dist: int,
    stats: Optional[OperationStats] = None,
) -> Optional[int]:
    """Compute Levenshtein distance if <= max_dist, otherwise return None.

    Uses:
    1. Length-difference pruning: ||a| - |b|| > max_dist => None.
    2. Diagonal band restriction: |i - j| <= max_dist.
    3. Early row abort: if every cell in row i inside the band exceeds max_dist,
       the minimum final distance is strictly > max_dist, so abort immediately.
    """
    if max_dist < 0:
        return None
    if a == b:
        return 0
    m, n = len(a), len(b)
    if abs(m - n) > max_dist:
        if stats is not None:
            stats.length_pruned += 1
        return None
    if max_dist == 0:
        return None

    if m < n:
        a, b = b, a
        m, n = n, m
    if n == 0:
        return m

    if stats is not None:
        stats.dp_calls += 1

    k = max_dist
    inf = k + 1
    prev = [j if j <= k else inf for j in range(n + 1)]
    curr = [inf] * (n + 1)
    cells = 0

    for i in range(1, m + 1):
        lo = i - k
        if lo < 1:
            lo = 1
        hi = i + k
        if hi > n:
            hi = n

        curr[lo - 1] = i if lo == 1 else inf
        if hi < n:
            curr[hi + 1] = inf

        ai = a[i - 1]
        row_min = inf
        cells += hi - lo + 1

        for j in range(lo, hi + 1):
            cost = 0 if ai == b[j - 1] else 1
            sub = prev[j - 1] + cost
            delete = prev[j] + 1
            insert = curr[j - 1] + 1
            best = sub if sub < delete else delete
            if insert < best:
                best = insert
            curr[j] = best
            if best < row_min:
                row_min = best

        if row_min > k:
            if stats is not None:
                stats.dp_cells_evaluated += cells
                stats.early_aborts += 1
            return None

        prev, curr = curr, prev

    if stats is not None:
        stats.dp_cells_evaluated += cells

    result = prev[n]
    return result if result <= k else None


def osa_full_dp(a: str, b: str, stats: Optional[OperationStats] = None) -> int:
    """Compute exact Optimal String Alignment (OSA) distance.

    Extends unit-cost Levenshtein by allowing adjacent character transpositions
    (e.g. 'ab' <-> 'ba') at cost 1, subject to the OSA restriction that no
    substring is edited more than once.
    """
    if a == b:
        return 0
    m, n = len(a), len(b)
    if m < n:
        a, b = b, a
        m, n = n, m
    if n == 0:
        return m

    if stats is not None:
        stats.dp_calls += 1
        stats.dp_cells_evaluated += m * n

    prev2 = [0] * (n + 1)
    prev = list(range(n + 1))
    curr = [0] * (n + 1)

    for i in range(1, m + 1):
        ai = a[i - 1]
        a_prev = a[i - 2] if i > 1 else ""
        curr[0] = i
        for j in range(1, n + 1):
            bj = b[j - 1]
            cost = 0 if ai == bj else 1
            sub = prev[j - 1] + cost
            delete = prev[j] + 1
            insert = curr[j - 1] + 1
            best = sub if sub < delete else delete
            if insert < best:
                best = insert
            if i > 1 and j > 1 and ai == b[j - 2] and a_prev == bj:
                trans = prev2[j - 2] + 1
                if trans < best:
                    best = trans
            curr[j] = best
        prev2, prev, curr = prev, curr, prev2

    return prev[n]


def osa_banded_dp(
    a: str,
    b: str,
    max_dist: int,
    stats: Optional[OperationStats] = None,
) -> Optional[int]:
    """Compute OSA distance if <= max_dist, otherwise return None.

    Uses length-difference pruning, diagonal band |i - j| <= max_dist, and
    early row abort. Because a transposition shifts (i, j) -> (i+2, j+2) and
    preserves (i - j), and because D[i-1, j-1] <= D[i-2, j-2] + 1 inside the
    band, both the band invariant and early row abort remain exact for OSA.
    """
    if max_dist < 0:
        return None
    if a == b:
        return 0
    m, n = len(a), len(b)
    if abs(m - n) > max_dist:
        if stats is not None:
            stats.length_pruned += 1
        return None
    if max_dist == 0:
        return None

    if m < n:
        a, b = b, a
        m, n = n, m
    if n == 0:
        return m

    if stats is not None:
        stats.dp_calls += 1

    k = max_dist
    inf = k + 1
    prev2 = [inf] * (n + 1)
    prev = [j if j <= k else inf for j in range(n + 1)]
    curr = [inf] * (n + 1)
    cells = 0

    for i in range(1, m + 1):
        lo = i - k
        if lo < 1:
            lo = 1
        hi = i + k
        if hi > n:
            hi = n

        curr[lo - 1] = i if lo == 1 else inf
        if hi < n:
            curr[hi + 1] = inf

        ai = a[i - 1]
        a_prev = a[i - 2] if i > 1 else ""
        row_min = inf
        cells += hi - lo + 1

        for j in range(lo, hi + 1):
            bj = b[j - 1]
            cost = 0 if ai == bj else 1
            sub = prev[j - 1] + cost
            delete = prev[j] + 1
            insert = curr[j - 1] + 1
            best = sub if sub < delete else delete
            if insert < best:
                best = insert
            if i > 1 and j > 1 and ai == b[j - 2] and a_prev == bj:
                trans = prev2[j - 2] + 1
                if trans < best:
                    best = trans
            curr[j] = best
            if best < row_min:
                row_min = best

        if row_min > k:
            if stats is not None:
                stats.dp_cells_evaluated += cells
                stats.early_aborts += 1
            return None

        prev2, prev, curr = prev, curr, prev2

    if stats is not None:
        stats.dp_cells_evaluated += cells

    result = prev[n]
    return result if result <= k else None
