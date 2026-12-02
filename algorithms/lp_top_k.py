from algorithms.lp_module import linear_solver, count_edges
import numpy as np

def top_k_rounding(x, k: int):
    nodes = np.argsort(-x, kind="stable")[:k]

    return np.sort(nodes)

def lp_top_k_am(M: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    x = linear_solver(M, k)
    nodes = top_k_rounding(x, k)

    return nodes, count_edges(M, nodes)