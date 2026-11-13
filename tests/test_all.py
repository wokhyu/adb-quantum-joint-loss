"""Regression tests: run with `python -m pytest -q` from the repository root."""
from dataclasses import replace

import numpy as np
import pytest
from scipy.linalg import expm

from src.baselines import Sampler
from src.model import (EQ_TAILS, REFERENCE, SCENARIOS, TARGETS, annual_distribution,
                       annual_rain_distribution, compound_poisson_rates, eq_generator,
                       exact_targets, shared_eq_rate, term_distribution)
from src.mps import Portfolio, dense_targets, dense_term, mps_targets, term_mps
from src.qae import iqae, problem_vectors, validate_circuit


def test_table2_rates():
    r = compound_poisson_rates(EQ_TAILS["KGZ"])
    assert np.allclose(r, [0.016147, 0.005498, 0.006215, 0.011743, 0.039604], atol=5e-7)


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_table5_reference(name):
    ex = exact_targets(SCENARIOS[name])
    for (k, v), ref in zip(ex.items(), REFERENCE[name]):
        # Table 5 is rounded; the tightest published figure has 2 significant digits
        assert abs(v - ref) / ref < 2e-2, k


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_term_law_is_three_year_compound_poisson(name):
    sc = SCENARIOS[name]
    term = term_distribution(annual_distribution(sc))
    r1, r2 = compound_poisson_rates(EQ_TAILS["KGZ"]), compound_poisson_rates(EQ_TAILS["TJK"])
    eq3 = expm(3 * eq_generator(r1, r2, shared_eq_rate(sc)))[0].reshape(5, 5)
    rain3 = annual_rain_distribution(replace(sc, rain_annual_prob=1 - (1 - sc.rain_annual_prob) ** 3))
    assert np.abs(np.einsum("ab,cd->abcd", eq3, rain3) - term).max() < 1e-14


def test_baselines_unbiased():
    sc = SCENARIOS["adb-base"]
    ex = exact_targets(sc)
    s = Sampler(sc)
    rng = np.random.default_rng(0)
    for m in Sampler.METHODS:
        est = np.mean([s.estimate(m, 2**14, rng)["term_joint_attachment_probability"] for _ in range(40)])
        assert abs(est - ex["term_joint_attachment_probability"]) / ex["term_joint_attachment_probability"] < 0.03


def test_qae_circuit_matches_theory():
    for t in TARGETS:
        _, _, rows = validate_circuit(SCENARIOS["adb-base"], t, powers=(0, 2))
        for _, sim, th in rows:
            assert abs(sim - th) < 1e-9


def test_iqae_rare_event():
    p, vecs = problem_vectors(SCENARIOS["adb-base"])
    g, _ = vecs["term_both_bonds_exhausted_probability"]
    a = float(p @ g)
    rng = np.random.default_rng(1)
    est, (lo, hi), q = iqae(np.arcsin(np.sqrt(a)), 0.01, rng)
    assert lo <= a <= hi and abs(est - a) / a < 0.02


@pytest.mark.parametrize("name,kw", [
    ("adb-base", {}),
    ("adb-independent", dict(eq_shared_multiplier=0, rain_shared_share=0)),
    ("adb-common-shock", dict(eq_shared_multiplier=2)),
    ("adb-rain-stress", dict(rain_rate_multiplier=2)),
    ("adb-rain-cover", dict(eq_sublimit=60e6, rain_sublimit=20e6)),
])
def test_mps_two_countries_equals_brief(name, kw):
    port = Portfolio(2, **kw)
    mt = mps_targets(term_mps(port), port)
    ex = exact_targets(SCENARIOS[name])
    for k in TARGETS:
        assert abs(mt[k] - ex[k]) / ex[k] < 1e-9


@pytest.mark.parametrize("structure", ["chain", "regional", "allpairs"])
def test_mps_matches_dense(structure):
    port = Portfolio(4, structure=structure, pair_scale=(1 / 3 if structure == "allpairs" else 1))
    dt = dense_targets(dense_term(port), port)
    mt = mps_targets(term_mps(port), port)
    for k in TARGETS:
        assert abs(mt[k] - dt[k]) / dt[k] < 1e-9
