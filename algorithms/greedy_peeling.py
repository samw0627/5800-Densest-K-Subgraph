def greedy_peeling(G, k):
    H = G.copy()

    while H.number_of_nodes() > k:
        v = min(H.degree, key=lambda x: x[1])[0]
        H.remove_node(v)

    return H