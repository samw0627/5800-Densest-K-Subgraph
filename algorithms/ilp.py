from algorithms.lp_module import linear_solver, count_edges
import numpy as np

def ilp_am(M: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    x = linear_solver(M, k, integer=True)
    nodes = np.where(x > 0.5)[0]

    return nodes, count_edges(M, nodes)