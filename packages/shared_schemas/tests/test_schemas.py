"""Unit tests for canonical AlphaDesk Quant shared schemas."""

import pytest
from pydantic import ValidationError

from packages.shared_schemas.alphadesk import (
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
    TradeSetupAlert,
)


def test_risk_model_weight_validation() -> None:
    valid = RiskModelSpec(take_profit_rr=[1.5, 3.0], tp_weights=[0.5, 0.5])
    assert sum(valid.tp_weights) == pytest.approx(1.0)

    with pytest.raises(ValidationError):
        RiskModelSpec(take_profit_rr=[1.5, 3.0], tp_weights=[0.5, 0.2])


def test_strategy_spec_defaults_and_serialization() -> None:
    spec = StrategySpec(
        strategy_id="test_strat",
        name="EMA + 4H Breakout",
        trend_filters=[IndicatorCondition(kind="PRICE_ABOVE_EMA_STACK", timeframe="30m", params={"fast": 12, "slow": 21})],
        entry_triggers=[IndicatorCondition(kind="HTF_CLOSE_ABOVE_KEY_LEVEL", timeframe="4h")],
    )
    dumped = spec.model_dump()
    restored = StrategySpec.model_validate(dumped)
    assert restored.execution_timeframe == "30m"
    assert restored.htf_timeframe == "4h"
    assert restored.trend_filters[0].params["fast"] == 12


def test_trade_alert_missed_trade_state() -> None:
    alert = TradeSetupAlert(
        alert_id="a1",
        candle_time_ms=1735300800000,
        strategy_id="s1",
        strategy_name="BTC 30m Continuation",
        symbol="BTCUSDT",
        timeframe="30m",
        htf_timeframe="4h",
        direction="LONG",
        entry_price=95000.0,
        entry_zone_low=94850.0,
        entry_zone_high=95150.0,
        stop_loss=93800.0,
        take_profits=[96800.0, 98000.0, 99200.0],
        risk_reward_primary=1.5,
        recommended_position_units=0.0833,
        recommended_notional_usd=7913.5,
        max_risk_usd=100.0,
        backtest_ev_r=0.34,
        ml_confidence=0.68,
        regime="TRENDING_UP",
        status="MISSED_TRADE",
        skip_reason="asleep",
    )
    assert alert.status == "MISSED_TRADE"
    assert alert.skip_reason == "asleep"
