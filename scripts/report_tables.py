"""Build Markdown tables for the report from results/*.json. Writes results/tables.md."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.model import REFERENCE, SCENARIOS, SHORT, TARGETS, exact_targets, fmt  # noqa: E402
from src.qae import problem_vectors, resource_counts  # noqa: E402
from src.resources import (C_QAE, comparator_cost, component_loader_design, crossover_table,  # noqa: E402
                           loss_accumulate_cost, saturating_add_cost, state_prep_cost)

RES = ROOT / "results"
METHODS = ["monte_carlo", "sobol", "stratified", "importance"]
LABEL = {"monte_carlo": "MC", "sobol": "Sobol", "stratified": "Strat.", "importance": "IS", "iqae": "IQAE"}


def interp_queries_for(err_target, xs, ys):
    """Log-log interpolate the budget needed to reach err_target (monotone envelope)."""
    xs, ys = np.asarray(xs, float), np.minimum.accumulate(np.asarray(ys, float))
    if ys[-1] > err_target:
        # extrapolate with the fitted slope of the last three points
        s = np.polyfit(np.log(xs[-3:]), np.log(ys[-3:]), 1)[0]
        return float(xs[-1] * (err_target / ys[-1]) ** (1 / s)), True
    if ys[0] <= err_target:
        return float(xs[0]), False
    i = int(np.argmax(ys <= err_target))
    x0, x1, y0, y1 = np.log(xs[i - 1]), np.log(xs[i]), np.log(ys[i - 1]), np.log(ys[i])
    return float(np.exp(x0 + (np.log(err_target) - y0) * (x1 - x0) / (y1 - y0))), False


def interp_err_at(budget, xs, ys):
    return float(np.exp(np.interp(np.log(budget), np.log(xs), np.log(ys))))


def main():
    out = []
    # 1. exact reproduction
    out.append("## Table A. Exact model vs published Table 5\n")
    out.append("| Scenario | " + " | ".join(SHORT[k] for k in TARGETS) + " |")
    out.append("|---" * (len(TARGETS) + 1) + "|")
    for name, sc in SCENARIOS.items():
        ex = exact_targets(sc)
        out.append(f"| {name} | " + " | ".join(f"{fmt(k, ex[k])} ({fmt(k, r)})" for k, r in zip(TARGETS, REFERENCE[name])) + " |")
    out.append("\nOur value (published value).\n")

    # 2. queries to reach 1% relative RMSE
    for eps in (0.01,):
        out.append(f"## Table B. Oracle queries / sampled paths needed for {eps:.0%} relative RMSE\n")
        out.append("| Scenario | Target | MC | Sobol | Strat. | IS | IQAE | best classical / IQAE |")
        out.append("|---|---|---|---|---|---|---|---|")
        for name in SCENARIOS:
            f = RES / f"convergence_{name}.json"
            if not f.exists():
                continue
            d = json.load(open(f))
            for k in TARGETS:
                cells, best = [], np.inf
                for m in METHODS:
                    q, extra = interp_queries_for(eps, d["budgets"], d["baselines"][m][k])
                    best = min(best, q)
                    cells.append(f"{q:.2g}{'*' if extra else ''}")
                qi = d["iqae"][k]
                q, extra = interp_queries_for(eps, qi["queries"], qi["rel_rmse"])
                cells.append(f"**{q:.2g}**{'*' if extra else ''}")
                out.append(f"| {name} | {SHORT[k]} | " + " | ".join(cells) + f" | {best / q:.1f}x |")
        out.append("\n`*` extrapolated beyond the largest simulated budget (2^20 paths) with the fitted slope.\n")

    # 3. fitted convergence slopes (base)
    f = RES / "convergence_adb-base.json"
    if f.exists():
        d = json.load(open(f))
        out.append("## Table C. Fitted log-log slope of relative RMSE vs budget (adb-base)\n")
        out.append("| Method | " + " | ".join(SHORT[k] for k in TARGETS) + " |")
        out.append("|---" * (len(TARGETS) + 1) + "|")
        for m, row in d["slopes"].items():
            out.append(f"| {LABEL[m]} | " + " | ".join(f"{row[k]:+.2f}" for k in TARGETS) + " |")
        out.append("\nMonte Carlo theory: -0.5. Amplitude estimation theory: -1.\n")
        out.append("IQAE confidence-interval coverage (nominal 99.9%): " + ", ".join(
            f"{SHORT[k]} {np.mean(d['iqae'][k]['ci_coverage']):.1%}" for k in TARGETS) + ".\n")

    # 4. scaling
    f = RES / "scaling.json"
    if f.exists():
        d = json.load(open(f))
        out.append("## Table D. Tensor-network engine vs number of countries\n")
        out.append("| Structure | n | dense states | max bond | stored numbers | seconds | P(all exhausted) |")
        out.append("|---|---|---|---|---|---|---|")
        for st, rows in d["mps"].items():
            for r in rows:
                if r["n"] in (2, 3, 5, 10, 20, 50, 12):
                    out.append(f"| {st} | {r['n']} | 1e{r['n']} | {r['max_bond']} | {r['params']:,} | "
                               f"{r['seconds']:.3f} | {r['targets']['term_both_bonds_exhausted_probability']:.3e} |")
        out.append("\n## Table E. Exactness vs dense tensor and amplitude-MPS ranks\n")
        out.append("| Structure | n | max rel. error (5 targets) | rank of p | rank of sqrt(p) at 1e-2 / 1e-4 / 1e-8 |")
        out.append("|---|---|---|---|---|")
        for st, rows in d["dense_check"].items():
            for r in rows:
                s = r["sqrt_max_rank"]
                out.append(f"| {st} | {r['n']} | {r['max_rel_err']:.1e} | {r['p_max_rank']} | "
                           f"{s['0.01']} / {s['0.0001']} / {s['1e-08']} |")

    # 5. resources
    out.append("\n## Table F. Proof-of-concept circuit (n = 2), transpiled to {cx, rz, sx, x}\n")
    out.append("| Circuit | qubits | CX | depth |")
    out.append("|---|---|---|---|")
    for r in resource_counts(SCENARIOS["adb-base"], "term_both_bonds_exhausted_probability", powers=(0, 1, 2)):
        out.append(f"| Q^{r['k']} A | {r['qubits']} | {r['cx']:,} | {r['depth']:,} |")
    out.append("\n## Table G. Scalable component loader + payoff oracle (one call of A)\n")
    out.append(f"Primitives: 4-qubit state prep {state_prep_cost(4)['cx']} CX; 8-qubit {state_prep_cost(8)['cx']} CX; "
               f"saturating add {saturating_add_cost()['cx']} CX; loss accumulate (7-bit) {loss_accumulate_cost(7)['cx']} CX; "
               f"comparator (7-bit) {comparator_cost(7)['cx']} CX.\n")
    out.append("| n | logical qubits | CX per A | depth per A | dense loader qubits | dense loader CX (~2^q) |")
    out.append("|---|---|---|---|---|---|")
    for n in (2, 3, 5, 10, 20, 50):
        c = component_loader_design(n)
        q = int(np.ceil(n * np.log2(10)))
        out.append(f"| {n} | {c['qubits']} | {c['cx_per_A']:,} | {c['depth_per_A']:,} | {q + 1} | 2^{q} |")

    out.append(f"\n## Table H. Query complexity at relative RMSE eps (IQAE constant c = {C_QAE:.0f})\n")
    out.append("| Target (adb-base) | a | eps | MC paths | IQAE queries | ratio | max Grover power |")
    out.append("|---|---|---|---|---|---|---|")
    p, vecs = problem_vectors(SCENARIOS["adb-base"])
    amps = {SHORT[k]: float(p @ vecs[k][0]) for k in ("term_joint_attachment_probability",
                                                       "term_portfolio_loss_exceedance_probability",
                                                       "term_both_bonds_exhausted_probability")}
    for r in crossover_table(amps):
        out.append(f"| {r['target']} | {r['a']:.2e} | {r['eps']} | {r['mc_paths']:.2e} | {r['qae_queries']:.2e} | "
                   f"{r['ratio']:.0f}x | {r['max_k']:.1e} |")
    (RES / "tables.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
