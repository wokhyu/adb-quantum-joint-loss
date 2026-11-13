"""Exact reference model for the ADB two-country joint-loss benchmark.

Implements steps 1-8 of the challenge brief: compound Poisson earthquake
rates, a 25-state CTMC for the joint annual earthquake payout, a correlated
Poisson precipitation trigger, and exact convolution over a three-year term.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np
from scipy.linalg import expm

# Table 1: annual earthquake payout exceedance probabilities (>=25%, >=50%, >=75%, 100%).
EQ_TAILS = {
    "KGZ": (0.03883, 0.02331, 0.01790, 0.01184),
    "TJK": (0.03925, 0.01743, 0.01332, 0.01043),
}
# Conditional probability that an event triggering one country triggers the other.
COND_TJK_GIVEN_KGZ = 0.075
COND_KGZ_GIVEN_TJK = 0.074

EQ_STEPS = 5       # 0..4 quarter steps
TERM_YEARS = 3
CAPS = (4, 4, 1, 1)
# Annual / term state (a, b, r1, r2); flat index = a*20 + b*4 + r1*2 + r2.
STATES = list(product(range(5), range(5), range(2), range(2)))
N_STATES = len(STATES)

TARGETS = (
    "term_expected_principal_loss_usd",
    "term_joint_attachment_probability",
    "term_portfolio_loss_exceedance_probability",
    "term_portfolio_stop_loss_usd",
    "term_both_bonds_exhausted_probability",
)
SHORT = {
    "term_expected_principal_loss_usd": "E[L]",
    "term_joint_attachment_probability": "P(both pay)",
    "term_portfolio_loss_exceedance_probability": "P(L>T)",
    "term_portfolio_stop_loss_usd": "E[(L-T)+]",
    "term_both_bonds_exhausted_probability": "P(both exhausted)",
}


@dataclass(frozen=True)
class Scenario:
    name: str = "adb-base"
    eq_shared_multiplier: float = 1.0      # m
    rain_rate_multiplier: float = 1.0
    rain_shared_share: float = 0.25
    rain_annual_prob: float = 0.02         # q
    eq_sublimit: float = 70e6
    rain_sublimit: float = 10e6
    threshold: float = 80e6                # T

    @property
    def principal(self) -> float:
        return self.eq_sublimit + self.rain_sublimit


SCENARIOS = {
    "adb-base": Scenario(),
    "adb-independent": Scenario("adb-independent", eq_shared_multiplier=0.0, rain_shared_share=0.0),
    "adb-common-shock": Scenario("adb-common-shock", eq_shared_multiplier=2.0),
    "adb-rain-stress": Scenario("adb-rain-stress", rain_rate_multiplier=2.0),
    "adb-rain-cover": Scenario("adb-rain-cover", eq_sublimit=60e6, rain_sublimit=20e6),
}

# Table 5 exact reference values (as published, rounded).
REFERENCE = {
    "adb-base":         (10.06e6, 0.04414, 0.01205, 282_355, 0.000032),
    "adb-independent":  (10.06e6, 0.02716, 0.00719, 171_266, 0.000004),
    "adb-common-shock": (10.06e6, 0.05053, 0.01607, 385_043, 0.000044),
    "adb-rain-stress":  (11.17e6, 0.07046, 0.01322, 306_286, 0.000069),
    "adb-rain-cover":   (9.97e6,  0.04414, 0.00700, 170_927, 0.000032),
}


def compound_poisson_rates(tails) -> np.ndarray:
    """Eq. (2)-(3): return [lambda_1..lambda_4, Lambda]."""
    t1, t2, t3, t4 = tails
    p0, p1, p2, p3 = 1 - t1, t1 - t2, t2 - t3, t3 - t4
    lam_tot = -np.log(p0)
    l1 = p1 / p0
    l2 = p2 / p0 - l1**2 / 2
    l3 = p3 / p0 - l1 * l2 - l1**3 / 6
    l4 = lam_tot - l1 - l2 - l3
    return np.array([l1, l2, l3, l4, lam_tot])


def eq_generator(rates1: np.ndarray, rates2: np.ndarray, shared: float) -> np.ndarray:
    """Step 4: 25x25 CTMC generator on capped cumulative quarter steps (a, b)."""
    L1, L2 = rates1[4], rates2[4]
    w1, w2 = rates1[:4] / L1, rates2[:4] / L2
    n = EQ_STEPS
    G = np.zeros((n * n, n * n))

    def idx(a, b):
        return a * n + b

    for a, b in product(range(n), range(n)):
        s = idx(a, b)
        for k in range(1, 5):
            G[s, idx(min(a + k, 4), b)] += (L1 - shared) * w1[k - 1]
            G[s, idx(a, min(b + k, 4))] += (L2 - shared) * w2[k - 1]
            for j in range(1, 5):
                G[s, idx(min(a + k, 4), min(b + j, 4))] += shared * w1[k - 1] * w2[j - 1]
        G[s, s] -= G[s].sum()  # capped self-transitions cancel; rows sum to zero
    return G


def shared_eq_rate(sc: Scenario) -> float:
    r1 = compound_poisson_rates(EQ_TAILS["KGZ"])
    r2 = compound_poisson_rates(EQ_TAILS["TJK"])
    return sc.eq_shared_multiplier * 0.5 * (COND_TJK_GIVEN_KGZ * r1[4] + COND_KGZ_GIVEN_TJK * r2[4])


def annual_eq_distribution(sc: Scenario) -> np.ndarray:
    """Return 5x5 matrix P[a, b] of annual joint earthquake quarter steps."""
    r1 = compound_poisson_rates(EQ_TAILS["KGZ"])
    r2 = compound_poisson_rates(EQ_TAILS["TJK"])
    G = eq_generator(r1, r2, shared_eq_rate(sc))
    return expm(G)[0].reshape(EQ_STEPS, EQ_STEPS)


def annual_rain_distribution(sc: Scenario) -> np.ndarray:
    """Step 5: 2x2 matrix P[r1, r2] of annual precipitation triggers."""
    mu = -np.log(1 - sc.rain_annual_prob) * sc.rain_rate_multiplier
    mu1 = mu2 = mu
    cr = sc.rain_shared_share * min(mu1, mu2)
    p00 = np.exp(-(mu1 + mu2 - cr))
    p10 = np.exp(-mu2) - p00
    p01 = np.exp(-mu1) - p00
    p11 = 1 - p00 - p10 - p01
    return np.array([[p00, p01], [p10, p11]])


def annual_distribution(sc: Scenario) -> np.ndarray:
    """Step 6: 4-D tensor P[a, b, r1, r2] (100 states)."""
    return np.einsum("ab,cd->abcd", annual_eq_distribution(sc), annual_rain_distribution(sc))


def capped_add(s, t):
    return tuple(min(x + y, c) for x, y, c in zip(s, t, CAPS))


def term_distribution(annual: np.ndarray, years: int = TERM_YEARS) -> np.ndarray:
    """Step 7: exact convolution with caps over `years` independent years."""
    term = np.zeros_like(annual)
    term[0, 0, 0, 0] = 1.0
    nz = [(s, annual[s]) for s in STATES if annual[s] > 0]
    for _ in range(years):
        nxt = np.zeros_like(annual)
        for s in STATES:
            ps = term[s]
            if ps == 0:
                continue
            for t, pt in nz:
                nxt[capped_add(s, t)] += ps * pt
        term = nxt
    return term


def state_losses(sc: Scenario):
    """Eq. (7): principal loss per country for each capped state, as 4-D arrays."""
    a, b, r1, r2 = np.meshgrid(range(5), range(5), range(2), range(2), indexing="ij")
    L1 = sc.eq_sublimit * a / 4 + sc.rain_sublimit * r1
    L2 = sc.eq_sublimit * b / 4 + sc.rain_sublimit * r2
    return L1, L2


def target_functions(sc: Scenario) -> dict[str, np.ndarray]:
    """f(x) for each focus target, evaluated on every capped term state (4-D arrays)."""
    L1, L2 = state_losses(sc)
    L = L1 + L2
    P = sc.principal
    return {
        "term_expected_principal_loss_usd": L,
        "term_joint_attachment_probability": ((L1 > 0) & (L2 > 0)).astype(float),
        "term_portfolio_loss_exceedance_probability": (L > sc.threshold).astype(float),
        "term_portfolio_stop_loss_usd": np.maximum(L - sc.threshold, 0.0),
        "term_both_bonds_exhausted_probability": (np.isclose(L1, P) & np.isclose(L2, P)).astype(float),
    }


def target_bounds(sc: Scenario) -> dict[str, float]:
    """Max of each f(x); used to rescale f into [0, 1] for amplitude estimation."""
    return {k: float(v.max()) or 1.0 for k, v in target_functions(sc).items()}


def path_term_index(annual_idx: np.ndarray) -> np.ndarray:
    """Map sampled annual-state indices (N, years) to the flat capped term-state index."""
    states = np.array(STATES)
    tot = np.minimum(states[annual_idx].sum(axis=1), np.array(CAPS))
    return tot[:, 0] * 20 + tot[:, 1] * 4 + tot[:, 2] * 2 + tot[:, 3]


def exact_targets(sc: Scenario) -> dict[str, float]:
    term = term_distribution(annual_distribution(sc))
    return {k: float((term * f).sum()) for k, f in target_functions(sc).items()}


def fmt(name, v):
    return f"USD {v:,.0f}" if name.endswith("_usd") else f"{100 * v:.4f}%"


def main():
    r1 = compound_poisson_rates(EQ_TAILS["KGZ"])
    r2 = compound_poisson_rates(EQ_TAILS["TJK"])
    print("Table 2 (lambda1..4, Lambda):")
    print("  KGZ", np.round(r1, 6))
    print("  TJK", np.round(r2, 6))
    base = SCENARIOS["adb-base"]
    print(f"Shared EQ rate c = {shared_eq_rate(base):.7f}  (brief: 0.0029667)")
    eq = annual_eq_distribution(base)
    print(f"Pr(no EQ payout either country, 1y) = {eq[0, 0]:.4%}  (brief: 92.62%)")
    rain = annual_rain_distribution(base)
    print(f"Rain: neither {rain[0,0]:.3%}, one-only {rain[1,0]:.3%}/{rain[0,1]:.3%}, both {rain[1,1]:.3%}")
    print(f"Pr(no payout of any kind, 1y) = {annual_distribution(base)[0,0,0,0]:.4%}  (brief: 89.40%)")
    print()
    worst = 0.0
    for name, sc in SCENARIOS.items():
        ex = exact_targets(sc)
        print(name)
        for (k, v), ref in zip(ex.items(), REFERENCE[name]):
            rel = abs(v - ref) / ref
            worst = max(worst, rel)
            print(f"  {k:46s} {fmt(k, v):>18s}   ref {fmt(k, ref):>18s}   rel.diff {rel:.2e}")
    print(f"\nWorst relative difference vs rounded Table 5: {worst:.2e}")


if __name__ == "__main__":
    main()
