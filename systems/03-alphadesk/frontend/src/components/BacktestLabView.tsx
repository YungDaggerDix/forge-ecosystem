"use client";

import { useEffect, useState } from "react";
import {
  BookmarkPlus,
  CheckCircle2,
  Grid3X3,
  Layers,
  Play,
  Plus,
  ShieldCheck,
  Sliders,
  Sparkles,
  Trash2,
  Wand2,
} from "lucide-react";
import EquityChart from "@/components/EquityChart";
import QuantV6AnalyticsPanel from "@/components/QuantV6AnalyticsPanel";
import TermTip from "@/components/TermTip";
import { apiFetch, fmtPct, fmtPrice, fmtR, fmtShortTime, fmtUsd } from "@/lib/api";
import type {
  BacktestReport,
  Direction,
  IndicatorCondition,
  ParameterSweepReport,
  PortfolioBacktestReport,
  StrategySpec,
  Timeframe,
} from "@/lib/types";

interface EVTemplateItem {
  strategy: StrategySpec;
  window_days: number;
  total_trades: number;
  expected_value_r: number;
  win_rate_pct: number;
  profit_factor: number;
  ev_grade: string;
}

const CONDITION_CATALOG: { kind: string; label: string; defaultParams: Record<string, number | string> }[] = [
  { kind: "KEY_LEVEL_TOUCH", label: "Key Level Touch / Sweep Zone", defaultParams: { lookback: 18, tolerance_atr: 0.65 } },
  { kind: "MARKET_STRUCTURE_BREAK", label: "Market Structure Break (CHoCH/BOS)", defaultParams: { pivot_window: 2, lookback: 16 } },
  { kind: "EMA_ZONE_RETEST", label: "EMA Ribbon Zone Retest", defaultParams: { fast: 12, slow: 21, tolerance_pct: 0.005 } },
  { kind: "LIQUIDITY_SWEEP_RECLAIM", label: "Liquidity Sweep & Reclaim", defaultParams: { lookback: 18 } },
  { kind: "FVG_IMBALANCE_FILL", label: "Fair Value Gap (FVG) Retest", defaultParams: { max_age_bars: 24 } },
  { kind: "PRICE_ABOVE_EMA_STACK", label: "Price > EMA Stack", defaultParams: { fast: 12, slow: 21 } },
  { kind: "PRICE_BELOW_EMA_STACK", label: "Price < EMA Stack", defaultParams: { fast: 12, slow: 21 } },
  { kind: "EMA_FAST_ABOVE_SLOW", label: "Fast EMA > Slow EMA", defaultParams: { fast: 12, slow: 21 } },
  { kind: "EMA_FAST_BELOW_SLOW", label: "Fast EMA < Slow EMA", defaultParams: { fast: 12, slow: 21 } },
  { kind: "HTF_CLOSE_ABOVE_KEY_LEVEL", label: "HTF Close > Key Resistance", defaultParams: { lookback: 20 } },
  { kind: "HTF_CLOSE_BELOW_KEY_LEVEL", label: "HTF Close < Key Support", defaultParams: { lookback: 20 } },
  { kind: "PRICE_VS_VWAP", label: "Price vs Daily UTC VWAP", defaultParams: { side: "ALIGNED" } },
  { kind: "ADX_TREND_STRENGTH", label: "ADX Trend Strength >=", defaultParams: { period: 14, min_adx: 20 } },
  { kind: "SUPERTREND_ALIGNED", label: "Supertrend Aligned", defaultParams: { period: 10, multiplier: 3.0 } },
  { kind: "BOLLINGER_SQUEEZE_BREAKOUT", label: "Bollinger Squeeze Breakout", defaultParams: { period: 20, max_bandwidth_pct: 6.0 } },
  { kind: "MACD_HISTOGRAM_BIAS", label: "MACD Histogram Momentum", defaultParams: { fast: 12, slow: 26, signal: 9 } },
  { kind: "RSI_RANGE", label: "RSI Bounded Zone", defaultParams: { min: 45, max: 72 } },
  { kind: "PULLBACK_TO_EMA", label: "Pullback to Fast EMA", defaultParams: { fast: 12, slow: 21 } },
  { kind: "CONTINUATION_BREAKOUT", label: "LTF Continuation Breakout", defaultParams: { lookback: 6 } },
  { kind: "VOLUME_SPIKE", label: "Volume Spike Multiplier", defaultParams: { multiplier: 1.35 } },
  { kind: "ATR_VOLATILITY_BAND", label: "ATR Volatility % Band", defaultParams: { min_atr_pct: 0.25, max_atr_pct: 2.2 } },
  { kind: "SESSION_UTC_WINDOW", label: "UTC Session Window (Hours)", defaultParams: { start_hour: 7, end_hour: 21 } },
  { kind: "AVOID_RED_FOLDER_NEWS", label: "ForexFactory Red-Folder Blackout", defaultParams: { buffer_minutes: 60 } },
];

type RunMode = "SINGLE" | "PORTFOLIO" | "SWEEP";

interface BacktestLabViewProps {
  defaultSymbol: string;
  incomingSpec?: StrategySpec | null;
  onClearIncomingSpec?: () => void;
  onPromotedToVault?: (spec: StrategySpec) => void;
}

export default function BacktestLabView({
  defaultSymbol,
  incomingSpec,
  onClearIncomingSpec,
  onPromotedToVault,
}: BacktestLabViewProps) {
  const [presets, setPresets] = useState<StrategySpec[]>([]);
  const [evTemplates, setEvTemplates] = useState<EVTemplateItem[]>([]);
  const [loadingEvTemplates, setLoadingEvTemplates] = useState(false);
  const [tpDraft, setTpDraft] = useState<string>("1.5, 2.5, 4.0");
  const [prompt, setPrompt] = useState(
    "4h trend reversal once key level is reached/liquidity swept, then breaking opposite side market structure with limit fill on FVG retest and exact 1R swing stop"
  );
  const [activeSpec, setActiveSpec] = useState<StrategySpec | null>(null);
  const [compilerNotes, setCompilerNotes] = useState<string[]>([]);
  const [compilerUsed, setCompilerUsed] = useState<string>("");

  const [runMode, setRunMode] = useState<RunMode>("SINGLE");
  const [symbol, setSymbol] = useState(defaultSymbol || "BTCUSDT");
  const [portfolioSymbols, setPortfolioSymbols] = useState("BTCUSDT, ETHUSDT, SOLUSDT");
  const [days, setDays] = useState(365);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [capital, setCapital] = useState(10000);

  // Visual Rule Adder
  const [newFilterKind, setNewFilterKind] = useState("AVOID_RED_FOLDER_NEWS");
  const [newTriggerKind, setNewTriggerKind] = useState("MARKET_STRUCTURE_BREAK");

  // 2D Parameter Sweep config
  const [xParam, setXParam] = useState<"stop_loss_value" | "ema_fast" | "tp1_rr" | "cooldown_bars">("stop_loss_value");
  const [yParam, setYParam] = useState<"stop_loss_value" | "ema_fast" | "tp1_rr" | "cooldown_bars">("tp1_rr");
  const [xValuesStr, setXValuesStr] = useState("1.0, 1.5, 2.0, 2.5");
  const [yValuesStr, setYValuesStr] = useState("1.2, 1.5, 2.0, 2.5");

  const [compiling, setCompiling] = useState(false);
  const [autoFilling, setAutoFilling] = useState(false);
  const [promoting, setPromoting] = useState(false);
  const [promoteBanner, setPromoteBanner] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [report, setReport] = useState<BacktestReport | null>(null);
  const [portfolioReport, setPortfolioReport] = useState<PortfolioBacktestReport | null>(null);
  const [sweepReport, setSweepReport] = useState<ParameterSweepReport | null>(null);
  const [showRawAst, setShowRawAst] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (defaultSymbol) setSymbol(defaultSymbol);
  }, [defaultSymbol]);

  useEffect(() => {
    setLoadingEvTemplates(true);
    apiFetch<{ templates: EVTemplateItem[] }>(`/api/strategies/positive-ev-templates?symbol=${encodeURIComponent(symbol)}`)
      .then((res) => setEvTemplates(res.templates || []))
      .catch(() => {})
      .finally(() => setLoadingEvTemplates(false));
  }, [symbol]);

  useEffect(() => {
    apiFetch<{ strategies: StrategySpec[] }>("/api/strategies")
      .then((res) => {
        setPresets(res.strategies);
        if (res.strategies.length > 0 && !activeSpec && !incomingSpec) {
          const first = res.strategies[0];
          setActiveSpec(first);
          setTpDraft(first.risk_model.take_profit_rr.join(", "));
          if (first.natural_language_prompt) setPrompt(first.natural_language_prompt);
          if (first.execution_timeframe === "4h") setDays(365);
        }
      })
      .catch(() => {});
  }, [activeSpec, incomingSpec]);

  useEffect(() => {
    if (incomingSpec) {
      setActiveSpec(incomingSpec);
      setTpDraft(incomingSpec.risk_model.take_profit_rr.join(", "));
      if (incomingSpec.natural_language_prompt) setPrompt(incomingSpec.natural_language_prompt);
      if (incomingSpec.symbols?.length) setSymbol(incomingSpec.symbols[0]);
      setDays(incomingSpec.execution_timeframe === "4h" ? 365 : incomingSpec.execution_timeframe === "1d" ? 730 : 180);
      setCompilerNotes([`Loaded "${incomingSpec.name}" into Backtest Lab.`]);
      onClearIncomingSpec?.();
    }
  }, [incomingSpec, onClearIncomingSpec]);

  async function handleCompile() {
    setCompiling(true);
    setError(null);
    setPromoteBanner(null);
    try {
      const res = await apiFetch<{
        strategy: StrategySpec;
        recommended_days?: number;
        compiler_used: string;
        audit_notes: string[];
      }>("/api/strategies/compile", {
        method: "POST",
        body: JSON.stringify({ prompt, default_symbol: symbol }),
      });
      setActiveSpec(res.strategy);
      setTpDraft(res.strategy.risk_model.take_profit_rr.join(", "));
      setCompilerNotes(res.audit_notes);
      setCompilerUsed(res.compiler_used);
      if (res.recommended_days) setDays(res.recommended_days);
      if (res.strategy.symbols.length > 0) setSymbol(res.strategy.symbols[0]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Compilation failed");
    } finally {
      setCompiling(false);
    }
  }

  async function handleAutoFillCriteria() {
    if (!activeSpec) return;
    setAutoFilling(true);
    setError(null);
    try {
      const res = await apiFetch<{
        strategy: StrategySpec;
        recommended_days: number;
        rationale: string[];
      }>("/api/strategies/autofill", {
        method: "POST",
        body: JSON.stringify(activeSpec),
      });
      setActiveSpec(res.strategy);
      setDays(res.recommended_days);
      setCompilerNotes((prev) => [...res.rationale, ...prev.slice(0, 3)]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Auto-fill failed");
    } finally {
      setAutoFilling(false);
    }
  }

  async function handlePromoteToVault(armInRadar: boolean) {
    if (!activeSpec || !report) return;
    setPromoting(true);
    setError(null);
    try {
      const res = await apiFetch<{ strategy: StrategySpec }>("/api/strategies/promote", {
        method: "POST",
        body: JSON.stringify({
          strategy: activeSpec,
          run_id: report.run_id,
          symbol: report.symbol,
          window_days: days,
          ev_r: report.expected_value_r,
          profit_factor: report.profit_factor,
          win_rate_pct: report.win_rate_pct,
          max_drawdown_pct: report.max_drawdown_pct,
          total_trades: report.total_trades,
          ev_grade: report.ev_grade,
          arm_in_radar: armInRadar,
        }),
      });
      setActiveSpec(res.strategy);
      setPromoteBanner(
        armInRadar
          ? `Promoted "${res.strategy.name}" (Grade ${report.ev_grade}, EV ${fmtR(report.expected_value_r)}) to System Vault & ARMED on Live Trigger Radar!`
          : `Saved "${res.strategy.name}" to your System Builder Vault.`
      );
      onPromotedToVault?.(res.strategy);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to promote strategy");
    } finally {
      setPromoting(false);
    }
  }

  function handleAutoRelaxStarvation() {
    if (!activeSpec) return;
    setActiveSpec({
      ...activeSpec,
      direction: "BOTH",
      trigger_logic: activeSpec.entry_triggers.length >= 2 ? "SEQUENCE" : activeSpec.trigger_logic,
      sequence_window_bars: Math.max(activeSpec.sequence_window_bars || 12, 16),
      cooldown_bars: Math.min(activeSpec.cooldown_bars, 3),
    });
    setDays((d) => Math.max(d, activeSpec.execution_timeframe === "4h" ? 365 : 180));
    setCompilerNotes([
      "Auto-Relaxed starvation bottlenecks: Direction -> BOTH, Trigger Logic -> SEQUENCE (16-bar window), Cooldown <= 3 bars, expanded lookback window. Re-run backtest now.",
    ]);
  }

  function addCondition(target: "trend_filters" | "entry_triggers", kind: string) {
    if (!activeSpec) return;
    const def = CONDITION_CATALOG.find((c) => c.kind === kind);
    const cond: IndicatorCondition = {
      kind,
      timeframe: kind.startsWith("HTF_") ? activeSpec.htf_timeframe : activeSpec.execution_timeframe,
      params: { ...(def?.defaultParams || {}) },
    };
    setActiveSpec({
      ...activeSpec,
      [target]: [...activeSpec[target], cond],
    });
  }

  function removeCondition(target: "trend_filters" | "entry_triggers", idx: number) {
    if (!activeSpec) return;
    setActiveSpec({
      ...activeSpec,
      [target]: activeSpec[target].filter((_, i) => i !== idx),
    });
  }

  function updateConditionParam(
    target: "trend_filters" | "entry_triggers",
    idx: number,
    paramKey: string,
    rawVal: string
  ) {
    if (!activeSpec) return;
    const list = activeSpec[target].map((c, i) => {
      if (i !== idx) return c;
      const numVal = Number(rawVal);
      return {
        ...c,
        params: {
          ...c.params,
          [paramKey]: rawVal !== "" && !Number.isNaN(numVal) && paramKey !== "side" ? numVal : rawVal,
        },
      };
    });
    setActiveSpec({ ...activeSpec, [target]: list });
  }

  async function handleRun() {
    if (!activeSpec) return;
    setRunning(true);
    setError(null);
    try {
      if (runMode === "SINGLE") {
        const res = await apiFetch<BacktestReport>("/api/backtest/run", {
          method: "POST",
          body: JSON.stringify({
            strategy: activeSpec,
            symbol,
            days,
            start_date: startDate || null,
            end_date: endDate || null,
            initial_capital: capital,
            run_monte_carlo: true,
            monte_carlo_runs: 500,
          }),
        });
        setReport(res);
      } else if (runMode === "PORTFOLIO") {
        const syms = portfolioSymbols
          .split(",")
          .map((s) => s.trim().toUpperCase())
          .filter(Boolean);
        const res = await apiFetch<PortfolioBacktestReport>("/api/backtest/portfolio", {
          method: "POST",
          body: JSON.stringify({
            strategy: activeSpec,
            symbols: syms.length ? syms : ["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            days,
            initial_capital: capital,
          }),
        });
        setPortfolioReport(res);
      } else {
        const xVals = xValuesStr.split(",").map((s) => Number(s.trim())).filter((n) => !Number.isNaN(n));
        const yVals = yValuesStr.split(",").map((s) => Number(s.trim())).filter((n) => !Number.isNaN(n));
        const res = await apiFetch<ParameterSweepReport>("/api/backtest/sweep", {
          method: "POST",
          body: JSON.stringify({
            strategy: activeSpec,
            symbol,
            days,
            initial_capital: capital,
            x_param: xParam,
            x_values: xVals.length ? xVals : [1.0, 1.5, 2.0, 2.5],
            y_param: yParam,
            y_values: yVals.length ? yVals : [1.2, 1.5, 2.0, 2.5],
          }),
        });
        setSweepReport(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setRunning(false);
    }
  }

  const gradeClass = (g: string) => (g === "A+" || g === "A" || g === "B" ? "good" : g === "C" ? "mid" : "bad");

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Advanced Strategy Composer &amp; Anti-Lookahead Backtest Workbench</h1>
          <p>
            Compose institutional AND/OR multi-timeframe rules (EMA, VWAP, ADX, Supertrend, Liquidity Sweeps, FVG, Sessions, Red-Folder News Blackout), configure limit/trailing execution, and stress-test via Single-Pair, Multi-Pair Portfolio, or 2D Sensitivity Heatmaps.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
          <div className="seg-group">
            <button id="mode-single" className={`seg-btn ${runMode === "SINGLE" ? "active" : ""}`} onClick={() => setRunMode("SINGLE")}>
              Single Pair
            </button>
            <button id="mode-portfolio" className={`seg-btn ${runMode === "PORTFOLIO" ? "active" : ""}`} onClick={() => setRunMode("PORTFOLIO")}>
              <Layers size={11} style={{ verticalAlign: "middle" }} /> Portfolio
            </button>
            <button id="mode-sweep" className={`seg-btn ${runMode === "SWEEP" ? "active" : ""}`} onClick={() => setRunMode("SWEEP")}>
              <Grid3X3 size={11} style={{ verticalAlign: "middle" }} /> 2D Heatmap
            </button>
          </div>
          <span className="badge bull">
            <ShieldCheck size={12} /> Zero-Lookahead Verified
          </span>
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}

      {/* Empirically Verified Positive-EV (+EV) Blueprint Templates */}
      <section className="panel" style={{ borderColor: "rgba(16, 185, 129, 0.35)" }}>
        <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
          <span className="panel-title" style={{ color: "var(--bull)" }}>
            <Sparkles size={14} /> Verified Positive-EV (+EV) Blueprints on {symbol} (Maker Limit + Exact 1.00R Swing SL)
          </span>
          <span className="badge bull mono">
            {loadingEvTemplates ? "VERIFYING ON LAKEHOUSE..." : `${evTemplates.length} HISTORICAL BLUEPRINTS RANKED`}
          </span>
        </div>
        <div className="panel-body">
          <div className="ev-template-grid">
            {evTemplates.slice(0, 4).map((tpl) => (
              <div key={tpl.strategy.strategy_id} className="ev-template-card">
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "6px" }}>
                    <strong style={{ fontSize: "12.5px", color: "var(--text-primary)", lineHeight: 1.3 }}>
                      {tpl.strategy.name}
                    </strong>
                    <span className={`badge mono ${tpl.expected_value_r > 0 ? "bull" : "amber"}`}>
                      {fmtR(tpl.expected_value_r)} EV
                    </span>
                  </div>
                  <div style={{ display: "flex", gap: "5px", flexWrap: "wrap", marginTop: "6px" }}>
                    <span className="badge cyan mono">{tpl.strategy.execution_timeframe}/{tpl.strategy.htf_timeframe}</span>
                    <span className="badge violet mono">{tpl.strategy.entry_order_type.replace("LIMIT_", "LIM ")}</span>
                    <span className="badge mono">WR {tpl.win_rate_pct}% · PF {tpl.profit_factor}</span>
                  </div>
                </div>
                <button
                  id={`btn-load-ev-${tpl.strategy.strategy_id}`}
                  className="btn btn-sm btn-bull"
                  onClick={() => {
                    setActiveSpec(tpl.strategy);
                    setTpDraft(tpl.strategy.risk_model.take_profit_rr.join(", "));
                    setDays(tpl.window_days);
                    if (tpl.strategy.natural_language_prompt) setPrompt(tpl.strategy.natural_language_prompt);
                    setCompilerNotes([
                      `Loaded Verified +EV Blueprint "${tpl.strategy.name}" (${tpl.window_days}d: EV ${fmtR(tpl.expected_value_r)}, Win Rate ${tpl.win_rate_pct}%, PF ${tpl.profit_factor}, ${tpl.total_trades} trades). Click Run Causal Backtest!`,
                    ]);
                  }}
                >
                  <Play size={11} /> Load +EV Blueprint ({tpl.total_trades}t)
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Top Row: Natural Language Compiler + Visual AND/OR Multi-Criteria Builder */}
      <div className="split-2col">
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">1. Natural-Language Compiler &amp; Institutional Presets</span>
            <select
              id="select-strategy-preset"
              className="select"
              style={{ width: "auto", maxWidth: "290px", padding: "4px 8px", fontSize: "11px" }}
              value={activeSpec?.strategy_id || ""}
              onChange={(e) => {
                const found = presets.find((p) => p.strategy_id === e.target.value);
                if (found) {
                  setActiveSpec(found);
                  if (found.natural_language_prompt) setPrompt(found.natural_language_prompt);
                  setCompilerNotes(["Loaded audited institutional strategy preset."]);
                }
              }}
            >
              {presets.map((p) => (
                <option key={p.strategy_id} value={p.strategy_id}>
                  Preset: {p.name}
                </option>
              ))}
            </select>
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <textarea
              id="textarea-strategy-nl"
              className="textarea"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g. Long on 30m liquidity sweep or FVG fill above daily VWAP during London/NY session avoiding red folder news with ATR trailing stop..."
            />
            <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
              <button id="btn-compile-strategy" className="btn" onClick={handleCompile} disabled={compiling}>
                <Sparkles size={13} /> {compiling ? "Compiling AST..." : "Compile Natural Language → AST"}
              </button>
              {compilerUsed && <span className="badge mono">{compilerUsed}</span>}
              <button className="btn btn-sm" onClick={() => setShowRawAst((v) => !v)}>
                {showRawAst ? "Hide JSON AST" : "Inspect JSON AST"}
              </button>
            </div>
            {compilerNotes.length > 0 && (
              <div style={{ fontSize: "11.5px", color: "var(--text-secondary)", display: "flex", flexDirection: "column", gap: "2px" }}>
                {compilerNotes.map((n, i) => (
                  <div key={i}>• {n}</div>
                ))}
              </div>
            )}
            {showRawAst && activeSpec && <pre className="code-block">{JSON.stringify(activeSpec, null, 2)}</pre>}

            {/* Visual Multi-Condition AND/OR Rule Composer */}
            {activeSpec && (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px", paddingTop: "10px", borderTop: "1px solid var(--border-subtle)" }}>
                {/* Trend / Regime Filters */}
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px", flexWrap: "wrap", gap: "6px" }}>
                    <span className="field-label">Regime &amp; Trend Filters ({activeSpec.trend_filters.length})</span>
                    <div style={{ display: "flex", gap: "5px", alignItems: "center" }}>
                      <select
                        className="select mono"
                        style={{ width: "auto", padding: "3px 6px", fontSize: "11px" }}
                        value={activeSpec.filter_logic}
                        onChange={(e) => setActiveSpec({ ...activeSpec, filter_logic: e.target.value as "AND" | "OR" })}
                      >
                        <option value="AND">Logic: ALL (AND)</option>
                        <option value="OR">Logic: ANY (OR)</option>
                      </select>
                      <select
                        className="select"
                        style={{ width: "auto", maxWidth: "185px", padding: "3px 6px", fontSize: "11px" }}
                        value={newFilterKind}
                        onChange={(e) => setNewFilterKind(e.target.value)}
                      >
                        {CONDITION_CATALOG.map((c) => (
                          <option key={c.kind} value={c.kind}>{c.label}</option>
                        ))}
                      </select>
                      <button id="btn-add-filter" className="btn btn-sm" type="button" onClick={() => addCondition("trend_filters", newFilterKind)}>
                        <Plus size={11} /> Filter
                      </button>
                    </div>
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
                    {activeSpec.trend_filters.map((cond, idx) => (
                      <div key={idx} className="hw-card" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px", flexWrap: "wrap", padding: "7px 10px" }}>
                        <span className="badge cyan mono">{cond.kind}</span>
                        <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
                          {Object.entries(cond.params).map(([pk, pv]) => (
                            <label key={pk} className="mono" style={{ display: "inline-flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                              <span className="text-muted">{pk}:</span>
                              <input
                                className="input mono"
                                style={{ width: "62px", padding: "2px 5px", fontSize: "11px" }}
                                value={String(pv)}
                                onChange={(e) => updateConditionParam("trend_filters", idx, pk, e.target.value)}
                              />
                            </label>
                          ))}
                          <button className="btn btn-sm btn-bear" type="button" onClick={() => removeCondition("trend_filters", idx)}>
                            <Trash2 size={11} />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Entry Triggers */}
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px", flexWrap: "wrap", gap: "6px" }}>
                    <span className="field-label">
                      {activeSpec.trigger_logic === "SEQUENCE"
                        ? `Sequential Causal Stages (${activeSpec.entry_triggers.length} · ${activeSpec.sequence_window_bars ?? 12}b window)`
                        : `Entry Activation Triggers (${activeSpec.entry_triggers.length})`}
                    </span>
                    <div style={{ display: "flex", gap: "5px", alignItems: "center", flexWrap: "wrap" }}>
                      <select
                        id="select-trigger-logic"
                        className="select mono"
                        style={{ width: "auto", padding: "3px 6px", fontSize: "11px" }}
                        value={activeSpec.trigger_logic}
                        onChange={(e) =>
                          setActiveSpec({
                            ...activeSpec,
                            trigger_logic: e.target.value as "AND" | "OR" | "SEQUENCE",
                          })
                        }
                      >
                        <option value="SEQUENCE">Logic: SEQUENCE (Ordered Stages)</option>
                        <option value="AND">Logic: ALL (Same Bar AND)</option>
                        <option value="OR">Logic: ANY (OR)</option>
                      </select>
                      {activeSpec.trigger_logic === "SEQUENCE" && (
                        <label className="mono" style={{ display: "inline-flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                          <span className="text-muted">Win:</span>
                          <input
                            type="number"
                            min={2}
                            max={96}
                            className="input mono"
                            style={{ width: "52px", padding: "2px 5px", fontSize: "11px" }}
                            value={activeSpec.sequence_window_bars ?? 12}
                            onChange={(e) =>
                              setActiveSpec({
                                ...activeSpec,
                                sequence_window_bars: Math.max(2, Number(e.target.value) || 12),
                              })
                            }
                          />
                        </label>
                      )}
                      <select
                        className="select"
                        style={{ width: "auto", maxWidth: "185px", padding: "3px 6px", fontSize: "11px" }}
                        value={newTriggerKind}
                        onChange={(e) => setNewTriggerKind(e.target.value)}
                      >
                        {CONDITION_CATALOG.map((c) => (
                          <option key={c.kind} value={c.kind}>{c.label}</option>
                        ))}
                      </select>
                      <button id="btn-add-trigger" className="btn btn-sm" type="button" onClick={() => addCondition("entry_triggers", newTriggerKind)}>
                        <Plus size={11} /> Stage
                      </button>
                    </div>
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
                    {activeSpec.entry_triggers.map((cond, idx) => (
                      <div key={idx} className="hw-card" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px", flexWrap: "wrap", padding: "7px 10px" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                          {activeSpec.trigger_logic === "SEQUENCE" && (
                            <span className="badge mono" style={{ fontSize: "10px" }}>S{idx + 1}</span>
                          )}
                          <span className="badge amber mono">{cond.kind}</span>
                        </div>
                        <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
                          {Object.entries(cond.params).map(([pk, pv]) => (
                            <label key={pk} className="mono" style={{ display: "inline-flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                              <span className="text-muted">{pk}:</span>
                              <input
                                className="input mono"
                                style={{ width: "62px", padding: "2px 5px", fontSize: "11px" }}
                                value={String(pv)}
                                onChange={(e) => updateConditionParam("entry_triggers", idx, pk, e.target.value)}
                              />
                            </label>
                          ))}
                          <button className="btn btn-sm btn-bear" type="button" onClick={() => removeCondition("entry_triggers", idx)}>
                            <Trash2 size={11} />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </section>

        {/* Right: Advanced Execution, Risk, Trailing Stop & Friction Criteria Panel */}
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Sliders size={13} /> 2. Execution, Risk, Trailing &amp; Simulation Criteria
            </span>
            <div style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
              <button
                id="btn-autofill-criteria"
                className="btn btn-sm btn-primary"
                type="button"
                onClick={handleAutoFillCriteria}
                disabled={autoFilling || !activeSpec}
                title="Automatically populate SL, TP ladder, trailing stop, cooldown, and lookback window based on your strategy style & timeframe"
              >
                <Wand2 size={11} /> {autoFilling ? "Auto-Filling..." : "Auto-Fill from Strategy"}
              </button>
              {activeSpec && (
                <span className={`badge mono ${activeSpec.direction === "LONG" ? "bull" : activeSpec.direction === "SHORT" ? "bear" : "cyan"}`}>
                  {activeSpec.direction} · {activeSpec.execution_timeframe}/{activeSpec.htf_timeframe}
                </span>
              )}
            </div>
          </div>

          {activeSpec && (
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "11px" }}>
              {/* Core Market & Timeframe Settings */}
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(115px, 1fr))", gap: "8px" }}>
                <div className="field-group">
                  <label className="field-label">Direction</label>
                  <select
                    id="select-direction"
                    className="select mono"
                    value={activeSpec.direction}
                    onChange={(e) => setActiveSpec({ ...activeSpec, direction: e.target.value as Direction })}
                  >
                    <option value="BOTH">BOTH (Long + Short)</option>
                    <option value="LONG">LONG Only</option>
                    <option value="SHORT">SHORT Only</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">Exec TF</label>
                  <select
                    id="select-exec-tf"
                    className="select mono"
                    value={activeSpec.execution_timeframe}
                    onChange={(e) => setActiveSpec({ ...activeSpec, execution_timeframe: e.target.value as Timeframe })}
                  >
                    {(["5m", "15m", "30m", "1h", "2h", "4h", "1d"] as Timeframe[]).map((tf) => (
                      <option key={tf} value={tf}>{tf}</option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">HTF Context</label>
                  <select
                    id="select-htf-tf"
                    className="select mono"
                    value={activeSpec.htf_timeframe}
                    onChange={(e) => setActiveSpec({ ...activeSpec, htf_timeframe: e.target.value as Timeframe })}
                  >
                    {(["1h", "4h", "1d"] as Timeframe[]).map((tf) => (
                      <option key={tf} value={tf}>{tf}</option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">
                    <TermTip term="fvg" label="Order Execution" />
                  </label>
                  <select
                    id="select-entry-order"
                    className="select mono"
                    value={activeSpec.entry_order_type}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        entry_order_type: e.target.value as StrategySpec["entry_order_type"],
                      })
                    }
                  >
                    <option value="LIMIT_FVG_RETEST">Limit FVG 50% Retest (Maker)</option>
                    <option value="LIMIT_SWING_RETEST">Limit Swing Retest (Maker)</option>
                    <option value="LIMIT_PULLBACK_EMA">Limit Pullback EMA (Maker)</option>
                    <option value="MARKET_NEXT_OPEN">Market Next Open (Taker)</option>
                    <option value="LIMIT_ATR_OFFSET">Limit ATR Offset (Maker)</option>
                    <option value="STOP_BREAKOUT">Stop Breakout (Taker)</option>
                  </select>
                </div>
              </div>

              {/* Stop Loss, Relevant Swing Lookback, Trailing Stop & Circuit Breaker */}
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(125px, 1fr))", gap: "8px" }}>
                <div className="field-group">
                  <label className="field-label">
                    <TermTip term="relevant_swing" label="Stop Loss Type" />
                  </label>
                  <select
                    id="select-sl-type"
                    className="select mono"
                    value={activeSpec.risk_model.stop_loss_type}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        risk_model: {
                          ...activeSpec.risk_model,
                          stop_loss_type: e.target.value as StrategySpec["risk_model"]["stop_loss_type"],
                        },
                      })
                    }
                  >
                    <option value="RELEVANT_SWING_LEVEL">Relevant Swing Level (1R)</option>
                    <option value="SWING_STRUCTURE">Swing Structure + ATR</option>
                    <option value="ATR_MULTIPLE">ATR Multiple</option>
                    <option value="EMA_INVALIDATION">EMA Invalidation</option>
                    <option value="FIXED_PCT">Fixed %</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">
                    <TermTip term="lookback" label="Swing Lookback" />
                  </label>
                  <input
                    type="number"
                    min={3}
                    max={120}
                    className="input mono"
                    value={activeSpec.risk_model.swing_lookback_bars ?? 14}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        risk_model: {
                          ...activeSpec.risk_model,
                          swing_lookback_bars: Math.max(3, Number(e.target.value) || 14),
                        },
                      })
                    }
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">SL Pad / Mult</label>
                  <input
                    type="number"
                    step="0.1"
                    className="input mono"
                    value={activeSpec.risk_model.stop_loss_value}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        risk_model: { ...activeSpec.risk_model, stop_loss_value: Number(e.target.value) || 1.25 },
                      })
                    }
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">Trailing Stop</label>
                  <select
                    id="select-trailing-stop"
                    className="select mono"
                    value={activeSpec.risk_model.trailing_stop_mode}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        risk_model: {
                          ...activeSpec.risk_model,
                          trailing_stop_mode: e.target.value as StrategySpec["risk_model"]["trailing_stop_mode"],
                        },
                      })
                    }
                  >
                    <option value="NONE">None (Fixed/BE)</option>
                    <option value="SWING_TRAIL">5-Bar Swing Trail</option>
                    <option value="ATR_TRAIL">ATR Trail</option>
                    <option value="EMA_TRAIL">Fast EMA Trail</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">Daily Loss Cap (R)</label>
                  <input
                    type="number"
                    step="0.5"
                    placeholder="Off"
                    className="input mono"
                    value={activeSpec.risk_model.daily_max_loss_r ?? ""}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        risk_model: {
                          ...activeSpec.risk_model,
                          daily_max_loss_r: e.target.value === "" ? null : Number(e.target.value),
                        },
                      })
                    }
                  />
                </div>
              </div>

              {/* Exact 1.00R Fee-Inclusive Toggle Banner */}
              <div
                style={{
                  padding: "7px 10px",
                  borderRadius: "var(--radius-sm)",
                  background: (activeSpec.risk_model.exact_1r_fee_inclusive ?? true) ? "var(--bull-dim)" : "var(--bg-inset)",
                  border: "1px solid rgba(16, 185, 129, 0.35)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: "8px",
                  flexWrap: "wrap",
                }}
              >
                <span style={{ fontSize: "12px" }}>
                  <TermTip term="exact_1r" label="Exact 1.00R Fee-Inclusive Stop Loss Sizing" /> — prevents{" "}
                  <code className="mono">-1.4R</code> fee/slippage bleed on tight stops
                </span>
                <button
                  id="btn-toggle-exact-1r"
                  type="button"
                  className={`btn btn-sm mono ${(activeSpec.risk_model.exact_1r_fee_inclusive ?? true) ? "btn-bull" : ""}`}
                  onClick={() =>
                    setActiveSpec({
                      ...activeSpec,
                      risk_model: {
                        ...activeSpec.risk_model,
                        exact_1r_fee_inclusive: !(activeSpec.risk_model.exact_1r_fee_inclusive ?? true),
                      },
                    })
                  }
                >
                  {(activeSpec.risk_model.exact_1r_fee_inclusive ?? true) ? "EXACT 1.00R: ON" : "EXACT 1.00R: OFF"}
                </button>
              </div>

              {/* Sizing, Decimal-Safe TP Ladder & Realistic Exchange Friction */}
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(125px, 1fr))", gap: "8px" }}>
                <div className="field-group">
                  <label className="field-label">Risk / Trade (%)</label>
                  <input
                    type="number"
                    step="0.25"
                    className="input mono"
                    value={activeSpec.risk_model.risk_per_trade_pct}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        risk_model: { ...activeSpec.risk_model, risk_per_trade_pct: Number(e.target.value) || 1.0 },
                      })
                    }
                  />
                </div>
                <div className="field-group" style={{ gridColumn: "span 2" }}>
                  <label className="field-label">
                    TP1 / TP2 / TP3 Targets in R (e.g. 1.2, 2.5, 4.0)
                  </label>
                  <input
                    id="input-tp-ladder"
                    type="text"
                    inputMode="decimal"
                    placeholder="1.2, 2.5, 4.0"
                    className="input mono"
                    value={tpDraft}
                    onChange={(e) => {
                      const raw = e.target.value;
                      setTpDraft(raw);
                      const arr = raw
                        .split(/[,;/\s]+/)
                        .map((v) => Number(v.trim()))
                        .filter((n) => Number.isFinite(n) && n > 0);
                      if (arr.length >= 1) {
                        const w = arr.map(() => Number((1 / arr.length).toFixed(2)));
                        w[w.length - 1] = Number((1 - w.slice(0, -1).reduce((a, b) => a + b, 0)).toFixed(2));
                        setActiveSpec({
                          ...activeSpec,
                          risk_model: { ...activeSpec.risk_model, take_profit_rr: arr, tp_weights: w },
                        });
                      }
                    }}
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">Taker / Maker (bps)</label>
                  <div style={{ display: "flex", gap: "4px" }}>
                    <input
                      aria-label="Taker fee bps"
                      type="number"
                      step="0.5"
                      className="input mono"
                      value={activeSpec.friction.taker_fee_bps}
                      onChange={(e) =>
                        setActiveSpec({
                          ...activeSpec,
                          friction: { ...activeSpec.friction, taker_fee_bps: Number(e.target.value) || 0 },
                        })
                      }
                    />
                    <input
                      aria-label="Maker fee bps"
                      type="number"
                      step="0.5"
                      className="input mono"
                      value={activeSpec.friction.maker_fee_bps}
                      onChange={(e) =>
                        setActiveSpec({
                          ...activeSpec,
                          friction: { ...activeSpec.friction, maker_fee_bps: Number(e.target.value) || 0 },
                        })
                      }
                    />
                  </div>
                </div>
                <div className="field-group">
                  <label className="field-label">Slippage (bps)</label>
                  <input
                    type="number"
                    step="0.5"
                    className="input mono"
                    value={activeSpec.friction.slippage_bps}
                    onChange={(e) =>
                      setActiveSpec({
                        ...activeSpec,
                        friction: { ...activeSpec.friction, slippage_bps: Number(e.target.value) || 0 },
                      })
                    }
                  />
                </div>
              </div>

              {/* Mode-Specific Simulation Inputs */}
              <div style={{ paddingTop: "8px", borderTop: "1px solid var(--border-subtle)", display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: "8px" }}>
                {runMode === "PORTFOLIO" ? (
                  <div className="field-group" style={{ gridColumn: "span 2" }}>
                    <label className="field-label">Portfolio Pairs (CSV)</label>
                    <input className="input mono" value={portfolioSymbols} onChange={(e) => setPortfolioSymbols(e.target.value)} />
                  </div>
                ) : (
                  <div className="field-group">
                    <label className="field-label" htmlFor="bt-symbol">Pair</label>
                    <input id="bt-symbol" className="input mono" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
                  </div>
                )}

                <div className="field-group">
                  <label className="field-label" htmlFor="bt-days">Window</label>
                  <select id="bt-days" className="select mono" value={days} onChange={(e) => setDays(Number(e.target.value))}>
                    <option value={30}>30 Days</option>
                    <option value={60}>60 Days</option>
                    <option value={90}>90 Days</option>
                    <option value={180}>180 Days</option>
                    <option value={365}>365 Days</option>
                    <option value={730}>730 Days (2 Yr)</option>
                  </select>
                </div>

                <div className="field-group">
                  <label className="field-label" htmlFor="bt-capital">Capital ($)</label>
                  <input id="bt-capital" type="number" className="input mono" value={capital} onChange={(e) => setCapital(Number(e.target.value))} />
                </div>

                {runMode === "SINGLE" && (
                  <>
                    <div className="field-group">
                      <label className="field-label">Start Date (Opt)</label>
                      <input type="date" className="input mono" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
                    </div>
                    <div className="field-group">
                      <label className="field-label">End Date (Opt)</label>
                      <input type="date" className="input mono" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
                    </div>
                  </>
                )}
              </div>

              {runMode === "SWEEP" && (
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
                  <div className="field-group">
                    <label className="field-label">X Axis Parameter &amp; Values</label>
                    <select className="select mono" value={xParam} onChange={(e) => setXParam(e.target.value as typeof xParam)}>
                      <option value="stop_loss_value">Stop Loss Mult</option>
                      <option value="tp1_rr">TP1 R:R</option>
                      <option value="ema_fast">EMA Fast Span</option>
                      <option value="cooldown_bars">Cooldown Bars</option>
                    </select>
                    <input className="input mono" value={xValuesStr} onChange={(e) => setXValuesStr(e.target.value)} />
                  </div>
                  <div className="field-group">
                    <label className="field-label">Y Axis Parameter &amp; Values</label>
                    <select className="select mono" value={yParam} onChange={(e) => setYParam(e.target.value as typeof yParam)}>
                      <option value="tp1_rr">TP1 R:R</option>
                      <option value="stop_loss_value">Stop Loss Mult</option>
                      <option value="ema_fast">EMA Fast Span</option>
                      <option value="cooldown_bars">Cooldown Bars</option>
                    </select>
                    <input className="input mono" value={yValuesStr} onChange={(e) => setYValuesStr(e.target.value)} />
                  </div>
                </div>
              )}

              <button id="btn-run-backtest" className="btn btn-primary" onClick={handleRun} disabled={running} style={{ width: "100%", padding: "10px" }}>
                <Play size={14} />{" "}
                {running
                  ? "Executing Causal Simulation..."
                  : runMode === "SINGLE"
                  ? "Run Anti-Lookahead Backtest"
                  : runMode === "PORTFOLIO"
                  ? "Run Synchronized Multi-Pair Portfolio Backtest"
                  : "Run 2D Parameter Sensitivity Heatmap"}
              </button>
            </div>
          )}
        </section>
      </div>

      {/* Mode 2 Output: Portfolio Backtest Report */}
      {runMode === "PORTFOLIO" && portfolioReport && (
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">Synchronized Portfolio Report ({portfolioReport.symbols.join(" + ")})</span>
            <span className={`badge ${gradeClass(portfolioReport.ev_grade) === "good" ? "bull" : "bear"}`}>
              GRADE {portfolioReport.ev_grade}
            </span>
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
            <div className="kpi-strip">
              <div className="kpi-tile">
                <div className="kpi-label">Portfolio EV</div>
                <div className={`kpi-value mono ${portfolioReport.expected_value_r >= 0 ? "text-bull" : "text-bear"}`}>
                  {fmtR(portfolioReport.expected_value_r)}
                </div>
                <div className="kpi-sub mono">{portfolioReport.total_trades} total trades</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Combined Return</div>
                <div className={`kpi-value mono ${portfolioReport.total_return_pct >= 0 ? "text-bull" : "text-bear"}`}>
                  {fmtPct(portfolioReport.total_return_pct)}
                </div>
                <div className="kpi-sub mono">{fmtUsd(portfolioReport.initial_capital)} → {fmtUsd(portfolioReport.final_capital)}</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Portfolio Profit Factor</div>
                <div className="kpi-value mono">{portfolioReport.profit_factor}</div>
                <div className="kpi-sub mono">Win Rate {portfolioReport.win_rate_pct}%</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Portfolio Max DD</div>
                <div className="kpi-value mono text-bear">-{portfolioReport.max_drawdown_pct}%</div>
              </div>
            </div>

            {portfolioReport.equity_curve.length > 1 && (
              <EquityChart
                primary={portfolioReport.equity_curve.map((pt) => ({ time: Math.floor(pt.timestamp / 1000), value: pt.equity }))}
                primaryLabel="Portfolio Equity ($)"
                height={220}
              />
            )}

            <table className="data-table">
              <thead>
                <tr>
                  <th>Symbol</th>
                  <th>Trades</th>
                  <th>Win Rate</th>
                  <th>EV (R)</th>
                  <th>Profit Factor</th>
                  <th>Return</th>
                  <th>Max DD</th>
                  <th>Grade</th>
                </tr>
              </thead>
              <tbody className="mono">
                {portfolioReport.per_symbol.map((p) => (
                  <tr key={p.symbol}>
                    <td><strong>{p.symbol}</strong></td>
                    <td>{p.trades}</td>
                    <td>{p.win_rate_pct}%</td>
                    <td className={p.expected_value_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(p.expected_value_r)}</td>
                    <td>{p.profit_factor}</td>
                    <td className={p.total_return_pct >= 0 ? "text-bull" : "text-bear"}>{fmtPct(p.total_return_pct)}</td>
                    <td className="text-bear">-{p.max_drawdown_pct}%</td>
                    <td><span className="badge">{p.ev_grade}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Mode 3 Output: 2D Parameter Sensitivity Heatmap */}
      {runMode === "SWEEP" && sweepReport && (
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">
              2D Robustness Heatmap — {sweepReport.symbol} ({sweepReport.x_param} vs {sweepReport.y_param})
            </span>
            <span className={`badge ${sweepReport.plateau_positive_pct >= 50 ? "bull" : "amber"}`}>
              Positive Plateau: {sweepReport.plateau_positive_pct}% of Grid
            </span>
          </div>
          <div className="panel-body">
            <div
              className="heatmap-grid"
              style={{ gridTemplateColumns: `90px repeat(${sweepReport.x_values.length}, minmax(95px, 1fr))` }}
            >
              <div className="mono text-muted" style={{ fontSize: "10.5px", padding: "6px" }}>
                {sweepReport.y_param} \ {sweepReport.x_param}
              </div>
              {sweepReport.x_values.map((xv) => (
                <div key={xv} className="mono" style={{ textAlign: "center", fontWeight: 600, fontSize: "11px", padding: "6px" }}>
                  {xv}
                </div>
              ))}
              {sweepReport.y_values.map((yv) => (
                <>
                  <div key={`y-${yv}`} className="mono" style={{ fontWeight: 600, fontSize: "11px", padding: "8px 6px" }}>
                    {yv}
                  </div>
                  {sweepReport.x_values.map((xv) => {
                    const cell = sweepReport.cells.find((c) => c.x === xv && c.y === yv);
                    const ev = cell?.ev_r ?? 0;
                    const bg =
                      ev >= 0.2
                        ? "rgba(45, 212, 155, 0.24)"
                        : ev > 0
                        ? "rgba(45, 212, 155, 0.11)"
                        : ev > -0.2
                        ? "rgba(226, 169, 59, 0.12)"
                        : "rgba(229, 77, 93, 0.18)";
                    return (
                      <div key={`c-${yv}-${xv}`} className="heatmap-cell" style={{ background: bg }}>
                        <div className={ev >= 0 ? "text-bull" : "text-bear"} style={{ fontWeight: 700 }}>
                          {fmtR(ev)}
                        </div>
                        <div className="text-muted" style={{ fontSize: "10px" }}>
                          PF {cell?.profit_factor ?? 0} · {cell?.total_trades ?? 0}t
                        </div>
                      </div>
                    );
                  })}
                </>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Mode 1 Output: Single-Pair Deep Backtest Report */}
      {runMode === "SINGLE" && report && (
        <>
          {/* Promote Validated Strategy -> Vault -> Trigger Radar Action Bar */}
          <div
            className="panel"
            style={{
              padding: "10px 14px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "10px",
              flexWrap: "wrap",
              borderLeft: "3px solid var(--metal-accent-strong)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
              <strong style={{ fontSize: "12.5px" }}>{report.strategy.name}</strong>
              <span className="badge mono">
                {report.strategy.direction} · {report.execution_timeframe}/{report.htf_timeframe} · {report.strategy.trigger_logic}
              </span>
              {report.direction_breakdown &&
                Object.entries(report.direction_breakdown).map(([side, st]) => (
                  <span key={side} className={`badge mono ${side === "LONG" ? "bull" : "bear"}`}>
                    {side}: {st.trades}t · WR {st.win_rate_pct}% · EV {fmtR(st.ev_r)}
                  </span>
                ))}
            </div>
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
              <button
                id="btn-promote-vault-only"
                className="btn btn-sm"
                onClick={() => handlePromoteToVault(false)}
                disabled={promoting}
              >
                <BookmarkPlus size={12} /> Save to System Vault
              </button>
              <button
                id="btn-promote-vault-and-arm"
                className="btn btn-sm btn-bull"
                onClick={() => handlePromoteToVault(true)}
                disabled={promoting}
              >
                <CheckCircle2 size={12} /> {promoting ? "Promoting..." : "Promote to Vault & Arm Radar"}
              </button>
            </div>
          </div>

          {promoteBanner && (
            <div className="panel" style={{ padding: "9px 14px", borderLeft: "3px solid var(--bull)" }}>
              <span className="text-bull" style={{ fontWeight: 600 }}>{promoteBanner}</span>
            </div>
          )}

          {report.starvation_diagnosis && (
            <div
              className="alert-banner"
              style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "12px", flexWrap: "wrap" }}
            >
              <div>
                <strong>Trade Starvation Diagnostics:</strong> {report.starvation_diagnosis}
              </div>
              <button id="btn-auto-relax" className="btn btn-sm btn-amber" onClick={handleAutoRelaxStarvation}>
                <Wand2 size={11} /> Auto-Relax Bottleneck
              </button>
            </div>
          )}

          {report.warnings.length > 0 && (
            <div className="alert-banner">
              <strong>Quant Audit Warnings:</strong> {report.warnings.join(" ")}
            </div>
          )}

          <div className="kpi-strip">
            <div className="kpi-tile" style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
              <div>
                <div className="kpi-label">EV Grade</div>
                <div className="kpi-sub mono">{report.symbol} · {report.bars_analyzed.toLocaleString()} bars</div>
              </div>
              <div id="backtest-ev-grade" className={`grade-box ${gradeClass(report.ev_grade)}`}>
                {report.ev_grade}
              </div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Expected Value (EV)</div>
              <div className={`kpi-value mono ${report.expected_value_r >= 0 ? "text-bull" : "text-bear"}`}>
                {fmtR(report.expected_value_r)}
              </div>
              <div className="kpi-sub mono">{fmtUsd(report.expected_value_usd)} / trade</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Profit Factor</div>
              <div className="kpi-value mono">{report.profit_factor.toFixed(2)}</div>
              <div className="kpi-sub mono">Win Rate {report.win_rate_pct.toFixed(1)}% ({report.total_trades} trades)</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Net Return</div>
              <div className={`kpi-value mono ${report.total_return_pct >= 0 ? "text-bull" : "text-bear"}`}>
                {fmtPct(report.total_return_pct)}
              </div>
              <div className="kpi-sub mono">{fmtUsd(report.initial_capital)} → {fmtUsd(report.final_capital)}</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Max Drawdown</div>
              <div className="kpi-value mono text-bear">-{report.max_drawdown_pct.toFixed(2)}%</div>
              <div className="kpi-sub mono">Max Loss Streak: {report.longest_losing_streak}</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Sharpe / Sortino</div>
              <div className="kpi-value mono">{report.sharpe_ratio.toFixed(2)} / {report.sortino_ratio.toFixed(2)}</div>
              <div className="kpi-sub mono">Avg W {fmtR(report.avg_win_r)} · L {fmtR(report.avg_loss_r)}</div>
            </div>
          </div>

          <div className="split-2col">
            <section className="panel">
              <div className="panel-header">
                <span className="panel-title">Simulated Equity Curve ({report.exchange_source})</span>
                <span className="badge mono">{report.execution_timeframe} / {report.htf_timeframe}</span>
              </div>
              <div style={{ padding: "8px", background: "#040609" }}>
                <EquityChart
                  primary={report.equity_curve.map((pt) => ({ time: Math.floor(pt.timestamp / 1000), value: pt.equity }))}
                  primaryLabel="Equity ($)"
                  height={235}
                />
              </div>
            </section>

            <section className="panel">
              <div className="panel-header">
                <span className="panel-title">Walk-Forward OOS, Monte Carlo &amp; Signal Funnel</span>
              </div>
              <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                {report.walk_forward ? (
                  <div className="split-even">
                    <div className="hw-card">
                      <div className="text-muted">In-Sample ({report.walk_forward.in_sample_trades}t)</div>
                      <div className="mono" style={{ fontSize: "14px", fontWeight: 600 }}>
                        EV {fmtR(report.walk_forward.in_sample_ev_r)} · PF {report.walk_forward.in_sample_profit_factor}
                      </div>
                    </div>
                    <div className="hw-card">
                      <div className="text-muted">Out-of-Sample ({report.walk_forward.out_of_sample_trades}t)</div>
                      <div className={`mono ${report.walk_forward.out_of_sample_ev_r >= 0 ? "text-bull" : "text-bear"}`} style={{ fontSize: "14px", fontWeight: 600 }}>
                        EV {fmtR(report.walk_forward.out_of_sample_ev_r)} · PF {report.walk_forward.out_of_sample_profit_factor}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-muted">Need at least 6 trades for Walk-Forward split.</div>
                )}

                {report.monte_carlo && (
                  <div className="mono" style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "8px", fontSize: "12px" }}>
                    <div className="hw-card">
                      <div className="text-muted">P05 Worst Case</div>
                      <strong>{fmtUsd(report.monte_carlo.p05_final_equity)}</strong>
                    </div>
                    <div className="hw-card">
                      <div className="text-muted">Median Equity</div>
                      <strong className="text-bull">{fmtUsd(report.monte_carlo.median_final_equity)}</strong>
                    </div>
                    <div className="hw-card">
                      <div className="text-muted">P95 Max DD</div>
                      <strong className="text-bear">-{report.monte_carlo.p95_max_drawdown_pct}%</strong>
                    </div>
                  </div>
                )}

                {report.funnel_diagnostics && report.funnel_diagnostics.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: "5px", paddingTop: "6px", borderTop: "1px solid var(--border-subtle)" }}>
                    <span className="field-label">Causal Signal Funnel (Bars Passing Each Gate)</span>
                    {report.funnel_diagnostics.map((st, idx) => (
                      <div key={idx} className="funnel-row mono">
                        <span className="text-secondary" title={st.kind} style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {st.stage_name}
                        </span>
                        <div className="funnel-track">
                          <div
                            className={`funnel-fill ${st.side === "LONG" ? "bull" : st.side === "SHORT" ? "bear" : ""}`}
                            style={{ width: `${Math.max(2, Math.min(100, st.pct_of_bars))}%` }}
                          />
                        </div>
                        <span style={{ textAlign: "right", fontSize: "11px" }}>
                          {st.bars_passed} ({st.pct_of_bars}%)
                        </span>
                      </div>
                    ))}
                  </div>
                )}

                {Object.keys(report.regime_breakdown).length > 0 && (
                  <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                    {Object.entries(report.regime_breakdown).map(([reg, st]) => (
                      <span key={reg} className={`badge mono ${st.ev_r >= 0 ? "bull" : "bear"}`}>
                        {reg}: {fmtR(st.ev_r)} ({st.trades}t, {st.win_rate_pct}%)
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </section>
          </div>

          <QuantV6AnalyticsPanel
            report={report}
            onApplyOptimizedSpec={(spec) => {
              setActiveSpec(spec);
              setTpDraft(spec.risk_model.take_profit_rr.join(", "));
            }}
          />

          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">Simulated Trade Ledger ({report.trades.length} trades)</span>
            </div>
            <div className="data-table-wrap" style={{ maxHeight: "320px", overflowY: "auto" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Entry UTC</th>
                    <th>Dir</th>
                    <th>Entry</th>
                    <th>Stop Loss</th>
                    <th>Exit</th>
                    <th>Reason</th>
                    <th>Net R</th>
                    <th>Net PnL</th>
                    <th>Friction</th>
                    <th>Regime</th>
                  </tr>
                </thead>
                <tbody className="mono">
                  {report.trades.slice().reverse().map((t) => (
                    <tr key={t.trade_index}>
                      <td>{t.trade_index}</td>
                      <td>{fmtShortTime(t.entry_time_ms)}</td>
                      <td><span className={`badge ${t.direction === "LONG" ? "bull" : "bear"}`}>{t.direction}</span></td>
                      <td>{fmtPrice(t.entry_price)}</td>
                      <td>{fmtPrice(t.stop_loss)}</td>
                      <td>{fmtPrice(t.exit_price)}</td>
                      <td><span className="badge">{t.exit_reason}</span></td>
                      <td className={t.net_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(t.net_r)}</td>
                      <td className={t.net_pnl_usd >= 0 ? "text-bull" : "text-bear"}>{fmtUsd(t.net_pnl_usd)}</td>
                      <td className="text-muted">{fmtUsd(t.fees_and_slippage_usd)}</td>
                      <td>{t.regime_at_entry}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </>
  );
}
