"""Canonical Pydantic v2 schemas shared across AlphaDesk Quant v2 and Forge Ecosystem."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


Timeframe = Literal["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"]
Direction = Literal["LONG", "SHORT", "BOTH"]
TradeDirection = Literal["LONG", "SHORT"]
TradeStatus = Literal[
    "ALERTED",
    "TAKEN",
    "CLOSED_WIN",
    "CLOSED_LOSS",
    "CLOSED_BE",
    "MISSED_TRADE",
    "DIDNT_TAKE",
    "INVALIDATED",
]
MarketRegime = Literal[
    "TRENDING_UP",
    "TRENDING_DOWN",
    "RANGING",
    "HIGH_VOL_CHOP",
    "UNKNOWN",
]
SkipReason = Literal[
    "asleep",
    "away_from_desk",
    "hesitated",
    "news_event",
    "correlated_risk",
    "spread_too_wide",
    "manual_override",
    "other",
]
MacroImpactTier = Literal["HIGH", "MEDIUM", "LOW", "HOLIDAY"]
NewsSentiment = Literal["BULLISH", "BEARISH", "NEUTRAL"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CandleBar(BaseModel):
    timestamp: int = Field(..., description="Bar open timestamp in UTC milliseconds")
    close_timestamp: int = Field(..., description="Bar close timestamp in UTC milliseconds")
    open: float
    high: float
    low: float
    close: float
    volume: float


class KeyLevel(BaseModel):
    price: float
    level_type: Literal["RESISTANCE", "SUPPORT", "PIVOT"]
    timeframe: Timeframe
    strength: int = Field(ge=1, le=10, default=5)
    confirmed_at_ms: int = Field(..., description="Timestamp when level became knowable without lookahead")


class WatchlistItem(BaseModel):
    symbol: str = Field(..., examples=["BTCUSDT"])
    exchange: str = "auto"
    group_name: str = "Core Majors"
    notes: str = ""
    last_price: float | None = None
    change_24h_pct: float | None = None
    volume_24h_usd: float | None = None
    funding_rate_pct: float | None = None
    regime: MarketRegime = "UNKNOWN"
    ema_12: float | None = None
    ema_21: float | None = None
    trend_bias: Literal["BULLISH", "BEARISH", "NEUTRAL"] = "NEUTRAL"


class IndicatorCondition(BaseModel):
    kind: Literal[
        "PRICE_ABOVE_EMA_STACK",
        "PRICE_BELOW_EMA_STACK",
        "EMA_FAST_ABOVE_SLOW",
        "EMA_FAST_BELOW_SLOW",
        "HTF_CLOSE_ABOVE_KEY_LEVEL",
        "HTF_CLOSE_BELOW_KEY_LEVEL",
        "RSI_RANGE",
        "VOLUME_SPIKE",
        "PULLBACK_TO_EMA",
        "CONTINUATION_BREAKOUT",
        # v2 Institutional & Smart-Money Causal Criteria
        "PRICE_VS_VWAP",
        "ADX_TREND_STRENGTH",
        "SUPERTREND_ALIGNED",
        "LIQUIDITY_SWEEP_RECLAIM",
        "FVG_IMBALANCE_FILL",
        "BOLLINGER_SQUEEZE_BREAKOUT",
        "MACD_HISTOGRAM_BIAS",
        "ATR_VOLATILITY_BAND",
        "SESSION_UTC_WINDOW",
        "FUNDING_RATE_FILTER",
        "AVOID_RED_FOLDER_NEWS",
        # v3 Causal Reversal & Market Structure Criteria
        "KEY_LEVEL_TOUCH",
        "MARKET_STRUCTURE_BREAK",
        "EMA_ZONE_RETEST",
    ]
    timeframe: Timeframe = "30m"
    params: dict[str, Any] = Field(default_factory=dict)


class RiskModelSpec(BaseModel):
    stop_loss_type: Literal[
        "RELEVANT_SWING_LEVEL", "SWING_STRUCTURE", "ATR_MULTIPLE", "EMA_INVALIDATION", "FIXED_PCT"
    ] = "RELEVANT_SWING_LEVEL"
    stop_loss_value: float = Field(default=1.5, gt=0)
    swing_lookback_bars: int = Field(default=14, ge=2, le=150)
    exact_1r_fee_inclusive: bool = Field(
        default=True,
        description="Size positions inclusive of fees/slippage so a full stop-loss exit equals exactly -1.00R net.",
    )
    take_profit_rr: list[float] = Field(default_factory=lambda: [1.5, 2.5, 3.5])
    tp_weights: list[float] = Field(default_factory=lambda: [0.4, 0.35, 0.25])
    risk_per_trade_pct: float = Field(default=1.0, gt=0, le=10.0)
    sizing_mode: Literal["COMPOUND_PCT", "FIXED_RISK_USD"] = "COMPOUND_PCT"
    fixed_risk_usd: float = Field(default=100.0, gt=0)
    move_sl_to_be_at_r: float | None = Field(default=1.0, ge=0.2)
    trailing_stop_mode: Literal["NONE", "ATR_TRAIL", "EMA_TRAIL", "SWING_TRAIL"] = "NONE"
    trailing_stop_value: float = Field(default=1.5, gt=0)
    daily_max_loss_r: float | None = Field(default=None, ge=0.5, le=20.0)
    max_bars_in_trade: int = Field(default=96, ge=2, le=2000)

    @field_validator("tp_weights")
    @classmethod
    def validate_weights(cls, v: list[float]) -> list[float]:
        if not v or abs(sum(v) - 1.0) > 0.03:
            raise ValueError("tp_weights must sum to 1.0")
        return v


class ExecutionFrictionSpec(BaseModel):
    maker_fee_bps: float = Field(default=2.0, ge=0.0, le=50.0)
    taker_fee_bps: float = Field(default=5.0, ge=0.0, le=100.0)
    slippage_bps: float = Field(default=3.0, ge=0.0, le=100.0)
    funding_bps_per_8h: float = Field(default=1.0, ge=-50.0, le=50.0)


class StrategyVaultMeta(BaseModel):
    in_vault: bool = False
    active_in_radar: bool = False
    promoted_from_run_id: str | None = None
    promoted_at: str | None = None
    verified_symbol: str | None = None
    verified_window_days: int | None = None
    verified_ev_r: float | None = None
    verified_pf: float | None = None
    verified_win_rate_pct: float | None = None
    verified_max_dd_pct: float | None = None
    verified_trades: int | None = None
    verified_grade: str | None = None
    tags: list[str] = Field(default_factory=list)


class StrategySpec(BaseModel):
    strategy_id: str
    name: str
    description: str = ""
    natural_language_prompt: str | None = None
    direction: Direction = "LONG"
    symbols: list[str] = Field(default_factory=lambda: ["BTCUSDT"])
    execution_timeframe: Timeframe = "30m"
    htf_timeframe: Timeframe = "4h"
    filter_logic: Literal["AND", "OR"] = "AND"
    trigger_logic: Literal["AND", "OR", "SEQUENCE"] = "AND"
    sequence_window_bars: int = Field(default=12, ge=2, le=96)
    strategy_archetype: str | None = None
    auto_fill_rationale: list[str] = Field(default_factory=list)
    entry_order_type: Literal[
        "MARKET_NEXT_OPEN",
        "LIMIT_FVG_RETEST",
        "LIMIT_SWING_RETEST",
        "LIMIT_PULLBACK_EMA",
        "LIMIT_ATR_OFFSET",
        "STOP_BREAKOUT",
    ] = "MARKET_NEXT_OPEN"
    entry_limit_offset_atr: float = Field(default=0.25, ge=0.0, le=3.0)
    entry_limit_expiry_bars: int = Field(default=6, ge=1, le=48)
    trend_filters: list[IndicatorCondition] = Field(default_factory=list)
    entry_triggers: list[IndicatorCondition] = Field(default_factory=list)
    key_level_lookback: int = Field(default=20, ge=5, le=200)
    key_level_pivot_window: int = Field(default=3, ge=1, le=15)
    risk_model: RiskModelSpec = Field(default_factory=RiskModelSpec)
    friction: ExecutionFrictionSpec = Field(default_factory=ExecutionFrictionSpec)
    cooldown_bars: int = Field(default=6, ge=0, le=200)
    vault_meta: StrategyVaultMeta = Field(default_factory=StrategyVaultMeta)


class FunnelStageStat(BaseModel):
    stage_name: str
    kind: str
    side: Literal["LONG", "SHORT", "SHARED"] = "SHARED"
    bars_passed: int
    pct_of_bars: float


class SimulatedTrade(BaseModel):
    trade_index: int
    symbol: str
    direction: TradeDirection
    entry_time_ms: int
    exit_time_ms: int
    entry_price: float
    stop_loss: float
    take_profits: list[float]
    exit_price: float
    exit_reason: Literal["TP1", "TP2", "TP3", "TP4", "STOP_LOSS", "TRAILING_STOP", "BREAKEVEN", "TIME_EXIT"]
    gross_r: float
    net_r: float
    net_pnl_usd: float
    net_pnl_pct: float
    fees_and_slippage_usd: float
    regime_at_entry: MarketRegime = "UNKNOWN"
    htf_key_level: float | None = None


class MonteCarloSummary(BaseModel):
    simulations: int
    median_final_equity: float
    p05_final_equity: float
    p95_final_equity: float
    median_max_drawdown_pct: float
    p95_max_drawdown_pct: float
    risk_of_20pct_drawdown_prob: float


class WalkForwardSummary(BaseModel):
    in_sample_ev_r: float
    out_of_sample_ev_r: float
    in_sample_profit_factor: float
    out_of_sample_profit_factor: float
    in_sample_trades: int
    out_of_sample_trades: int
    degradation_ratio: float
    overfitting_warning: str | None = None


class BacktestRequest(BaseModel):
    strategy: StrategySpec
    symbol: str = "BTCUSDT"
    days: int = Field(default=180, ge=7, le=1825)
    start_date: str | None = None
    end_date: str | None = None
    initial_capital: float = Field(default=10000.0, gt=100.0)
    run_monte_carlo: bool = True
    monte_carlo_runs: int = Field(default=500, ge=100, le=5000)


class PortfolioBacktestRequest(BaseModel):
    strategy: StrategySpec
    symbols: list[str] = Field(default_factory=lambda: ["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    days: int = Field(default=90, ge=14, le=1095)
    initial_capital: float = Field(default=10000.0, gt=100.0)


class ParameterSweepRequest(BaseModel):
    strategy: StrategySpec
    symbol: str = "BTCUSDT"
    days: int = Field(default=90, ge=14, le=730)
    initial_capital: float = Field(default=10000.0, gt=100.0)
    x_param: Literal["ema_fast", "stop_loss_value", "tp1_rr", "cooldown_bars"] = "stop_loss_value"
    x_values: list[float] = Field(default_factory=lambda: [1.0, 1.5, 2.0, 2.5])
    y_param: Literal["ema_fast", "stop_loss_value", "tp1_rr", "cooldown_bars"] = "tp1_rr"
    y_values: list[float] = Field(default_factory=lambda: [1.2, 1.5, 2.0, 2.5])


class BacktestReport(BaseModel):
    run_id: str
    created_at: datetime = Field(default_factory=utc_now)
    symbol: str
    exchange_source: str
    execution_timeframe: Timeframe
    htf_timeframe: Timeframe
    strategy: StrategySpec
    bars_analyzed: int
    date_start_ms: int
    date_end_ms: int
    initial_capital: float
    final_capital: float
    total_return_pct: float
    total_trades: int
    win_rate_pct: float
    expected_value_r: float
    expected_value_usd: float
    profit_factor: float
    avg_win_r: float
    avg_loss_r: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown_pct: float
    longest_losing_streak: int
    ev_grade: Literal["A+", "A", "B", "C", "D", "F"]
    warnings: list[str] = Field(default_factory=list)
    walk_forward: WalkForwardSummary | None = None
    monte_carlo: MonteCarloSummary | None = None
    equity_curve: list[dict[str, float | int]] = Field(default_factory=list)
    trades: list[SimulatedTrade] = Field(default_factory=list)
    regime_breakdown: dict[str, dict[str, float | int]] = Field(default_factory=dict)
    direction_breakdown: dict[str, dict[str, float | int]] = Field(default_factory=dict)
    funnel_diagnostics: list[FunnelStageStat] = Field(default_factory=list)
    starvation_diagnosis: str | None = None


class TraderProfile(BaseModel):
    profile_id: str = "default"
    name: str = "Intraday BTC Trader"
    trading_style: Literal["SCALP", "INTRADAY", "SWING"] = "INTRADAY"
    preferred_timeframes: list[Timeframe] = Field(default_factory=lambda: ["30m", "4h"])
    watched_symbols: list[str] = Field(default_factory=lambda: ["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    active_strategy_ids: list[str] = Field(default_factory=lambda: ["btc_30m_ema12_21_4h_continuation"])
    account_equity_usd: float = Field(default=10000.0, gt=0)
    risk_per_trade_pct: float = Field(default=1.0, gt=0, le=10.0)
    daily_digest_hour_utc: int = Field(default=7, ge=0, le=23)
    min_ml_confidence: float = Field(default=0.50, ge=0.0, le=1.0)


class TradeSetupAlert(BaseModel):
    alert_id: str
    created_at: datetime = Field(default_factory=utc_now)
    candle_time_ms: int
    strategy_id: str
    strategy_name: str
    symbol: str
    timeframe: Timeframe
    htf_timeframe: Timeframe
    direction: Direction
    entry_price: float
    entry_zone_low: float
    entry_zone_high: float
    stop_loss: float
    take_profits: list[float]
    risk_reward_primary: float
    recommended_position_units: float
    recommended_notional_usd: float
    max_risk_usd: float
    backtest_ev_r: float
    ml_confidence: float = Field(ge=0.0, le=1.0)
    regime: MarketRegime
    rationale: list[str] = Field(default_factory=list)
    news_risk_warning: str | None = None
    status: TradeStatus = "ALERTED"
    skip_reason: SkipReason | None = None
    user_notes: str = ""
    actual_entry_price: float | None = None
    actual_exit_price: float | None = None
    actual_r: float | None = None
    shadow_outcome_r: float | None = None
    shadow_status: Literal["OPEN", "HIT_TP1", "HIT_TP2", "HIT_TP3", "HIT_SL", "EXPIRED"] = "OPEN"


class ManualTradeCreateRequest(BaseModel):
    symbol: str = "BTCUSDT"
    timeframe: Timeframe = "30m"
    htf_timeframe: Timeframe = "4h"
    direction: Direction = "LONG"
    entry_price: float = Field(..., gt=0)
    stop_loss: float = Field(..., gt=0)
    take_profits: list[float] = Field(default_factory=list)
    account_equity_usd: float = Field(default=10000.0, gt=0)
    risk_per_trade_pct: float = Field(default=1.0, gt=0, le=10.0)
    strategy_name: str = "Manual Entered Trade"
    notes: str = ""


class JournalUpdateRequest(BaseModel):
    status: TradeStatus
    skip_reason: SkipReason | None = None
    user_notes: str = ""
    actual_entry_price: float | None = None
    actual_exit_price: float | None = None
    actual_r: float | None = None


class ExecutionLeakageReport(BaseModel):
    total_alerts: int
    taken_count: int
    missed_count: int
    didnt_take_count: int
    invalidated_count: int
    theoretical_total_r: float
    executed_total_r: float
    missed_opportunity_r: float
    discretionary_skip_delta_r: float
    execution_capture_pct: float
    skip_reason_breakdown: dict[str, dict[str, float | int]] = Field(default_factory=dict)
    equity_comparison: list[dict[str, Any]] = Field(default_factory=list)


class MLModelStatus(BaseModel):
    trained: bool
    model_version: str | None = None
    trained_at: datetime | None = None
    hardware_accelerator: str = "cpu"
    samples_trained: int = 0
    symbols_covered: list[str] = Field(default_factory=list)
    purged_cv_roc_auc: float | None = None
    purged_cv_brier_score: float | None = None
    feature_importances: dict[str, float] = Field(default_factory=dict)


# --- S3.8 Macro Economic Calendar, Crypto News & Outcome Estimator ---
class MacroCalendarEvent(BaseModel):
    event_id: str
    title: str
    country: str
    impact: MacroImpactTier
    timestamp_ms: int
    iso_time: str
    forecast: str = ""
    previous: str = ""
    minutes_until: int
    crypto_sensitivity: Literal["CRITICAL", "HIGH", "MODERATE", "LOW"] = "LOW"
    expected_atr_multiplier: float = 1.0
    source: str = "ForexFactory"


class CryptoNewsItem(BaseModel):
    news_id: str
    title: str
    source: str
    published_at_ms: int
    iso_time: str
    url: str = ""
    summary: str = ""
    sentiment: NewsSentiment = "NEUTRAL"
    sentiment_score: float = 0.0
    affected_assets: list[str] = Field(default_factory=list)
    urgency: Literal["BREAKING", "HIGH", "NORMAL"] = "NORMAL"


class ManualTradeEvalRequest(BaseModel):
    symbol: str = "BTCUSDT"
    timeframe: Timeframe = "30m"
    direction: Direction = "LONG"
    entry_price: float = Field(..., gt=0)
    stop_loss: float = Field(..., gt=0)
    take_profits: list[float] = Field(default_factory=list)
    account_equity_usd: float = Field(default=10000.0, gt=0)
    risk_per_trade_pct: float = Field(default=1.0, gt=0, le=10.0)
    hold_horizon_hours: int = Field(default=24, ge=1, le=168)
    trade_state: Literal["UPCOMING", "ENTERED_ACTIVE"] = "ENTERED_ACTIVE"
    notes: str = ""


class ScenarioProjection(BaseModel):
    scenario: Literal["HAWKISH_RISK_OFF", "DOVISH_RISK_ON", "IN_LINE_MEAN_REVERT"]
    label: str
    probability_weight_pct: int
    expected_move_pct: float
    projected_price: float
    estimated_r_outcome: float
    estimated_pnl_usd: float
    trigger_conditions: str
    recommended_action: str


class TradeOutcomeEstimate(BaseModel):
    symbol: str
    direction: Direction
    trade_state: Literal["UPCOMING", "ENTERED_ACTIVE"]
    live_price: float
    entry_price: float
    stop_loss: float
    take_profits: list[float]
    distance_to_sl_pct: float
    primary_rr: float
    position_units: float
    notional_usd: float
    max_risk_usd: float
    live_atr_pct: float
    expected_event_wick_pct: float
    stop_sweep_risk: Literal["LOW", "MODERATE", "HIGH", "EXTREME"]
    stop_sweep_probability_pct: int
    regime: MarketRegime
    ml_directional_confidence: float
    macro_sentiment_bias: NewsSentiment
    news_sentiment_score: float
    colliding_events: list[MacroCalendarEvent] = Field(default_factory=list)
    relevant_headlines: list[CryptoNewsItem] = Field(default_factory=list)
    scenarios: list[ScenarioProjection] = Field(default_factory=list)
    composite_expected_r: float
    risk_recommendations: list[str] = Field(default_factory=list)
    ai_executive_brief: str = ""


class ConsultantQueryRequest(BaseModel):
    message: str
    symbol: str | None = "BTCUSDT"
    timeframe: Timeframe | None = "30m"
    include_journal_context: bool = True
    include_macro_news: bool = True
    history: list[dict[str, str]] = Field(default_factory=list)
    eyehawk_screen_context: dict[str, Any] | None = None


class ConsultantResponse(BaseModel):
    reply: str
    provider_used: str
    model_used: str
    tools_executed: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    structured_data: dict[str, Any] = Field(default_factory=dict)
