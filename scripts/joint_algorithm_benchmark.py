from algorithms.brute_force import brute_force_am
from algorithms.greedy_peeling import greedy_peeling_am
from algorithms.lp import lp_relaxation_am
from scripts.read_dataset import load_graph_am

import time

def main(filename, k):
    M = load_graph_am(filename)

    algorithms = [
        ("Brute Force", brute_force_am),
        ("Greedy Peeling", greedy_peeling_am),
        ("LP Relaxation", lp_relaxation_am)
    ]

    print(f"Dataset: {filename}")
    print(f"Number of nodes: {M.shape[0]}")
    print(f"Number of edges: {M.sum() // 2}")
    print(f"k: {k}")

    for name, algorithm in algorithms:
        start = time.perf_counter()
        nodes, edge_count = algorithm(M, k)
        end = time.perf_counter()

        print(f"\nAlgorithm: {name}")
        print(f"Selected nodes: {nodes + 1}")
        print(f"Subgraph edges: {edge_count}")
        print(f"Execution time: {end - start:.8f} seconds")


if __name__ == "__main__":
    main("PB1_d05.txt", 5)