"""Accuracy-per-query study: classical sampling baselines vs ideal IQAE.

Outputs results/convergence_<scenario>.json, results/fig_convergence_<scenario>.png and
results/fixed_budget_table.csv (all scenarios at a matched query budget).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.baselines import Sampler  # noqa: E402
from src.model import SCENARIOS, SHORT, TARGETS, exact_targets  # noqa: E402
from src.qae import iqae, problem_vectors  # noqa: E402

RESULTS = ROOT / "results"
LABEL = {"monte_carlo": "Monte Carlo", "sobol": "Scrambled Sobol", "stratified": "Stratified",
         "importance": "Importance sampling", "iqae": "IQAE (ideal)"}


def baseline_curves(sc, budgets, reps, seed):
    rng = np.random.default_rng(seed)
    s = Sampler(sc)
    ex = exact_targets(sc)
    out = {m: {k: [] for k in TARGETS} for m in Sampler.METHODS}
    for n in budgets:
        ests = {m: {k: [] for k in TARGETS} for m in Sampler.METHODS}
        for _ in range(reps):
            for m in Sampler.METHODS:
                e = s.estimate(m, n, rng)
                for k in TARGETS:
                    ests[m][k].append(e[k])
        for m in Sampler.METHODS:
            for k in TARGETS:
                a = np.array(ests[m][k])
                out[m][k].append(float(np.sqrt(np.mean((a - ex[k]) ** 2)) / ex[k]))
    return out


def iqae_curves(sc, eps_list, reps, seed):
    rng = np.random.default_rng(seed)
    p, vecs = problem_vectors(sc)
    out = {}
    for k in TARGETS:
        g, _ = vecs[k]
        a = float(p @ g)
        th = np.arcsin(np.sqrt(a))
        qs, errs, cover = [], [], []
        for eps in eps_list:
            r = [iqae(th, eps, rng, alpha=0.001) for _ in range(reps)]
            est = np.array([x[0] for x in r])
            qs.append(float(np.mean([x[2] for x in r])))
            errs.append(float(np.sqrt(np.mean((est - a) ** 2)) / a))
            cover.append(float(np.mean([x[1][0] <= a <= x[1][1] for x in r])))
        out[k] = {"queries": qs, "rel_rmse": errs, "ci_coverage": cover, "eps": list(eps_list)}
    return out


def plot(name, budgets, base, q, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 5, figsize=(22, 4.4), sharey=False)
    colors = {"monte_carlo": "#6b7280", "sobol": "#2563eb", "stratified": "#059669",
              "importance": "#d97706", "iqae": "#dc2626"}
    for ax, k in zip(axes, TARGETS):
        for m in Sampler.METHODS:
            ax.loglog(budgets, base[m][k], "o-", ms=3, color=colors[m], label=LABEL[m])
        ax.loglog(q[k]["queries"], q[k]["rel_rmse"], "s-", ms=4, color=colors["iqae"], lw=2, label=LABEL["iqae"])
        ax.set_title(SHORT[k])
        ax.set_xlabel("oracle queries (paths for classical)")
        ax.grid(True, which="both", alpha=0.3)
    axes[0].set_ylabel("relative RMSE vs exact")
    axes[-1].legend(fontsize=8)
    fig.suptitle(f"Accuracy per query, scenario {name}")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def loglog_slope(x, y):
    x, y = np.log(np.asarray(x)), np.log(np.asarray(y))
    return float(np.polyfit(x, y, 1)[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="*", default=["adb-base"])
    ap.add_argument("--max-log2", type=int, default=20)
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)

    budgets = [2**j for j in range(8, args.max_log2 + 1, 2)]
    eps_list = [0.3, 0.1, 0.03, 0.01, 0.003, 0.001]
    for name in args.scenarios:
        sc = SCENARIOS[name]
        t = time.time()
        base = baseline_curves(sc, budgets, args.reps, args.seed)
        q = iqae_curves(sc, eps_list, args.reps, args.seed + 1)
        slopes = {m: {k: loglog_slope(budgets, base[m][k]) for k in TARGETS} for m in Sampler.METHODS}
        slopes["iqae"] = {k: loglog_slope(q[k]["queries"], q[k]["rel_rmse"]) for k in TARGETS}
        json.dump({"budgets": budgets, "baselines": base, "iqae": q, "slopes": slopes},
                  open(RESULTS / f"convergence_{name}.json", "w"), indent=1)
        plot(name, budgets, base, q, RESULTS / f"fig_convergence_{name}.png")
        print(f"{name}: done in {time.time() - t:.0f}s")
        for m, d in slopes.items():
            print(f"  slope {LABEL[m]:20s} " + "  ".join(f"{SHORT[k]}={v:+.2f}" for k, v in d.items()))


if __name__ == "__main__":
    main()
