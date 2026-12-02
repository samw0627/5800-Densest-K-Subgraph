from algorithms.lp_module import linear_solver, count_edges
import numpy as np


def randomized_rounding(x: np.ndarray,k: int, rng: np.random.Generator) -> np.ndarray:
    x = np.clip(x, 0, 1)
    p = x / x.sum()

    return rng.choice(len(x), size=k, replace=False, p=p)

def lp_randomized_rounding_am(M: np.ndarray, k: int, trials: int = 100, seed: int = 123) -> tuple[np.ndarray, int]:
    x = linear_solver(M, k)
    rng = np.random.default_rng(seed)

    best_nodes = None
    best_edges = -1

    for _ in range(trials):
        nodes = randomized_rounding(x, k, rng)
        edges = count_edges(M, nodes)

        if edges > best_edges:
            best_nodes = nodes
            best_edges = edges

        if best_edges == k * (k - 1) // 2:
            break

    return np.sort(best_nodes), best_edges