"""Benchmark LP relaxation + rounding for DkS against known optima.

Methods
    lp_topk     solve the LP, keep the k vertices with the largest x_v
                (ties: higher degree, then lower index)
    lp_rand     solve the LP, sample k vertices with probability ∝ x_v,
                best of --trials draws (the mean is recorded too)
    greedy      greedy peeling (baseline, no LP)

Datasets
    cnam        all 270 CNAM k-cluster problems (90 graphs × k ∈ {n/4, n/2, 3n/4}),
                ground truth from Dataset/optima.csv
    planted     G(n, p) with a planted k-clique, optimum = C(k, 2) by construction.
                n = 100, p ∈ {0.05, 0.1, 0.25, 0.5}, k ∈ {5, 10, ..., 30}, 5 seeds each

For every problem we also record the LP value (an upper bound) and whether the
LP solution was uniform (every x_v = k/n), in which case top-k rounding is
decided by the tie-break alone.

Usage (from the repo root):
    python3 experiments/benchmark_lp.py              # full benchmark
    python3 experiments/benchmark_lp.py --quick      # a few problems, smoke run
    python3 experiments/benchmark_lp.py --plot-only  # redraw from the CSVs

Outputs (results/):
    lp_benchmark_cnam.csv
    lp_benchmark_planted.csv
    lp_benchmark_ratio.png      ratio to optimum, CNAM, one panel per density
    lp_benchmark_planted.png    LP tightness and optimal-set rate, planted clique, one panel per p
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import time
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dks import Graph, greedy_peel, load_kcluster, planted_clique  # noqa: E402
from dks.lp import randomized_round, solve_lp, top_k_round  # noqa: E402

DATASET = ROOT / "Dataset"
RESULTS = ROOT / "results"
CNAM_CSV = RESULTS / "lp_benchmark_cnam.csv"
PLANTED_CSV = RESULTS / "lp_benchmark_planted.csv"

# Filename schemes (see Dataset/README.md).
PATTERNS = [
    re.compile(r"^PB(?P<i>\d)_d(?P<d>\d+)$"),                       # n = 40
    re.compile(r"^ALEA(?P<i>\d)n(?P<n>\d+)_d(?P<d>\d+)_method2$"),  # n = 80, 100
    re.compile(r"^PB(?P<i>\d)_n(?P<n>\d+)_d(?P<d>\d+)$"),           # n = 120..160
]
DENSITY = {"025": 25, "05": 50, "050": 50, "075": 75}


def parse_name(stem: str) -> tuple[int, int, int]:
    """Return (n, density %, instance) for a CNAM graph filename."""
    for pat in PATTERNS:
        m = pat.match(stem)
        if m:
            n = int(m.groupdict().get("n") or 40)
            return n, DENSITY[m["d"]], int(m["i"])
    raise ValueError(f"unrecognised graph file name: {stem}")


def load_optima() -> dict[tuple[int, int, int, int], int]:
    with (DATASET / "optima.csv").open() as f:
        return {
            (int(r["n"]), int(r["density"]), int(r["k"]), int(r["instance"])): int(r["optimum"])
            for r in csv.DictReader(f)
        }


def run_methods(g: Graph, k: int, trials: int, seed: int) -> dict:
    lp = solve_lp(g, k)
    t0 = time.perf_counter()
    topk_e, topk_s = top_k_round(g, lp.x, k)
    topk_t = time.perf_counter() - t0
    t0 = time.perf_counter()
    rand_e, _, rand_mean = randomized_round(g, lp.x, k, trials=trials, seed=seed)
    rand_t = time.perf_counter() - t0
    t0 = time.perf_counter()
    greedy_e, greedy_s = greedy_peel(g, k)
    greedy_t = time.perf_counter() - t0
    return {
        "lp_value": round(lp.value, 4),
        "lp_seconds": round(lp.seconds, 5),
        "lp_distinct_x": lp.n_distinct,
        "lp_fractional": lp.n_fractional,
        "lp_uniform": int(lp.n_distinct == 1),
        "lp_topk": topk_e,
        "lp_topk_round_seconds": round(topk_t, 5),
        "lp_rand_best": rand_e,
        "lp_rand_mean": round(rand_mean, 2),
        "lp_rand_round_seconds": round(rand_t, 5),
        "greedy": greedy_e,
        "greedy_seconds": round(greedy_t, 5),
        "_topk_set": topk_s,
        "_greedy_set": greedy_s,
    }


def bench_cnam(trials: int, quick: bool) -> list[dict]:
    optima = load_optima()
    files = sorted(DATASET.glob("*.txt"), key=lambda p: parse_name(p.stem))
    if quick:
        files = [f for f in files if parse_name(f.stem)[2] == 1][:4]
    rows = []
    for path in files:
        n, d, inst = parse_name(path.stem)
        g = load_kcluster(path)
        for k in (n // 4, n // 2, 3 * n // 4):
            opt = optima[(n, d, k, inst)]
            r = run_methods(g, k, trials, seed=inst)
            r.pop("_topk_set"), r.pop("_greedy_set")
            row = {"file": path.stem, "n": n, "density": d, "instance": inst, "k": k, "m": g.m,
                   "optimum": opt, **r}
            if max(row["lp_topk"], row["lp_rand_best"], row["greedy"]) > opt or row["lp_value"] < opt - 1e-6:
                raise AssertionError(f"bounds violated on {path.stem} k={k}: {row}")
            rows.append(row)
            print(f"{path.stem:28s} k={k:3d}  opt={opt:5d}  lp={row['lp_value']:9.1f}  "
                  f"topk={row['lp_topk']:5d}  rand={row['lp_rand_best']:5d}  greedy={row['greedy']:5d}  "
                  f"uniform={row['lp_uniform']}  ({row['lp_seconds']:.2f}s)", flush=True)
    return rows


def bench_planted(trials: int, quick: bool) -> list[dict]:
    n = 100
    ps = (0.05, 0.1, 0.25, 0.5)
    ks = (5, 10, 15, 20, 25, 30)
    seeds = range(2) if quick else range(5)
    if quick:
        ps, ks = (0.1, 0.5), (10, 20)
    rows = []
    for p in ps:
        for k in ks:
            for seed in seeds:
                g, clique = planted_clique(n, p, k, seed=seed)
                opt = comb(k, 2)
                r = run_methods(g, k, trials, seed=seed)
                cl = set(clique)
                row = {"n": n, "p": p, "k": k, "seed": seed, "m": g.m, "optimum": opt,
                       "lp_topk_recovered": int(set(r.pop("_topk_set")) == cl),
                       "greedy_recovered": int(set(r.pop("_greedy_set")) == cl), **r}
                row["lp_tight"] = int(abs(r["lp_value"] - opt) < 1e-6)
                row["lp_topk_optimal"] = int(r["lp_topk"] == opt)
                row["greedy_optimal"] = int(r["greedy"] == opt)
                # Value of the uniform LP solution x = k/n; the LP is tight roughly when this is < C(k, 2).
                row["uniform_value"] = round(g.m * k / n, 4)
                rows.append(row)
            sub = [x for x in rows if x["p"] == p and x["k"] == k]
            print(f"planted p={p:<4} k={k:2d}  topk recovered {sum(x['lp_topk_recovered'] for x in sub)}/{len(sub)}  "
                  f"greedy recovered {sum(x['greedy_recovered'] for x in sub)}/{len(sub)}  "
                  f"uniform LP {sum(x['lp_uniform'] for x in sub)}/{len(sub)}  "
                  f"LP tight {sum(x['lp_tight'] for x in sub)}/{len(sub)}", flush=True)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    def conv(v: str):
        for t in (int, float):
            try:
                return t(v)
            except ValueError:
                pass
        return v
    with path.open() as f:
        return [{k: conv(v) for k, v in r.items()} for r in csv.DictReader(f)]


# --------------------------------------------------------------------------- #
# Summary + plots
# --------------------------------------------------------------------------- #

def summarize(cnam: list[dict], planted: list[dict]) -> None:
    print("\nCNAM: mean ratio to optimum (and LP bound / optimum)")
    print(f"{'density':>7} {'k/n':>5} {'topk':>7} {'rand':>7} {'greedy':>7} {'LP/opt':>7} {'uniform':>8}")
    groups = defaultdict(list)
    for r in cnam:
        groups[(r["density"], r["k"] * 4 // r["n"])].append(r)
    for (d, q), rs in sorted(groups.items()):
        mean = lambda key: sum(x[key] / x["optimum"] for x in rs) / len(rs)  # noqa: E731
        print(f"{d:>6}% {q}/4 {mean('lp_topk'):7.3f} {mean('lp_rand_best'):7.3f} {mean('greedy'):7.3f} "
              f"{mean('lp_value'):7.3f} {sum(x['lp_uniform'] for x in rs):>4}/{len(rs)}")
    print(f"uniform LP solutions: {sum(r['lp_uniform'] for r in cnam)}/{len(cnam)}")
    if planted:
        print(f"planted: uniform LP solutions {sum(r['lp_uniform'] for r in planted)}/{len(planted)}")
        print("\nPlanted: per (p, k), counts out of seeds")
        print(f"{'p':>5} {'k':>3} {'p*n':>4} {'LP tight':>8} {'topk opt':>8} {'topk rec':>8} "
              f"{'greedy opt':>10} {'greedy rec':>10} {'uniform/opt':>11}")
        groups = defaultdict(list)
        for r in planted:
            groups[(r["p"], r["k"])].append(r)
        for (p, k), rs in sorted(groups.items()):
            c = lambda key: f"{sum(x[key] for x in rs)}/{len(rs)}"  # noqa: E731
            u = sum(x["uniform_value"] / x["optimum"] for x in rs) / len(rs)
            print(f"{p:>5} {k:>3} {p * rs[0]['n']:>4.0f} {c('lp_tight'):>8} {c('lp_topk_optimal'):>8} "
                  f"{c('lp_topk_recovered'):>8} {c('greedy_optimal'):>10} {c('greedy_recovered'):>10} {u:>11.2f}")


# Reference categorical slots 1-3 (validated all-pairs, light mode) and neutrals.
SURFACE, INK, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#898781", "#e1e0d9", "#c3c2b7"
COLORS = {"lp_topk": "#257de0", "lp_rand_best": "#f47230", "greedy": "#00b894"}
LABELS = {"lp_topk": "LP + top-k", "lp_rand_best": "LP + randomized (best of trials)", "greedy": "Greedy peeling"}
MARKERS = {"lp_topk": "o", "lp_rand_best": "s", "greedy": "^"}


def _style(ax, title, xlabel, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.grid(True, axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8)


def plot(cnam: list[dict], planted: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # 1. CNAM ratio to optimum: one panel per density, x = k as a fraction of n.
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True, facecolor=SURFACE)
    lo = 1.0
    for ax, d in zip(axes, (25, 50, 75)):
        for key in COLORS:
            xs, ys = [], []
            for q in (1, 2, 3):
                rs = [r for r in cnam if r["density"] == d and r["k"] * 4 // r["n"] == q]
                if rs:
                    xs.append(q / 4)
                    ys.append(sum(r[key] / r["optimum"] for r in rs) / len(rs))
            lo = min(lo, *ys)
            ax.plot(xs, ys, color=COLORS[key], lw=2, marker=MARKERS[key], ms=8,
                    markeredgecolor=SURFACE, markeredgewidth=1.5, label=LABELS[key])
        _style(ax, f"{d}% edge density", "k / n", "Edges found ÷ optimum" if d == 25 else "")
        ax.set_xticks([0.25, 0.5, 0.75], ["1/4", "1/2", "3/4"])
        ax.axhline(1.0, color=AXIS, lw=1, ls="--")
    axes[0].set_ylim(max(0, lo - 0.05), 1.02)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, fontsize=9, labelcolor=INK,
               bbox_to_anchor=(0.5, 1.0))
    fig.suptitle("CNAM benchmark: mean approximation ratio (30 problems per point)", x=0.01, y=1.08,
                 ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(RESULTS / "lp_benchmark_ratio.png", dpi=160, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)

    if not planted:
        return
    # 2. Planted clique recovery: one panel per background density p.
    ps = sorted({r["p"] for r in planted})
    fig, axes = plt.subplots(1, len(ps), figsize=(3 * len(ps) + 1, 3.4), sharey=True, facecolor=SURFACE)
    axes = list(axes) if len(ps) > 1 else [axes]
    for ax, p in zip(axes, ps):
        ks = sorted({r["k"] for r in planted if r["p"] == p})
        def frac(key):
            return [sum(r[key] for r in planted if r["p"] == p and r["k"] == k)
                    / len([r for r in planted if r["p"] == p and r["k"] == k]) for k in ks]
        for key, label in (("greedy_optimal", "Greedy found an optimal k-set"),
                           ("lp_topk_optimal", "LP + top-k found an optimal k-set")):
            col = "greedy" if key.startswith("greedy") else "lp_topk"
            ax.plot(ks, frac(key), color=COLORS[col], lw=2, marker=MARKERS[col], ms=8,
                    markeredgecolor=SURFACE, markeredgewidth=1.5, label=label, zorder=2)
        # Often coincides with the top-k line, so draw it on top as dashed with hollow markers.
        ax.plot(ks, frac("lp_tight"), color=COLORS["lp_rand_best"], lw=2, ls=(0, (4, 3)), marker="s", ms=12,
                markerfacecolor="none", markeredgecolor=COLORS["lp_rand_best"], markeredgewidth=2,
                label="LP bound tight (LP value = optimum)", zorder=3)
        _style(ax, f"p = {p}", "planted clique size k", "Fraction of 5 seeds" if p == ps[0] else "")
        ax.set_ylim(-0.04, 1.04)
        pn = p * planted[0]["n"]
        if ks[0] <= pn <= ks[-1]:
            ax.axvline(pn, color=AXIS, lw=1, ls=":")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, fontsize=9, labelcolor=INK,
               bbox_to_anchor=(0.5, 1.0))
    fig.suptitle("Planted clique, n = 100: LP tightness and optimal solutions found (dotted line: k = p·n)",
                 x=0.01, y=1.08, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(RESULTS / "lp_benchmark_planted.png", dpi=160, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trials", type=int, default=50, help="randomized-rounding draws per problem")
    ap.add_argument("--quick", action="store_true", help="small smoke run (does not overwrite CSVs)")
    ap.add_argument("--plot-only", action="store_true")
    args = ap.parse_args()

    if args.plot_only:
        cnam, planted = read_csv(CNAM_CSV), read_csv(PLANTED_CSV)
    else:
        cnam = bench_cnam(args.trials, args.quick)
        planted = bench_planted(args.trials, args.quick)
        if args.quick:
            summarize(cnam, planted)
            return
        write_csv(CNAM_CSV, cnam)
        write_csv(PLANTED_CSV, planted)
    summarize(cnam, planted)
    plot(cnam, planted)


if __name__ == "__main__":
    main()
