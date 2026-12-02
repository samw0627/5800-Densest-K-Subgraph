import numpy as np
from scipy.optimize import linprog


def lp_relaxation_am(M: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    n = M.shape[0]

    if not 1 <= k <= n:
        raise ValueError("Invalid k")

    # Extract edges
    # O(n^2)
    edges = np.argwhere(np.triu(M, k=1))
    m = len(edges)

    # Objective function
    c = np.zeros(n + m)
    c[n:] = -1

    # Equality constraint: sum(x) = k
    A_eq = np.zeros((1, n + m))
    A_eq[0, :n] = 1
    b_eq = np.array([k])

    # Inequality constraints
    A_ub = np.zeros((2 * m, n + m))
    b_ub = np.zeros(2 * m)

    for e, (u, v) in enumerate(edges):
        A_ub[2 * e, n + e] = 1
        A_ub[2 * e, u] = -1

        A_ub[2 * e + 1, n + e] = 1
        A_ub[2 * e + 1, v] = -1

    # Variable bounds
    bounds = [(0, 1)] * (n + m)

    # Solve LP
    result = linprog(
        c,
        A_ub=A_ub if m else None,
        b_ub=b_ub if m else None,
        A_eq=A_eq,
        b_eq=b_eq,
        bounds=bounds,
        method="highs"
    )

    if not result.success:
        raise RuntimeError(result.message)

    # Rounding: select top k nodes
    x = result.x[:n]
    nodes = np.argsort(-x, kind="stable")[:k]
    nodes = np.sort(nodes)

    # Count actual edges
    edge_count = M[np.ix_(nodes, nodes)].sum() // 2

    return nodes, int(edge_count)