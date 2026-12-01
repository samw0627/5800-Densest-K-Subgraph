# Asymptotic Behaviour: How Runtime and Quality Scale

The project guideline asks us to infer each algorithm's asymptotic performance by mapping how runtime and output quality change as the input grows. Everything here comes from `experiments/scaling.py`. The new runtime measurements are in `scaling_runtime.csv`; the exact-method and quality data are reused from `exact_benchmark.csv` and `lp_benchmark_cnam.csv`.

## Method

- **Inputs:** random graphs G(n, p) with p ∈ {0.25, 0.5, 0.75} and k = n/2.
  - Greedy: n = 10 → 3,200.
  - LP: n = 10 → 1,200.
  - Exact methods: n = 10 → 50, from the exact benchmark.
- **Timing:** median of 3 random graphs (seeds) per point. A method stops growing n once a run exceeds 60 s.
- **Timing repeats:** runs faster than 0.2 s are repeated and averaged.
- **Polynomial methods:** fit t ≈ c·n^a on a log–log scale, using only large n (greedy n ≥ 400, interior-point LP n ≥ 300, simplex n ≥ 150) so fixed overheads at small n don't distort the exponent. Also fit t ≈ c·m^b. At fixed density m ≈ p·n²/2, so b ≈ a/2.
- **Exact methods:** fit t ≈ c·gⁿ on a log-linear scale, using points with t ≥ 1 ms. g is the multiplier per added vertex.
- **Quality:** ratio to the published optimum for n = 40 → 160 (15 problems per point), plus two theory references.
- **Limits:** fits over 1–2 decades of n are estimates, not proofs. Absolute times are pure Python on one machine.

## Runtime

![Runtime vs n](scaling_runtime.png)

| Method | Theory (k = n/2) | Measured fit | R² | Range |
|---|---|---|---|---|
| Brute force (incremental) | Θ(C(n, n/2)) ≈ 2ⁿ/√n, i.e. ×1.95 per vertex over this range | **1.96ⁿ**; constant 0.31–0.32 µs per subset | 1.000 | n = 14–30 |
| Brute force (naive) | Θ(C(n, n/2)·k) | **2.04ⁿ** (the extra ·k factor) | 1.000 | n = 14–26 |
| Branch and bound | Exponential worst case | **1.54ⁿ** (25%: 1.56ⁿ, 75%: 1.51ⁿ); search nodes grow 1.47–1.53ⁿ | 0.98–0.99 | n = 20–50 |
| Greedy peeling | Θ(n²) as implemented (n − k minimum-degree scans plus m updates) | **n^2.24 / n^2.32 / n^2.36** at 25 / 50 / 75%, i.e. ≈ m^1.1–1.2 | ≥ 0.999 | n = 400–3,200 |
| LP + top-k, interior point | Polynomial in LP size (n + m variables); no tight bound | **n^3.0 / n^2.8 / n^3.3**, i.e. ≈ m^1.4–1.6 | 0.95–0.98 | n = 300–1,200 |
| LP + top-k, simplex (HiGHS default) | Exponential worst case; this LP is highly degenerate | **n^7.5** (≈ m^3.7) and still steepening | 0.98 | n = 150–300 |

**Brute force matches theory almost exactly.** Its time per subset is constant, so runtime is just C(n, n/2) × 0.31 µs. Every +10 vertices costs about 800×.

**Branch and bound is still exponential, just with a smaller base.** Pruning lowers the base from about 2 to about 1.5 per vertex: +10 vertices costs about 76× instead of 800×. Search nodes grow at nearly the same rate as time, so the cost per node is constant and the growth comes from the search itself, not overhead. The base barely depends on density.

**Greedy is close to its Θ(n²) prediction.** The fitted exponent is 2.2–2.4 rather than 2.0. Time ÷ n² stays flat (2.6–2.8 × 10⁻⁸ s) from n = 30 to 400, then rises to 5.6 × 10⁻⁸ s at n = 3,200. That pattern points to memory and cache effects once the graph no longer fits in cache, not a worse algorithm. Denser graphs are slightly slower at the same n because the Θ(m) neighbour updates grow with density.

**The LP is the most expensive polynomial step, and the solver matters enormously.**
- **Interior point** grows about n³, or m^1.5. That's roughly one power of n worse than greedy. At n = 800 and 50% density it takes 8.2 s against greedy's 0.022 s, about 370× slower, and the gap widens with n.
- **Simplex**, HiGHS's default and the method behind every earlier LP result, fits n^7.5 and is still getting steeper (×11 from n = 200 to 250). It reaches 62 s at n = 300, where interior point takes 0.70 s.
- **Both give the same answers.** On all 270 benchmark problems the two methods return identical LP values and top-k sets, and interior point is 6.4× faster in total (27 s against 173 s). The earlier results are unchanged either way. `solve_lp(..., method="highs-ipm")` switches solvers; the default is unchanged so the published numbers reproduce exactly.

**Small n behaves differently.** Every solve pays about 0.5–1 ms of fixed solver overhead, so at small n the LP is the slowest method. At 50% density, brute force is faster than it up to n ≈ 14 and branch and bound up to n ≈ 20. Asymptotic rankings only take over past these crossovers.

So, at k = n/2, the four approaches fall into three classes:
- **Exponential:** brute force (≈ 2ⁿ) and branch and bound (≈ 1.5ⁿ).
- **Polynomial but steep:** the LP (≈ n³, needs interior point).
- **Near-quadratic:** greedy (≈ n², linear in the number of edges).

## Output quality

![Quality vs n](scaling_quality.png)

Gap = 1 − edges found ÷ optimum, averaged over 15 benchmark problems per point (5 instances × 3 densities):

| k | Greedy gap, n = 40 → 160 | LP + top-k gap | Random k-set gap | Fitted gap ∝ n^a (greedy / LP / random) |
|---|---|---|---|---|
| n/4 | 0.031 → 0.019 | 0.207 → 0.138 | 0.426 → 0.291 | −0.31 / −0.28 / −0.28 |
| n/2 | 0.009 → 0.006 | 0.082 → 0.044 | 0.271 → 0.160 | −0.44 / −0.42 / −0.39 |
| 3n/4 | 0.0018 → 0.0006 | 0.020 → 0.009 | 0.142 → 0.077 | −0.73 / −0.59 / −0.45 |

"Random k-set" is the expected value of a uniformly random k-set, m·C(k,2)/C(n,2), divided by the optimum. It's a baseline, not a method we ran.

**Every method's gap shrinks as n grows.** In a random graph with k = cn, the optimum is only slightly above the average-density value p·C(k, 2): the excess is Θ(k^1.5) edges, a relative excess of Θ(1/√k). So even a random k-set approaches ratio 1 at about n^−0.5, up to log factors. Its fitted −0.28 to −0.45 is consistent with that rate approached slowly. On these benchmarks the problem gets *easier* as n grows, and good ratios at large n say more about the graphs than about the algorithm.

**The ranking holds at every size.** Greedy's gap is about 10× smaller than the LP's, and the LP's about 3× smaller than random's. The gaps shrink at similar rates, so the ratio between methods stays roughly constant: greedy's advantage neither fades nor grows with n.

**The LP upper bound gets *worse* with n.** LP value ÷ optimum rises with n toward its limit n/k for random graphs: 4, 2 and 4/3 for k = n/4, n/2, 3n/4. It does so because the uniform LP value m·k/n grows like p·n·k/2 while the optimum grows like p·k²/2. At n = 160 it is already 2.89, 1.69 and 1.23. As a certificate of solution quality, the LP becomes asymptotically useless on random graphs.

**Caveat:** quality uses ground truth, so it covers only n = 40 → 160, a factor of 4. The exponents are rough. The theory references (gap ∝ 1/√k, LP ÷ optimum → n/k) are what make the trend interpretable.

## Reproduce

```bash
python3 experiments/scaling.py              # full sweep, about 15–25 minutes
python3 experiments/scaling.py --quick      # smoke run, does not overwrite the CSV
python3 experiments/scaling.py --plot-only  # refit and redraw from the CSVs
```
