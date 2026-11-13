"""Classical sampling baselines from step 9 of the challenge brief.

Every estimator treats a term as a path of three annual states and returns
estimates for all five focus targets from a budget of N sampled paths.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import qmc

from .model import (
    TARGETS,
    TERM_YEARS,
    Scenario,
    annual_distribution,
    path_term_index,
    state_losses,
    target_functions,
)


class Sampler:
    def __init__(self, sc: Scenario):
        self.sc = sc
        self.p = annual_distribution(sc).reshape(-1)
        self.p = self.p / self.p.sum()
        self.cdf = np.cumsum(self.p)
        self.f = {k: v.reshape(-1) for k, v in target_functions(sc).items()}
        # stratified sampling: conditional annual distribution given a payout
        self.p0 = self.p[0]
        self.p_pay = self.p.copy()
        self.p_pay[0] = 0.0
        self.p_pay /= self.p_pay.sum()
        self.cdf_pay = np.cumsum(self.p_pay)
        # importance sampling: half true, half tilted by annual principal loss
        L1, L2 = state_losses(sc)
        loss = (L1 + L2).reshape(-1)
        tilt = self.p * loss
        tilt /= tilt.sum()
        self.q = 0.5 * self.p + 0.5 * tilt
        self.cdf_q = np.cumsum(self.q)
        self.ratio = np.divide(self.p, self.q, out=np.zeros_like(self.p), where=self.q > 0)

    @staticmethod
    def _invert(cdf, u):
        return np.minimum(np.searchsorted(cdf, u, side="right"), len(cdf) - 1)

    def _eval(self, idx, weights=None):
        term = path_term_index(idx)
        w = 1.0 if weights is None else weights
        return {k: self.f[k][term] * w for k in TARGETS}

    def monte_carlo(self, n, rng):
        u = rng.random((n, TERM_YEARS))
        vals = self._eval(self._invert(self.cdf, u))
        return {k: v.mean() for k, v in vals.items()}

    def sobol(self, n, rng, scrambles=8):
        m = max(int(np.log2(max(n // scrambles, 1))), 0)
        ests = {k: [] for k in TARGETS}
        for _ in range(scrambles):
            eng = qmc.Sobol(d=TERM_YEARS, scramble=True, seed=rng)
            u = eng.random_base2(m)
            vals = self._eval(self._invert(self.cdf, u))
            for k in TARGETS:
                ests[k].append(vals[k].mean())
        return {k: float(np.mean(v)) for k, v in ests.items()}

    def stratified(self, n, rng):
        """Strata = first year with any payout; zero-payout paths contribute exactly zero."""
        per = max(n // TERM_YEARS, 1)
        out = {k: 0.0 for k in TARGETS}
        for k_year in range(TERM_YEARS):
            weight = self.p0**k_year * (1 - self.p0)
            idx = np.zeros((per, TERM_YEARS), dtype=int)
            idx[:, k_year] = self._invert(self.cdf_pay, rng.random(per))
            if k_year + 1 < TERM_YEARS:
                idx[:, k_year + 1:] = self._invert(self.cdf, rng.random((per, TERM_YEARS - k_year - 1)))
            vals = self._eval(idx)
            for k in TARGETS:
                out[k] += weight * vals[k].mean()
        return out

    def importance(self, n, rng):
        idx = self._invert(self.cdf_q, rng.random((n, TERM_YEARS)))
        w = np.prod(self.ratio[idx], axis=1)
        vals = self._eval(idx, w)
        return {k: v.mean() for k, v in vals.items()}

    METHODS = ("monte_carlo", "sobol", "stratified", "importance")

    def estimate(self, method, n, rng):
        return getattr(self, method)(n, rng)


def convergence(sc: Scenario, budgets, reps, seed=0):
    """Return {method: {target: array(len(budgets), reps)}} of estimates."""
    rng = np.random.default_rng(seed)
    s = Sampler(sc)
    out = {m: {k: np.zeros((len(budgets), reps)) for k in TARGETS} for m in Sampler.METHODS}
    for i, n in enumerate(budgets):
        for r in range(reps):
            for m in Sampler.METHODS:
                est = s.estimate(m, n, rng)
                for k in TARGETS:
                    out[m][k][i, r] = est[k]
    return out
