from scripts.read_dataset import load_graph_am
from algorithms.greedy_peeling import greedy_peeling_am
import time


filename = "PB1_d05.txt"
k = 8

def run_greedy_peeling_algorithm(filename, k):
    M = load_graph_am(filename)

    start = time.perf_counter()

    nodes, edge_count = greedy_peeling_am(M, k)

    end = time.perf_counter()

    print(f"Dataset: {filename}")
    print(f"Number of nodes: {M.shape[0]}")
    print(f"Number of edges: {M.sum() // 2}")
    print(f"k: {k}")
    print(f"Selected nodes: {nodes + 1}")
    print(f"Subgraph edges: {edge_count}")
    print(f"Execution time: {end - start:.8f} seconds")


if __name__ == "__main__":
    run_greedy_peeling_algorithm(filename=filename, k=k)