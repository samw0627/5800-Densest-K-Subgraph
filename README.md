# Densest k-Subgraph: an empirical study

Given a graph G and an integer k, Densest k-Subgraph (DkS) asks for the k vertices that induce the most edges. This repo implements exact, LP-based and greedy algorithms for it and measures how close each gets to the known optimum and how its runtime grows with the input.

- Project plan and status: [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md)
- Results so far: [`results/README.md`](results/README.md)
- Report outline: [`report/outline.md`](report/outline.md)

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
| `dks/` | Main package: graph loading (`graph.py`), brute force (`brute_force.py`), branch and bound and greedy peeling (`branch_and_bound.py`), LP relaxation and rounding (`lp.py`) |
| `algorithms/` | Adjacency-matrix versions of brute force, greedy peeling, LP + top-k, LP + randomized rounding, and an exact ILP |
| `scripts/` | Dataset loader for `algorithms/` and one-graph run scripts, e.g. `python3 -m scripts.run_greedy_peeling_algorithm` |
| `experiments/` | The benchmarks behind every number in `results/` |
| `tests/` | Unit tests, including a cross-check that `algorithms/` and `dks/` agree on CNAM graphs |
| `Dataset/` | 90 CNAM k-cluster graphs and their published optima (`optima.csv`, 270 problems) |
| `results/` | CSVs, figures and write-ups |
| `report/` | Paper outline |

Run the scripts in `scripts/` from the repo root with `python3 -m scripts.<name>`, so that `algorithms` can be imported.

## Reproducing the experiments

Use the environment's Python (`.venv/bin/python`, or activate it with `source .venv/bin/activate`).

| Command | Produces | Time (full run) |
|---|---|---|
| `python experiments/benchmark_exact.py` | `results/exact_benchmark.{csv,png}`: brute force and branch and bound vs n | long (60 s limit per run) |
| `python experiments/benchmark_lp.py` | `results/lp_benchmark_*.{csv,png}`: LP + rounding vs greedy on 270 CNAM problems and planted cliques | a few minutes |
| `python experiments/scaling.py` | `results/scaling_*.{csv,png}`: runtime growth and quality vs n (Figures 1 and 2) | about 15–25 min |

Each script also takes `--plot-only` (redraw figures from the saved CSVs). `benchmark_lp.py` and `scaling.py` take `--quick` (small smoke run that doesn't overwrite anything). `benchmark_exact.py` takes `--limit 5` for a short run.

## Workflow

`main` stays stable. Work on your own branch, run `./run_tests.sh` before pushing, and tell the group before merging into `main`.
