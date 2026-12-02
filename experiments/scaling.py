"""Infer how runtime and solution quality scale with input size.

Runtime (new measurements, G(n, p) random graphs, k = n/2, 3 seeds, median time)
    greedy        n = 10 … 3200,   p ∈ {0.25, 0.5, 0.75}
    LP, IPM       n = 10 … 1200    (HiGHS interior point + crossover, top-k rounding)
    LP, simplex   n = 10 … 300     (HiGHS default = dual simplex; p = 0.5 only, it gets slow fast)
    A method stops growing n at a density once one solve exceeds --limit seconds.
Runtime (reused from results/exact_benchmark.csv, k = n/2)
    brute force (incremental) and branch and bound

Fits
    polynomial methods:  t ≈ c·n^a  and  t ≈ c·m^b   (least squares in log–log, n ≥ FIT_MIN_N only)
    exact methods:       t ≈ c·g^n   (g = growth factor per added vertex, points with t ≥ 1 ms)
    brute force is also checked against Θ(C(n, k)): seconds per subset should stay constant.

Quality (reused from results/lp_benchmark_cnam.csv, n = 40 … 160)
    gap = 1 − edges/optimum vs n, for greedy, LP + top-k and a random k-set
    (expected edges m·C(k,2)/C(n,2)); and LP value ÷ optimum vs n against its
    limit n/k for random graphs.

Usage (from the repo root):
    python3 experiments/scaling.py              # run the sweep (~15–25 min), analyse, plot
    python3 experiments/scaling.py --quick      # small sweep, does not overwrite the CSV
    python3 experiments/scaling.py --plot-only  # analyse + plot from the CSVs

Outputs (results/):
    scaling_runtime.csv
    scaling_runtime.png   runtime vs n (log–log), all methods, p = 0.5
    scaling_quality.png   optimality gap vs n, and LP bound vs n
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
import time
from collections import defaultdict
from math import comb, log10
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dks import gnp, greedy_peel  # noqa: E402
from dks.lp import solve_lp, top_k_round  # noqa: E402

RESULTS = ROOT / "results"
CSV_PATH = RESULTS / "scaling_runtime.csv"
EXACT_CSV = RESULTS / "exact_benchmark.csv"
CNAM_CSV = RESULTS / "lp_benchmark_cnam.csv"

PS = (0.25, 0.5, 0.75)
SEEDS = (0, 1, 2)
SIZES = {
    "greedy": (10, 20, 30, 50, 100, 200, 400, 800, 1600, 3200),
    "lp_ipm": (10, 20, 30, 50, 100, 200, 300, 400, 600, 800, 1200),
    "lp_simplex": (10, 20, 30, 50, 100, 150, 200, 250, 300),
}
# Fits use only n ≥ this, so fixed overheads at small n don't distort the exponent.
FIT_MIN_N = {"greedy": 400, "lp_ipm": 300, "lp_simplex": 150}
SIMPLEX_PS = (0.5,)


def timed(fn, min_total: float = 0.2, max_runs: int = 1000) -> float:
    runs, total = 0, 0.0
    while True:
        t0 = time.perf_counter()
        fn()
        total += time.perf_counter() - t0
        runs += 1
        if total >= min_total or runs >= max_runs:
            return total / runs


def run_method(method: str, g, k: int) -> float:
    if method == "greedy":
        return timed(lambda: greedy_peel(g, k))
    solver = "highs-ipm" if method == "lp_ipm" else "highs-ds"
    # Includes rounding. Slow solves (> 0.2 s) run once; fast ones are repeated and averaged.
    return timed(lambda: top_k_round(g, solve_lp(g, k, method=solver).x, k))


def sweep(limit: float, quick: bool) -> list[dict]:
    rows = []
    for method, sizes in SIZES.items():
        ps = SIMPLEX_PS if method == "lp_simplex" else PS
        if quick:
            sizes, ps = sizes[:3], ps[:1]
        for p in ps:
            for n in sizes:
                times, m_vals = [], []
                for seed in (SEEDS[:1] if quick else SEEDS):
                    g = gnp(n, p, seed=seed)
                    m_vals.append(g.m)
                    times.append(run_method(method, g, n // 2))
                t = statistics.median(times)
                rows.append({"method": method, "p": p, "n": n, "k": n // 2,
                             "m": round(statistics.mean(m_vals)), "seconds": f"{t:.6g}",
                             "seconds_min": f"{min(times):.6g}", "seconds_max": f"{max(times):.6g}"})
                print(f"{method:10s} p={p:<4} n={n:5d} m={rows[-1]['m']:8d}  {t:10.4f} s", flush=True)
                if t > limit:
                    print(f"  {method} exceeded {limit:g} s at n={n}; stopping this density", flush=True)
                    break
    return rows


# --------------------------------------------------------------------------- #
# Fits
# --------------------------------------------------------------------------- #

def slope(xs, ys) -> tuple[float, float]:
    """Least-squares slope and R² of ys on xs."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    a, b = np.polyfit(xs, ys, 1)
    pred = a * xs + b
    ss_res = float(np.sum((ys - pred) ** 2))
    ss_tot = float(np.sum((ys - ys.mean()) ** 2)) or 1.0
    return float(a), 1 - ss_res / ss_tot


def read_csv(path: Path) -> list[dict]:
    with path.open() as f:
        return list(csv.DictReader(f))


def poly_fits(rows: list[dict]) -> dict:
    """Exponent of n and of m, fitted on n ≥ FIT_MIN_N[method]."""
    out = {}
    series = defaultdict(list)
    for r in rows:
        series[(r["method"], float(r["p"]))].append((int(r["n"]), int(r["m"]), float(r["seconds"])))
    for key, pts in series.items():
        pts.sort()
        big = [x for x in pts if x[0] >= FIT_MIN_N[key[0]]]
        if len(big) < 2:  # --quick sweeps stop below the fit window; fit what there is
            big = pts
        if len(big) < 2:
            continue
        an, r2n = slope([log10(n) for n, _, _ in big], [log10(t) for _, _, t in big])
        am, r2m = slope([log10(m) for _, m, _ in big], [log10(t) for _, _, t in big])
        out[key] = {"a_n": an, "r2_n": r2n, "a_m": am, "r2_m": r2m,
                    "n_range": (big[0][0], big[-1][0]), "points": len(big)}
    return out


def exact_fits() -> dict:
    rows = [r for r in read_csv(EXACT_CSV) if r["status"] == "ok"]
    out = {}
    for method in ("naive", "incremental", "bnb"):
        for d in ("25%", "50%", "75%"):
            pts = sorted((int(r["n"]), float(r["seconds"]), r) for r in rows
                         if r["method"] == method and r["density"] == d and float(r["seconds"]) >= 1e-3)
            if len(pts) < 3:
                continue
            a, r2 = slope([n for n, _, _ in pts], [log10(t) for _, t, _ in pts])
            fit = {"growth": 10 ** a, "r2": r2, "n_range": (pts[0][0], pts[-1][0])}
            if method == "bnb":
                nodes = [(n, int(r["nodes"])) for n, _, r in pts if r["nodes"]]
                an, _ = slope([n for n, _ in nodes], [log10(x) for _, x in nodes])
                fit["node_growth"] = 10 ** an
            else:
                per = [t / comb(n, n // 2) for n, t, _ in pts]
                fit["us_per_subset"] = (min(per) * 1e6, max(per) * 1e6)
                fit["binom_growth"] = (comb(pts[-1][0], pts[-1][0] // 2) / comb(pts[0][0], pts[0][0] // 2)) ** (
                    1 / (pts[-1][0] - pts[0][0]))
            out[(method, d)] = fit
    return out


def quality_by_n() -> dict:
    """Mean over densities and instances (15 problems) for each (k/n, n)."""
    rows = read_csv(CNAM_CSV)
    groups = defaultdict(list)
    for r in rows:
        n, k, m, opt = int(r["n"]), int(r["k"]), int(r["m"]), int(r["optimum"])
        groups[(k * 4 // n, n)].append({
            "greedy": int(r["greedy"]) / opt,
            "lp_topk": int(r["lp_topk"]) / opt,
            "random": m * comb(k, 2) / comb(n, 2) / opt,
            "lp_bound": float(r["lp_value"]) / opt,
        })
    return {key: {m: statistics.mean(x[m] for x in v) for m in v[0]} for key, v in groups.items()}


def analyse(rows: list[dict]) -> tuple[dict, dict, dict]:
    pf, ef, q = poly_fits(rows), exact_fits(), quality_by_n()
    print("\nPolynomial fits  t ≈ c·n^a, t ≈ c·m^b  (n ≥ FIT_MIN_N, median of 3 seeds)")
    print(f"{'method':11s} {'p':>5} {'n range':>11} {'a (n)':>7} {'R²':>6} {'b (m)':>7} {'R²':>6}")
    for (method, p), f in sorted(pf.items()):
        print(f"{method:11s} {p:>5} {f['n_range'][0]:>5}-{f['n_range'][1]:<5} {f['a_n']:7.2f} {f['r2_n']:6.3f} "
              f"{f['a_m']:7.2f} {f['r2_m']:6.3f}")
    print("\nExponential fits  t ≈ c·g^n  (points with t ≥ 1 ms)")
    for (method, d), f in sorted(ef.items()):
        extra = (f"node growth {f['node_growth']:.2f}/vertex" if "node_growth" in f else
                 f"C(n,n/2) grows {f['binom_growth']:.2f}/vertex; {f['us_per_subset'][0]:.2f}–"
                 f"{f['us_per_subset'][1]:.2f} µs per subset")
        print(f"{method:11s} {d:>4} n={f['n_range'][0]}-{f['n_range'][1]}  g = {f['growth']:.2f}/vertex "
              f"(×{f['growth'] ** 10:,.0f} per +10)  R²={f['r2']:.3f}  {extra}")
    print("\nQuality vs n (CNAM, mean of 15 problems per point): gap = 1 − ratio")
    for q4 in (1, 2, 3):
        ns = sorted(n for (qq, n) in q if qq == q4)
        print(f"  k = {q4}n/4")
        for n in ns:
            v = q[(q4, n)]
            print(f"    n={n:3d}  greedy {1 - v['greedy']:.4f}  LP {1 - v['lp_topk']:.4f}  "
                  f"random {1 - v['random']:.4f}  LP/opt {v['lp_bound']:.3f} (limit {4 / q4:.2f})")
        for key in ("greedy", "lp_topk", "random"):
            gaps = [(n, 1 - q[(q4, n)][key]) for n in ns if 1 - q[(q4, n)][key] > 0]
            if len(gaps) >= 3:
                a, r2 = slope([log10(n) for n, _ in gaps], [log10(g) for _, g in gaps])
                print(f"    gap({key}) ≈ n^{a:.2f}  (R²={r2:.2f})")
    return pf, ef, q


# --------------------------------------------------------------------------- #
# Plots
# --------------------------------------------------------------------------- #

SURFACE, INK, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#898781", "#e1e0d9", "#c3c2b7"
# Same entity colours as compare_benchmark.png (validated categorical slots 1-4).
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"


def _style(ax, title, xlabel, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.grid(True, which="major", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(which="both", colors=MUTED, labelsize=8)


def _label(ax, x, y, text, dx=6, dy=0, ha="left"):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                fontsize=7.5, color=INK)


def plot(rows: list[dict], pf: dict, ef: dict, q: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # ---- Runtime vs n, p = 0.5, log–log ----
    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    _style(ax, "Runtime vs input size (G(n, 0.5), k = n/2), log–log", "Number of vertices n (log scale)",
           "Seconds (log scale)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    exact = [r for r in read_csv(EXACT_CSV) if r["status"] == "ok" and r["density"] == "50%"]
    for method, color, marker, name in (("incremental", ORANGE, "D", "Brute force"),
                                        ("bnb", YELLOW, "s", "Branch and bound")):
        pts = sorted((int(r["n"]), float(r["seconds"])) for r in exact if r["method"] == method)
        xs, ys = zip(*pts)
        g = ef[(method, "50%")]["growth"]
        ax.plot(xs, ys, color=color, lw=2, marker=marker, ms=5, markeredgecolor=SURFACE, markeredgewidth=1,
                label=f"{name}: exponential, ≈ {g:.2f}$^n$")
    for method, color, marker, ls, name in (("greedy", AQUA, "^", "-", "Greedy peeling"),
                                            ("lp_ipm", BLUE, "o", "-", "LP + top-k (interior point)"),
                                            ("lp_simplex", BLUE, "o", (0, (4, 2)), "LP + top-k (simplex, default)")):
        pts = sorted((int(r["n"]), float(r["seconds"])) for r in rows if r["method"] == method and float(r["p"]) == 0.5)
        if not pts:
            continue
        xs, ys = zip(*pts)
        a = pf[(method, 0.5)]["a_n"]
        ax.plot(xs, ys, color=color, lw=2, ls=ls, marker=marker, ms=5,
                markerfacecolor=color if ls == "-" else SURFACE, markeredgecolor=color if ls != "-" else SURFACE,
                markeredgewidth=1.2, label=f"{name}: ≈ $n^{{{a:.1f}}}$")
        _label(ax, xs[-1], ys[-1], f"$n^{{{a:.1f}}}$")
    ax.legend(frameon=False, fontsize=8, labelcolor=INK, loc="lower right")
    ax.set_xlim(8, 6000)
    fig.tight_layout()
    fig.savefig(RESULTS / "scaling_runtime.png", facecolor=SURFACE)
    plt.close(fig)

    # ---- Quality vs n ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.3), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    ns = sorted(n for (qq, n) in q if qq == 2)
    _style(ax1, "Optimality gap vs n (k = n/2, CNAM, 15 problems per point)", "Number of vertices n (log scale)",
           "Gap = 1 − edges/optimum (log scale)")
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    for key, color, marker, ls, name in (("random", MUTED, "x", (0, (4, 2)), "Random k-set (expected)"),
                                         ("lp_topk", BLUE, "o", "-", "LP + top-k"),
                                         ("greedy", AQUA, "^", "-", "Greedy peeling")):
        pts = [(n, 1 - q[(2, n)][key]) for n in ns if 1 - q[(2, n)][key] > 0]
        xs, ys = zip(*pts)
        a, _ = slope([log10(x) for x in xs], [log10(y) for y in ys])
        ax1.plot(xs, ys, color=color, lw=2, ls=ls, marker=marker, ms=6, markeredgecolor=SURFACE if marker != "x" else color,
                 markeredgewidth=1.2 if marker != "x" else 2, label=f"{name}: gap ≈ $n^{{{a:.2f}}}$")
    ax1.set_xticks(ns, [str(n) for n in ns])
    ax1.minorticks_off()
    ax1.legend(frameon=False, fontsize=8, labelcolor=INK, loc="center left", bbox_to_anchor=(0.0, 0.40))

    _style(ax2, "LP upper bound vs n (CNAM)", "Number of vertices n", "LP value ÷ optimum")
    shades = {1: "#6da7ec", 2: "#2a78d6", 3: "#104281"}  # ordinal: one hue, light → dark
    for q4 in (1, 2, 3):
        xs = sorted(n for (qq, n) in q if qq == q4)
        ys = [q[(q4, n)]["lp_bound"] for n in xs]
        ax2.plot(xs, ys, color=shades[q4], lw=2, marker="o", ms=6, markeredgecolor=SURFACE, markeredgewidth=1.2,
                 label=f"k = {q4}n/4")
        ax2.axhline(4 / q4, color=shades[q4], lw=1, ls=":")
        _label(ax2, xs[-1], 4 / q4, f"limit n/k = {4 / q4:.2f}", dx=0, dy=7, ha="right")
    ax2.set_ylim(1, 4.3)
    ax2.legend(frameon=False, fontsize=8, labelcolor=INK, loc="upper left", bbox_to_anchor=(0.0, 0.9))
    fig.tight_layout()
    fig.savefig(RESULTS / "scaling_quality.png", facecolor=SURFACE)
    plt.close(fig)
    print("\nwrote results/scaling_runtime.png, results/scaling_quality.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=float, default=60.0, help="stop growing n once a run exceeds this (s)")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plot-only", action="store_true")
    args = ap.parse_args()
    if args.plot_only:
        rows = read_csv(CSV_PATH)
    else:
        rows = sweep(args.limit, args.quick)
        if args.quick:
            analyse(rows)
            return
        with CSV_PATH.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    plot(rows, *analyse(rows))


if __name__ == "__main__":
    main()
