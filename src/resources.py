"""Quantum resource estimation.

1. Proof-of-concept circuit (n = 2): exact transpiled counts of A and of the Grover operator Q.
2. Scalable design for n countries ("component loader"): QAE only needs A|0> = sum_x sqrt(p(x))|x>|g_x>
   with arbitrary garbage g_x, so every independent Poisson component is prepared on its own small
   register and combined by reversible saturating adders. Primitive costs are obtained by
   transpiling the actual primitive circuits; totals are assembled per component count.
3. Query complexity: IQAE needs ~ c_q / (eps * sqrt(a)) oracle calls (c_q fitted from our IQAE runs)
   versus (1 - a) / (a * eps^2) Monte Carlo paths for the same relative RMSE eps.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, transpile
from qiskit.circuit.library import StatePreparation

BASIS = ["cx", "rz", "sx", "x"]


def _counts(qc: QuantumCircuit):
    t = transpile(qc, basis_gates=BASIS, optimization_level=2, seed_transpiler=3)
    ops = t.count_ops()
    return {"qubits": t.num_qubits, "cx": int(ops.get("cx", 0)), "depth": int(t.depth()),
            "gates": int(sum(ops.values()))}


@lru_cache(None)
def state_prep_cost(n_qubits: int):
    rng = np.random.default_rng(n_qubits)
    v = rng.random(2**n_qubits)
    v /= np.linalg.norm(v)
    qc = QuantumCircuit(n_qubits)
    qc.append(StatePreparation(v), range(n_qubits))
    return _counts(qc)


@lru_cache(None)
def saturating_add_cost():
    """Out-of-place capped add of two local states (a in 0..4 on 3 qubits, r on 1 qubit).

    Built as a reversible lookup: for each of the 5x5 earthquake input pairs write cap(a1+a2) into a
    3-qubit output (multi-controlled X), and r_out = r1 OR r2. Upper bound; arithmetic adders do better.
    """
    x = QuantumRegister(4, "x")
    y = QuantumRegister(4, "y")
    z = QuantumRegister(4, "z")
    qc = QuantumCircuit(x, y, z)
    a_x, a_y, a_z = list(x[:3]), list(y[:3]), list(z[:3])
    for a1 in range(5):
        for a2 in range(5):
            out = min(a1 + a2, 4)
            if out == 0:
                continue
            ctrl_state = (a2 << 3) | a1  # little-endian over [a_x..., a_y...]
            for bit in range(3):
                if (out >> bit) & 1:
                    qc.mcx(a_x + a_y, a_z[bit], ctrl_state=ctrl_state)
    # r_out = r1 OR r2 = NOT(NOT r1 AND NOT r2)
    qc.x([x[3], y[3]])
    qc.ccx(x[3], y[3], z[3])
    qc.x([x[3], y[3], z[3]])
    return _counts(qc)


@lru_cache(None)
def loss_accumulate_cost(sum_bits: int):
    """Add a site's loss (lookup over 10 local states -> up to 6-bit value) into a sum register.

    Uses a lookup into a 6-bit scratch register, a CDKM ripple-carry adder, and uncompute.
    """
    from qiskit.circuit.library import CDKMRippleCarryAdder

    site = QuantumRegister(4, "s")
    scratch = QuantumRegister(sum_bits, "v")
    acc = QuantumRegister(sum_bits, "acc")
    anc = QuantumRegister(2, "anc")
    qc = QuantumCircuit(site, scratch, acc, anc)
    units = [0, 4, 7, 11, 14, 18, 21, 25, 28, 32]  # loss units (USD 2.5m) of local states a*2+r
    lookup = QuantumCircuit(site, scratch)
    for z, u in enumerate(units):
        for bit in range(min(sum_bits, 6)):
            if (u >> bit) & 1:
                lookup.mcx(list(site), scratch[bit], ctrl_state=z)
    qc.compose(lookup, [*site, *scratch], inplace=True)
    adder = CDKMRippleCarryAdder(sum_bits, kind="half")
    qc.append(adder, [anc[0], *scratch, *acc, anc[1]] if adder.num_qubits == 2 * sum_bits + 2
              else list(qc.qubits)[: adder.num_qubits])
    qc.compose(lookup.inverse(), [*site, *scratch], inplace=True)
    return _counts(qc)


@lru_cache(None)
def comparator_cost(bits: int):
    """L > T on a `bits`-wide register, flipping the objective qubit (IntegerComparator)."""
    from qiskit.circuit.library import IntegerComparator

    T = 2 ** (bits - 1)
    cmp = IntegerComparator(bits, T, geq=False)
    qc = QuantumCircuit(cmp.num_qubits)
    qc.append(cmp, range(cmp.num_qubits))
    return _counts(qc)


def component_loader_design(n: int, structure: str = "chain"):
    """Assemble qubit and CNOT counts of A for n countries (exceedance-type target)."""
    pairs = n - 1 if structure in ("chain", "regional") else n * (n - 1) // 2
    sp4, sp8 = state_prep_cost(4), state_prep_cost(8)
    sat = saturating_add_cost()
    sum_bits = math.ceil(math.log2(32 * n + 1))
    acc = loss_accumulate_cost(sum_bits)
    cmp = comparator_cost(sum_bits)
    # each site: own component (4q) + one 4q half of each incident pair component; capped adds
    # chained: (#incident components) adds per site, each producing a fresh 4-qubit register
    if structure in ("chain", "regional"):
        incident = [1 + (1 if i > 0 else 0) + (1 if i < n - 1 else 0) for i in range(n)]
    else:
        incident = [1 + (n - 1)] * n
    adds = sum(k - 1 for k in incident)
    qubits = 4 * n + 8 * pairs + 4 * adds + 2 * sum_bits + 2 + 1
    cx = n * sp4["cx"] + pairs * sp8["cx"] + adds * sat["cx"] + n * acc["cx"] + cmp["cx"]
    depth = sp8["depth"] + max(k - 1 for k in incident) * sat["depth"] + n * acc["depth"] + cmp["depth"]
    return {"n": n, "structure": structure, "qubits": qubits, "cx_per_A": cx, "depth_per_A": depth,
            "components": n + pairs, "sum_bits": sum_bits}


def dense_loader_design(n: int):
    """Generic amplitude loading of all 10^n states (what you get without structure)."""
    q = math.ceil(math.log2(10**n))
    return {"n": n, "qubits": q + 1, "cx_per_A_approx": 2**q}


# --------------------------------------------------------------------------- query complexity

C_QAE = 80.0  # fitted: IQAE (100 shots/round, alpha=0.05) needs ~80/(eps*sqrt(a)) A-calls


def qae_queries(a, eps):
    return C_QAE / (eps * math.sqrt(a))


def mc_paths(a, eps):
    return (1 - a) / (a * eps**2)


def max_grover_power(a, eps):
    """Largest k used by IQAE scales like 1/(eps*theta); empirical prefactor ~0.5."""
    return 0.5 / (eps * math.asin(math.sqrt(a)))


def crossover_table(targets: dict, eps_list=(0.1, 0.01, 0.001)):
    rows = []
    for name, a in targets.items():
        for eps in eps_list:
            rows.append({"target": name, "a": a, "eps": eps, "mc_paths": mc_paths(a, eps),
                         "qae_queries": qae_queries(a, eps), "ratio": mc_paths(a, eps) / qae_queries(a, eps),
                         "max_k": max_grover_power(a, eps)})
    return rows
