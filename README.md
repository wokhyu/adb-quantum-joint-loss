# Joint-loss modelling for natural catastrophe risk: tensor networks and quantum amplitude estimation

Phase 1 prototype for the ADB Quantum Innovation Challenge (Joint-Loss Modelling for Disaster Risk Financing).

## What is here

| Path | Content |
|---|---|
| `src/model.py` | Exact reference model from the challenge brief (steps 1–8). Reproduces Tables 2 and 5. |
| `src/baselines.py` | Monte Carlo, scrambled Sobol (8 scrambles), stratified and importance sampling baselines (step 9). |
| `src/qae.py` | Quantum circuit `A` (7 state qubits + 1 objective qubit), Grover operator, statevector validation, Qiskit Aer runs, MLAE and IQAE. |
| `src/mps.py` | Tensor-network (MPS) engine for n-country portfolios with chain, regional-shock and all-pairs dependence; tail-weighted compression; dense reference. |
| `src/resources.py` | Resource estimation: transpiled proof-of-concept counts, scalable component loader for n countries, query-complexity crossover. |
| `scripts/convergence.py` | Accuracy per query: baselines vs IQAE on all five scenarios. |
| `scripts/scaling.py` | MPS bond dimension, memory and runtime vs number of countries; exactness vs dense tensors. |
| `scripts/report_tables.py` | Builds the tables used in the report from `results/`. |
| `tests/test_all.py` | 22 regression tests. |
| `report/` | Scientific proposal (Phase 1 submission). |

## Reproduce

```bash
python -m pip install -r requirements.txt
python -m pytest -q                         # 22 tests, ~10 s
python -m src.model                         # Table 2 / Table 5 reproduction
python -m src.qae                           # circuit validation vs sin^2((2k+1)theta)
python scripts/convergence.py --scenarios adb-base adb-independent adb-common-shock adb-rain-stress adb-rain-cover
python scripts/scaling.py
python scripts/report_tables.py
```

Tested on Windows 11, Python 3.11.9, AMD Ryzen laptop CPU (no GPU). Versions are pinned in `requirements.txt`.
Note: on Windows, Qiskit Aer crashes when given raw `StatePreparation`/`UCRY` gates; `src/qae.py` transpiles to a
`cx, rz, sx, x` basis before simulation.

## Hardware and simulators

* Classical: Windows 11 laptop, AMD Ryzen CPU, 15 GB RAM, no GPU.
* Quantum: noiseless simulation only. Qiskit `Statevector` for exact circuit validation and Qiskit Aer
  (`AerSimulator`, shot-based) for end-to-end IQAE and MLAE runs. No quantum hardware was used.

## Team

Pig4: Quoc-Hieu Nguyen (Viet Nam), single-member team.

## Disclosure of AI tools used

Claude (Anthropic), used through Claude Code, assisted with code development, numerical experiments and
drafting of the proposal. Every reported number is produced by the code in this repository and can be
regenerated with the scripts above. The team is responsible for the methodology, results and content.

## Main findings (two-country benchmark)

* The exact model is reproduced to the published precision (stop-loss to the dollar for all scenarios).
* The three-year capped term law equals the capped law of the compound Poisson process run for three years
  (`exp(3G)`), verified to 1e-16. The term distribution therefore inherits the Poisson component structure.
* Ideal IQAE (circuit validated to 1e-10 against theory) reaches a lower relative RMSE than all four
  classical baselines on the joint-tail targets at equal oracle-query budgets, with error decaying as ~1/N
  instead of ~1/sqrt(N). Scrambled Sobol stays competitive on the smooth target E[L].
* The MPS engine computes all five targets exactly (machine precision) and scales linearly in the number
  of countries for chain and regional dependence (bond dimension 10 and at most 30).
