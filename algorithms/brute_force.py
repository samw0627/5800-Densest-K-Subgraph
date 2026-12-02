# from scripts.read_dataset import list_datasets, load_graph
from itertools import combinations
import networkx as nx
import numpy as np

def brute_force_nx(G: nx, k: int):
    best_nodes = None
    best_edges = -1

    for nodes in combinations(G.nodes(), k):
        H = G.subgraph(nodes)
        edge_count = H.number_of_edges()

        if edge_count > best_edges:
            best_edges = edge_count
            best_nodes = nodes

        if best_edges == k * (k - 1) // 2:
            break

    return best_nodes, best_edges


def brute_force_am(M: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    n = M.shape[0]

    best_nodes = None
    best_edges = -1

    # O(n + C(n,k))
    for nodes in combinations(range(n), k):
        # O(k)
        nodes = np.array(nodes)

        # O(k^2)
        edge_count = M[np.ix_(nodes, nodes)].sum() // 2

        if edge_count > best_edges:
            best_edges = edge_count
            best_nodes = nodes

        if best_edges == k * (k - 1) / 2:
            break

    return best_nodes, int(best_edges)
