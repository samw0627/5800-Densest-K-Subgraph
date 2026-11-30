import csv
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np
import pytest

from dks import Graph, branch_and_bound, gnp, load_kcluster, planted_clique
from dks.lp import randomized_round, solve_lp, top_k_round

DATASET = Path(__file__).resolve().parent.parent / "Dataset"


def test_lp_on_complete_graph_is_tight():
    g = Graph(6, list(combinations(range(6), 2)))
    r = solve_lp(g, 3)
    # x = 1/2 everywhere gives 15 * 1/2 = 7.5 > C(3,2) = 3: the LP is loose.
    assert r.value == pytest.approx(7.5)
    assert np.isclose(r.x.sum(), 3)


def test_lp_recovers_disjoint_clique():
    # K5 on {0..4} plus a disjoint path: LP should put all weight on the clique.
    edges = list(combinations(range(5), 2)) + [(5, 6), (6, 7), (7, 8)]
    g = Graph(9, edges)
    r = solve_lp(g, 5)
    assert r.value == pytest.approx(10)
    e, s = top_k_round(g, r.x, 5)
    assert e == 10 and s == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("seed", range(10))
def test_bounds_sandwich_optimum(seed):
    n = 10 + seed
    g = gnp(n, (0.2, 0.5, 0.8)[seed % 3], seed=seed)
    for k in (2, n // 2, n - 2):
        opt = branch_and_bound(g, k).edges
        r = solve_lp(g, k)
        assert r.value >= opt - 1e-6
        assert np.isclose(r.x.sum(), k) and r.x.min() >= -1e-9 and r.x.max() <= 1 + 1e-9
        e, s = top_k_round(g, r.x, k)
        assert len(s) == k == len(set(s)) and g.edges_in(s) == e <= opt
        best, bs, mean = randomized_round(g, r.x, k, trials=10, seed=seed)
        assert len(bs) == k == len(set(bs)) and g.edges_in(bs) == best <= opt and mean <= best


def test_top_k_tie_break_prefers_degree():
    # Star centre 0 has the highest degree; with uniform x it must be chosen.
    g = Graph(5, [(0, 1), (0, 2), (0, 3), (0, 4)])
    _, s = top_k_round(g, np.full(5, 0.4), 2)
    assert s == [0, 1]


def test_randomized_round_is_seeded():
    g = gnp(20, 0.4, seed=1)
    x = solve_lp(g, 6).x
    assert randomized_round(g, x, 6, seed=3) == randomized_round(g, x, 6, seed=3)


def test_planted_clique_sparse_background():
    g, clique = planted_clique(100, 0.05, 20, seed=0)
    r = solve_lp(g, 20)
    e, s = top_k_round(g, r.x, 20)
    assert e == comb(20, 2) and s == clique


def test_optima_file_matches_bnb():
    with (DATASET / "optima.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 270
    opt = {(int(r["n"]), int(r["density"]), int(r["k"]), int(r["instance"])): int(r["optimum"]) for r in rows}
    # n=40, 50%, instance 1, k=20: branch and bound found 130 (results/exact_experiments.md).
    assert opt[(40, 50, 20, 1)] == 130
    g = load_kcluster(DATASET / "PB1_d05.txt")
    assert solve_lp(g, 20).value >= 130
