import numpy as np
from scipy.optimize import linprog


def linear_solver(M: np.ndarray, k: int, integer: bool=False) -> np.ndarray:
    n = M.shape[0]

    if not 1 <= k <= n:
        raise ValueError("Invalid k")

    edges = np.argwhere(np.triu(M, k=1))
    m = len(edges)

    # Objective function
    c = np.zeros(n + m)
    c[n:] = -1

    # Equality constraint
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

    bounds = [(0, 1)] * (n + m)

    integrality = np.full(n + m, int(integer))

    result = linprog(
        c,
        A_ub=A_ub if m else None,
        b_ub=b_ub if m else None,
        A_eq=A_eq,
        b_eq=b_eq,
        bounds=bounds,
        integrality=integrality,
        method="highs"
    )

    if not result.success:
        raise RuntimeError(result.message)

    return result.x[:n]


def count_edges(M: np.ndarray, nodes: np.ndarray) -> int:
    return int(M[np.ix_(nodes, nodes)].sum() // 2)



