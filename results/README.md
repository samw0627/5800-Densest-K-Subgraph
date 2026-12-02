# Results Summary

This file collects the main findings from every experiment so far. The details are in the two write-ups:

- [`exact_experiments.md`](exact_experiments.md): brute force and branch and bound (`experiments/benchmark_exact.py`)
- [`lp_experiments.md`](lp_experiments.md): LP relaxation + rounding versus greedy peeling (`experiments/benchmark_lp.py`)
- [`scaling.md`](scaling.md): asymptotic runtime and quality as the input grows (`experiments/scaling.py`)

## Algorithms

| Method | Type | Code | Where it was tested |
|---|---|---|---|
| Brute force (naive, incremental) | Exact | `dks/brute_force.py` | Subgraphs of benchmark graphs, n ≤ 32 |
| Branch and bound | Exact | `dks/branch_and_bound.py` | Subgraphs of benchmark graphs, n ≤ 50 |
| Greedy peeling | Heuristic | `greedy_peel` in `dks/branch_and_bound.py` | All 270 CNAM problems + 120 planted graphs |
| LP + top-k rounding | LP-based approximation | `dks/lp.py` | All 270 CNAM problems + 120 planted graphs |
| LP + randomized rounding (best of 50) | LP-based approximation | `dks/lp.py` | All 270 CNAM problems + 120 planted graphs |

## Ground truth

- **CNAM benchmark:** 90 graphs × 3 values of k = 270 problems, n = 40–160, densities 25/50/75%. The published optimal edge counts are in `Dataset/optima.csv`. They agree with branch and bound where both are available. The source doesn't publish the optimal vertex sets.
- **Planted clique:** G(100, p) with a planted k-clique. The optimum is C(k, 2), and the planted vertices are known. p ∈ {0.05, 0.1, 0.25, 0.5}, k ∈ {5, …, 30}, 5 seeds each (120 graphs).

## Key numbers

### 1. Exact methods stop scaling around n ≈ 40–50 (k = n/2, 60 s limit)

| Method | Largest n solved |
|---|---|
| Naive brute force | 26 |
| Incremental brute force | 30 |
| Branch and bound (25% / 50% / 75%) | 50 / 42 / 40 |

None of them reaches the full benchmark sizes (n = 80–160).

### 2. Greedy is near-optimal on CNAM; the LP is not

| | LP + top-k | LP + randomized | Greedy |
|---|---:|---:|---:|
| Mean ratio to optimum (all 270) | 0.922 | 0.853 | **0.990** |
| Range of group means (density × k) | 0.77–0.99 | 0.66–0.96 | 0.97–0.999 |
| Worst single problem | 0.52 (14/27) | — | 0.90 (36/40) |
| Problems solved exactly | 0 | — | 44 |
| Problems within 1% of optimum | — | — | 186 |
| Mean time at n = 160 | 2.0 s (LP solve) | — | 1.2 ms |

- Greedy does better than LP + top-k on all 270 problems.
- Every method does worst at k = n/4 and best at k = 3n/4.

### 3. Why the LP fails on random graphs

- On 255 of 270 CNAM problems, the LP returns x_v = k/n for every vertex. Its value is then just m·k/n, which is 1.15–3.3× the optimum.
- With all x equal, top-k rounding just picks the k highest-degree vertices (the tie-break), and randomized rounding picks a uniformly random k-set.
- Because the bound is so loose, rounded ÷ LP can't certify quality. For example it gives 0.30 where the true ratio is 0.88.

### 4. Planted clique: when the LP works

- **The LP is tight (LP value = C(k, 2)) when C(k, 2) > m·k/n, roughly k > p·n.** That holds in all 24 (p, k) groups. There the LP returns exactly the clique and proves it optimal.
- **Elsewhere:** the LP gives the even-spread bound, and any recovery by top-k comes from the degree tie-break. For example, at p = 0.25 with k = 25–30, top-k recovers the clique but the LP is not tight.
- **Greedy** finds an optimal set wherever the LP is tight, and also in most cases where it isn't (for example every k ≥ 20 at p = 0.5).
- **The planted set isn't always the unique optimum.** At k = 5, greedy returned a different optimal 5-clique 7 times.

### 5. All four methods on the same graphs

`experiments/benchmark_compare.py` runs greedy and LP + top-k on the graph sequence from the exact benchmark (n = 10–160, k = n/2). The brute-force and branch-and-bound times are reused from `exact_benchmark.csv`. The exact optimum comes from branch and bound for n ≤ 42–50 (depending on density) and from the published values for the full graphs. There is no known optimum for the induced subgraphs in between.

![Exact vs approximate](compare_benchmark.png)

| | 25% | 50% | 75% |
|---|---:|---:|---:|
| Graphs with a known optimum | 26 | 22 | 21 |
| Greedy: exact / worst / mean ratio | 12 / 0.962 / 0.990 | 12 / 0.962 / 0.995 | 10 / 0.976 / 0.995 |
| LP + top-k: exact / worst / mean ratio | 6 / 0.843 / 0.928 | 3 / 0.885 / 0.945 | 3 / 0.926 / 0.961 |
| Branch and bound slower than the LP from n = | 24 | 22 | 20 |

At 50% density:
- **Greedy** goes from 5 µs at n = 10 to 0.7 ms at n = 160.
- **LP + top-k** goes from 0.6 ms to 0.46 s.
- **Branch and bound** goes from 47 µs to 26 s at n = 42, and times out at n = 44.
- **Brute force** times out at n = 32.

Greedy is the fastest method at every n and is also more accurate than the LP. The LP is only "fast" compared with the exact methods once n > 20.

### 6. Asymptotic behaviour (see `scaling.md`)

Fitted at k = n/2:

| Method | Runtime growth | Theory |
|---|---|---|
| Brute force | ≈ 1.96ⁿ (constant 0.31 µs per subset) | Θ(C(n, n/2)) |
| Branch and bound | ≈ 1.54ⁿ (time and search nodes alike) | Exponential |
| Greedy peeling | ≈ n^2.2–2.4 (≈ m^1.1–1.2), measured n = 10 to 3,200 | Θ(n²) as implemented |
| LP + top-k, interior point | ≈ n^2.8–3.3 (≈ m^1.4–1.6), measured up to n = 1,200 | Polynomial |
| LP + top-k, simplex (default) | ≈ n^7.5 and steepening; 62 s at n = 300 | Exponential worst case |

- **Solver choice:** interior point gives identical results on all 270 benchmark problems and is 6.4× faster in total. Use `solve_lp(..., method="highs-ipm")`.
- **Quality:** every method's optimality gap shrinks with n (greedy about n^−0.3 to n^−0.7). Even a random k-set's gap shrinks, like about 1/√k, because random graphs have no dense core. Greedy's gap stays about 10× smaller than the LP's at every n.
- **The LP bound gets worse with n:** LP value ÷ optimum rises toward n/k (4, 2, 1.33).

## Not done yet (from the top-level `README.md`)

- Adversarial example where greedy peeling fails
- Local search after greedy or rounding
- Exact integer program (needed only if CNAM vertex sets or larger exact runs are required)
- Repeated runs / error bars for the exact-method timings
- Real-world graphs (question for David)
