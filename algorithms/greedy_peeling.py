import networkx as nx
import numpy as np

def greedy_peeling_nx(G: nx.Graph, k: int) -> nx.graph:
    H = G.copy()

    while H.number_of_nodes() > k:
        v = min(H.degree, key=lambda x: x[1])[0]
        H.remove_node(v)

    return H


# O(n^2)
def greedy_peeling_am(M: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    n = M.shape[0]

    if not 1 <= k <= n:
        raise ValueError("Invalid k")

    # O(n^2)
    degrees = M.sum(axis=1, dtype=float)
    # O(n)
    selected = np.ones(n, dtype=bool)

    # O(n-k)
    for _ in range(n - k):
        # O(n)
        v = np.argmin(degrees)

        # O(n)
        degrees -= M[v]
        selected[v] = False
        degrees[v] = np.inf

    # O(n)
    nodes = np.where(selected)[0]

    # O(k^2)
    edge_count = M[np.ix_(nodes, nodes)].sum() // 2

    return nodes, int(edge_count)