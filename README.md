# Densest k-Subgraph (DkS): an empirical study

Given an undirected graph G = (V, E) and an integer k, find a set S ⊆ V with |S| = k that maximizes the number of edges inside S.

DkS is NP-hard (the maximum clique problem reduces to it) and hard to approximate: the best known guarantee is O(n^(1/4+ε)) (Bhaskara et al., 2010). We take an implementation-and-experiments approach rather than a proof-heavy one: we measure how close practical algorithms get to the true optimum, how their runtime grows with the input, and where they break down. Background reading: *A Survey on the Densest Subgraph Problem and Its Variants* (Lanciano et al.), Section 3.1.1.

**Deliverable:** a 2-page paper, plus being ready to discuss findings and answer questions.

- All findings: [`results/README.md`](results/README.md)
- Report outline: [`report/outline.md`](report/outline.md)
- Detailed write-ups: [`results/exact_experiments.md`](results/exact_experiments.md), [`results/lp_experiments.md`](results/lp_experiments.md), [`results/scaling.md`](results/scaling.md)

## Status (updated 2026-12-01)

- **Done:** all three algorithms, both datasets with ground truth, experiments 1–3b, and a report outline. PR #1 (`algorithms/`, `scripts/`) is merged and cross-checked against `dks/`.
- **Not done:** the adversarial example (experiment 4), local search, and drafting the paper.
- **Headline result:** greedy peeling reaches 0.990 of the optimum on average across the 270 benchmark problems, in about 1 ms. LP + top-k rounding reaches 0.922 and loses on every problem, because the LP solution is uniform (x_v = k/n) on 255 of 270. The LP is exact only on planted cliques much denser than the background (k ≳ p·n).
- **Asymptotics (k = n/2):** brute force ≈ 1.96ⁿ, branch and bound ≈ 1.54ⁿ, LP ≈ n³ with interior point (n^7.5 with the default simplex), greedy ≈ n^2.3.

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/samw0627/5800-Densest-K-Subgraph.git
cd 5800-Densest-K-Subgraph
./run_tests.sh
```

The first run creates a virtual environment in `.venv/` and installs the dependencies from `requirements.txt` (about 20 s). Later runs skip setup and take a few seconds. The script reinstalls automatically if `requirements.txt` changes.

| Command | What it does |
|---|---|
| `./run_tests.sh` | Runs all unit tests |
| `./run_tests.sh --quick` | Tests plus quick smoke runs of the LP and scaling experiments (a few seconds; nothing in `results/` is overwritten) |
| `./run_tests.sh -k lp` | Extra arguments go to pytest, e.g. only tests whose name contains `lp` |
| `PYTHON=python3.12 ./run_tests.sh` | Use a specific Python to create the environment |

**Windows** (no bash): run the same steps by hand.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
```

## Repository layout

| Path | Contents |
|---|---|
| `dks/` | Main package: graph loading and generators (`graph.py`), brute force (`brute_force.py`), branch and bound and greedy peeling (`branch_and_bound.py`), LP relaxation and rounding (`lp.py`) |
| `algorithms/` | Adjacency-matrix versions of brute force, greedy peeling, LP + top-k, LP + randomized rounding, and an exact ILP |
| `scripts/` | Dataset loader for `algorithms/` and one-graph run scripts, e.g. `python3 -m scripts.run_greedy_peeling_algorithm` |
| `experiments/` | The benchmarks behind every number in `results/` |
| `tests/` | Unit tests, including a cross-check that `algorithms/` and `dks/` agree on CNAM graphs |
| `Dataset/` | 90 CNAM k-cluster graphs and their published optima (`optima.csv`, 270 problems) |
| `results/` | CSVs, figures and write-ups |
| `report/` | Paper outline |

Run the scripts in `scripts/` from the repo root with `python3 -m scripts.<name>`, so that `algorithms` can be imported.

## Algorithms

| Algorithm | Role | Code | Notes |
|---|---|---|---|
| **Brute force** | Exact baseline | `dks/brute_force.py`, `algorithms/brute_force.py` | Checks all C(n, k) subsets. Naive and incremental versions reach n = 26 and n = 30 at k = n/2 within 60 s. |
| **Branch and bound** | Exact, scales further | `dks/branch_and_bound.py` | Brute force plus upper-bound pruning, seeded with greedy. Reaches n = 50 / 42 / 40 at 25 / 50 / 75% density. Used to verify the other methods. |
| **Greedy peeling** | Main heuristic | `greedy_peel` in `dks/branch_and_bound.py`, `algorithms/greedy_peeling.py` | Repeatedly remove the lowest-degree vertex until k remain. Worst-case guarantee is only O(n/k) (Asahiro et al.). |
| **LP relaxation + rounding** | Third algorithm | `dks/lp.py`, `algorithms/lp_*.py` | Relaxation: max Σ y_uv subject to y_uv ≤ x_u, y_uv ≤ x_v, Σ x_v = k, 0 ≤ x, y ≤ 1. Solved with SciPy/HiGHS. Rounded with top-k by x_v (degree tie-break) or randomized (best of 50 in `dks/`, 100 in `algorithms/`). The LP value is an upper bound on the optimum. |
| **Exact ILP** | Exact, gives vertex sets | `algorithms/ilp.py` | The same LP with integer variables, solved by HiGHS. Not yet used in the experiments. |

`dks/` and `algorithms/` give identical LP values, greedy results and top-k results on all 270 CNAM problems (`tests/test_algorithms_crosscheck.py` checks a sample).

Not implemented: greedy + local search (still optional), SDP relaxations and the Bhaskara et al. algorithm. The last two will be acknowledged in the report only.

## Datasets

### 1. Benchmark instances with known optima

Source: [k-cluster instances, CEDRIC/CNAM](https://cedric.cnam.fr/~lamberta/Library/k-cluster.html), with published [optimal values](https://cedric.cnam.fr/~lamberta/Library/solutions_k-cluster.html).

- 90 random graphs (n ∈ {40, 80, 100, 120, 140, 160}, edge density ∈ {25%, 50%, 75%}, 5 instances each) × k ∈ {n/4, n/2, 3n/4} = **270 problems**.
- The graph files are in `Dataset/` and follow three naming schemes (for example `PB3_n160_d050.txt`). The problem name `kcluster160_050_40_3` means that graph with k = 40. See `Dataset/README.md`.
- File format: first line `n m` (k is not stored), then one line per edge `i j w` with i < j. Nodes are **1-indexed**. The weight w is a constant (0.5 or 1), so treat every edge as unweighted.
- Published optima are in **`Dataset/optima.csv`**, as the number of edges in the best k-subset. They agree with our branch and bound. The source does **not** publish the optimal vertex sets.
- Sanity check: on `kcluster160_050_40_3`, greedy peeling finds 537 edges against an optimum of 547 (98.2%).

**Caveat (confirmed):** these graphs have no planted structure, so simple heuristics already land close to optimal. Greedy averages 0.990 of the optimum. The gaps between methods are largest at k = n/4.

### 2. Synthetic graphs with a planted k-clique

- Generate a random graph G(n, p), then make k chosen vertices fully connected.
- A k-clique has the maximum possible C(k, 2) edges, so **the optimum is known exactly at any graph size**. No brute force needed.
- Difficulty knobs: background density p, and clique size k relative to √n. In G(n, 1/2), cliques much smaller than about √n are hard to find; much larger ones are easy.
- Generator: `planted_clique` in `dks/graph.py`. Used with n = 100, p ∈ {0.05, 0.1, 0.25, 0.5}, k ∈ {5, …, 30}, 5 seeds each.
- The planted set is not always the *only* optimum. At small k with a dense background, random edges can form another k-clique, so we report "found an optimal set" alongside "recovered the planted set".

### 3. Adversarial example (optional, not built yet)

A small hand-built graph where greedy peeling fails: a dense cluster of moderate-degree vertices plus a few high-degree "decoy" hubs connected to many sparse leaves. Greedy keeps the hubs and discards the real cluster.

## Metrics

- **Approximation ratio:** edges found ÷ optimal edges.
- **Runtime** as n and k grow, with fitted asymptotic growth rates (exponent of n, or growth per vertex for exact methods) compared against theory, as the project guideline requires.
- **Recovery rate** (planted graphs): fraction of trials where the algorithm returns the planted clique. Also the fraction where it returns *any* optimal k-set.
- **LP bound quality:** LP value ÷ optimum, and whether the LP is tight (LP value = optimum, which certifies optimality).

The full metrics table (what each measures, for which algorithms) is in [`report/outline.md`](report/outline.md).

## Experiments

| # | Experiment | Status | Command → output |
|---|---|---|---|
| 1 | Ratio to optimum on all benchmark instances, by size, density and k | Done | `experiments/benchmark_lp.py` → `results/lp_benchmark_cnam.csv`, `lp_benchmark_ratio.png` |
| 2 | Planted-clique sweep: recovery, optimal sets and LP tightness across k and p | Done | `experiments/benchmark_lp.py` → `results/lp_benchmark_planted.{csv,png}`. Finding: the LP is tight exactly when C(k, 2) > m·k/n (roughly k > p·n). |
| 3 | Runtime of the exact methods on small graphs | Done | `experiments/benchmark_exact.py` → `results/exact_benchmark.csv`, `exact_benchmark_runtime.png`, `exact_benchmark_bnb_density.png` |
| 3b | Asymptotic scaling: fitted runtime growth (n up to 3,200) and quality trend vs n, compared with theory | Done | `experiments/scaling.py` → `results/scaling.md`, `scaling_runtime.png` (Figure 1), `scaling_quality.png` (Figure 2) |
| 4 | (Optional) Adversarial example illustrating greedy's failure mode | Not started | — |

### Reproducing them

Use the environment's Python (`.venv/bin/python`, or activate it with `source .venv/bin/activate`).

| Command | Time (full run) |
|---|---|
| `python experiments/benchmark_exact.py` | long (60 s limit per run) |
| `python experiments/benchmark_lp.py` | a few minutes |
| `python experiments/scaling.py` | about 15–25 min |

Each script also takes `--plot-only` (redraw figures from the saved CSVs). `benchmark_lp.py` and `scaling.py` take `--quick` (small smoke run that doesn't overwrite anything). `benchmark_exact.py` takes `--limit 5` for a short run.

## Phases

1. **Baseline:** data loader, graph generators, brute force, and verification against known optima. **Done.**
2. **Implement:** greedy peeling and the third algorithm (LP + rounding); run experiments. **Done**, except the optional adversarial example and local search.
3. **Visualize and report:** figures, analysis, 2-page paper. **In progress:** figures done, outline in `report/outline.md`, paper not drafted.

## Team workflow

- Communication on Discord.
- GitHub: `main` stays stable. Work on your own branch, run `./run_tests.sh` before pushing, and tell the group before merging into `main`.

## Open questions

- Ask David whether he recommends additional datasets, especially real-world graphs.
- Build the adversarial example? It would show greedy's O(n/k) worst case, which the benchmarks never trigger.
- Add local search as a fourth method? Greedy is already at 0.99 on the benchmarks, so the gain may be small.
- Use `algorithms/ilp.py` to get optimal vertex sets for the CNAM problems?

Resolved:

- **Third algorithm:** LP relaxation + rounding.
- **Figures:** Figure 1 is `results/scaling_runtime.png` (asymptotic runtime), Figure 2 is `results/scaling_quality.png` (quality as n grows). The planted-clique results are text only; `compare_benchmark.png` is not used in the report.
- **Language:** Python. Pruning (branch and bound) took exact search from n ≈ 30 to n ≈ 50 without needing a faster language.
- **Top-k tie-break:** both implementations break ties in x by degree. Without it, top-k on a uniform LP returns the first k vertices (0.809 instead of 0.922).
