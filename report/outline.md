# Report Outline (2 pages)

**Working title:** *How Close Do Practical Algorithms Get? An Empirical Study of Densest k-Subgraph*

**Thesis:** On standard random benchmarks, simple greedy peeling gets within about 1% of the optimum in milliseconds. The LP relaxation, despite its theoretical appeal, is uninformative on these graphs: its solution is uniform on 255 of 270 problems. The LP becomes exact only when the dense subgraph stands out sharply from its background (k ≳ p·n).

Page budget: about 2 pages with 2 figures and 2 small tables. Approximate allocations are given per section.

**Main figure (Figure 1):** `results/compare_benchmark.png`. It shows all three approaches (exact, greedy, LP) on the same graphs, with runtime and solution quality side by side.

---

## 1. Introduction (~0.25 page)

- DkS: given G and k, find k vertices inducing the most edges. Mention one or two applications (community detection, fraud rings).
- NP-hard (reduction from max clique) and hard to approximate: best known guarantee O(n^(1/4+ε)) (Bhaskara et al., 2010).
- Our angle: measure, rather than prove, how close practical algorithms get to known optima and where they break.
- Contributions, one line each:
  1. Exact methods and how far they scale.
  2. Greedy versus LP-based approximation on 270 benchmark problems with known optima.
  3. A planted-clique sweep explaining when the LP relaxation helps.

## 2. Algorithms (~0.4 page)

- **Exact:** brute force (naive and incremental) and branch and bound (degree-ordered search, greedy incumbent, upper bound from neighbour counts). One sentence on the bound.
- **Greedy peeling** (Asahiro et al.): repeatedly remove a minimum-degree vertex. O(n/k) worst-case guarantee.
- **LP relaxation:** state the LP in 2–3 lines (max Σ y_uv, y_uv ≤ x_u, x_v, Σ x = k). Its value is an upper bound on the optimum.
- **Rounding:**
  - Top-k by x_v, with a degree tie-break.
  - Randomized: draw k vertices with probability ∝ x_v, best of 50.
- Acknowledge, without implementing: SDP relaxations, the Bhaskara et al. algorithm, integer programming.

## 3. Experimental setup (~0.25 page)

- **CNAM k-cluster benchmark:** 90 random graphs, n = 40–160, densities 25/50/75%, k ∈ {n/4, n/2, 3n/4}. That is 270 problems with published optimal edge counts, cross-checked against our branch and bound.
- **Size sweep (for Figure 1):** one graph per size, n = 10–160 at k = n/2. For n < 40 and 40 < n < 80, these are the first n vertices of a benchmark graph; otherwise they are full benchmark graphs. The exact optimum comes from branch and bound up to n ≈ 42–50 and from the published values for the full graphs.
- **Planted clique:** G(100, p) with a planted k-clique. p ∈ {0.05, 0.1, 0.25, 0.5}, k = 5–30, 5 seeds. The optimum is C(k, 2) and the vertices are known.
- **Metrics:**
  - Ratio to optimum
  - LP value ÷ optimum (how loose the bound is)
  - On planted graphs: LP tight, found an optimal set, recovered the planted set
  - Runtime
  - Asymptotic growth: fitted exponents (polynomial methods) or growth per vertex (exact methods), compared with theory
- **Environment:** pure Python; SciPy/HiGHS for the LP; 60 s limit for exact methods.

## 4. Results (~0.8 page)

### 4.1 Exact vs. approximate on the same graphs (Figure 1, main figure)

- **Figure 1:** `results/compare_benchmark.png`, at 50% density with k = n/2.
  - Left panel: runtime against n on a log scale, for brute force, branch and bound, greedy and LP + top-k.
  - Right panel: edges found ÷ exact optimum, for greedy and LP + top-k.
- **Exact methods hit a wall.** Brute force times out at n = 32 and branch and bound at n = 44. Pruning buys far more than faster counting (about 500× at n = 30), but neither reaches the benchmark sizes.
- **Greedy dominates the LP on both axes, at every n.**
  - Runtime from n = 10 to 160: greedy 5 µs → 0.7 ms, LP 0.6 ms → 0.46 s.
  - Mean ratio: greedy 0.995 (exact on 12 of 22 graphs, worst 0.962), LP 0.945 (worst 0.885).
- The LP beats the exact methods on speed only past about n = 20.
- Caption note: the shaded band (n = 44–78) has no known optimum, because those graphs are cut-down versions of larger ones and branch and bound can't solve them.

### 4.2 The pattern holds across all 270 benchmark problems (table)

- Figure 1 shows one graph per size at one density and k. This table backs the claim across the whole benchmark.
- **Table:** mean ratio 0.990 (greedy), 0.922 (LP + top-k), 0.853 (randomized). Greedy wins on all 270 problems, is exact on 44, and is within 1% on 186.
- Break the table down by k: the gap is largest at k = n/4 and at 25% density, as the brief predicted, which Figure 1 (k = n/2 only) doesn't show.
- (Optional, if space allows: `results/lp_benchmark_ratio.png` shows the same breakdown as a figure.)

### 4.3 Asymptotic scaling (table; required by the project guideline)

- Map how runtime and quality change as n grows, and fit growth rates (`results/scaling.md`). Random graphs G(n, p), k = n/2, n up to 3,200 for greedy and 1,200 for the LP.
- **Table:** fitted growth against theory.
  - Brute force: 1.96ⁿ, against Θ(C(n, n/2)), with a constant 0.31 µs per subset.
  - Branch and bound: 1.54ⁿ.
  - Greedy: n^2.2–2.4, against Θ(n²) as implemented.
  - LP with interior point: about n³.
  - LP with simplex: n^7.5 and steepening.
- Point 1: the four methods fall into three classes. Exponential (the exact methods), steep polynomial (the LP), and near-quadratic (greedy, linear in m).
- Point 2: the solver matters. The default simplex is about 90× slower than interior point at n = 300, with identical results on all 270 problems.
- Point 3, quality: every gap shrinks with n, even a random k-set's (about 1/√k, because random graphs have no dense core). So the benchmark gets easier as n grows. Greedy's gap stays about 10× smaller than the LP's at every n. The LP bound gets worse, approaching n/k.
- (Optional figure if space allows: `results/scaling_runtime.png`, log–log runtime with fitted exponents.)

### 4.4 Why: the LP is uniform

- The LP solution is x = k/n on 255 of 270 problems, with value m·k/n, 1.15–3.3× the optimum.
- Consequences:
  - Top-k reduces to "k highest-degree vertices".
  - Randomized rounding reduces to a random k-set.
  - Rounded ÷ LP is useless as a certificate (0.30 versus a true ratio of 0.88).

### 4.5 When the LP works: planted cliques (Figure 2)

- **Figure 2:** `results/lp_benchmark_planted.png`, LP tightness and optimal sets found, one panel per p.
- The LP is tight exactly when C(k, 2) > m·k/n (k ≳ p·n), in all 24 groups. There it returns the clique and certifies optimality.
- Otherwise any success comes from the degree tie-break, not the LP (p = 0.25, k ≥ 25).
- Greedy succeeds wherever the LP does, and in most other cases too. The LP's only advantage is the certificate.

## 5. Discussion and limitations (~0.2 page)

- These benchmarks have no planted structure, so the optimum is only slightly denser than the graph as a whole, which favours degree-based heuristics. Greedy's O(n/k) worst case doesn't show up here. Mention the adversarial example (if built) or note it as future work.
- The basic LP is a weak relaxation. Stronger relaxations (Sherali–Adams lifts, SDP) or exact integer programming would tighten the bound at higher cost.
- Pure Python and single-run timings, so absolute times are machine-dependent and there are no error bars.
- No real-world graphs.

## 6. Conclusion (~0.1 page)

- For practical DkS on random-like graphs, use greedy peeling: about 99% of optimum, near-linear time.
- The LP is worth its cost only when you need a certificate, and it gives one only when the dense subgraph is very distinct from the background.

## References

- Asahiro, Iwama, Tamaki, Tokuyama (2000): greedy peeling
- Bhaskara, Charikar, Chlamtác, Feige, Vijayaraghavan (2010): O(n^(1/4+ε)) approximation
- Billionnet, Elloumi, Lambert, Wiegele (2017): the CNAM benchmark instances
- Lanciano et al.: survey on densest subgraph, Sec. 3.1.1

---

## Open decisions for the team

1. **Adversarial example:** build it (a short, striking result for §5) or cite greedy's worst case only? It's the one planned experiment not done.
2. **Local search:** add it as a fourth method, or leave it out? Greedy is already at 0.99, so the gain may be small.
3. ~~Main figure~~ **Decided:** `compare_benchmark.png` is Figure 1. The planted-clique figure is Figure 2. The 270-problem breakdown is a table.
4. **Real-world graphs:** still waiting on David's recommendation.
