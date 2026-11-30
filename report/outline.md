# Report Outline (2 pages)

**Working title:** *How Close Do Practical Algorithms Get? An Empirical Study of Densest k-Subgraph*

**Thesis:** On standard random benchmarks, simple greedy peeling gets within about 1% of the optimum in milliseconds. The LP relaxation, despite its theoretical appeal, is uninformative on these graphs: its solution is uniform on 255 of 270 problems. The LP becomes exact only when the dense subgraph stands out sharply from its background (k ≳ p·n).

Page budget: about 2 pages with 2 figures and 2 small tables. Approximate allocations are given per section.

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
- **Planted clique:** G(100, p) with a planted k-clique. p ∈ {0.05, 0.1, 0.25, 0.5}, k = 5–30, 5 seeds. The optimum is C(k, 2) and the vertices are known.
- **Metrics:**
  - Ratio to optimum
  - LP value ÷ optimum (how loose the bound is)
  - On planted graphs: LP tight, found an optimal set, recovered the planted set
  - Runtime
- **Environment:** pure Python; SciPy/HiGHS for the LP; 60 s limit for exact methods.

## 4. Results (~0.8 page)

### 4.1 Exact methods hit a wall at n ≈ 40–50

- Small table, or one sentence: naive n = 26, incremental n = 30, branch and bound n = 50 / 42 / 40 at 25 / 50 / 75% density.
- Point: pruning buys far more than faster counting. Branch and bound is about 500× faster than incremental brute force at n = 30. Still, nothing reaches the benchmark sizes, which motivates the heuristics.
- (Optional figure if space allows: `results/compare_benchmark.png`, which shows all four methods on the same graphs, runtime and ratio side by side. It could replace Figure 1 plus the runtime table if space is tight.)

### 4.2 Greedy is near-optimal; LP rounding is not (Figure 1)

- **Figure 1:** `results/lp_benchmark_ratio.png`, ratio to optimum by density and k for the three methods.
- **Table:** mean ratio 0.990 (greedy), 0.922 (LP + top-k), 0.853 (randomized). Greedy wins on all 270 problems, is exact on 44, and is within 1% on 186.
- The gap is largest at k = n/4 and at 25% density, as the brief predicted.
- Runtime: greedy 1.2 ms versus 2.0 s for the LP solve at n = 160.

### 4.3 Why: the LP is uniform

- The LP solution is x = k/n on 255 of 270 problems, with value m·k/n, 1.15–3.3× the optimum.
- Consequences:
  - Top-k reduces to "k highest-degree vertices".
  - Randomized rounding reduces to a random k-set.
  - Rounded ÷ LP is useless as a certificate (0.30 versus a true ratio of 0.88).

### 4.4 When the LP works: planted cliques (Figure 2)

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
3. **The third figure slot:** `compare_benchmark.png` (all four methods on the same graphs), the exact-only runtime plot, or a table only?
4. **Real-world graphs:** still waiting on David's recommendation.
