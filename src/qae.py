"""Quantum amplitude estimation for the five focus targets.

Circuit A (the "oracle" counted as one query):
  * 7 state qubits loaded with sqrt(p(x)) over the 100 capped term states (padded to 128),
  * 1 objective qubit rotated by a uniformly controlled RY so that
    P(objective = 1 | x) = f(x) / f_max  (exact, no linear approximation).
Then a = sum_x p(x) f(x) / f_max = mu / f_max = sin^2(theta).

Estimation uses Maximum-Likelihood Amplitude Estimation (Suzuki et al. 2020) with an
exponential schedule of Grover powers. Shots at power k cost (2k+1) oracle calls.
"""
from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import StatePreparation, UCRYGate, grover_operator
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize_scalar

from .model import TARGETS, Scenario, target_functions, term_distribution, annual_distribution

N_STATE_QUBITS = 7


def problem_vectors(sc: Scenario):
    """Return padded term probabilities and per-target scaled payoffs f/f_max (length 128)."""
    p = term_distribution(annual_distribution(sc)).reshape(-1)
    size = 2**N_STATE_QUBITS
    pp = np.zeros(size)
    pp[: p.size] = p / p.sum()
    out = {}
    for k, f in target_functions(sc).items():
        f = f.reshape(-1)
        fmax = float(f.max()) or 1.0
        g = np.zeros(size)
        g[: f.size] = f / fmax
        out[k] = (g, fmax)
    return pp, out


def a_operator(p: np.ndarray, g: np.ndarray) -> QuantumCircuit:
    """State preparation A on 7 state qubits (0..6) + objective qubit (7)."""
    qc = QuantumCircuit(N_STATE_QUBITS + 1, name="A")
    qc.append(StatePreparation(np.sqrt(p)), range(N_STATE_QUBITS))
    angles = list(2 * np.arcsin(np.sqrt(np.clip(g, 0, 1))))
    # UCRYGate: first qubit is the target, the rest are the select (control) qubits.
    qc.append(UCRYGate(angles), [N_STATE_QUBITS] + list(range(N_STATE_QUBITS)))
    return qc


def q_operator(a_op: QuantumCircuit) -> QuantumCircuit:
    oracle = QuantumCircuit(a_op.num_qubits)
    oracle.z(a_op.num_qubits - 1)
    return grover_operator(oracle, state_preparation=a_op)


def circuit_for_power(a_op: QuantumCircuit, k: int) -> QuantumCircuit:
    qc = a_op.copy()
    if k:
        q = q_operator(a_op)
        for _ in range(k):
            qc.compose(q, inplace=True)
    return qc


def objective_probability(qc: QuantumCircuit) -> float:
    sv = Statevector.from_instruction(qc)
    return float(sv.probabilities([qc.num_qubits - 1])[1])


def validate_circuit(sc: Scenario, target: str, powers=(0, 1, 2, 3)):
    """Check the circuit realises P(obj=1) = sin^2((2k+1) theta) with sin^2(theta) = mu/f_max."""
    p, vecs = problem_vectors(sc)
    g, fmax = vecs[target]
    a_true = float(p @ g)
    theta = np.arcsin(np.sqrt(a_true))
    a_op = a_operator(p, g)
    rows = []
    for k in powers:
        sim = objective_probability(circuit_for_power(a_op, k))
        rows.append((k, sim, np.sin((2 * k + 1) * theta) ** 2))
    return a_true, fmax, rows


# ---------------------------------------------------------------- MLAE (ideal, noiseless)

def schedule(m: int):
    """Grover powers 0, 1, 2, 4, ..., 2^(m-1)."""
    return [0] + [2**j for j in range(m)]


def mlae(theta_true: float, m: int, shots: int, rng) -> tuple[float, int]:
    """Sample ideal measurement outcomes and return (theta_hat, oracle_queries).

    Outcomes are drawn from the exact Born probabilities sin^2((2k+1)theta), which is what the
    validated noiseless circuit produces; this lets us scan budgets far beyond statevector cost.
    """
    ks = schedule(m)
    hits = [rng.binomial(shots, np.sin((2 * k + 1) * theta_true) ** 2) for k in ks]
    queries = shots * sum(2 * k + 1 for k in ks)
    return mle_theta(ks, hits, shots), queries


def mle_theta(ks, hits, shots) -> float:
    def nll(th, upto):
        val = 0.0
        for k, h in zip(ks[:upto], hits[:upto]):
            pk = np.clip(np.sin((2 * k + 1) * th) ** 2, 1e-15, 1 - 1e-15)
            val -= h * np.log(pk) + (shots - h) * np.log(1 - pk)
        return val

    lo, hi = 0.0, np.pi / 2
    th = None
    for j in range(1, len(ks) + 1):
        grid = np.linspace(lo, hi, 2001)
        vals = np.array([nll(t, j) for t in grid])
        i = int(np.argmin(vals))
        a, b = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
        res = minimize_scalar(lambda t: nll(t, j), bounds=(a, b), method="bounded", options={"xatol": 1e-12})
        th = float(res.x)
        fisher = 4 * shots * sum((2 * k + 1) ** 2 for k in ks[:j])
        half = 8 / np.sqrt(fisher)
        lo, hi = max(0.0, th - half), min(np.pi / 2, th + half)
    return th


def mlae_estimate(a_true: float, m: int, shots: int, rng) -> tuple[float, int]:
    th, q = mlae(np.arcsin(np.sqrt(a_true)), m, shots, rng)
    return float(np.sin(th) ** 2), q


# ---------------------------------------------------------------- IQAE (Grinko et al. 2021)

def _clopper_pearson(h, n, alpha):
    from scipy.stats import beta

    lo = 0.0 if h == 0 else beta.ppf(alpha / 2, h, n - h + 1)
    hi = 1.0 if h == n else beta.ppf(1 - alpha / 2, h + 1, n - h)
    return lo, hi


def _find_next_k(k, th_l, th_u, up, r=2):
    big_k = 4 * k + 2
    k_max = int(np.floor(np.pi / (th_u - th_l)))
    cand = k_max - (k_max - 2) % 4
    while cand >= r * big_k:
        lo = (cand * th_l) % (2 * np.pi)
        hi = (cand * th_u) % (2 * np.pi)
        if lo <= hi <= np.pi:
            return (cand - 2) // 4, True
        if np.pi <= lo <= hi:
            return (cand - 2) // 4, False
        cand -= 4
    return k, up


def iqae(theta_true: float | None, eps_rel: float, rng, shots: int = 100, alpha: float = 0.05,
         eps_abs: float = 1e-12, max_rounds: int = 200, measure=None):
    """Iterative QAE with Clopper-Pearson intervals and a relative-precision stopping rule.

    By default outcomes are sampled from the exact Born probability sin^2((2k+1)theta) of the
    validated circuit; pass measure(k, shots) -> hits to run real circuits instead.
    Returns (a_hat, (a_lo, a_hi), oracle_queries) where queries count applications of A.
    """
    if measure is None:
        def measure(k, n):
            return rng.binomial(n, np.sin((2 * k + 1) * theta_true) ** 2)
    th_l, th_u = 0.0, np.pi / 2
    k, up = 0, True
    t_rounds = int(np.ceil(np.log2(np.pi / (8 * max(eps_abs, 1e-15)))))
    queries = 0
    hits = n_tot = 0
    last_k = None
    for _ in range(max_rounds):
        a_l, a_u = np.sin(th_l) ** 2, np.sin(th_u) ** 2
        if a_u - a_l <= 2 * eps_abs or (a_u + a_l > 0 and (a_u - a_l) / (a_u + a_l) <= eps_rel):
            break
        k, up = _find_next_k(k, th_l, th_u, up)
        big_k = 4 * k + 2
        h = measure(k, shots)
        queries += shots * (2 * k + 1)
        if k == last_k:
            hits, n_tot = hits + h, n_tot + shots
        else:
            hits, n_tot = h, shots
        last_k = k
        c_lo, c_hi = _clopper_pearson(hits, n_tot, alpha / t_rounds)
        # arccos(1 - 2c) written as 2*atan2(sqrt(c), sqrt(1-c)): stable for rare events (c ~ 0)
        ang = lambda c: 2 * np.arctan2(np.sqrt(c), np.sqrt(1 - c))
        if up:
            lo_ang, hi_ang = ang(c_lo), ang(c_hi)
        else:
            lo_ang, hi_ang = 2 * np.pi - ang(c_hi), 2 * np.pi - ang(c_lo)
        # one period index for both bounds (from the midpoint): at large K, separate floor() calls on
        # th_l and th_u can land in adjacent periods through rounding and invert the interval
        j = np.floor(big_k * 0.5 * (th_l + th_u) / (2 * np.pi))
        new_l = (j * 2 * np.pi + lo_ang) / big_k
        new_u = (j * 2 * np.pi + hi_ang) / big_k
        cand_l, cand_u = max(th_l, new_l), min(th_u, new_u)
        if cand_l <= cand_u:  # an empty intersection means the CI missed; keep the previous interval
            th_l, th_u = cand_l, cand_u
    a_l, a_u = np.sin(th_l) ** 2, np.sin(th_u) ** 2
    return 0.5 * (a_l + a_u), (a_l, a_u), queries


def run_on_aer(sc: Scenario, target: str, m: int, shots: int, seed: int = 7):
    """Run real circuits on Qiskit Aer (shot-based) for a small schedule; return estimate."""
    from qiskit_aer import AerSimulator

    p, vecs = problem_vectors(sc)
    g, fmax = vecs[target]
    a_op = a_operator(p, g)
    sim = AerSimulator(seed_simulator=seed)
    ks = schedule(m)
    hits = []
    for k in ks:
        qc = circuit_for_power(a_op, k)
        qc.measure_all()
        # Decompose to a hardware basis first: Aer crashes on raw StatePreparation/UCRY on Windows.
        tqc = transpile(qc, basis_gates=["cx", "rz", "sx", "x", "measure"], optimization_level=1,
                        seed_transpiler=1)
        counts = sim.run(tqc, shots=shots).result().get_counts()
        hits.append(sum(c for b, c in counts.items() if b[0] == "1"))
    th = mle_theta(ks, hits, shots)
    return float(np.sin(th) ** 2) * fmax, shots * sum(2 * k + 1 for k in ks)


def iqae_on_aer(sc: Scenario, target: str, eps_rel: float, shots: int = 100, seed: int = 5):
    """IQAE where every round executes the circuit A followed by Q^k on Aer with real shots.

    Q^k is applied as one 8-qubit unitary (matrix power of the transpiled Grover operator), which is
    exact and keeps simulation cost independent of k.
    """
    from qiskit.circuit.library import UnitaryGate
    from qiskit.quantum_info import Operator
    from qiskit_aer import AerSimulator

    p, vecs = problem_vectors(sc)
    g, fmax = vecs[target]
    a_op = a_operator(p, g)
    q_mat = Operator(q_operator(a_op)).data
    a_t = transpile(a_op, basis_gates=["cx", "rz", "sx", "x"], optimization_level=1, seed_transpiler=1)
    sim = AerSimulator(seed_simulator=seed)
    log = []

    def measure(k, n):
        qc = a_t.copy()
        if k:
            qc.append(UnitaryGate(np.linalg.matrix_power(q_mat, k), check_input=False), range(qc.num_qubits))
        qc.measure_all()
        tqc = transpile(qc, sim, optimization_level=0)
        counts = sim.run(tqc, shots=n).result().get_counts()
        h = sum(c for b, c in counts.items() if b[0] == "1")
        log.append((k, n, h))
        return h

    rng = np.random.default_rng(seed)
    est, (lo, hi), queries = iqae(None, eps_rel, rng, shots=shots, measure=measure)
    return est * fmax, (lo * fmax, hi * fmax), queries, log


def resource_counts(sc: Scenario, target: str, powers=(0, 1, 2, 4)):
    """Transpile A and Q^k A to a CX/U basis and report width, depth and two-qubit gate counts."""
    p, vecs = problem_vectors(sc)
    g, _ = vecs[target]
    a_op = a_operator(p, g)
    rows = []
    for k in powers:
        qc = circuit_for_power(a_op, k)
        t = transpile(qc, basis_gates=["cx", "rz", "sx", "x"], optimization_level=2, seed_transpiler=1)
        ops = t.count_ops()
        rows.append({"k": k, "qubits": t.num_qubits, "depth": t.depth(), "cx": int(ops.get("cx", 0)),
                     "total_gates": int(sum(ops.values()))})
    return rows


if __name__ == "__main__":
    from .model import SCENARIOS, SHORT

    sc = SCENARIOS["adb-base"]
    for t in TARGETS:
        a, fmax, rows = validate_circuit(sc, t)
        print(f"{SHORT[t]:18s} a={a:.6e} fmax={fmax:.3g}")
        for k, sim, th in rows:
            print(f"    k={k}: statevector {sim:.10f}   theory {th:.10f}")
