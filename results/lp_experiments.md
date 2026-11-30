# LP Relaxation + Rounding for DkS

These experiments measure how close an LP-based approximation gets to the true optimum. Everything comes from `experiments/benchmark_lp.py`. The raw numbers are in `lp_benchmark_cnam.csv` and `lp_benchmark_planted.csv`.

## The LP

One variable x_v per vertex and one y_uv per edge (`dks/lp.py`):

```
maximize    Σ y_uv
subject to  y_uv ≤ x_u,  y_uv ≤ x_v   for every edge uv
            Σ x_v = k,   0 ≤ x, y ≤ 1
```

With integer x this is exactly DkS, so the LP value is an **upper bound** on the optimum. It is solved with SciPy's HiGHS backend (`scipy.optimize.linprog`). The slowest solve took 6.9 s (n = 160, 75% density).

## Methods

| Method | Code | Idea |
|---|---|---|
| LP + top-k | `top_k_round` | Keep the k vertices with the largest x_v. Ties go to the higher degree, then the lower index. Deterministic. |
| LP + randomized | `randomized_round` | Draw k distinct vertices with probability ∝ x_v. Best of 50 draws (seeded); the mean is in the CSV. |
| Greedy peeling | `greedy_peel` | Baseline with no LP: repeatedly delete a minimum-degree vertex. |

## Ground truth

- **CNAM benchmark, 270 problems:** published optima from the [CNAM solutions page](https://cedric.cnam.fr/~lamberta/Library/solutions_k-cluster.html), stored in `Dataset/optima.csv`. The values are edge counts, not weighted values. They agree with branch and bound (130 on `PB1_d05` with k = 20) and with the brief's sanity check (547 on `kcluster160_050_40_3`).
- **Planted clique:** G(100, p) with a planted k-clique, so the optimum is C(k, 2). p ∈ {0.05, 0.1, 0.25, 0.5}, k ∈ {5, 10, …, 30}, 5 seeds each (120 problems).

Every result was checked: rounded value ≤ optimum ≤ LP value.

## Results

### CNAM: mean ratio to optimum (30 problems per row)

| Density | k | LP + top-k | LP + randomized | Greedy | LP value ÷ opt | Uniform LP |
|---:|---:|---:|---:|---:|---:|---:|
| 25% | n/4 | 0.768 | 0.658 | **0.968** | 2.16 | 25/30 |
| 25% | n/2 | 0.922 | 0.791 | **0.991** | 1.44 | 25/30 |
| 25% | 3n/4 | 0.982 | 0.907 | **0.998** | 1.15 | 25/30 |
| 50% | n/4 | 0.834 | 0.770 | **0.973** | 2.77 | 30/30 |
| 50% | n/2 | 0.943 | 0.868 | **0.994** | 1.65 | 30/30 |
| 50% | 3n/4 | 0.988 | 0.939 | **0.999** | 1.22 | 30/30 |
| 75% | n/4 | 0.910 | 0.866 | **0.988** | 3.30 | 30/30 |
| 75% | n/2 | 0.961 | 0.917 | **0.996** | 1.79 | 30/30 |
| 75% | 3n/4 | 0.991 | 0.961 | **0.999** | 1.27 | 30/30 |

![CNAM ratio](lp_benchmark_ratio.png)

- Greedy does better than LP + top-k on **all 270** problems. Greedy hits the exact optimum on 44 of them; top-k hits it on none.
- Worst single ratio: top-k 0.52, greedy 0.90.
- Randomized rounding does worse than top-k everywhere.

### Planted clique: how often the exact clique is returned

![Planted recovery](lp_benchmark_planted.png)

- **Sparse background (p ≤ 0.1), large enough k (k ≥ 10 at p = 0.05, k ≥ 15 at p = 0.1):** the LP solution is integral and equals the clique, so the LP finds it *and* certifies it optimal.
- **p = 0.5:** the LP is uniform on every instance and never recovers the clique. Greedy recovers it for every k ≥ 20.
- **p = 0.25:** the LP only recovers the clique at k ≥ 25.

## Why: the LP is almost always uniform

On **255 of 270** CNAM problems the solver returned x_v = k/n for every vertex, and the LP value is exactly m·k/n. (The other 15 are 25%-density graphs where a few low-degree vertices get x = 0; there are still only two distinct x values.) In those cases:

1. **The LP carries no information about which vertices to pick.** Top-k rounding is decided entirely by the tie-break, so "LP + top-k" is really "the k highest-degree vertices". Randomized rounding becomes a uniform random k-set, which is why it does worst.
2. **The upper bound is weak.** LP value ÷ optimum is 1.15–3.3, and is worst at small k. So rounded ÷ LP, the ratio you can certify without knowing the optimum, badly underestimates the real quality: for example 484 ÷ 1590 ≈ 0.30 on `kcluster160_050_40_3`, against a true ratio of 0.88.

The LP is only informative when the dense part stands out sharply from a sparse background, as with the planted clique at p ≤ 0.1. There it is exact.

## Reproduce

```bash
python3 experiments/benchmark_lp.py              # full run
python3 experiments/benchmark_lp.py --quick      # smoke run, does not overwrite CSVs
python3 experiments/benchmark_lp.py --plot-only  # redraw figures from the CSVs
python3 -m pytest tests/test_lp.py
```
