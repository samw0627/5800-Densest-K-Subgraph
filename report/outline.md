# Report Outline (2 pages)

**Working title:** *How Close Do Practical Algorithms Get? An Empirical Study of Densest k-Subgraph*

**Thesis:** As inputs grow, the exact methods grow exponentially (≈ 1.96ⁿ and ≈ 1.54ⁿ), the LP relaxation grows about n³, and greedy peeling grows about n². Greedy is also the most accurate of the approximations: within about 1% of the optimum on 270 benchmark problems, with a gap about 10× smaller than the LP's at every size. The LP is uninformative on these random graphs: its solution is uniform on 255 of 270 problems, and its bound gets worse as n grows. It becomes exact only when the dense subgraph stands out sharply from its background (k ≳ p·n).

Page budget: about 2 pages with 2 figures and 1–2 small tables. Approximate allocations are given per section.

**Figures:**
- **Figure 1:** `results/scaling_runtime.png`, runtime against n (log–log) for all methods, with fitted growth rates.
- **Figure 2:** `results/scaling_quality.png`, optimality gap against n, and the LP bound against n.

---

## 1. Introduction (~0.25 page)

- DkS: given G and k, find k vertices inducing the most edges. Mention one or two applications (community detection, fraud rings).
- NP-hard (reduction from max clique) and hard to approximate. The best known guarantee is O(n^(1/4+ε)) (Bhaskara et al., 2010). Even strong SDP relaxations have n^Ω(1) integrality gaps.
- Our angle: measure, rather than prove, how runtime and solution quality scale with input size, against known optima.
- Contributions, one line each:
  1. Asymptotic runtime of exact, LP-based and greedy methods, with fitted growth rates compared against theory.
  2. Solution quality on 270 benchmark problems with known optima, and how it changes with n.
  3. Why the LP relaxation fails on random graphs, and when it succeeds (planted cliques).

## 2. Algorithms (~0.4 page)

- **Exact:** brute force and branch and bound (degree-ordered search, greedy incumbent, upper bound from neighbour counts). One sentence on the bound.
- **Greedy peeling** (Asahiro et al.): repeatedly remove a minimum-degree vertex. Worst-case guarantee O(n/k); Θ(n²) as implemented.
- **LP relaxation:** state the LP in 2–3 lines (max Σ y_uv, y_uv ≤ x_u, y_uv ≤ x_v, Σ x_v = k, 0 ≤ x, y ≤ 1). Its value is an upper bound on the optimum. Solved with HiGHS.
- **Rounding**, one sentence: *We use the two standard rounding schemes, deterministic top-k thresholding (degree tie-break) and Raghavan–Thompson randomized rounding (best of 50), as simple representatives of deterministic and randomized rounding.*
- Related work, without implementing:
  - Stronger relaxations: Feige & Langberg SDP; Ye & Zhang, a 1.7048-approximation for k = n/2; Bhaskara et al.
  - The practical exact state of the art: SDP-bounded branch and bound and quadratic convex reformulation (Malick & Roupin; Krislock et al.; Billionnet et al.). These produced the benchmark optima.
  - Scalable heuristics: spectral search (Papailiopoulos et al.) and Lovász-extension ADMM (Konar & Sidiropoulos).

## 3. Experimental setup (~0.25 page)

Draft paragraph:

> *We use two sources of ground truth. Our main test set is the CNAM k-cluster benchmark (Billionnet et al.): 90 random graphs with n = 40–160 and edge density 25%, 50% or 75%, each paired with k ∈ {n/4, n/2, 3n/4} for 270 problems. Its published optimal values agree with our branch and bound wherever the latter finishes. These graphs contain no planted dense subgraph, so the optimum is only slightly denser than the graph overall. To test recovery of hidden structure, we also generate G(100, p) graphs with a planted k-clique (p = 0.05–0.5, k = 5–30, 5 seeds), whose optimum is C(k, 2) by construction. Exact methods are timed at k = n/2 on induced subgraphs of benchmark graphs (the first n vertices), n = 10–50. Greedy and the LP are timed on G(n, p) graphs up to n = 3,200 and n = 1,200, where no optimum is needed.*

- **Metrics:**

  | Metric | What it measures | Algorithms |
  |---|---|---|
  | Ratio to optimum (edges found ÷ optimal edges) | Solution quality against the known optimum | Greedy, LP + top-k, LP + randomized (exact methods are 1 by definition and are used to verify the optima) |
  | Optimality gap vs n (1 − ratio, fitted as ∝ n^a) | How solution quality changes as the input grows | Greedy, LP + top-k; a random k-set as a reference baseline |
  | LP value ÷ optimum | How loose the LP's upper bound is, and how that changes with n (limit n/k) | LP relaxation |
  | Uniform LP solution (every x_v = k/n) | Whether the LP solution carries any information for rounding to use | LP relaxation |
  | Runtime (seconds) | Speed at a given input size | All: brute force, branch and bound, greedy, LP (interior point and simplex) |
  | Fitted runtime growth | Asymptotic runtime: t ≈ c·n^a for polynomial methods, t ≈ c·gⁿ for exact methods, compared with theory | n^a: greedy, LP. gⁿ: brute force, branch and bound |
  | Time per subset / search nodes | Whether runtime is explained by the size of the search | Brute force (per subset), branch and bound (nodes) |
  | LP tight (LP value = optimum), planted graphs | Whether the LP finds the optimum and proves it optimal | LP relaxation |
  | Optimal set found, planted graphs | Success when the planted clique may not be the only optimum | Greedy, LP + top-k |

- **Environment:** pure Python; SciPy/HiGHS for the LP; 60 s limit for exact methods; median of 3 graphs per point in the scaling sweep.

## 4. Results (~0.8 page)

### 4.1 Asymptotic runtime (Figure 1)

- **Figure 1:** `results/scaling_runtime.png`, G(n, 0.5), k = n/2, log–log, every method from n = 10.
- **Table: fitted growth against theory**

  | Method | Measured | Theory |
  |---|---|---|
  | Brute force | ≈ 1.96ⁿ; constant 0.31 µs per subset | Θ(C(n, n/2)) ≈ 2ⁿ/√n |
  | Branch and bound | ≈ 1.54ⁿ (time and search nodes alike) | Exponential |
  | Greedy | ≈ n^2.2–2.4 (≈ m^1.1–1.2) | Θ(n²) as implemented |
  | LP, interior point | ≈ n^2.8–3.3 | Polynomial |
  | LP, simplex (default) | ≈ n^7.5 and steepening | Exponential worst case |

- **Point 1: three classes.** Exponential (the exact methods, 60 s limit reached at n = 30 for brute force and n = 40–50 for branch and bound), steep polynomial (the LP), and near-quadratic (greedy).
- **Point 2: pruning changes the base, not the class.** Branch and bound turns +10 vertices from about 800× slower into about 76× slower. It's still exponential.
- **Point 3: the solver matters.** Simplex takes 62 s at n = 300 where interior point takes 0.70 s, with identical results on all 270 problems.
- **Point 4: small n is different.** The LP's fixed overhead (about 1 ms) makes it slower than branch and bound up to n ≈ 20. Asymptotic rankings take over only past these crossovers.
- Caption note: greedy's extra exponent above 2 is a memory effect. Time ÷ n² is flat up to n = 400 and only rises after that.

### 4.2 Solution quality as n grows (Figure 2 + table)

- **Figure 2:** `results/scaling_quality.png`.
  - Left panel: gap against n at k = n/2 for greedy, LP + top-k and a random k-set.
  - Right panel: LP value ÷ optimum against n, approaching n/k.
- **Table, all 270 problems:** mean ratio 0.990 (greedy), 0.922 (LP + top-k), 0.853 (randomized). Greedy wins on every problem, is exact on 44, and is within 1% on 186. Break the table down by k: the gap is largest at k = n/4.
- **Point 1: every gap shrinks with n,** even a random k-set's (≈ 1/√k), because random graphs have no dense core. The benchmark gets easier as n grows, so good ratios at large n say as much about the graphs as about the algorithms.
- **Point 2: the ranking is stable.** Greedy's gap stays about 10× smaller than the LP's at every n, so its advantage neither fades nor grows.
- **Point 3: the LP bound gets worse with n.** LP value ÷ optimum approaches n/k (4, 2, 1.33). As a quality certificate the LP becomes asymptotically useless here.
- Caveat: quality is measured only over n = 40–160 (where optima exist), so those exponents are rough.

### 4.3 Why the LP fails: uniform solutions

- The LP solution is x = k/n on 255 of 270 problems, with value m·k/n, 1.15–3.3× the optimum.
- **The rounding isn't the bottleneck.**
  - With uniform x, randomized rounding equals a random k-set (mean ratio 0.800 for both).
  - Top-k's better score (0.927) comes only from its degree tie-break.
  - Whenever the LP was integral, top-k was optimal (all 45 tight planted instances).

### 4.4 When the LP works: planted cliques (text only)

- G(100, p) with a planted k-clique: the LP is tight exactly when C(k, 2) > m·k/n, i.e. k ≳ p·n, in all 24 (p, k) groups. There it returns the clique and certifies optimality.
- Greedy finds an optimal set wherever the LP does, and in most other cases too (for example every k ≥ 20 at p = 0.5, where the LP never does). The LP's only advantage is the certificate.
- (Optional figure if space allows: `results/lp_benchmark_planted.png`.)

## 5. Discussion and limitations (~0.2 page)

- All graphs are random. The benchmarks have no planted structure, which favours degree-based heuristics, and greedy's O(n/k) worst case doesn't show up. Mention the adversarial example (if built) or note it as future work.
- The basic LP is the weakest relaxation. This is consistent with the n^Ω(1) gap barrier even for strong SDPs. Stronger relaxations or SDP-based exact solvers would tighten the bound at much higher cost.
- Fits span 1–2 decades of n: estimates, not proofs. Pure Python on one machine.
- No real-world graphs.

## 6. Conclusion (~0.1 page)

- For practical DkS on random-like graphs, use greedy peeling: about 99% of optimum and about n² time, against n³ for the LP and exponential time for exact search.
- The LP is worth its cost only when you need a certificate, and it gives one only when the dense subgraph is very distinct from the background.

## References

- Asahiro, Iwama, Tamaki, Tokuyama (2000): greedy peeling
- Bhaskara, Charikar, Chlamtác, Feige, Vijayaraghavan (2010): O(n^(1/4+ε)) approximation; SDP integrality gaps
- Billionnet, Elloumi, Lambert, Wiegele (2017): the CNAM benchmark instances
- Feige & Langberg; Ye & Zhang: SDP-based approximations
- Malick & Roupin; Krislock et al.: SDP-based branch and bound
- Papailiopoulos et al.; Konar & Sidiropoulos: scalable heuristics
- Raghavan & Thompson (1987): randomized rounding
- Lanciano, Miyauchi, Fazzone, Bonchi: survey on densest subgraph, Sec. 3.1.1

(Check years and venues for the survey-cited works against the survey's reference list before submitting.)

---

## Open decisions for the team

1. **Adversarial example:** build it (a short, striking result for §5) or cite greedy's worst case only? It's the one planned experiment not done.
2. **Local search:** add it as a fourth method, or leave it out? Greedy is already at 0.99, so the gain may be small.
3. ~~Figures~~ **Decided:** Figure 1 is `scaling_runtime.png`, Figure 2 is `scaling_quality.png`. The planted-clique results are text only (figure optional). `compare_benchmark.png` is not used.
4. **Real-world graphs:** still waiting on David's recommendation.
