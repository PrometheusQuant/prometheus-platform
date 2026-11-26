"""Bordes del riesgo pre-trade (PQ-121): límites exactos, signos y detalles de cada rechazo.

Complementa test_risk_contrato.py (PQ-99). Lo que aún sobrevivía en ``risk.py``: ``<=`` frente a
``<`` en los límites, el signo al cerrar, el detalle que leen el diario y el runbook, y los
límites que vienen de la configuración.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from prometheus_platform.domain.model import InstrumentId, Side, Venue
from prometheus_platform.ops.settings import Settings
from prometheus_platform.portfolio_risk.risk import (
    Leg,
    PendingOrder,
    PortfolioSnapshot,
    Position,
    ProposedOrder,
    RiskLimits,
    RiskManager,
    flatten_orders,
    hedge_imbalances,
)

D = Decimal
SPOT = InstrumentId("SOLUSDT", Venue.BINANCE)
PERP = InstrumentId("SOLUSDT-PERP", Venue.BINANCE)
LIMITS = RiskLimits(
    max_notional_symbol=D(500),
    max_notional_total=D(1000),
    max_leverage=D(1),
    hard_leverage=D("1.5"),
    max_daily_loss=D("0.02"),
    max_hedge_imbalance=D("0.15"),
    imbalance_grace_seconds=300,
)
RISK = RiskManager(LIMITS)


def book(*positions: Position, equity: str = "1000", **kwargs: object) -> PortfolioSnapshot:
    return PortfolioSnapshot(D(equity), D(equity), positions, **kwargs)  # type: ignore[arg-type]


def spot(qty: str, price: str = "100") -> Position:
    return Position(SPOT, "SOLUSDT", Leg.SPOT, D(qty), D(price))


def perp(qty: str, price: str = "100") -> Position:
    return Position(PERP, "SOLUSDT", Leg.PERP, D(qty), D(price))


def buy(qty: str, price: str = "100", side: Side = Side.BUY) -> ProposedOrder:
    return ProposedOrder("x", SPOT, "SOLUSDT", Leg.SPOT, side, D(qty), D(price))


# --- Reducir ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("held", "side", "qty", "reduces"),
    [
        ("2", Side.SELL, "2", True),  # cerrar del todo
        ("2", Side.SELL, "1", True),
        ("-2", Side.BUY, "1", True),  # reducir un corto
        ("-2", Side.BUY, "2", True),
        ("2", Side.SELL, "4", False),  # cruza al corto con el mismo tamaño
        ("-2", Side.BUY, "4", False),  # cruza al largo con el mismo tamaño
        ("0.5", Side.SELL, "1", False),  # de largo 0,5 a corto 0,5
        ("-0.5", Side.BUY, "1", False),
    ],
)
def test_reducing_means_towards_zero_without_crossing(
    held: str, side: Side, qty: str, reduces: bool
) -> None:
    # Con el kill-switch activo solo pasa lo que reduce: así se aísla _reduces.
    decision = RISK.pre_trade(buy(qty, side=side), book(spot(held)), kill_switch_active=True)
    assert decision.approved is reduces
    if not reduces:
        assert decision.detail == "activado: solo se permiten órdenes que reducen"


# --- Límites de exposición -------------------------------------------------------------------


def test_the_total_notional_limit_allows_reaching_it_exactly() -> None:
    limits = RiskLimits(D(1000), D(600), D(5), D(6), D("0.02"), D("0.15"), 300)
    other = Position(PERP, "BTCUSDT", Leg.PERP, D(4), D(100))
    decision = RiskManager(limits).pre_trade(buy("2"), book(other), kill_switch_active=False)
    assert decision.approved  # 400 + 200 = 600: justo en el límite
    decision = RiskManager(limits).pre_trade(buy("2.01"), book(other), kill_switch_active=False)
    assert (decision.rule, decision.detail) == ("nocional_total", "601.00 > 600")


def test_leverage_may_reach_the_limit_exactly() -> None:
    limits = RiskLimits(D(1000), D(1000), D(1), D("1.5"), D("0.02"), D("0.15"), 300)
    other = Position(PERP, "BTCUSDT", Leg.PERP, D(3), D(100))
    decision = RiskManager(limits).pre_trade(
        buy("2"), book(other, equity="500"), kill_switch_active=False
    )
    assert decision.approved  # 500 / 500 = 1,000x
    decision = RiskManager(limits).pre_trade(
        buy("2.5"), book(other, equity="500"), kill_switch_active=False
    )
    assert (decision.rule, decision.detail) == ("apalancamiento", "1.100x > 1x")


def test_each_rejection_carries_its_detail() -> None:
    wrong = ProposedOrder("x", SPOT, "BTCUSDT", Leg.SPOT, Side.BUY, D(1), D(100))
    decision = RISK.pre_trade(wrong, book(spot("1")), kill_switch_active=False)
    assert decision.detail == f"{SPOT} es SOLUSDT en la cartera, no BTCUSDT"
    decision = RISK.pre_trade(buy("1"), book(equity="0"), kill_switch_active=False)
    assert (decision.rule, decision.detail) == ("equity", "equity no positiva: 0")


def test_a_pending_order_is_valued_at_the_held_price_when_higher() -> None:
    pending = PendingOrder(SPOT, "SOLUSDT", Leg.SPOT, D(1), D(50))
    snapshot = book(spot("1", "200"), pending=(pending,))
    assert snapshot.committed_legs()[SPOT] == ("SOLUSDT", Leg.SPOT, D(200))
    assert snapshot.pending_quantity(PERP) == 0
    assert snapshot.committed_notional_by_symbol() == {"SOLUSDT": D(400)}


# --- Monitoreo -------------------------------------------------------------------------------


def test_monitor_details_say_what_went_wrong() -> None:
    assert [b.detail for b in RISK.monitor(book(equity="-5"))] == ["equity no positiva: -5"]
    no_reference = PortfolioSnapshot(D(1000), D(0))
    assert [b.detail for b in RISK.monitor(no_reference)] == [
        "sin referencia válida para la pérdida diaria: 0"
    ]
    hard = RISK.monitor(book(spot("16"), perp("-0.01")))
    assert [(b.rule, b.detail) for b in hard][:1] == [("apalancamiento_duro", "1.601x > 1.5x")]
    soft = RISK.monitor(book(spot("6"), perp("-6")))
    assert [(b.rule, b.detail) for b in soft] == [("apalancamiento", "1.200x > 1x")]


def test_hedge_imbalance_exactly_at_the_limit_is_not_a_breach() -> None:
    # |100 - 85| / 100 = 15 %: justo en el límite.
    assert RISK.monitor(book(spot("1"), perp("-0.85"))) == []
    breaches = RISK.monitor(book(spot("1"), perp("-0.84")))
    assert [b.rule for b in breaches] == ["pata_sin_cubrir"]


def test_every_symbol_is_checked_even_after_a_balanced_one() -> None:
    balanced_first = (
        Position(InstrumentId("AAAUSDT", Venue.BINANCE), "AAAUSDT", Leg.SPOT, D(1), D(10)),
        Position(InstrumentId("AAAUSDT-PERP", Venue.BINANCE), "AAAUSDT", Leg.PERP, D(-1), D(10)),
        spot("1"),
    )
    breaches = RISK.monitor(book(*balanced_first))
    assert [b.detail.split(":")[0] for b in breaches] == ["SOLUSDT"]


def test_the_grace_period_includes_its_last_second() -> None:
    at_grace = book(spot("1"), imbalance_age_seconds={"SOLUSDT": 300})
    assert [b.trips_kill_switch for b in RISK.monitor(at_grace)] == [False]
    past = book(spot("1"), imbalance_age_seconds={"SOLUSDT": 301})
    assert [b.trips_kill_switch for b in RISK.monitor(past)] == [True]


def test_imbalance_adds_legs_of_the_same_kind_with_their_sign() -> None:
    two_spots = (
        spot("1"),
        Position(InstrumentId("SOLUSDT-B", Venue.BINANCE), "SOLUSDT", Leg.SPOT, D(1), D(100)),
        perp("-2"),
    )
    assert hedge_imbalances(two_spots) == {"SOLUSDT": D(0)}
    assert hedge_imbalances((spot("1"),)) == {"SOLUSDT": D(1)}  # sin perp: 100 % al descubierto
    assert hedge_imbalances((perp("-1"),)) == {"SOLUSDT": D(1)}  # sin spot


# --- Cierre del kill-switch ------------------------------------------------------------------


def test_flatten_sells_longs_buys_shorts_and_signs_as_kill_switch() -> None:
    orders = flatten_orders(book(spot("0.5", "120"), perp("-0.5", "121")))
    assert [(o.instrument, o.side, o.quantity, o.price) for o in orders] == [
        (SPOT, Side.SELL, D("0.5"), D(120)),
        (PERP, Side.BUY, D("0.5"), D(121)),
    ]
    assert {o.strategy_id for o in orders} == {"kill-switch"}
    assert {o.strategy_id for o in flatten_orders(book(spot("1")), "manual")} == {"manual"}


def test_flatten_closes_pending_orders_at_their_price_when_nothing_is_held() -> None:
    pending = PendingOrder(SPOT, "SOLUSDT", Leg.SPOT, D(-1), D(90))
    orders = flatten_orders(book(pending=(pending,)))
    assert [(o.side, o.quantity, o.price) for o in orders] == [(Side.BUY, D(1), D(90))]


def test_flatten_uses_the_mark_of_what_is_held() -> None:
    pending = PendingOrder(SPOT, "SOLUSDT", Leg.SPOT, D(1), D(150))
    orders = flatten_orders(book(spot("1", "100"), pending=(pending,)))
    assert [(o.quantity, o.price) for o in orders] == [(D(2), D(100))]


# --- Configuración ---------------------------------------------------------------------------


def test_limits_come_from_every_setting() -> None:
    settings = Settings(
        risk_max_notional_symbol_usd=100.0,
        risk_max_notional_total_usd=200.0,
        risk_max_leverage=1.2,
        risk_hard_leverage=1.8,
        risk_max_daily_loss=0.03,
        risk_max_hedge_imbalance=0.1,
        risk_imbalance_grace_seconds=60,
    )
    assert RiskLimits.from_settings(settings) == RiskLimits(
        D(100), D(200), D("1.2"), D("1.8"), D("0.03"), D("0.1"), 60
    )
    assert RiskManager(LIMITS).limits is LIMITS


def test_invalid_quantities_and_prices_name_the_instrument() -> None:
    with pytest.raises(ValueError, match=f"Cantidad no finita en {SPOT}"):
        spot("NaN")
    with pytest.raises(ValueError, match=f"precio de la orden pendiente de {SPOT}"):
        PendingOrder(SPOT, "SOLUSDT", Leg.SPOT, D(1), D(0))
    with pytest.raises(ValueError, match="El precio de la orden"):
        buy("1", price="0")
