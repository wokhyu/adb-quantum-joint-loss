"""Scaling study for the tensor-network (MPS) joint-loss engine.

* Bond dimension, parameter count and runtime versus number of countries n for three
  dependence structures (chain, regional shock, all-pairs).
* Exactness check against the dense 10^n tensor where that is still feasible (n <= 5).
* Bond dimensions of the amplitude MPS sqrt(p) (what a quantum loader must prepare).

Outputs results/scaling.json and results/fig_scaling.png.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.model import SHORT, TARGETS  # noqa: E402
from src.mps import Portfolio, dense_targets, dense_term, mps_targets, term_mps  # noqa: E402

RESULTS = ROOT / "results"


def make_port(n, structure):
    kw = {}
    if structure == "allpairs":
        # keep each country's total shared rate comparable to the two-country base case
        kw["pair_scale"] = 1.0 / max(n - 1, 1)
    return Portfolio(n, structure=structure, **kw)


def tt_ranks(dense, rel_tol):
    """TT-SVD ranks of a dense tensor at relative Frobenius tolerance rel_tol."""
    n = dense.ndim
    d = dense.shape[0]
    total = np.linalg.norm(dense)
    eps_site = rel_tol * total / np.sqrt(max(n - 1, 1))
    ranks = []
    C = dense.reshape(1, -1)
    r = 1
    for _ in range(n - 1):
        C = C.reshape(r * d, -1)
        U, S, Vt = np.linalg.svd(C, full_matrices=False)
        tail = np.sqrt(np.cumsum(S[::-1] ** 2))[::-1]
        keep = max(1, int(np.sum(tail > eps_site)))
        ranks.append(keep)
        C = S[:keep, None] * Vt[:keep]
        r = keep
    return ranks


def main():
    RESULTS.mkdir(exist_ok=True)
    out = {"mps": {}, "dense_check": {}, "sqrt_ranks": {}}
    ns = {"chain": [2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 40, 50],
          "regional": [2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 40, 50],
          "allpairs": [2, 3, 4, 5, 6, 7, 8, 9, 10, 12]}
    for st, n_list in ns.items():
        rows = []
        for n in n_list:
            port = make_port(n, st)
            t = time.perf_counter()
            m = term_mps(port)
            tg = mps_targets(m, port)
            dt = time.perf_counter() - t
            rows.append({"n": n, "max_bond": m.max_bond, "params": m.n_params(),
                         "dense_states": float(10.0**n), "seconds": dt, "targets": tg,
                         "total_prob": m.total()})
            print(f"{st:9s} n={n:3d} chi_max={m.max_bond:4d} params={m.n_params():9d} "
                  f"time={dt:7.3f}s  P(all exhausted)={tg['term_both_bonds_exhausted_probability']:.3e}")
        out["mps"][st] = rows

    for st in ns:
        checks = []
        for n in [2, 3, 4, 5]:
            port = make_port(n, st)
            m = term_mps(port)
            t = time.perf_counter()
            P = dense_term(port)
            dense_time = time.perf_counter() - t
            dtg = dense_targets(P, port)
            mtg = mps_targets(m, port)
            err = {k: abs(mtg[k] - dtg[k]) / max(abs(dtg[k]), 1e-300) for k in TARGETS}
            sq = np.sqrt(np.clip(P, 0, None))
            ranks = {tol: max(tt_ranks(sq, tol), default=1) for tol in (1e-2, 1e-4, 1e-8)}
            checks.append({"n": n, "max_rel_err": max(err.values()), "per_target": err,
                           "dense_seconds": dense_time, "sqrt_max_rank": ranks,
                           "p_max_rank": max(tt_ranks(P, 1e-12), default=1)})
            print(f"dense {st:9s} n={n} max rel err {max(err.values()):.2e}  "
                  f"sqrt(p) ranks {ranks}  p rank {checks[-1]['p_max_rank']}  dense {dense_time:.2f}s")
        out["dense_check"][st] = checks
    json.dump(out, open(RESULTS / "scaling.json", "w"), indent=1, default=float)
    plot(out)


def plot(out):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    for st, rows in out["mps"].items():
        n = [r["n"] for r in rows]
        ax[0].plot(n, [r["max_bond"] for r in rows], "o-", label=st)
        ax[1].semilogy(n, [r["params"] for r in rows], "o-", label=f"MPS {st}")
        ax[2].semilogy(n, [r["seconds"] for r in rows], "o-", label=st)
    nn = np.arange(2, 51)
    ax[1].semilogy(nn[nn <= 20], 10.0 ** nn[nn <= 20], "k--", label="dense 10^n states")
    ax[0].set(xlabel="countries n", ylabel="max bond dimension chi", title="Exact MPS bond dimension")
    ax[1].set(xlabel="countries n", ylabel="stored numbers", title="Memory: MPS vs dense")
    ax[2].set(xlabel="countries n", ylabel="seconds (build + 5 targets)", title="Runtime (laptop CPU)")
    for a in ax:
        a.grid(alpha=0.3)
        a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_scaling.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    main()
