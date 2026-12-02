import time
from scripts.read_dataset import load_graph_am
from algorithms.lp_randomized_rounding import lp_randomized_rounding_am

filename = "PB1_d05.txt"
k = 8

def run_lp_algorithm(filename, k):
    M = load_graph_am(filename)

    start = time.perf_counter()
    nodes, edge_count = lp_randomized_rounding_am(M, k)
    end = time.perf_counter()

    print(f"Dataset: {filename}")
    print(f"Number of nodes: {M.shape[0]}")
    print(f"Number of edges: {M.sum() // 2}")
    print(f"k: {k}")
    print(f"Selected nodes: {nodes + 1}")
    print(f"Subgraph edges: {edge_count}")
    print(f"Execution time: {end - start:.8f} seconds")


if __name__ == "__main__":
    run_lp_algorithm(filename=filename, k=k)