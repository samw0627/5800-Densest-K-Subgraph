"""LP relaxation of Densest k-Subgraph, plus rounding to a feasible k-set.

The LP (one variable x_v per vertex, one y_uv per edge):

    maximize    Σ_{uv ∈ E} y_uv
    subject to  y_uv ≤ x_u,  y_uv ≤ x_v      for every edge uv
                Σ_v x_v = k
                0 ≤ x, y ≤ 1

With x ∈ {0, 1} this is exactly DkS, so the LP optimum is an upper bound on
the true optimum. The rounding functions below turn the fractional x into an
actual k-subset, whose edge count is a lower bound.

Solved with SciPy's HiGHS backend (``scipy.optimize.linprog``).
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from .graph import Graph

# x values closer than this are treated as equal when sorting / counting.
TOL = 1e-7


@dataclass
class LPResult:
    value: float          # LP optimum (upper bound on the DkS optimum)
    x: np.ndarray         # vertex values, length n
    seconds: float        # solver wall time

    @property
    def n_fractional(self) -> int:
        """Vertices with 0 < x_v < 1 (up to TOL)."""
        return int(np.sum((self.x > TOL) & (self.x < 1 - TOL)))

    @property
    def n_distinct(self) -> int:
        """Distinct x values (rounded to TOL). 1 means a uniform solution."""
        return len(np.unique(np.round(self.x / TOL).astype(np.int64)))


def solve_lp(g: Graph, k: int, method: str = "highs") -> LPResult:
    """Solve the LP relaxation.

    ``method`` is passed to ``scipy.optimize.linprog``: "highs" (default; picks dual
    simplex on these LPs), "highs-ds" (dual simplex) or "highs-ipm" (interior point
    with crossover to a vertex solution). On DkS LPs the simplex is far slower as
    the graph grows; see results/scaling.md.
    """
    if not 0 <= k <= g.n:
        raise ValueError(f"k must be in [0, {g.n}], got {k}")
    n, m = g.n, g.m
    # Variable order: x_0..x_{n-1}, then y_0..y_{m-1}.
    c = np.concatenate([np.zeros(n), -np.ones(m)])  # linprog minimizes

    # Two rows per edge e = (u, v):  y_e - x_u ≤ 0  and  y_e - x_v ≤ 0.
    e_idx = np.arange(m)
    us = np.fromiter((u for u, _ in g.edges), dtype=np.int64, count=m)
    vs = np.fromiter((v for _, v in g.edges), dtype=np.int64, count=m)
    rows = np.concatenate([e_idx, e_idx, m + e_idx, m + e_idx])
    cols = np.concatenate([n + e_idx, us, n + e_idx, vs])
    vals = np.concatenate([np.ones(m), -np.ones(m), np.ones(m), -np.ones(m)])
    A_ub = coo_matrix((vals, (rows, cols)), shape=(2 * m, n + m)).tocsr()
    b_ub = np.zeros(2 * m)

    A_eq = coo_matrix((np.ones(n), (np.zeros(n, dtype=np.int64), np.arange(n))), shape=(1, n + m)).tocsr()
    b_eq = np.array([float(k)])

    t0 = time.perf_counter()
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=(0, 1), method=method)
    seconds = time.perf_counter() - t0
    if res.status != 0:
        raise RuntimeError(f"LP solve failed: {res.message}")
    x = np.clip(res.x[:n], 0.0, 1.0)
    return LPResult(value=-res.fun, x=x, seconds=seconds)


def top_k_round(g: Graph, x: np.ndarray, k: int) -> tuple[int, list[int]]:
    """Keep the k vertices with the largest x_v.

    Ties (x equal up to TOL) go to the higher-degree vertex, then the lower
    index, so the result is deterministic. Returns (edges, sorted vertices).
    """
    xr = np.round(np.asarray(x) / TOL)
    order = sorted(range(g.n), key=lambda v: (-xr[v], -g.degree(v), v))
    chosen = sorted(order[:k])
    return g.edges_in(chosen), chosen


def randomized_round(
    g: Graph, x: np.ndarray, k: int, trials: int = 50, seed: int | None = 0
) -> tuple[int, list[int], float]:
    """Sample k distinct vertices with probability proportional to x, `trials` times.

    Each trial draws exactly k vertices without replacement, weighted by x
    (no repair step needed). Returns (best edges, best vertices, mean edges).
    """
    rng = np.random.default_rng(seed)
    p = np.clip(np.asarray(x, dtype=float), 0.0, None)
    support = int(np.sum(p > TOL))
    if support < k:  # cannot happen for a valid LP solution, but stay safe
        p = p + TOL
    p = p / p.sum()
    best_e, best_s, total = -1, [], 0
    for _ in range(trials):
        s = sorted(int(v) for v in rng.choice(g.n, size=k, replace=False, p=p))
        e = g.edges_in(s)
        total += e
        if e > best_e:
            best_e, best_s = e, s
    return best_e, best_s, total / trials
