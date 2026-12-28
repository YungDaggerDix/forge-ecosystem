export type Timeframe = "1m" | "5m" | "15m" | "30m" | "1h" | "2h" | "4h" | "1d";
export type Direction = "LONG" | "SHORT";
export type MarketRegime = "TRENDING_UP" | "TRENDING_DOWN" | "RANGING" | "HIGH_VOL_CHOP" | "UNKNOWN";
export type TradeStatus =
  | "ALERTED"
  | "TAKEN"
  | "CLOSED_WIN"
  | "CLOSED_LOSS"
  | "CLOSED_BE"
  | "MISSED_TRADE"
  | "DIDNT_TAKE"
  | "INVALIDATED";

export type SkipReason =
  | "asleep"
  | "away_from_desk"
  | "hesitated"
  | "news_event"
  | "correlated_risk"
  | "spread_too_wide"
  | "manual_override"
  | "other";

export interface WatchlistItem {
  symbol: string;
  exchange: string;
  group_name: string;
  notes: string;
  last_price: number | null;
  change_24h_pct: number | null;
  volume_24h_usd: number | null;
  funding_rate_pct: number | null;
  regime: MarketRegime;
  ema_12: number | null;
  ema_21: number | null;
  trend_bias: "BULLISH" | "BEARISH" | "NEUTRAL";
}

export interface CandlePoint {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  ema12: number;
  ema21: number;
}

export interface KeyLevel {
  price: number;
  level_type: "RESISTANCE" | "SUPPORT" | "PIVOT";
  timeframe: Timeframe;
  strength: number;
  confirmed_at_ms: number;
}

export interface MarketCandlesResponse {
  symbol: string;
  timeframe: Timeframe;
  htf_timeframe: Timeframe;
  source: string;
  regime: MarketRegime;
  ml_long_confidence: number;
  ml_short_confidence: number;
  key_levels: KeyLevel[];
  candles: CandlePoint[];
}

export interface IndicatorCondition {
  kind: string;
  timeframe: Timeframe;
  params: Record<string, number | string>;
}

export interface StrategySpec {
  strategy_id: string;
  name: string;
  description: string;
  natural_language_prompt?: string | null;
  direction: Direction;
  symbols: string[];
  execution_timeframe: Timeframe;
  htf_timeframe: Timeframe;
  trend_filters: IndicatorCondition[];
  entry_triggers: IndicatorCondition[];
  key_level_lookback: number;
  key_level_pivot_window: number;
  risk_model: {
    stop_loss_type: "ATR_MULTIPLE" | "SWING_STRUCTURE" | "EMA_INVALIDATION" | "FIXED_PCT";
    stop_loss_value: number;
    take_profit_rr: number[];
    tp_weights: number[];
    risk_per_trade_pct: number;
    move_sl_to_be_at_r: number | null;
    max_bars_in_trade: number;
  };
  friction: {
    maker_fee_bps: number;
    taker_fee_bps: number;
    slippage_bps: number;
    funding_bps_per_8h: number;
  };
  cooldown_bars: number;
}

export interface SimulatedTrade {
  trade_index: number;
  symbol: string;
  direction: Direction;
  entry_time_ms: number;
  exit_time_ms: number;
  entry_price: number;
  stop_loss: number;
  take_profits: number[];
  exit_price: number;
  exit_reason: string;
  gross_r: number;
  net_r: number;
  net_pnl_usd: number;
  net_pnl_pct: number;
  fees_and_slippage_usd: number;
  regime_at_entry: MarketRegime;
  htf_key_level: number | null;
}

export interface BacktestReport {
  run_id: string;
  created_at: string;
  symbol: string;
  exchange_source: string;
  execution_timeframe: Timeframe;
  htf_timeframe: Timeframe;
  strategy: StrategySpec;
  bars_analyzed: number;
  date_start_ms: number;
  date_end_ms: number;
  initial_capital: number;
  final_capital: number;
  total_return_pct: number;
  total_trades: number;
  win_rate_pct: number;
  expected_value_r: number;
  expected_value_usd: number;
  profit_factor: number;
  avg_win_r: number;
  avg_loss_r: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown_pct: number;
  longest_losing_streak: number;
  ev_grade: "A+" | "A" | "B" | "C" | "D" | "F";
  warnings: string[];
  walk_forward: {
    in_sample_ev_r: number;
    out_of_sample_ev_r: number;
    in_sample_profit_factor: number;
    out_of_sample_profit_factor: number;
    in_sample_trades: number;
    out_of_sample_trades: number;
    degradation_ratio: number;
    overfitting_warning: string | null;
  } | null;
  monte_carlo: {
    simulations: number;
    median_final_equity: number;
    p05_final_equity: number;
    p95_final_equity: number;
    median_max_drawdown_pct: number;
    p95_max_drawdown_pct: number;
    risk_of_20pct_drawdown_prob: number;
  } | null;
  equity_curve: { timestamp: number; equity: number; drawdown_pct: number }[];
  trades: SimulatedTrade[];
  regime_breakdown: Record<string, { trades: number; win_rate_pct: number; ev_r: number; total_r: number }>;
}

export interface TraderProfile {
  profile_id: string;
  name: string;
  trading_style: "SCALP" | "INTRADAY" | "SWING";
  preferred_timeframes: Timeframe[];
  watched_symbols: string[];
  active_strategy_ids: string[];
  account_equity_usd: number;
  risk_per_trade_pct: number;
  daily_digest_hour_utc: number;
  min_ml_confidence: number;
}

export interface RadarRow {
  symbol: string;
  strategy_id: string;
  strategy_name: string;
  direction: Direction;
  timeframe: Timeframe;
  htf_timeframe: Timeframe;
  last_price: number;
  ema_fast: number;
  ema_slow: number;
  htf_key_level: number | null;
  distance_to_key_pct: number | null;
  regime: MarketRegime;
  ml_confidence: number;
  backtest_ev_r: number;
  readiness: "TRIGGERED" | "ARMED_WATCH" | "MONITORING";
  checklist: { label: string; met: boolean; detail: string }[];
}

export interface TradeSetupAlert {
  alert_id: string;
  created_at: string;
  candle_time_ms: number;
  strategy_id: string;
  strategy_name: string;
  symbol: string;
  timeframe: Timeframe;
  htf_timeframe: Timeframe;
  direction: Direction;
  entry_price: number;
  entry_zone_low: number;
  entry_zone_high: number;
  stop_loss: number;
  take_profits: number[];
  risk_reward_primary: number;
  recommended_position_units: number;
  recommended_notional_usd: number;
  max_risk_usd: number;
  backtest_ev_r: number;
  ml_confidence: number;
  regime: MarketRegime;
  rationale: string[];
  status: TradeStatus;
  skip_reason: SkipReason | null;
  user_notes: string;
  actual_entry_price: number | null;
  actual_exit_price: number | null;
  actual_r: number | null;
  shadow_outcome_r: number | null;
  shadow_status: string;
}

export interface ExecutionLeakageReport {
  total_alerts: number;
  taken_count: number;
  missed_count: number;
  didnt_take_count: number;
  invalidated_count: number;
  theoretical_total_r: number;
  executed_total_r: number;
  missed_opportunity_r: number;
  discretionary_skip_delta_r: number;
  execution_capture_pct: number;
  skip_reason_breakdown: Record<string, { count: number; shadow_r: number }>;
  equity_comparison: {
    timestamp: number;
    alert_id: string;
    symbol: string;
    status: TradeStatus;
    theoretical_cum_r: number;
    executed_cum_r: number;
  }[];
}

export interface MLModelStatus {
  trained: boolean;
  model_version: string | null;
  trained_at: string | null;
  hardware_accelerator: string;
  samples_trained: number;
  symbols_covered: string[];
  purged_cv_roc_auc: number | null;
  purged_cv_brier_score: number | null;
  feature_importances: Record<string, number>;
}

export interface HealthSnapshot {
  status: string;
  timestamp: string;
  env: string;
  live_execution_enabled: boolean;
  active_exchange: string;
  storage: {
    used_mb: number;
    used_gb: number;
    max_nvme_cap_gb: number;
    utilization_pct: number;
    parquet_files: { file: string; size_mb: number }[];
  };
  meshgpu: {
    mode: string;
    vram_profile: string;
    gaming_pause_active: boolean;
    local_ollama_model: string;
    local_ollama_online: boolean;
    cloud_providers_configured: string[];
    local_calls_today: number;
    cloud_calls_today: number;
    fallback_events: number;
    max_daily_cloud_calls: number;
  };
  ml_brain: MLModelStatus;
}

export interface ConsultantResponse {
  reply: string;
  provider_used: string;
  model_used: string;
  tools_executed: string[];
  citations: string[];
  structured_data: Record<string, unknown>;
}
