"""Contrato del riesgo de contraparte (PQ-121): bordes exactos, signos y motivos.

Los mutantes que sobrevivían en ``counterparty.assess`` cambiaban ``>=`` por ``>``, perdían el
valor absoluto o añadían motivos de más. Estos tests fijan cada caso en su borde.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from prometheus_platform.domain.counterparty import CounterpartyReading
from prometheus_platform.portfolio_risk.counterparty import (
    EXPOSURE_ON_ALERT,
    Level,
    Thresholds,
    assess,
)

T0 = datetime(2026, 11, 22, tzinfo=UTC)
CALM = {"system_normal": True, "usdt_premium": 0.0, "perp_spread": 0.0}


def at(**kwargs: object) -> CounterpartyReading:
    return CounterpartyReading(at=T0, **{**CALM, **kwargs})  # type: ignore[arg-type]


@pytest.mark.parametrize("signal", ["usdt_premium", "perp_spread"])
@pytest.mark.parametrize(
    ("value", "level"),
    [
        (0.0049, Level.NORMAL),
        (0.005, Level.ALERTA),  # justo en el umbral de alerta: ya es alerta
        (0.0199, Level.ALERTA),
        (0.02, Level.CRITICO),  # justo en el umbral crítico: ya es crítico
        (-0.005, Level.ALERTA),  # el signo no importa: un descuento también alerta
        (-0.02, Level.CRITICO),
        (-0.0049, Level.NORMAL),
    ],
)
def test_each_band_starts_exactly_at_its_threshold(signal: str, value: float, level: Level) -> None:
    assert assess(at(**{signal: value})).level is level


def test_a_calm_reading_has_no_reasons_and_nothing_unknown() -> None:
    result = assess(at())
    assert result.level is Level.NORMAL
    assert result.reasons == []
    assert result.unknown == []
    assert result.exposure_scale == 1.0


def test_only_the_signals_out_of_band_give_a_reason() -> None:
    result = assess(at(usdt_premium=0.006))
    assert result.reasons == ["USDT frente a USDC: +0.60%"]
    result = assess(at(perp_spread=-0.03))
    assert result.reasons == ["perpetuo de BTC frente a otros exchanges: -3.00%"]


def test_a_system_not_normal_is_an_alert_with_its_reason() -> None:
    result = assess(at(system_normal=False))
    assert result.level is Level.ALERTA
    assert result.reasons == ["el exchange no informa operación normal"]


def test_an_alert_never_downgrades_a_critical_and_vice_versa() -> None:
    critical_first = assess(at(usdt_premium=0.03, perp_spread=0.006))
    assert critical_first.level is Level.CRITICO
    alert_last = assess(at(system_normal=False, usdt_premium=0.0, perp_spread=0.0))
    assert alert_last.level is Level.ALERTA
    assert len(assess(at(system_normal=False, usdt_premium=0.03, perp_spread=0.006)).reasons) == 3


def test_exposure_is_halved_on_alert_and_on_critical() -> None:
    assert assess(at(usdt_premium=0.006)).exposure_scale == EXPOSURE_ON_ALERT == 0.5
    assert assess(at(usdt_premium=0.03)).exposure_scale == EXPOSURE_ON_ALERT


def test_unknown_signals_are_listed_in_order() -> None:
    result = assess(
        CounterpartyReading(at=T0, system_normal=None, usdt_premium=None, perp_spread=None)
    )
    assert result.level is Level.NORMAL
    assert result.unknown == ["estado del sistema", "prima de USDT", "spread del perpetuo"]


def test_custom_thresholds_are_used_and_the_defaults_are_the_documented_ones() -> None:
    assert Thresholds() == Thresholds(0.005, 0.02, 0.005, 0.02)
    tight = Thresholds(
        usdt_alert=0.001, usdt_critical=0.002, spread_alert=0.001, spread_critical=0.002
    )
    assert assess(at(usdt_premium=0.0015), tight).level is Level.ALERTA
    assert assess(at(perp_spread=0.002), tight).level is Level.CRITICO


@pytest.mark.parametrize(
    "kwargs",
    [
        {"usdt_alert": 0.0},
        {"usdt_alert": 0.02, "usdt_critical": 0.02},
        {"spread_alert": 0.0},
        {"spread_alert": 0.02, "spread_critical": 0.02},
    ],
)
def test_thresholds_must_be_positive_and_ordered(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="alerta < crítico"):
        Thresholds(**kwargs)
