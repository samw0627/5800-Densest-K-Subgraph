"""The algorithms/ implementations (adjacency matrix) agree with dks/ on CNAM graphs."""
from pathlib import Path

import pytest

from algorithms.greedy_peeling import greedy_peeling_am
from algorithms.lp_module import linear_solver
from algorithms.lp_top_k import lp_top_k_am, top_k_rounding
from dks import greedy_peel, load_kcluster
from dks.lp import solve_lp, top_k_round
from scripts.read_dataset import load_graph_am
import numpy as np

DATASET = Path(__file__).resolve().parent.parent / "Dataset"
FILES = ["PB1_d025.txt", "PB2_d05.txt", "PB3_d075.txt", "ALEA1n80_d05_method2.txt"]


@pytest.mark.parametrize("name", FILES)
def test_matches_dks(name):
    M, g = load_graph_am(name), load_kcluster(DATASET / name)
    assert M.shape[0] == g.n and M.sum() // 2 == g.m
    for k in (g.n // 4, g.n // 2, 3 * g.n // 4):
        assert greedy_peeling_am(M, k)[1] == greedy_peel(g, k)[0]
        x, lp = linear_solver(M, k), solve_lp(g, k)
        iu = np.argwhere(np.triu(M, 1))
        assert np.minimum(x[iu[:, 0]], x[iu[:, 1]]).sum() == pytest.approx(lp.value, abs=1e-6)
        assert lp_top_k_am(M, k)[1] == top_k_round(g, lp.x, k)[0]


def test_top_k_tie_break():
    x = np.full(5, 0.4)  # uniform LP solution, k = 2
    assert list(top_k_rounding(x, 2, degrees=[1, 3, 0, 3, 2])) == [1, 3]
    assert list(top_k_rounding(x, 2)) == [0, 1]
    assert list(top_k_rounding(np.array([0.1, 0.9, 0.5]), 2, degrees=[9, 0, 0])) == [1, 2]
