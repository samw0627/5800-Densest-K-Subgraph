import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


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

    # Inequality constraints: rows 2e and 2e+1 are y_e - x_u <= 0 and y_e - x_v <= 0.
    # Sparse (4 nonzeros per edge); a dense matrix is ~1.5 GB at n = 160, density 0.75.
    e_idx = np.arange(m)
    rows = np.concatenate([2 * e_idx, 2 * e_idx, 2 * e_idx + 1, 2 * e_idx + 1])
    cols = np.concatenate([n + e_idx, edges[:, 0], n + e_idx, edges[:, 1]])
    vals = np.concatenate([np.ones(m), -np.ones(m), np.ones(m), -np.ones(m)])
    A_ub = coo_matrix((vals, (rows, cols)), shape=(2 * m, n + m)).tocsr()
    b_ub = np.zeros(2 * m)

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



