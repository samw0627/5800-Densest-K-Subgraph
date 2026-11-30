"""Compare exact methods, greedy peeling and LP + top-k rounding on the same graphs.

Uses the graph schedule of ``benchmark_exact.py`` (n = 10 … 160, k = n/2) at all
three densities. Greedy and LP are timed here. Brute-force and branch-and-bound
times are read from ``results/exact_benchmark.csv``, so the slow exact runs
don't have to be repeated; rerun ``benchmark_exact.py`` first if that file changes.

Exact optimum for each graph:
    n ≤ 50         branch and bound, from exact_benchmark.csv (where it finished)
    n = 40, 80–160 the full benchmark graphs (instance 1), from Dataset/optima.csv
The induced subgraphs at n = 52–78 have no known optimum, so they get no ratio.

Usage (from the repo root):
    python3 experiments/benchmark_compare.py              # time greedy + LP, then plot
    python3 experiments/benchmark_compare.py --plot-only  # redraw from the CSV

Outputs (results/):
    compare_benchmark.csv
    compare_benchmark.png   runtime vs n (all four methods) and ratio to optimum
                            (greedy, LP + top-k), 50% density
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))

from benchmark_exact import CSV_PATH as EXACT_CSV  # noqa: E402
from benchmark_exact import graph_schedule  # noqa: E402

from dks import Graph, greedy_peel  # noqa: E402
from dks.lp import solve_lp, top_k_round  # noqa: E402

RESULTS = ROOT / "results"
CSV_PATH = RESULTS / "compare_benchmark.csv"
DENSITIES = ("25%", "50%", "75%")


def timed(fn, min_total: float = 0.2, max_runs: int = 50):
    """Run fn repeatedly until min_total seconds or max_runs; return (result, mean seconds)."""
    runs, total = 0, 0.0
    while True:
        t0 = time.perf_counter()
        r = fn()
        total += time.perf_counter() - t0
        runs += 1
        if total >= min_total or runs >= max_runs:
            return r, total / runs


def lp_topk(g: Graph, k: int) -> int:
    return top_k_round(g, solve_lp(g, k).x, k)[0]


def load_optima() -> dict[tuple[int, int, int, int], int]:
    with (ROOT / "Dataset" / "optima.csv").open() as f:
        return {(int(r["n"]), int(r["density"]), int(r["k"]), int(r["instance"])): int(r["optimum"])
                for r in csv.DictReader(f)}


def exact_rows() -> dict[tuple[str, str, int], dict]:
    with EXACT_CSV.open() as f:
        return {(r["method"], r["density"], int(r["n"])): r for r in csv.DictReader(f)}


def benchmark() -> list[dict]:
    optima = load_optima()
    exact = exact_rows()
    rows = []
    for density in DENSITIES:
        d = int(density.rstrip("%"))
        for n, source, g in graph_schedule(density):
            k = n // 2
            greedy_edges, greedy_s = timed(lambda: greedy_peel(g, k)[0])
            lp_edges, lp_s = timed(lambda: lp_topk(g, k))
            bnb = exact.get(("bnb", density, n))
            bf = exact.get(("incremental", density, n))
            opt, opt_source = None, ""
            if bnb and bnb["status"] == "ok":
                opt, opt_source = int(bnb["edges"]), "branch and bound"
            elif "first" not in source and (n, d, k, 1) in optima:
                opt, opt_source = optima[(n, d, k, 1)], "published (optima.csv)"
            if opt is not None and (greedy_edges > opt or lp_edges > opt):
                raise AssertionError(f"heuristic beat the optimum at {density} n={n}")
            row = {
                "density": density, "n": n, "k": k, "m": g.m, "source": source,
                "optimum": "" if opt is None else opt, "optimum_source": opt_source,
                "greedy_edges": greedy_edges, "greedy_seconds": f"{greedy_s:.6g}",
                "lp_topk_edges": lp_edges, "lp_topk_seconds": f"{lp_s:.6g}",
                "bruteforce_status": bf["status"] if bf else "not run",
                "bruteforce_seconds": bf["seconds"] if bf and bf["status"] == "ok" else "",
                "bnb_status": bnb["status"] if bnb else "not run",
                "bnb_seconds": bnb["seconds"] if bnb and bnb["status"] == "ok" else "",
            }
            rows.append(row)
            ratio = lambda e: f"{e / opt:.3f}" if opt else "  -  "  # noqa: E731
            print(f"{density} n={n:3d}  greedy {greedy_s * 1e3:8.3f} ms ({ratio(greedy_edges)})  "
                  f"LP {lp_s * 1e3:9.2f} ms ({ratio(lp_edges)})  opt={row['optimum']}", flush=True)
    return rows


# --------------------------------------------------------------------------- #
# Plot
# --------------------------------------------------------------------------- #

SURFACE, INK, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#898781", "#e1e0d9", "#c3c2b7"
# Categorical slots 1-4 (validated, light mode). LP + top-k and greedy match the LP figures.
SERIES = {
    "lp_topk": ("LP + top-k", "#257de0", "o"),
    "bruteforce": ("Brute force (incremental)", "#f47230", "D"),
    "greedy": ("Greedy peeling", "#00b894", "^"),
    "bnb": ("Branch and bound", "#f2a600", "s"),
}


def _style(ax, title, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel("Number of vertices n  (k = n/2)", color=MUTED, fontsize=9)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.grid(True, axis="y", which="major", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(which="both", colors=MUTED, labelsize=8)


def _line(ax, xs, ys, key, label_end=True, dy=0):
    label, color, marker = SERIES[key]
    ax.plot(xs, ys, color=color, lw=2, marker=marker, ms=5, markeredgecolor=SURFACE,
            markeredgewidth=1.0, label=label)
    if label_end and xs:
        ax.annotate(label, (xs[-1], ys[-1]), xytext=(6, dy), textcoords="offset points",
                    va="center", fontsize=7.5, color=INK)


def plot(rows: list[dict], density: str = "50%") -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sel = [r for r in rows if r["density"] == density]
    for r in sel:
        r["n"] = int(r["n"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.3), dpi=200,
                                   gridspec_kw={"width_ratios": [1.15, 1]})
    fig.patch.set_facecolor(SURFACE)

    # Left: runtime, log scale. Exact methods end where they hit the 60 s limit.
    _style(ax1, "Runtime", "Seconds (log scale)")
    ax1.set_yscale("log")
    # Exact curves are steep, so label them beside the curve rather than at the end.
    label_at = {"bruteforce": (28, -8, "right", "Brute force"), "bnb": (36, 8, "left", "Branch and bound")}
    for key in ("bruteforce", "bnb"):
        pts = [(r["n"], float(r[f"{key}_seconds"])) for r in sel if r[f"{key}_seconds"] != ""]
        xs, ys = zip(*pts)
        _line(ax1, list(xs), list(ys), key, label_end=False)
        at, dx, ha, text = label_at[key]
        if at in xs:
            ax1.annotate(text, (at, ys[xs.index(at)]), xytext=(dx, 0), textcoords="offset points",
                         ha=ha, va="center", fontsize=7.5, color=INK)
        bad = [r["n"] for r in sel if r[f"{key}_status"] == "infeasible"]
        if bad:
            ax1.plot([bad[0]], [60], marker="X", ms=8, color=SERIES[key][1],
                     markeredgecolor=SURFACE, linestyle="none")
    for key, dy in (("lp_topk", 0), ("greedy", 0)):
        xs = [r["n"] for r in sel]
        ys = [float(r[f"{key}_seconds"]) for r in sel]
        _line(ax1, xs, ys, key, dy=dy)
    ax1.axhline(60, color=INK, lw=1, ls="--", zorder=1)
    ax1.annotate("60 s limit (× = first n that timed out)", (0.01, 60), xycoords=("axes fraction", "data"),
                 xytext=(0, 6), textcoords="offset points", fontsize=7.5, color=INK)
    ax1.set_ylim(top=600)
    ax1.set_xlim(right=200)

    # Right: ratio to the exact optimum where one is known.
    _style(ax2, "Solution quality", "Edges found ÷ exact optimum")
    known = [r for r in sel if r["optimum"] != ""]
    ax2.axhline(1.0, color=AXIS, lw=1, ls="--")
    ax2.annotate("Brute force and branch and bound are exact (= 1)", (0.01, 1.0),
                 xycoords=("axes fraction", "data"), xytext=(0, 5), textcoords="offset points",
                 fontsize=7.5, color=INK)
    # Split at the gap in known optima so no line is drawn through it.
    segments, cur = [], []
    for r in sel:
        if r["optimum"] == "":
            if cur:
                segments.append(cur)
            cur = []
        else:
            cur.append(r)
    if cur:
        segments.append(cur)
    # (series, n of the point to label under). Picked to avoid neighbouring markers.
    for key, at in (("lp_topk", 120), ("greedy", 160)):
        for i, seg in enumerate(segments):
            xs = [r["n"] for r in seg]
            ys = [int(r[f"{key}_edges"]) / int(r["optimum"]) for r in seg]
            _line(ax2, xs, ys, key, label_end=False)
            if at in xs:
                ax2.annotate(SERIES[key][0], (at, ys[xs.index(at)]), xytext=(0, -9), textcoords="offset points",
                             ha="center" if at != xs[-1] else "right", va="top", fontsize=7.5, color=INK)
    lo = min(min(int(r["lp_topk_edges"]) / int(r["optimum"]) for r in known),
             min(int(r["greedy_edges"]) / int(r["optimum"]) for r in known))
    ax2.set_ylim(max(0, lo - 0.05), 1.03)
    gap = [r["n"] for r in sel if r["optimum"] == ""]
    if gap:
        ax2.axvspan(min(gap) - 1, max(gap) + 1, color=GRID, alpha=0.5, lw=0)
        ax2.annotate("no known optimum", ((min(gap) + max(gap)) / 2, max(0, lo - 0.05)),
                     xytext=(0, 6), textcoords="offset points", ha="center", fontsize=7.5, color=MUTED)

    handles = [ax1.lines[i] for i in range(len(ax1.lines)) if not ax1.lines[i].get_label().startswith("_")]
    order = ["LP + top-k", "Brute force (incremental)", "Greedy peeling", "Branch and bound"]
    handles = sorted(handles, key=lambda h: order.index(h.get_label()))
    fig.legend(handles, [h.get_label() for h in handles], loc="upper center", ncol=4, frameon=False,
               fontsize=8.5, labelcolor=INK, bbox_to_anchor=(0.5, 1.0))
    fig.suptitle(f"Exact vs. approximate DkS on the same graphs ({density} density, k = n/2)",
                 x=0.01, y=1.07, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(RESULTS / "compare_benchmark.png", facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    print("wrote results/compare_benchmark.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plot-only", action="store_true")
    args = ap.parse_args()
    if args.plot_only:
        with CSV_PATH.open() as f:
            rows = list(csv.DictReader(f))
    else:
        rows = benchmark()
        with CSV_PATH.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    plot(rows)


if __name__ == "__main__":
    main()
