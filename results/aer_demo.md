## Table J. Aer gate-level MLAE (Grover powers 0, 1, 2, 4, 8; 200 shots each)
| Target | Aer estimate | Exact | Relative error | Oracle queries |
|---|---|---|---|---|
| E[L] | USD 10,080,350 | USD 10,063,513 | 0.2% | 7,000 |
| P(both pay) | 4.3607% | 4.4138% | 1.2% | 7,000 |
| P(L>T) | 1.1672% | 1.2047% | 3.1% | 7,000 |
| E[(L-T)+] | USD 272,802 | USD 282,355 | 3.4% | 7,000 |
| P(both exhausted) | 0.0074% | 0.0032% | 134.9% | 7,000 |

## Table I. Aer IQAE (2% relative precision target)
| Target | Aer IQAE estimate | 95% CI | Exact | Rel. error | Oracle queries | Max Grover power | MC paths for same precision |
|---|---|---|---|---|---|---|---|
| E[L] | USD 10,086,287 | [USD 10,011,551, USD 10,161,024] | USD 10,063,513 | 0.23% | 22,300 | 85 | 9.0e+05 |
| P(both pay) | 4.4261% | [4.3931%, 4.4591%] | 4.4138% | 0.28% | 27,200 | 102 | 2.8e+06 |
| P(L>T) | 1.1996% | [1.1909%, 1.2084%] | 1.2047% | 0.42% | 52,900 | 204 | 4.7e+06 |
| E[(L-T)+] | USD 282,682 | [USD 277,623, USD 287,741] | USD 282,355 | 0.12% | 40,500 | 154 | 1.1e+08 |
| P(both exhausted) | 0.0032% | [0.0031%, 0.0032%] | 0.0032% | 0.83% | 476,800 | 1883 | 4.5e+08 |