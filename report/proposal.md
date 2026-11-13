# Tensor Networks and Quantum Amplitude Estimation for Joint Catastrophe Loss

:::subtitle ADB Quantum Innovation Challenge: Joint-Loss Modelling for Disaster Risk Financing · Phase 1 Scientific Proposal · Team Pig4

:::box **Summary.** We propose a two-layer method for the joint tail of multi-country catastrophe-bond portfolios. Layer 1 is a quantum-inspired tensor-network (matrix product state, MPS) engine that represents the full joint term-loss distribution exactly, with memory and runtime linear in the number of countries for the dependence structures in the ADB model. It computes all five focus targets to machine precision, including a 3e-5 joint-exhaustion probability, and handles 50 countries (10^50 joint states) in under a second on a laptop. When every country is linked to every other, its bond dimension grows, which marks where it stops scaling. Layer 2 is a quantum amplitude estimation (QAE) pipeline. Its state-preparation oracle is derived from the same Poisson-component structure, so its qubit and gate counts grow linearly with portfolio size. On the ADB benchmark, ideal IQAE converges as 1/N (fitted slopes −0.92 to −1.07, against −0.5 for sampling) in all five scenarios. To reach 1% relative error it needs 26x to 64x fewer oracle queries than the best of the four classical samplers on the joint-exhaustion probability, and 1.3x to 10x fewer on the other joint-tail targets. Scrambled Sobol remains about 2.5x better on the smooth target E[L]. The validated circuit, run on Qiskit Aer with real shots, estimates every target within 1%. We also report honestly where quantum does not help today: wall-clock time, error-correction overhead, and the fact that tensor networks already solve this exact model class. Phase 2 targets richer dependence models where tensor-network bond dimension grows, which is where QAE's query advantage becomes decisive.

## 1. Problem and classical bottleneck

The portfolio holds two USD 80m bonds (Kyrgyz Republic, Tajikistan) over a three-year term. Each bond has a USD 70m earthquake sub-limit paid in quarter steps and a USD 10m precipitation sub-limit. The challenge targets are expectations µ = E_p[f(c_1(X), ..., c_n(X))] over the joint term state X. Exact enumeration is instant for two countries, but the state space grows as 10^n with the number of countries n. Sampling then becomes the only classical option, and its error on joint-tail targets scales as sqrt((1 - a)/(a N)) for a target probability a and N paths. For the joint-exhaustion probability (a ≈ 3.2e-5), plain Monte Carlo needs about 3 x 10^8 paths for 1% relative error. Our baseline study (Section 4) shows that variance reduction helps by constant factors but does not change the 1/sqrt(N) rate. Scrambled Sobol gains on the smooth target E[L] and loses its advantage on indicator-type tail targets.

We reproduced the brief's model exactly (Table A). Every value matches the published one to the printed precision, and the stop-loss matches to the dollar in all five scenarios.

{{include results/tables.md#Table A}}

## 2. Structural results that the method builds on

We prove and verify three properties of the benchmark model. Together they turn "joint tail estimation" into a low-complexity tensor problem.

1. **The term law is a three-year compound Poisson law.** Capped accumulation is associative: min(min(x + y, c) + z, c) = min(x + y + z, c) for non-negative steps. Therefore the brief's exact method (three capped convolutions of the annual distribution) equals the capped state of the process run for three years, that is, the first row of exp(3G) for earthquakes and a Poisson trigger with 3µ for precipitation. This is verified to 1e-16 in all scenarios (`tests/test_all.py`).
2. **Component decomposition.** Country-only events, pairwise shared events and regional shocks are independent Poisson classes. The term state is the capped sum of independent components, each of which touches at most two countries (or, for a regional shock, all countries through a 5-valued event count).
3. **Locality of the caps.** Caps act on each (country, peril) unit separately. Capped convolution therefore acts site by site on an MPS: bond dimensions multiply and can then be recompressed.

## 3. Method

### 3.1 Layer 1: quantum-inspired tensor-network engine

Each country is one MPS site with local dimension d = 10, the state (a, r) with a ∈ {0..4} earthquake quarter steps and r ∈ {0, 1} rain trigger. Every Poisson component is written as an MPS: products for country-only events, a rank ≤ 10 two-site factor passed through intermediate sites for pairwise events, and a bond-5 mixture over the event count for a regional shock. The engine accumulates components by site-local capped convolution and recompresses after each step.

**Tail-weighted compression.** A plain SVD truncation controls error relative to the largest entry and destroys tiny joint-tail probabilities. With all-pairs dependence it gave a relative error of 6e-5 on a 2e-12 probability. We therefore compress in a reweighted gauge: each site's physical index is scaled by 1/sqrt(local marginal) before truncation and unscaled afterwards. The truncation then controls error relative to sqrt(p) and preserves rare joint events. All five targets then agree with the dense 10^n tensor to about 1e-15 (Table E).

**Targets by contraction.** One left-to-right sweep carries (bond index, partial loss in USD 2.5m units). It returns the exact portfolio loss distribution, and with it E[L], Pr(L > T) and E[(L − T)+], in O(n χ² d S) time. Two more sweeps count paying and exhausted countries. For n countries we report the natural generalisations: at least two countries pay, the pool loss exceeds half the pool principal, and all bonds are exhausted. For n = 2 these reduce exactly to the brief's targets.

### 3.2 Layer 2: quantum amplitude estimation

**Oracle A (proof of concept, n = 2).** Seven qubits are loaded with amplitudes sqrt(p(x)) over the 100 capped term states (`StatePreparation`). One objective qubit is then rotated by a uniformly controlled RY, so that Pr(objective = 1 | x) = f(x)/f_max. This encoding is exact for every target, including the expectation targets E[L] and E[(L − T)+], so no linear-rotation approximation error enters. Then a = µ/f_max = sin²θ, and the Grover operator Q = A S_0 A† S_χ is used for amplitude estimation.

**Estimator.** We first used maximum-likelihood AE (Suzuki et al. 2020). For the rare target it locked onto a wrong likelihood mode in about 13% of runs, because low Grover powers record almost no hits. We therefore use iterative QAE (Grinko et al. 2021) with Clopper–Pearson intervals (failure probability α split across rounds) and a relative-precision stopping rule, so that the requested accuracy is *relative to the target itself*. This is the right metric for rare joint events. A numerically stable angle map 2·atan2(sqrt(c), sqrt(1 − c)) replaces arccos(1 − 2c) near c = 0.

**Validation.** The statevector of Q^k A reproduces sin²((2k + 1)θ) to 1e-10 for all five targets and k = 0..3. On Qiskit Aer with real shots, IQAE estimates every target within 1% (Table I), including the joint-exhaustion probability (0.83% error, 95% CI containing the exact value, Grover powers up to k = 1,883).

**Scalable oracle for n countries: the component loader.** QAE only needs A|0⟩ = Σ_x sqrt(p(x)) |x⟩|g_x⟩ with an arbitrary garbage register g_x. We therefore prepare every Poisson component on its own small register (4 qubits per country-only component, 8 qubits per pairwise component), then combine them into each country's state register with reversible saturating adders. A ripple-carry adder accumulates the portfolio loss, and a comparator or controlled rotation writes the payoff. Qubits and gates grow linearly in n and depth is dominated by the loss accumulation (Table G), whereas generic amplitude loading needs about 2^(3.32 n) gates. The same construction loads learned or MPS-represented distributions through sequential MPS-to-circuit isometries, whose cost is set by the bond dimension of sqrt(p) (Table E: 5 to 12 at 1e-4 accuracy).

## 4. Results

### 4.1 Accuracy per query: classical baselines vs QAE

We implemented the four baselines exactly as specified in the brief (step 9). We measured relative RMSE against the exact value over 100 independent repetitions for budgets of 2^8 to 2^20 paths, and compared with ideal IQAE (α = 0.1%, 100 shots per round), counting each application of A as one query. The relative RMSE includes every IQAE failure: with α = 1%, a single confidence-interval miss in 100 repetitions (as designed, about 1 in 100) dominated the tightest-precision points. α = 0.1% removes this at a logarithmic cost in queries. Figure 1 shows the base scenario. Table B gives the budget each method needs for 1% relative RMSE in all scenarios.

![Figure 1. Relative RMSE against the exact value vs number of oracle queries (sampled paths for classical methods), scenario adb-base, 100 repetitions per point.](results/fig_convergence_adb-base.png)

{{include results/tables.md#Table B}}

{{include results/tables.md#Table C}}

**Reading the results.** QAE shows the predicted 1/N convergence, against 1/sqrt(N) for all classical samplers. The advantage is largest exactly where the challenge says sampling struggles. On the joint-exhaustion probability, every classical method would need more than 2^20 paths; IQAE needs 1.8–8.8 x 10^5 queries, 26x to 64x fewer than the best classical method (importance sampling). On P(both pay), P(L > T) and the stop-loss the gain is 1.3x to 10x. Scrambled Sobol is the strongest classical method on the smooth target E[L], where it needs about 2.5x fewer evaluations than IQAE. We report this openly: QAE's query advantage is specific to non-smooth, rare-event targets.

### 4.2 Execution on a circuit simulator

{{include results/aer_demo.md#Table I}}

IQAE with each round executed on Qiskit Aer (real shots; Q^k applied as an exact 8-qubit unitary). The last column is the number of plain Monte Carlo paths whose standard error equals the error IQAE achieved.

### 4.3 Scaling to larger portfolios with tensor networks

We extend the benchmark to n countries with three dependence structures. *Chain*: shared earthquake and rain events between neighbouring countries, which for n = 2 is exactly the ADB model. *Regional*: chain plus a regional shock that hits every country. *All-pairs*: every pair shares events, with pair rates scaled by 1/(n − 1) so that each country's total rate is preserved.

![Figure 2. Bond dimension, memory and runtime of the exact MPS engine vs number of countries.](results/fig_scaling.png)

{{include results/tables.md#Table D}}

{{include results/tables.md#Table E}}

For chain and regional dependence, the bond dimension stays bounded as n grows: 10 for chain, at most 30 for regional. The engine is therefore exact and linear-time for the dependence classes used in today's parametric pools. This answers "how large a portfolio can be simulated while maintaining accuracy" directly: in this class, any size, at machine precision. 50 countries take under one second.

All-pairs dependence behaves differently. Every country shares events with every other, so the bond dimension grows with n (28 at n = 5, 59 at n = 10, 70 at n = 12) and runtime rises to minutes. A plain truncation would keep χ ≤ 25, but only by sacrificing accuracy on the joint tail. This is the first measured sign of the regime where tensor networks lose their edge. Dense spatial dependence, as in correlated ground-motion fields over many sites, is expected to push further in this direction. It is the regime that Phase 2 targets with QAE.

## 5. Resource estimation

{{include results/tables.md#Table F}}

{{include results/tables.md#Table G}}

{{include results/tables.md#Table H}}

**Interpretation and hardware mapping.**

- *Query advantage.* For a relative error ε on a target with probability a, IQAE needs about 80/(ε sqrt(a)) oracle calls (constant fitted from our runs at α = 5%), against (1 − a)/(a ε²) Monte Carlo paths. For the joint-exhaustion target at ε = 1% this is a 220x reduction, and the ratio grows as the tail gets rarer or the precision tighter.
- *Depth.* Reaching that precision needs Grover powers up to about 10^4. The PoC operator Q has about 660 CX per application, so the deepest circuit holds roughly 10^7 two-qubit gates. This is far beyond NISQ coherence and requires fault-tolerant hardware. We map it to an error-corrected superconducting or trapped-ion device. On NISQ hardware we would use low-depth variants (power-law AE, maximum-likelihood AE with k ≤ 8, plus zero-noise extrapolation and readout mitigation) for the frequent targets only.
- *Wall clock.* Following Chakrabarti et al. (2021), a logical oracle call on early fault-tolerant hardware takes milliseconds, while a classical path takes about 100 ns. For the two-country model this outweighs the query advantage, and exact tensor networks are faster still. We do **not** claim a practical quantum speed-up on this benchmark.
- *Where quantum is needed.* QAE's cost depends on the loader, not on the entanglement of p. Tensor-network cost grows with bond dimension, which rises for spatially correlated hazard fields (many sites, 2-D correlation), non-Poisson clustering, many overlapping shocks and learned copulas. In those models a loader that stays polynomial (component loader, quantum circuit Born machine, or a quantum copula) combined with QAE keeps the quadratic query advantage, while both exact enumeration and MPS stop scaling. Phase 2 quantifies this crossover.

## 6. Phase 2 plan of action (30 Nov 2026 – 22 Jan 2027)

| Weeks | Milestone | Deliverable | GPU use |
|---|---|---|---|
| 1–2 | Port MPS engine to GPU (cuTensorNet / CuPy); hazard-realistic n-country portfolios (Central Asia + Pacific pools), spatial dependence from ground-motion correlation | GPU engine, benchmark set with exact references up to n = 6 | contraction of large-bond MPS / PEPS |
| 2–4 | Dependence stress tests: bond dimension vs spatial correlation; identify the regime where MPS cost explodes | crossover map "TN exact / TN approximate / sampling" | sweeps on GPU |
| 3–5 | End-to-end QAE with the component loader for n = 2–4 on GPU statevector (cuStateVec, up to about 32 qubits); noise models and low-depth AE variants | validated circuits, noisy-vs-ideal accuracy per query | statevector simulation |
| 4–6 | Learned loaders: QCBM / quantum copula trained on the joint tail; tensor-network-initialised circuits | loader fidelity on tail events, resource tables | training |
| 6–7 | Fault-tolerant resource estimation (logical qubits, Toffoli/T counts, surface-code footprint, wall-clock) with honest classical comparison | resource report | – |
| 7–8 | Reproducible package, documentation, demo, business case | final report, code, demo | – |

**Risks and fallbacks.**

- *QAE depth infeasible on near-term hardware.* Expected. Fallback: GPU-scale tensor networks deliver the production value, and QAE is reported as a resource-estimated roadmap with low-depth variants on frequent targets.
- *Bond dimension blow-up in realistic dependence.* Fallback: tail-weighted DMRG-style truncation with error certificates, and tensor-network proposals for importance sampling (TN-guided IS).
- *Loader training instability.* Fallback: exact component loader for Poisson-structured models.

**Business case (to be expanded in Phase 2).** The product is a joint-tail risk engine for sovereign disaster risk finance (ADB, World Bank, regional risk pools, reinsurers and cat-bond arrangers). It prices pooled parametric covers and stress-tests trigger correlation in seconds instead of hours of simulation. The same engine applies to correlated credit defaults, operational-loss aggregation and climate-transition stress testing.

## 7. Team

[TEAM: names, roles, quantum / ML / actuarial experience, relevant publications or projects. 1–5 members.]

## 8. Reproducibility and AI use

All code, tests and figures are in the repository https://github.com/wokhyu/adb-quantum-joint-loss (kept private until the selection is announced, in line with the confidentiality rule; access is granted to the jury on request). Environment: Python 3.11.9, NumPy 2.4.6, SciPy 1.17.1, Qiskit 2.6.1, Qiskit Aer 0.18.0, Matplotlib 3.11.1; Windows 11 laptop CPU, no GPU. `python -m pytest` runs 22 regression tests in about 10 seconds. `scripts/` regenerates every table and figure in this document. All quantum results are from noiseless simulation (Aer shot-based and ideal statevector).

AI use disclosure: [TO BE COMPLETED BY THE TEAM].

## References

- Brassard, G., Høyer, P., Mosca, M., Tapp, A. (2002). Quantum amplitude amplification and estimation. *Contemporary Mathematics* 305.
- Montanaro, A. (2015). Quantum speedup of Monte Carlo methods. *Proc. R. Soc. A* 471.
- Woerner, S., Egger, D. J. (2019). Quantum risk analysis. *npj Quantum Information* 5, 15.
- Egger, D. J. et al. (2021). Credit risk analysis using quantum computers. *IEEE Trans. Computers* 70(12).
- Suzuki, Y. et al. (2020). Amplitude estimation without phase estimation. *Quantum Inf. Process.* 19, 75.
- Grinko, D., Gacon, J., Zoufal, C., Woerner, S. (2021). Iterative quantum amplitude estimation. *npj Quantum Information* 7, 52.
- Chakrabarti, S. et al. (2021). A threshold for quantum advantage in derivative pricing. *Quantum* 5, 463.
- Giurgica-Tiron, T. et al. (2022). Low depth algorithms for quantum amplitude estimation. *Quantum* 6, 745.
- Herman, D. et al. (2023). Quantum computing for finance. *Nature Reviews Physics* 5, 450.
- Grover, L., Rudolph, T. (2002). Creating superpositions that correspond to efficiently integrable probability distributions. arXiv:quant-ph/0208112.
- Schön, C., Solano, E., Verstraete, F., Cirac, J. I., Wolf, M. M. (2005). Sequential generation of entangled multiqubit states. *Phys. Rev. Lett.* 95, 110503.
- Shende, V., Bullock, S., Markov, I. (2006). Synthesis of quantum-logic circuits. *IEEE TCAD* 25(6).
- Cuccaro, S. et al. (2004). A new quantum ripple-carry addition circuit. arXiv:quant-ph/0410184.
- Benedetti, M. et al. (2019). A generative modeling approach for benchmarking and training shallow quantum circuits. *npj Quantum Information* 5, 45.
- Zhu, E. Y. et al. (2022). Generative quantum learning of joint probability distribution functions. *Phys. Rev. Research* 4, 043092.
- Han, Z.-Y. et al. (2018). Unsupervised generative modeling using matrix product states. *Phys. Rev. X* 8, 031012.
- Oseledets, I. (2011). Tensor-train decomposition. *SIAM J. Sci. Comput.* 33(5).
- Orús, R. (2014). A practical introduction to tensor networks. *Annals of Physics* 349, 117.
- Glasserman, P. (2003). *Monte Carlo Methods in Financial Engineering*. Springer.
- Owen, A. B. (1997). Scrambled net variance for integrals of smooth functions. *Annals of Statistics* 25(4).
- Embrechts, P., Klüppelberg, C., Mikosch, T. (1997). *Modelling Extremal Events for Insurance and Finance*. Springer.
- Joe, H. (2014). *Dependence Modeling with Copulas*. CRC Press.
