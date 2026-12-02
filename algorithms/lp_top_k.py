from algorithms.lp_module import linear_solver, count_edges
import numpy as np

def top_k_rounding(x, k: int, degrees=None):
    """Keep the k largest x_v. Ties (x equal to 7 decimals) go to the higher degree, then the lower index.

    The LP solution is often uniform (x_v = k/n), so without a degree tie-break this returns
    the first k vertices.
    """
    xr = np.round(np.asarray(x), 7)
    deg = np.zeros(len(xr)) if degrees is None else np.asarray(degrees)
    nodes = np.lexsort((np.arange(len(xr)), -deg, -xr))[:k]  # last key is the primary key

    return np.sort(nodes)

def lp_top_k_am(M: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    x = linear_solver(M, k)
    nodes = top_k_rounding(x, k, degrees=M.sum(axis=1))

    return nodes, count_edges(M, nodes)