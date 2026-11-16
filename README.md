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
| `scripts/aer_demo.py` | Shot-based runs of the full QAE circuits on Qiskit Aer (MLAE and IQAE). |
| `scripts/report_tables.py` | Builds the tables used in the report from `results/`. |
| `scripts/build_report.py` | Renders `report/proposal.md` to HTML and PDF (Chrome or Edge headless). |
| `scripts/build_package.py` | Prints the whole repository (manifest with SHA-256, README, results, all source code) into one PDF. |
| `tests/test_all.py` | 22 regression tests. |
| `results/` | Sample outputs: JSON data, figures and Markdown tables produced by the scripts. |
| `report/` | Scientific proposal (Phase 1 submission), Markdown source and PDF. |
| `deck/` | Solution presentation (`Pig4_solution_presentation.pptx` and `.pdf`), built by `deck/build_deck.js` from `deck/deck_data.json` (`python deck/extract_data.py`). |

## Environment

* Python 3.11 (tested with 3.11.9). Python 3.10+ should work; 3.11 is the tested version.
* Dependencies, pinned in `requirements.txt`: NumPy 2.4.6, SciPy 1.17.1, Qiskit 2.6.1, Qiskit Aer 0.18.0,
  Matplotlib 3.11.1, pytest 8.3.4.
* No GPU, quantum hardware account or API key is needed.
* Optional: Google Chrome or Microsoft Edge, only for `scripts/build_report.py` (PDF export).

## Setup

```bash
git clone https://github.com/wokhyu/adb-quantum-joint-loss.git
cd adb-quantum-joint-loss
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

Run every command from the repository root.

| Command | What it does | Runtime (laptop CPU) |
|---|---|---|
| `python -m pytest -q` | 22 regression tests (Table 2/5 reproduction, exp(3G) identity, baselines, circuits, IQAE, MPS vs dense) | ~10 s |
| `python -m src.model` | Prints Table 2 rates and all five targets for the five scenarios next to the published Table 5 | ~1 s |
| `python -m src.qae` | Statevector check of Q^k A against sin^2((2k+1)theta) for every target | ~10 s |
| `python scripts/aer_demo.py` | Runs the QAE circuits on Qiskit Aer with real shots; writes `results/aer_demo.md` | ~1 min |
| `python scripts/convergence.py --scenarios adb-base adb-independent adb-common-shock adb-rain-stress adb-rain-cover` | Accuracy per query of the four baselines and IQAE (100 repetitions, budgets 2^8 to 2^20); writes `results/convergence_*.json` and `results/fig_convergence_*.png` | ~2 min per scenario |
| `python scripts/scaling.py` | MPS scaling up to 50 countries and exactness vs dense tensors; writes `results/scaling.json` and `results/fig_scaling.png` | ~15 min (all-pairs n = 10, 12 dominate) |
| `python scripts/report_tables.py` | Builds `results/tables.md` from the JSON outputs | ~10 s |
| `python scripts/build_report.py` | Renders `report/proposal.pdf` | ~10 s |
| `python scripts/build_package.py` | Renders the repository as one PDF, `submission/Pig4_prototype_package.pdf` | ~15 s |

Random seeds are fixed in every script, so reruns reproduce the committed results.

Windows note: Qiskit Aer crashes when given raw `StatePreparation`/`UCRY` gates, so `src/qae.py` transpiles
circuits to a `cx, rz, sx, x` basis before simulation.

## Sample results

Committed outputs are in `results/`:

* `tables.md`: all report tables (exact reproduction, queries to 1% error, convergence slopes, MPS scaling,
  resource estimates).
* `fig_convergence_<scenario>.png`: relative RMSE vs oracle queries for the four baselines and IQAE.
* `fig_scaling.png`: MPS bond dimension, memory and runtime vs number of countries.
* `aer_demo.md`: Qiskit Aer shot-based estimates with 95% confidence intervals.

Expected output of `python -m src.model` for the base scenario (relative-difference column omitted):

```
adb-base
  term_expected_principal_loss_usd                   USD 10,063,513   ref     USD 10,060,000
  term_joint_attachment_probability                         4.4138%   ref            4.4140%
  term_portfolio_loss_exceedance_probability                1.2047%   ref            1.2050%
  term_portfolio_stop_loss_usd                          USD 282,355   ref        USD 282,355
  term_both_bonds_exhausted_probability                     0.0032%   ref            0.0032%
```

Qiskit Aer IQAE (real shots, `results/aer_demo.md`): every target is within 1% of the exact value. The
joint-exhaustion probability is estimated with 0.83% error using 476,800 oracle queries.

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
* Ideal IQAE (circuit validated to 1e-10 against theory) converges as ~1/N instead of ~1/sqrt(N). To reach 1%
  relative RMSE it needs 26x to 64x fewer queries than the best classical baseline on the joint-exhaustion
  probability and 1.3x to 10x fewer on the other joint-tail targets. Scrambled Sobol is about 2.5x better on
  the smooth target E[L].
* The MPS engine computes all five targets exactly (machine precision) and scales linearly in the number
  of countries for chain and regional dependence (bond dimension 10 and at most 30).
