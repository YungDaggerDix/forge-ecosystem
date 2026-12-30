export type Timeframe = "1m" | "5m" | "15m" | "30m" | "1h" | "2h" | "4h" | "1d";
export type Direction = "LONG" | "SHORT" | "BOTH";
export type TradeDirection = "LONG" | "SHORT";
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

export type AlienTheme = "obsidian-silver" | "obsidian-gold" | "obsidian-emerald" | "obsidian-ruby";
export type DeskKind =
  | "watchlist"
  | "veloflow"
  | "replay"
  | "backtest"
  | "builder"
  | "screener"
  | "macro"
  | "scanner"
  | "journal"
  | "consultant";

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
  ema50?: number;
  ema200?: number;
  bb_upper?: number | null;
  bb_mid?: number | null;
  bb_lower?: number | null;
  kc_upper?: number | null;
  kc_lower?: number | null;
  ichi_tenkan?: number | null;
  ichi_kijun?: number | null;
  ichi_span_a?: number | null;
  ichi_span_b?: number | null;
  supertrend?: number | null;
  supertrend_dir?: number;
  vwap?: number | null;
  rsi14?: number | null;
  stoch_rsi?: number | null;
  macd?: number | null;
  macd_signal?: number | null;
  macd_hist?: number | null;
  adx14?: number | null;
  obv?: number | null;
  mfi14?: number | null;
  cvd?: number | null;
}

export interface KeyLevel {
  price: number;
  level_type: "RESISTANCE" | "SUPPORT" | "PIVOT";
  timeframe: Timeframe;
  strength: number;
  confirmed_at_ms: number;
}

export interface LiqOverlayBand {
  price: number;
  band_low: number;
  band_high: number;
  side: "LONG_LIQ" | "SHORT_LIQ";
  intensity: number;
  distance_pct: number;
}

export interface MarketCandlesResponse {
  symbol: string;
  timeframe: Timeframe;
  htf_timeframe: Timeframe;
  source: string;
  regime: MarketRegime;
  ml_long_confidence: number;
  ml_short_confidence: number;
  long_ratio_pct?: number;
  short_ratio_pct?: number;
  conviction_pct?: number;
  bias_label?: "LONG" | "SHORT" | "NEUTRAL";
  key_levels: KeyLevel[];
  liq_overlay_bands?: LiqOverlayBand[];
  candles: CandlePoint[];
}

export interface ScreenerRow {
  symbol: string;
  group_name: string;
  last_price: number;
  change_24h_pct: number | null;
  funding_rate_pct: number | null;
  volume_24h_usd: number | null;
  timeframe: Timeframe;
  htf_timeframe: Timeframe;
  ltf_bias: "BULLISH" | "BEARISH" | "NEUTRAL";
  htf_bias: "BULLISH" | "BEARISH" | "NEUTRAL";
  regime: MarketRegime;
  rsi14: number;
  atr_pct: number;
  long_ratio_pct: number;
  short_ratio_pct: number;
  conviction_pct: number;
  recent_sweep: "BULL" | "BEAR" | "NONE";
  recent_choch: "BULL" | "BEAR" | "NONE";
  reversal_signal: "BULL_REVERSAL_ARMED" | "BEAR_REVERSAL_ARMED" | "LIQUIDITY_SWEPT" | "STRUCTURE_BROKEN" | "NEUTRAL";
}

export interface IndicatorCondition {
  kind: string;
  timeframe: Timeframe;
  params: Record<string, number | string>;
}

export interface StrategyVaultMeta {
  in_vault: boolean;
  active_in_radar: boolean;
  promoted_from_run_id?: string | null;
  promoted_at?: string | null;
  verified_symbol?: string | null;
  verified_window_days?: number | null;
  verified_ev_r?: number | null;
  verified_pf?: number | null;
  verified_win_rate_pct?: number | null;
  verified_max_dd_pct?: number | null;
  verified_trades?: number | null;
  verified_grade?: string | null;
  tags: string[];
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
  filter_logic: "AND" | "OR";
  trigger_logic: "AND" | "OR" | "SEQUENCE";
  sequence_window_bars: number;
  strategy_archetype?: string | null;
  auto_fill_rationale?: string[];
  entry_order_type:
    | "MARKET_NEXT_OPEN"
    | "LIMIT_FVG_RETEST"
    | "LIMIT_SWING_RETEST"
    | "LIMIT_PULLBACK_EMA"
    | "LIMIT_ATR_OFFSET"
    | "STOP_BREAKOUT";
  entry_limit_offset_atr: number;
  entry_limit_expiry_bars: number;
  trend_filters: IndicatorCondition[];
  entry_triggers: IndicatorCondition[];
  key_level_lookback: number;
  key_level_pivot_window: number;
  risk_model: {
    stop_loss_type: "RELEVANT_SWING_LEVEL" | "SWING_STRUCTURE" | "ATR_MULTIPLE" | "EMA_INVALIDATION" | "FIXED_PCT";
    stop_loss_value: number;
    swing_lookback_bars?: number;
    exact_1r_fee_inclusive?: boolean;
    take_profit_rr: number[];
    tp_weights: number[];
    risk_per_trade_pct: number;
    sizing_mode: "COMPOUND_PCT" | "FIXED_RISK_USD";
    fixed_risk_usd: number;
    move_sl_to_be_at_r: number | null;
    trailing_stop_mode: "NONE" | "ATR_TRAIL" | "EMA_TRAIL" | "SWING_TRAIL";
    trailing_stop_value: number;
    daily_max_loss_r: number | null;
    max_bars_in_trade: number;
  };
  friction: {
    maker_fee_bps: number;
    taker_fee_bps: number;
    slippage_bps: number;
    funding_bps_per_8h: number;
  };
  cooldown_bars: number;
  vault_meta?: StrategyVaultMeta;
}

export interface EyeHawkScreenContext {
  active_tab: string;
  selected_symbol: string;
  timeframe?: string;
  focus_rsi?: number | null;
  focus_choch?: string | null;
  summary?: string;
}

export interface FunnelStageStat {
  stage_name: string;
  kind: string;
  side: "LONG" | "SHORT" | "SHARED";
  bars_passed: number;
  pct_of_bars: number;
}

export interface SimulatedTrade {
  trade_index: number;
  symbol: string;
  direction: TradeDirection;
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
  direction_breakdown?: Record<string, { trades: number; win_rate_pct: number; ev_r: number; total_r: number }>;
  funnel_diagnostics?: FunnelStageStat[];
  starvation_diagnosis?: string | null;
}

export interface PortfolioBacktestReport {
  strategy_name: string;
  symbols: string[];
  initial_capital: number;
  final_capital: number;
  total_return_pct: number;
  total_trades: number;
  win_rate_pct: number;
  expected_value_r: number;
  profit_factor: number;
  max_drawdown_pct: number;
  ev_grade: string;
  per_symbol: {
    symbol: string;
    trades: number;
    win_rate_pct: number;
    expected_value_r: number;
    profit_factor: number;
    total_return_pct: number;
    max_drawdown_pct: number;
    ev_grade: string;
  }[];
  equity_curve: { timestamp: number; equity: number; drawdown_pct: number; trade_num: number }[];
}

export interface ParameterSweepReport {
  symbol: string;
  x_param: string;
  x_values: number[];
  y_param: string;
  y_values: number[];
  plateau_positive_pct: number;
  best_cell: {
    x: number;
    y: number;
    ev_r: number;
    profit_factor: number;
    win_rate_pct: number;
    total_trades: number;
    max_drawdown_pct: number;
    ev_grade: string;
  } | null;
  cells: {
    x: number;
    y: number;
    ev_r: number;
    profit_factor: number;
    win_rate_pct: number;
    total_trades: number;
    max_drawdown_pct: number;
    ev_grade: string;
  }[];
}

export interface MacroCalendarEvent {
  event_id: string;
  title: string;
  country: string;
  impact: "HIGH" | "MEDIUM" | "LOW" | "HOLIDAY";
  timestamp_ms: number;
  iso_time: string;
  forecast: string;
  previous: string;
  minutes_until: number;
  crypto_sensitivity: "CRITICAL" | "HIGH" | "MODERATE" | "LOW";
  expected_atr_multiplier: number;
  source: string;
}

export interface CryptoNewsItem {
  news_id: string;
  title: string;
  source: string;
  published_at_ms: number;
  iso_time: string;
  url: string;
  summary: string;
  sentiment: "BULLISH" | "BEARISH" | "NEUTRAL";
  sentiment_score: number;
  affected_assets: string[];
  urgency: "BREAKING" | "HIGH" | "NORMAL";
}

export interface ScenarioProjection {
  scenario: "HAWKISH_RISK_OFF" | "DOVISH_RISK_ON" | "IN_LINE_MEAN_REVERT";
  label: string;
  probability_weight_pct: number;
  expected_move_pct: number;
  projected_price: number;
  estimated_r_outcome: number;
  estimated_pnl_usd: number;
  trigger_conditions: string;
  recommended_action: string;
}

export interface TradeOutcomeEstimate {
  symbol: string;
  direction: Direction;
  trade_state: "UPCOMING" | "ENTERED_ACTIVE";
  live_price: number;
  entry_price: number;
  stop_loss: number;
  take_profits: number[];
  distance_to_sl_pct: number;
  primary_rr: number;
  position_units: number;
  notional_usd: number;
  max_risk_usd: number;
  live_atr_pct: number;
  expected_event_wick_pct: number;
  stop_sweep_risk: "LOW" | "MODERATE" | "HIGH" | "EXTREME";
  stop_sweep_probability_pct: number;
  regime: MarketRegime;
  ml_directional_confidence: number;
  macro_sentiment_bias: "BULLISH" | "BEARISH" | "NEUTRAL";
  news_sentiment_score: number;
  colliding_events: MacroCalendarEvent[];
  relevant_headlines: CryptoNewsItem[];
  scenarios: ScenarioProjection[];
  composite_expected_r: number;
  risk_recommendations: string[];
  ai_executive_brief: string;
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
  active_side?: TradeDirection;
  timeframe: Timeframe;
  htf_timeframe: Timeframe;
  trigger_logic?: "AND" | "OR" | "SEQUENCE";
  stage_badge?: string | null;
  last_price: number;
  ema_fast: number;
  ema_slow: number;
  htf_key_level: number | null;
  distance_to_key_pct: number | null;
  regime: MarketRegime;
  ml_confidence: number;
  long_ratio_pct?: number;
  short_ratio_pct?: number;
  conviction_pct?: number;
  backtest_ev_r: number;
  backtest_trades?: number;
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
  news_risk_warning?: string | null;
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
  version?: string;
  timestamp: string;
  env: string;
  live_execution_enabled: boolean;
  active_exchange: string;
  next_macro_event?: MacroCalendarEvent | null;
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

export interface MacroPulseEvent {
  event_id: string;
  event_key: string;
  title: string;
  country: string;
  impact: "HIGH" | "MEDIUM" | "LOW" | "HOLIDAY";
  timestamp_ms: number;
  iso_time: string;
  minutes_until: number;
  actual: string;
  forecast: string;
  previous: string;
  inverse_indicator: boolean;
  beat_miss: "BEAT" | "MISS" | "INLINE" | "PENDING";
  signed_surprise: number | null;
  surprise_z: number | null;
  history_n: number;
  is_crypto_critical: boolean;
  source: string;
}

export interface MacroSessionRow {
  session: string;
  open_utc: number;
  close_utc: number;
  is_open: boolean;
}

export interface MacroReactionRow {
  event: string;
  n: number;
  mean_ret_1h: number;
  mean_ret_4h: number;
  mean_ret_24h: number;
  mean_abs_1h: number;
  mean_abs_4h: number;
  up_rate_4h: number;
  vol_expansion_1h: number;
}
