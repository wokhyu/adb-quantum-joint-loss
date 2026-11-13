"""Shot-based execution of the QAE circuits on Qiskit Aer.

1. MLAE with explicitly composed Grover powers 0,1,2,4,8 (full gate-level circuits).
2. IQAE (2% relative precision target) where each round runs A then Q^k on Aer with real shots.

Writes results/aer_demo.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.model import SCENARIOS, SHORT, TARGETS, exact_targets, fmt  # noqa: E402
from src.qae import iqae_on_aer, run_on_aer  # noqa: E402


def main():
    sc = SCENARIOS["adb-base"]
    ex = exact_targets(sc)
    out = ["## Table J. Aer gate-level MLAE (Grover powers 0, 1, 2, 4, 8; 200 shots each)",
           "| Target | Aer estimate | Exact | Relative error | Oracle queries |", "|---|---|---|---|---|"]
    for k in TARGETS:
        est, q = run_on_aer(sc, k, m=4, shots=200, seed=11)
        out.append(f"| {SHORT[k]} | {fmt(k, est)} | {fmt(k, ex[k])} | {abs(est - ex[k]) / ex[k]:.1%} | {q:,} |")
        print(out[-1])
    out += ["", "## Table I. Aer IQAE (2% relative precision target)",
            "| Target | Aer IQAE estimate | 95% CI | Exact | Rel. error | Oracle queries | Max Grover power | MC paths for same precision |",
            "|---|---|---|---|---|---|---|---|"]
    for k in TARGETS:
        est, (lo, hi), q, log = iqae_on_aer(sc, k, 0.02)
        rel = abs(est - ex[k]) / ex[k]
        # plain-MC paths whose standard error equals the error IQAE achieved: Var[f] / (rel * mu)^2
        n_mc = mc_path_variance(sc, k) / (max(rel, 1e-4) * ex[k]) ** 2
        out.append(f"| {SHORT[k]} | {fmt(k, est)} | [{fmt(k, lo)}, {fmt(k, hi)}] | {fmt(k, ex[k])} | {rel:.2%} | "
                   f"{q:,} | {max(x[0] for x in log)} | {n_mc:.1e} |")
        print(out[-1])
    (ROOT / "results" / "aer_demo.md").write_text("\n".join(out), encoding="utf-8")


def mc_path_variance(sc, target):
    """Exact variance of f over term paths (= Var_p[f(X)] on the term distribution)."""
    from src.model import annual_distribution, target_functions, term_distribution

    p = term_distribution(annual_distribution(sc)).reshape(-1)
    f = target_functions(sc)[target].reshape(-1)
    mu = p @ f
    return float(p @ (f - mu) ** 2)


if __name__ == "__main__":
    main()
