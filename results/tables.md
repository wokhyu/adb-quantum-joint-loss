## Table A. Exact model vs published Table 5

| Scenario | E[L] | P(both pay) | P(L>T) | E[(L-T)+] | P(both exhausted) |
|---|---|---|---|---|---|
| adb-base | USD 10,063,513 (USD 10,060,000) | 4.4138% (4.4140%) | 1.2047% (1.2050%) | USD 282,355 (USD 282,355) | 0.0032% (0.0032%) |
| adb-independent | USD 10,063,513 (USD 10,060,000) | 2.7156% (2.7160%) | 0.7186% (0.7190%) | USD 171,266 (USD 171,266) | 0.0004% (0.0004%) |
| adb-common-shock | USD 10,063,513 (USD 10,060,000) | 5.0526% (5.0530%) | 1.6066% (1.6070%) | USD 385,043 (USD 385,043) | 0.0044% (0.0044%) |
| adb-rain-stress | USD 11,170,506 (USD 11,170,000) | 7.0464% (7.0460%) | 1.3215% (1.3220%) | USD 306,286 (USD 306,286) | 0.0069% (0.0069%) |
| adb-rain-cover | USD 9,970,051 (USD 9,970,000) | 4.4138% (4.4140%) | 0.6997% (0.7000%) | USD 170,927 (USD 170,927) | 0.0032% (0.0032%) |

Our value (published value).

## Table B. Oracle queries / sampled paths needed for 1% relative RMSE

| Scenario | Target | MC | Sobol | Strat. | IS | IQAE | best classical / IQAE |
|---|---|---|---|---|---|---|---|
| adb-base | E[L] | 5e+04 | 2.3e+03 | 6.5e+03 | 1.1e+04 | **5.7e+03** | 0.4x |
| adb-base | P(both pay) | 1.9e+05 | 3.2e+04 | 5.1e+04 | 1.1e+05 | **6.9e+03** | 4.6x |
| adb-base | P(L>T) | 8.3e+05 | 1e+05 | 2.2e+05 | 1e+05 | **1.4e+04** | 7.5x |
| adb-base | E[(L-T)+] | 1.3e+06* | 1.1e+05 | 3.8e+05 | 1.3e+05 | **2.4e+04** | 4.4x |
| adb-base | P(both exhausted) | 5.1e+08* | 3.9e+08* | 9e+07* | 1.1e+07* | **2.3e+05** | 49.5x |
| adb-independent | E[L] | 4.9e+04 | 2e+03 | 6.4e+03 | 1.1e+04 | **5.7e+03** | 0.4x |
| adb-independent | P(both pay) | 3e+05 | 5.8e+04 | 9.7e+04 | 1e+05 | **1e+04** | 5.5x |
| adb-independent | P(L>T) | 1e+06 | 1.6e+05 | 4e+05 | 1.2e+05 | **1.8e+04** | 6.3x |
| adb-independent | E[(L-T)+] | 1.7e+06* | 1.8e+05 | 6.3e+05 | 1.4e+05 | **3.3e+04** | 4.3x |
| adb-independent | P(both exhausted) | 1.2e+12* | 3.9e+11* | 9.4e+08* | 5.6e+07* | **8.8e+05** | 64.0x |
| adb-common-shock | E[L] | 5.2e+04 | 2.5e+03 | 6.2e+03 | 1.1e+04 | **5.7e+03** | 0.4x |
| adb-common-shock | P(both pay) | 1.5e+05 | 3e+04 | 4.5e+04 | 8.3e+04 | **6.7e+03** | 4.5x |
| adb-common-shock | P(L>T) | 7.5e+05 | 7.7e+04 | 1.7e+05 | 1e+05 | **1.2e+04** | 6.6x |
| adb-common-shock | E[(L-T)+] | 1.1e+06* | 7.2e+04 | 2.4e+05 | 1.3e+05 | **2.9e+04** | 2.5x |
| adb-common-shock | P(both exhausted) | 5.3e+08* | 8.3e+07* | 4.1e+07* | 1.3e+07* | **2.1e+05** | 63.1x |
| adb-rain-stress | E[L] | 4.3e+04 | 2e+03 | 8.5e+03 | 1e+04 | **5.8e+03** | 0.3x |
| adb-rain-stress | P(both pay) | 1.2e+05 | 2.4e+04 | 4.6e+04 | 7.7e+04 | **5.5e+03** | 4.4x |
| adb-rain-stress | P(L>T) | 7.6e+05 | 1e+05 | 2.2e+05 | 1e+05 | **1.2e+04** | 8.0x |
| adb-rain-stress | E[(L-T)+] | 1.2e+06* | 9.5e+04 | 4.1e+05 | 1.3e+05 | **7.2e+04** | 1.3x |
| adb-rain-stress | P(both exhausted) | 1.3e+08* | 9.3e+07* | 3.1e+07* | 4.8e+06* | **1.8e+05** | 26.1x |
| adb-rain-cover | E[L] | 4.3e+04 | 2.3e+03 | 4.6e+03 | 1.2e+04 | **6.1e+03** | 0.4x |
| adb-rain-cover | P(both pay) | 1.9e+05 | 3.2e+04 | 5.1e+04 | 6.9e+04 | **7e+03** | 4.5x |
| adb-rain-cover | P(L>T) | 1.3e+06* | 2.1e+05 | 3.8e+05 | 1.6e+05 | **1.5e+04** | 10.2x |
| adb-rain-cover | E[(L-T)+] | 1.4e+06* | 2.1e+05 | 5.2e+05 | 1.9e+05 | **3.3e+04** | 5.8x |
| adb-rain-cover | P(both exhausted) | 5.1e+08* | 3.9e+08* | 9e+07* | 9.6e+06* | **2.3e+05** | 41.0x |

`*` extrapolated beyond the largest simulated budget (2^20 paths) with the fitted slope.

## Table C. Fitted log-log slope of relative RMSE vs budget (adb-base)

| Method | E[L] | P(both pay) | P(L>T) | E[(L-T)+] | P(both exhausted) |
|---|---|---|---|---|---|
| MC | -0.51 | -0.51 | -0.49 | -0.50 | -0.29 |
| Sobol | -0.83 | -0.73 | -0.68 | -0.72 | -0.54 |
| Strat. | -0.51 | -0.51 | -0.51 | -0.51 | -0.50 |
| IS | -0.50 | -0.50 | -0.51 | -0.51 | -0.47 |
| IQAE | -1.00 | -1.04 | -1.03 | -1.01 | -0.93 |

Monte Carlo theory: -0.5. Amplitude estimation theory: -1.

IQAE confidence-interval coverage (nominal 99.9%): E[L] 100.0%, P(both pay) 100.0%, P(L>T) 100.0%, E[(L-T)+] 100.0%, P(both exhausted) 100.0%.

## Table D. Tensor-network engine vs number of countries

| Structure | n | dense states | max bond | stored numbers | seconds | P(all exhausted) |
|---|---|---|---|---|---|---|
| chain | 2 | 1e2 | 10 | 200 | 0.002 | 3.163e-05 |
| chain | 3 | 1e3 | 10 | 1,200 | 0.004 | 1.498e-07 |
| chain | 5 | 1e5 | 10 | 3,200 | 0.009 | 8.301e-12 |
| chain | 10 | 1e10 | 10 | 8,200 | 0.026 | 1.480e-22 |
| chain | 20 | 1e20 | 10 | 18,200 | 0.094 | 4.306e-44 |
| chain | 50 | 1e50 | 10 | 48,200 | 0.557 | 1.103e-108 |
| regional | 2 | 1e2 | 10 | 200 | 0.003 | 3.997e-05 |
| regional | 3 | 1e3 | 10 | 1,200 | 0.008 | 4.814e-07 |
| regional | 5 | 1e5 | 30 | 15,200 | 0.025 | 9.065e-10 |
| regional | 10 | 1e10 | 30 | 60,200 | 0.071 | 9.674e-16 |
| regional | 20 | 1e20 | 26 | 113,560 | 0.190 | 8.127e-26 |
| regional | 50 | 1e50 | 18 | 152,080 | 0.808 | 8.045e-53 |
| allpairs | 2 | 1e2 | 10 | 200 | 0.002 | 3.163e-05 |
| allpairs | 3 | 1e3 | 10 | 1,200 | 0.008 | 1.008e-07 |
| allpairs | 5 | 1e5 | 28 | 13,640 | 2.104 | 2.135e-12 |
| allpairs | 10 | 1e10 | 59 | 130,720 | 244.684 | 3.562e-24 |
| allpairs | 12 | 1e12 | 70 | 219,430 | 448.277 | 7.105e-29 |

## Table E. Exactness vs dense tensor and amplitude-MPS ranks

| Structure | n | max rel. error (5 targets) | rank of p | rank of sqrt(p) at 1e-2 / 1e-4 / 1e-8 |
|---|---|---|---|---|
| chain | 2 | 2.7e-15 | 9 | 3 / 5 / 8 |
| chain | 3 | 2.6e-15 | 9 | 3 / 5 / 10 |
| chain | 4 | 2.8e-15 | 9 | 3 / 7 / 17 |
| chain | 5 | 5.3e-15 | 9 | 3 / 7 / 17 |
| regional | 2 | 2.3e-15 | 9 | 3 / 5 / 9 |
| regional | 3 | 2.2e-15 | 9 | 3 / 5 / 10 |
| regional | 4 | 3.2e-15 | 24 | 5 / 11 / 32 |
| regional | 5 | 4.3e-15 | 24 | 5 / 12 / 34 |
| allpairs | 2 | 2.7e-15 | 9 | 3 / 5 / 8 |
| allpairs | 3 | 3.6e-14 | 9 | 3 / 5 / 9 |
| allpairs | 4 | 2.5e-12 | 18 | 3 / 6 / 16 |
| allpairs | 5 | 5.3e-11 | 17 | 3 / 7 / 18 |

## Table F. Proof-of-concept circuit (n = 2), transpiled to {cx, rz, sx, x}

| Circuit | qubits | CX | depth |
|---|---|---|---|
| Q^0 A | 8 | 248 | 895 |
| Q^1 A | 8 | 909 | 2,913 |
| Q^2 A | 8 | 1,570 | 4,931 |

## Table G. Scalable component loader + payoff oracle (one call of A)

Primitives: 4-qubit state prep 11 CX; 8-qubit 247 CX; saturating add 628 CX; loss accumulate (7-bit) 805 CX; comparator (7-bit) 66 CX.

| n | logical qubits | CX per A | depth per A | dense loader qubits | dense loader CX (~2^q) |
|---|---|---|---|---|---|
| 2 | 41 | 3,201 | 6,395 | 8 | 2^7 |
| 3 | 61 | 5,520 | 9,777 | 11 | 2^10 |
| 5 | 103 | 10,250 | 13,350 | 18 | 2^17 |
| 10 | 205 | 22,097 | 23,018 | 35 | 2^34 |
| 20 | 407 | 45,939 | 42,621 | 68 | 2^67 |
| 50 | 1009 | 117,761 | 101,964 | 168 | 2^167 |

## Table H. Query complexity at relative RMSE eps (IQAE constant c = 80)

| Target (adb-base) | a | eps | MC paths | IQAE queries | ratio | max Grover power |
|---|---|---|---|---|---|---|
| P(both pay) | 4.41e-02 | 0.1 | 2.17e+03 | 3.81e+03 | 1x | 2.4e+01 |
| P(both pay) | 4.41e-02 | 0.01 | 2.17e+05 | 3.81e+04 | 6x | 2.4e+02 |
| P(both pay) | 4.41e-02 | 0.001 | 2.17e+07 | 3.81e+05 | 57x | 2.4e+03 |
| P(L>T) | 1.20e-02 | 0.1 | 8.20e+03 | 7.29e+03 | 1x | 4.5e+01 |
| P(L>T) | 1.20e-02 | 0.01 | 8.20e+05 | 7.29e+04 | 11x | 4.5e+02 |
| P(L>T) | 1.20e-02 | 0.001 | 8.20e+07 | 7.29e+05 | 113x | 4.5e+03 |
| P(both exhausted) | 3.16e-05 | 0.1 | 3.16e+06 | 1.42e+05 | 22x | 8.9e+02 |
| P(both exhausted) | 3.16e-05 | 0.01 | 3.16e+08 | 1.42e+06 | 222x | 8.9e+03 |
| P(both exhausted) | 3.16e-05 | 0.001 | 3.16e+10 | 1.42e+07 | 2222x | 8.9e+04 |