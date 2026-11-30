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

### Planted clique

Three things are measured for each graph:

- **LP tight:** the LP value equals C(k, 2). Then the LP solution is exactly the clique (x = 1 on it, 0 elsewhere), so the LP both finds the optimum and *proves* it optimal, with no ground truth needed.
- **Found an optimal k-set:** the method returned some k-set with C(k, 2) edges, i.e. some k-clique.
- **Recovered:** the method returned exactly the planted vertex set. This is stricter. When k is small and the background is dense, random edges can form *another* k-clique, and returning it is optimal but does not count as recovery. That happened for greedy in 7 cases, all at k = 5 (2 at p = 0.25, 5 at p = 0.5). LP + top-k had none. Both counts are in `lp_benchmark_planted.csv`.

![Planted clique](lp_benchmark_planted.png)

#### When the LP is tight

The LP is effectively choosing between concentrating on the clique (worth C(k, 2)) and spreading evenly with x = k/n (worth m·k/n). Roughly, the clique wins when k > p·n, the expected background degree. "Even spread ÷ optimum" below is m·k/n ÷ C(k, 2); the LP is tight when it is below 1.

| p | k | p·n | LP tight | Even spread ÷ optimum | LP + top-k optimal | Greedy optimal |
|---:|---:|---:|---:|---:|---:|---:|
| 0.05 | 5 | 5 | 0/5 | 1.24 | 0/5 | 5/5 |
| 0.05 | 10–30 | 5 | **5/5** | 0.44–0.64 | 5/5 | 5/5 |
| 0.1 | 5 | 10 | 0/5 | 2.40 | 0/5 | 2/5 |
| 0.1 | 10 | 10 | 0/5 | 1.16 | 0/5 | 5/5 |
| 0.1 | 15–30 | 10 | **5/5** | 0.61–0.84 | 5/5 | 5/5 |
| 0.25 | 5 | 25 | 0/5 | 6.21 | 0/5 | 2/5 |
| 0.25 | 10 | 25 | 0/5 | 2.82 | 0/5 | 4/5 |
| 0.25 | 15–20 | 25 | 0/5 | 1.45–1.84 | 0/5 | 5/5 |
| 0.25 | 25 | 25 | 0/5 | 1.21 | 4/5 | 5/5 |
| 0.25 | 30 | 25 | 0/5 | 1.08 | 5/5 | 5/5 |
| 0.5 | 5 | 50 | 0/5 | 12.46 | 0/5 | 5/5 |
| 0.5 | 10 | 50 | 0/5 | 5.61 | 0/5 | 0/5 |
| 0.5 | 15 | 50 | 0/5 | 3.62 | 0/5 | 2/5 |
| 0.5 | 20–30 | 50 | 0/5 | 1.87–2.72 | 0/5 | 5/5 |

The rule matches all 24 (p, k) groups: the LP is tight in every group where the even spread is worth less than the clique, and in no group where it is worth more. This is an empirical pattern, not a proof, since the even spread isn't the only fractional solution available to the LP.

**Correction to an earlier reading.** At p = 0.25 with k = 25 and 30, LP + top-k does return the clique, but the LP is *not* tight there: its value is the even-spread value. The clique wins only because its vertices have k − 1 extra neighbours, and degree is the tie-break. That success belongs to the degree heuristic, not the LP, the same as on the CNAM graphs.

**Takeaways:**

- The LP is exact, and certifies optimality, only when the planted clique is much denser than the background (k ≳ p·n).
- Everywhere else it returns the even-spread bound m·k/n, and any good rounding comes from the degree tie-break.
- Greedy finds an optimal set in every case where the LP is tight, and in many more. The LP's only advantage is the certificate.

## Why: the LP is almost always uniform

On **255 of 270** CNAM problems the solver returned x_v = k/n for every vertex, and the LP value is exactly m·k/n. (The other 15 are 25%-density graphs where a few low-degree vertices get x = 0; there are still only two distinct x values.) In those cases:

1. **The LP carries no information about which vertices to pick.** Top-k rounding is decided entirely by the tie-break, so "LP + top-k" is really "the k highest-degree vertices". Randomized rounding becomes a uniform random k-set, which is why it does worst.
2. **The upper bound is weak.** LP value ÷ optimum is 1.15–3.3, and is worst at small k. So rounded ÷ LP, the ratio you can certify without knowing the optimum, badly underestimates the real quality: for example 484 ÷ 1590 ≈ 0.30 on `kcluster160_050_40_3`, against a true ratio of 0.88.

The LP is only informative when the dense part stands out sharply from its background (planted clique with k ≳ p·n). There it is exact and certifies optimality.

## Reproduce

```bash
python3 experiments/benchmark_lp.py              # full run
python3 experiments/benchmark_lp.py --quick      # smoke run, does not overwrite CSVs
python3 experiments/benchmark_lp.py --plot-only  # redraw figures from the CSVs
python3 -m pytest tests/test_lp.py
```
