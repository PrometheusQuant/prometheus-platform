"""Contrato de la validación (PQ-121): cada métrica fijada con su fórmula, calculada a mano.

Los mutantes de ``performance``, ``cpcv_splits``, ``expected_max_sharpe`` y del PBO sobrevivían
porque los tests comprobaban propiedades (crece, baja) y no valores exactos.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pytest

from prometheus_platform.research import validation as v

RETURNS = np.array([0.02, -0.01, 0.03, -0.04, 0.01, 0.0, 0.02, -0.02])


def test_performance_matches_each_formula() -> None:
    perf = v.performance(RETURNS)
    n = RETURNS.size
    mean, sd = RETURNS.mean(), RETURNS.std(ddof=1)
    equity = np.cumprod(1 + RETURNS)
    drawdown = float(np.min(equity / np.maximum.accumulate(equity) - 1))
    cagr = equity[-1] ** (365 / n) - 1
    centered = RETURNS - mean
    assert perf.days == n
    assert perf.sharpe_daily == pytest.approx(mean / sd)
    assert perf.sharpe == pytest.approx(mean / sd * math.sqrt(365))
    assert perf.t_stat == pytest.approx(mean / sd * math.sqrt(n))
    assert perf.max_drawdown == pytest.approx(drawdown)
    assert perf.cagr == pytest.approx(cagr)
    assert perf.calmar == pytest.approx(cagr / abs(drawdown))
    assert perf.skew == pytest.approx(np.mean(centered**3) / sd**3)
    assert perf.kurtosis == pytest.approx(np.mean(centered**4) / sd**4)


def test_a_series_without_drawdown_has_infinite_calmar() -> None:
    perf = v.performance(np.array([0.01, 0.02, 0.005]))
    assert perf.max_drawdown == 0.0
    assert perf.calmar == math.inf


def test_a_flat_series_has_zero_sharpe_and_normal_shape() -> None:
    perf = v.performance(np.zeros(10))
    assert perf.sharpe == 0.0
    assert perf.t_stat == 0.0
    assert perf.skew == 0.0
    assert perf.kurtosis == 3.0  # la de la normal, por convención
    assert perf.cagr == pytest.approx(0.0)


def test_performance_needs_two_days() -> None:
    with pytest.raises(ValueError, match="al menos 2"):
        v.performance(np.array([0.01]))
    v.performance(np.array([0.01, 0.02]))  # con dos ya se puede


def test_sharpe_of_a_tiny_but_real_spread_is_not_zero() -> None:
    assert v.sharpe_daily(np.array([0.001, 0.002, 0.003])) == pytest.approx(0.002 / 0.001)
    assert v.sharpe_daily(np.array([0.5])) == 0.0  # un solo dato no tiene desviación


def test_cpcv_purges_and_embargoes_exactly() -> None:
    splits = v.cpcv_splits(60, n_groups=6, n_test_groups=2, purge=2, embargo=0.05)
    assert len(splits) == math.comb(6, 2)
    first = splits[0]  # grupos de prueba 0 y 1: días 0 a 19
    assert first.test_groups == (0, 1)
    assert first.test.tolist() == list(range(20))
    # Tras cada bloque de prueba se quitan purge (2) + embargo (ceil(0,05 · 60) = 3) días.
    assert first.train.tolist() == list(range(25, 60))
    middle = next(s for s in splits if s.test_groups == (2, 4))  # días 20-29 y 40-49
    banned = set(range(18, 35)) | set(range(38, 55))
    assert middle.train.tolist() == [i for i in range(60) if i not in banned]
    last = next(s for s in splits if s.test_groups == (4, 5))
    assert last.train.tolist() == list(range(38))  # 40 menos purge, y nada después


def test_cpcv_defaults() -> None:
    splits = v.cpcv_splits(100)
    assert len(splits) == 15
    assert all(len(s.test_groups) == 2 for s in splits)


def test_test_sharpes_use_only_the_test_block() -> None:
    returns = np.column_stack([np.r_[np.full(50, 0.01), np.full(50, -0.01)], np.zeros(100)])
    returns[::2, 0] += 0.001  # algo de dispersión para que el Sharpe exista
    splits = v.cpcv_splits(100, n_groups=2, n_test_groups=1, purge=0, embargo=0.0)
    table = v.cpcv_test_sharpes(returns, splits)
    assert table.shape == (2, 2)
    expected = v.sharpe_daily(returns[splits[0].test, 0]) * math.sqrt(365)
    assert table[0, 0] == pytest.approx(expected)
    assert table[0, 1] == 0.0


def test_expected_max_sharpe_follows_bailey_and_lopez_de_prado() -> None:
    normal, g = NormalDist(), 0.5772156649015329
    n, var = 20, 0.0025
    expected = math.sqrt(var) * (
        (1 - g) * normal.inv_cdf(1 - 1 / n) + g * normal.inv_cdf(1 - 1 / (n * math.e))
    )
    assert v.expected_max_sharpe(n, var) == pytest.approx(expected)
    assert v.expected_max_sharpe(1, var) == 0.0
    assert v.expected_max_sharpe(2, var) > 0.0
    assert v.expected_max_sharpe(n, 4 * var) == pytest.approx(2 * expected)  # escala con √var


def test_pbo_is_zero_when_the_best_stays_best_and_positive_when_it_flips() -> None:
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 0.001, (160, 3))
    stable = noise + np.array([0.003, 0.0, -0.003])
    assert v.probability_of_backtest_overfitting(stable, n_blocks=8) == 0.0
    # Dos configuraciones que se turnan: la mejor de una mitad es la peor de la otra.
    flip = np.zeros((160, 2))
    for block in range(8):
        sign = 1 if block % 2 else -1
        flip[block * 20 : (block + 1) * 20, 0] = (
            sign * 0.01 + noise[block * 20 : (block + 1) * 20, 0]
        )
        flip[block * 20 : (block + 1) * 20, 1] = (
            -sign * 0.01 + noise[block * 20 : (block + 1) * 20, 1]
        )
    assert 0.0 < v.probability_of_backtest_overfitting(flip, n_blocks=8) <= 1.0
    with pytest.raises(ValueError, match="par"):
        v.probability_of_backtest_overfitting(stable, n_blocks=7)
