"""Matrix-product-state (tensor-train) model of the joint term-loss distribution for n countries.

Key structural facts used (both verified numerically in tests):
1. Capped accumulation is associative: min(min(x+y,c)+z,c) = min(x+y+z,c) for x,y,z >= 0.
   Hence the three-year capped term law equals the capped law of a compound Poisson process
   run for t = 3 years (the 3-fold convolution collapses to exp(3G)).
2. With Poisson event classes (country-only, pairwise shared, regional shock) the term state is
   the capped sum of independent components. Capping is local to each (country, peril) unit,
   so capped convolution acts site-by-site on an MPS and bond dimensions multiply, then compress.

Site i carries the local state (a_i, r_i): a_i in 0..4 earthquake quarter steps, r_i in 0..1
precipitation trigger, local dimension d = 10 (index = a*2 + r).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

import numpy as np
from scipy.linalg import expm

from .model import COND_KGZ_GIVEN_TJK, COND_TJK_GIVEN_KGZ, EQ_TAILS, compound_poisson_rates

D_LOCAL = 10
EQ_CAP, RAIN_CAP = 4, 1


def local_index(a, r):
    return a * 2 + r


# ------------------------------------------------------------------ portfolio definition

@dataclass
class Portfolio:
    """n-country generalisation of the ADB two-country bond pool.

    structure: "chain"    shared EQ/rain events between neighbours i, i+1 (n=2 = ADB model)
               "regional" chain + one regional shock hitting every country
               "allpairs" shared events for every pair (dense dependence)
    """
    n: int
    structure: str = "chain"
    eq_shared_multiplier: float = 1.0
    rain_shared_share: float = 0.25
    rain_rate_multiplier: float = 1.0
    rain_annual_prob: float = 0.02
    regional_rate: float = 0.002            # per year, used by "regional"
    eq_sublimit: float = 70e6
    rain_sublimit: float = 10e6
    years: float = 3.0
    pair_scale: float = 1.0                 # multiplies every pairwise shared rate
    rates: list = field(default_factory=list)

    def __post_init__(self):
        if not self.rates:
            # alternate the two published country profiles for synthetic extra countries
            prof = [compound_poisson_rates(EQ_TAILS["KGZ"]), compound_poisson_rates(EQ_TAILS["TJK"])]
            self.rates = [prof[i % 2] for i in range(self.n)]

    @property
    def principal(self):
        return self.eq_sublimit + self.rain_sublimit

    @property
    def threshold(self):
        # n=2 -> USD 80m (the brief's T); in general half of the pool principal
        return 0.5 * self.n * self.principal

    def pairs(self):
        if self.structure in ("chain", "regional"):
            return [(i, i + 1) for i in range(self.n - 1)]
        if self.structure == "allpairs":
            return [(i, j) for i in range(self.n) for j in range(i + 1, self.n)]
        raise ValueError(self.structure)

    def eq_pair_rate(self, i, j):
        # brief eq. (4); for i odd/even this alternates the 7.5% / 7.4% conditionals
        return self.pair_scale * self.eq_shared_multiplier * 0.5 * (
            COND_TJK_GIVEN_KGZ * self.rates[i][4] + COND_KGZ_GIVEN_TJK * self.rates[j][4])

    def rain_mu(self):
        return -np.log(1 - self.rain_annual_prob) * self.rain_rate_multiplier

    def rain_pair_rate(self):
        return self.pair_scale * self.rain_shared_share * self.rain_mu()

    def components(self):
        """Independent Poisson event classes as (sites, dense joint pmf over local states)."""
        t = self.years
        pairs = self.pairs()
        reg = self.regional_rate if self.structure == "regional" else 0.0
        comps = []
        for i in range(self.n):
            shared = sum(self.eq_pair_rate(*p) for p in pairs if i in p) + reg
            own = self.rates[i][4] - shared
            rain_own = self.rain_mu() - sum(self.rain_pair_rate() for p in pairs if i in p)
            if own < 0 or rain_own < 0:
                raise ValueError("shared rates exceed a country's total rate; reduce dependence")
            eq = capped_cp_1d(self.rates[i], own * t)
            rain = np.array([np.exp(-rain_own * t), 1 - np.exp(-rain_own * t)])
            comps.append(((i,), np.einsum("a,r->ar", eq, rain).reshape(D_LOCAL)))
        for (i, j) in pairs:
            eq2 = capped_cp_2d_shared(self.rates[i], self.rates[j], self.eq_pair_rate(i, j) * t)
            cr = self.rain_pair_rate() * t
            rain2 = np.zeros((2, 2))
            rain2[0, 0], rain2[1, 1] = np.exp(-cr), 1 - np.exp(-cr)
            joint = np.einsum("ab,rs->arbs", eq2, rain2).reshape(D_LOCAL, D_LOCAL)
            comps.append(((i, j), joint))
        if reg > 0:
            comps.append((tuple(range(self.n)), ("regional", reg * t)))
        return comps


def capped_cp_1d(rates, total_rate):
    """Capped (0..4) compound Poisson pmf with jump sizes w_k = lambda_k / Lambda."""
    w = rates[:4] / rates[4]
    G = np.zeros((5, 5))
    for a in range(5):
        for k in range(1, 5):
            G[a, min(a + k, EQ_CAP)] += total_rate * w[k - 1]
        G[a, a] -= G[a].sum()
    return expm(G)[0]


def capped_cp_2d_shared(r1, r2, rate):
    """Joint capped pmf (5x5) of steps from events that hit both countries (independent sizes)."""
    w1, w2 = r1[:4] / r1[4], r2[:4] / r2[4]
    G = np.zeros((25, 25))
    for a, b in product(range(5), range(5)):
        s = a * 5 + b
        for k in range(1, 5):
            for j in range(1, 5):
                G[s, min(a + k, 4) * 5 + min(b + j, 4)] += rate * w1[k - 1] * w2[j - 1]
        G[s, s] -= G[s].sum()
    return expm(G)[0].reshape(5, 5)


def nfold_size_pmf(rates, n_events):
    """pmf over capped steps (0..4) of the sum of n_events iid jump sizes."""
    w = rates[:4] / rates[4]
    pmf = np.zeros(5)
    pmf[0] = 1.0
    for _ in range(n_events):
        nxt = np.zeros(5)
        for a in range(5):
            for k in range(1, 5):
                nxt[min(a + k, 4)] += pmf[a] * w[k - 1]
        pmf = nxt
    return pmf


# ------------------------------------------------------------------ MPS utilities

class MPS:
    """List of site tensors with shape (D_left, d, D_right)."""

    def __init__(self, tensors):
        self.t = tensors

    @property
    def n(self):
        return len(self.t)

    @property
    def bond_dims(self):
        return [x.shape[2] for x in self.t[:-1]]

    @property
    def max_bond(self):
        return max(self.bond_dims, default=1)

    def n_params(self):
        return int(sum(x.size for x in self.t))

    def dense(self):
        out = self.t[0]
        for x in self.t[1:]:
            out = np.tensordot(out, x, axes=([-1], [0]))
        return out.reshape([x.shape[1] for x in self.t])

    def total(self):
        v = np.ones(1)
        for x in self.t:
            v = v @ x.sum(axis=1)
        return float(v.squeeze())


def product_mps(local_vectors):
    return MPS([v.reshape(1, -1, 1).astype(float) for v in local_vectors])


def identity_mps(n):
    """The 'delta at zero' distribution: neutral element of capped convolution."""
    e0 = np.zeros(D_LOCAL)
    e0[0] = 1.0
    return product_mps([e0] * n)


def component_mps(n, sites, joint):
    """Embed a 1- or 2-site component into an n-site MPS (delta-at-zero elsewhere)."""
    e0 = np.zeros(D_LOCAL)
    e0[0] = 1.0
    if len(sites) == 1:
        vecs = [e0] * n
        vecs = list(vecs)
        vecs[sites[0]] = joint
        return product_mps(vecs)
    i, j = sites
    U, S, Vt = np.linalg.svd(joint)
    r = int(np.sum(S > S[0] * 1e-15))
    U, S, Vt = U[:, :r] * S[:r], S[:r], Vt[:r]
    tensors = []
    for s in range(n):
        if s < i or s > j:  # bond dimension 1 outside [i, j]
            x = np.zeros((1, D_LOCAL, 1))
            x[0, 0, 0] = 1.0
        elif s == i:
            x = U.reshape(1, D_LOCAL, r)
        elif s == j:
            x = Vt.reshape(r, D_LOCAL, 1)
        else:  # pass the bond through intermediate sites carrying the zero state
            x = np.zeros((r, D_LOCAL, r))
            x[:, 0, :] = np.eye(r)
        tensors.append(x)
    return MPS(tensors)


def regional_mps(port: Portfolio, mean_events):
    """Mixture over N regional events (N >= 4 saturates every site): bond dimension 5."""
    from math import factorial

    probs = [np.exp(-mean_events) * mean_events**k / factorial(k) for k in range(4)]
    probs.append(1 - sum(probs))
    K = len(probs)
    tensors = []
    for s in range(port.n):
        loc = np.zeros((K, D_LOCAL))
        for k in range(K):
            eq = nfold_size_pmf(port.rates[s], k)
            for a in range(5):
                loc[k, local_index(a, 0)] = eq[a]
        if port.n == 1:
            x = (np.array(probs) @ loc).reshape(1, D_LOCAL, 1)
        elif s == 0:
            x = (np.array(probs)[:, None] * loc).T.reshape(1, D_LOCAL, K)
        elif s == port.n - 1:
            x = loc.reshape(K, D_LOCAL, 1)
        else:
            x = np.zeros((K, D_LOCAL, K))
            for k in range(K):
                x[k, :, k] = loc[k]
        tensors.append(x)
    return MPS(tensors)


def _cap_table():
    """T[x, y, z] = 1 if cap(x + y) == z on the local (a, r) state."""
    T = np.zeros((D_LOCAL, D_LOCAL, D_LOCAL))
    for a1, r1, a2, r2 in product(range(5), range(2), range(5), range(2)):
        z = local_index(min(a1 + a2, EQ_CAP), min(r1 + r2, RAIN_CAP))
        T[local_index(a1, r1), local_index(a2, r2), z] = 1.0
    return T


CAP = _cap_table()


def capped_conv(A: MPS, B: MPS) -> MPS:
    out = []
    for x, y in zip(A.t, B.t):
        # (la, i, ra) x (lb, j, rb) with CAP[i, j, z] -> (la*lb, z, ra*rb)
        z = np.einsum("aip,bjq,ijz->abzpq", x, y, CAP)
        la, lb, d, ra, rb = z.shape
        out.append(z.reshape(la * lb, d, ra * rb))
    return MPS(out)


def compress(m: MPS, rel_tol=1e-13, max_bond=None) -> MPS:
    """Exact-up-to-tolerance two-sweep SVD compression (left-canonicalise, then truncate)."""
    t = [x.copy() for x in m.t]
    for i in range(len(t) - 1):  # left sweep: QR
        l, d, r = t[i].shape
        q, rr = np.linalg.qr(t[i].reshape(l * d, r))
        t[i] = q.reshape(l, d, q.shape[1])
        t[i + 1] = np.tensordot(rr, t[i + 1], axes=([1], [0]))
    for i in range(len(t) - 1, 0, -1):  # right sweep: truncated SVD
        l, d, r = t[i].shape
        U, S, Vt = np.linalg.svd(t[i].reshape(l, d * r), full_matrices=False)
        keep = int(np.sum(S > S[0] * rel_tol)) if S[0] > 0 else 1
        if max_bond:
            keep = min(keep, max_bond)
        t[i] = Vt[:keep].reshape(keep, d, r)
        t[i - 1] = np.tensordot(t[i - 1], U[:, :keep] * S[:keep], axes=([2], [0]))
    return MPS(t)


def _scale(m: MPS, w):
    return MPS([x * wi[None, :, None] for x, wi in zip(m.t, w)])


def tail_weights(port: Portfolio, comps):
    """Per-site physical weights 1/sqrt(local marginal): truncation then controls error
    relative to sqrt(p) rather than to the largest entry, which protects rare joint tails."""
    w = []
    for i in range(port.n):
        own = next(p for s, p in comps if s == (i,))
        w.append(1.0 / np.sqrt(np.maximum(own, 1e-300)))
    return w


def term_mps(port: Portfolio, rel_tol=1e-13, tail_protect=True) -> MPS:
    comps = port.components()
    w = tail_weights(port, comps) if tail_protect else None
    acc = identity_mps(port.n)
    for sites, payload in comps:
        if isinstance(payload, tuple) and payload[0] == "regional":
            comp = regional_mps(port, payload[1])
        else:
            comp = component_mps(port.n, sites, payload)
        acc = capped_conv(acc, comp)
        if w is None:
            acc = compress(acc, rel_tol)
        else:
            acc = _scale(compress(_scale(acc, w), rel_tol), [1.0 / x for x in w])
    return acc


# ------------------------------------------------------------------ targets by contraction

UNIT = 2.5e6  # common loss unit for EQ quarter steps and rain sub-limits


def _site_loss_units(port: Portfolio):
    u = np.zeros(D_LOCAL, dtype=int)
    for a, r in product(range(5), range(2)):
        loss = port.eq_sublimit * a / 4 + port.rain_sublimit * r
        u[local_index(a, r)] = int(round(loss / UNIT))
    return u


def loss_distribution(m: MPS, port: Portfolio):
    """Exact pmf of the portfolio loss L (in UNIT steps) by a left-to-right transfer sweep.

    The carried object is (bond, partial-sum) -> cost O(n * chi^2 * d * S), S = max total units.
    """
    units = _site_loss_units(port)
    S = int(units.max()) * port.n + 1
    carry = np.zeros((1, S))
    carry[0, 0] = 1.0
    for x in m.t:
        l, d, r = x.shape
        nxt = np.zeros((r, S))
        for z in range(d):
            u = units[z]
            contrib = x[:, z, :].T @ carry  # (r, S)
            nxt[:, u:] += contrib[:, : S - u]
        carry = nxt
    return carry[0]


def _count_sweep(m: MPS, local_flags, cap):
    """pmf of min(#sites with flag, cap) by transfer sweep."""
    carry = np.zeros((1, cap + 1))
    carry[0, 0] = 1.0
    for x in m.t:
        l, d, r = x.shape
        nxt = np.zeros((r, cap + 1))
        for z in range(d):
            contrib = x[:, z, :].T @ carry
            if local_flags[z]:
                nxt[:, 1:] += contrib[:, :-1]
                nxt[:, cap] += contrib[:, cap]
            else:
                nxt += contrib
        carry = nxt
    return carry[0]


def mps_targets(m: MPS, port: Portfolio) -> dict:
    units = _site_loss_units(port)
    pmf = loss_distribution(m, port)
    L = np.arange(pmf.size) * UNIT
    T = port.threshold
    pays = units > 0
    exhausted = units == int(round(port.principal / UNIT))
    n_pay = _count_sweep(m, pays, 2)
    n_exh = _count_sweep(m, exhausted, port.n)
    return {
        "term_expected_principal_loss_usd": float(pmf @ L),
        "term_joint_attachment_probability": float(n_pay[2]),      # >= 2 countries pay
        "term_portfolio_loss_exceedance_probability": float(pmf[L > T + 1e-6].sum()),
        "term_portfolio_stop_loss_usd": float(pmf @ np.maximum(L - T, 0.0)),
        "term_both_bonds_exhausted_probability": float(n_exh[port.n]),  # all bonds exhausted
    }


# ------------------------------------------------------------------ dense reference (n <= 6)

def dense_term(port: Portfolio) -> np.ndarray:
    """Independent dense construction (capped convolution on the full 10^n tensor)."""
    n = port.n
    P = np.zeros([D_LOCAL] * n)
    P[(0,) * n] = 1.0
    shape = [D_LOCAL] * n
    for sites, payload in port.components():
        if isinstance(payload, tuple) and payload[0] == "regional":
            comp = regional_mps(port, payload[1]).dense()
            P = _dense_capped_conv_full(P, comp)
            continue
        new = np.zeros(shape)
        if len(sites) == 1:
            (i,) = sites
            for x in range(D_LOCAL):
                if payload[x] == 0:
                    continue
                for y in range(D_LOCAL):
                    z = int(np.argmax(CAP[y, x]))
                    src = [slice(None)] * n
                    dst = [slice(None)] * n
                    src[i], dst[i] = y, z
                    new[tuple(dst)] += payload[x] * P[tuple(src)]
        else:
            i, j = sites
            for x1, x2 in product(range(D_LOCAL), range(D_LOCAL)):
                w = payload[x1, x2]
                if w == 0:
                    continue
                for y1, y2 in product(range(D_LOCAL), range(D_LOCAL)):
                    z1, z2 = int(np.argmax(CAP[y1, x1])), int(np.argmax(CAP[y2, x2]))
                    src = [slice(None)] * n
                    dst = [slice(None)] * n
                    src[i], src[j], dst[i], dst[j] = y1, y2, z1, z2
                    new[tuple(dst)] += w * P[tuple(src)]
        P = new
    return P


def _dense_capped_conv_full(P, Q):
    n = P.ndim
    out = np.zeros_like(P)
    for idx in zip(*np.nonzero(Q)):
        w = Q[idx]
        # shift P by idx with caps, site by site
        R = P
        for ax, x in enumerate(idx):
            R = np.tensordot(R, CAP[:, x, :], axes=([0], [0]))  # moves axis to end
        out += w * R
    return out


def dense_targets(P: np.ndarray, port: Portfolio) -> dict:
    units = _site_loss_units(port)
    n = port.n
    grids = np.meshgrid(*[np.arange(D_LOCAL)] * n, indexing="ij")
    u = sum(units[g] for g in grids)
    L = u * UNIT
    pays = sum((units[g] > 0).astype(int) for g in grids)
    full = int(round(port.principal / UNIT))
    exh = np.prod([(units[g] == full) for g in grids], axis=0)
    T = port.threshold
    return {
        "term_expected_principal_loss_usd": float((P * L).sum()),
        "term_joint_attachment_probability": float(P[pays >= 2].sum()),
        "term_portfolio_loss_exceedance_probability": float(P[L > T + 1e-6].sum()),
        "term_portfolio_stop_loss_usd": float((P * np.maximum(L - T, 0)).sum()),
        "term_both_bonds_exhausted_probability": float(P[exh.astype(bool)].sum()),
    }
