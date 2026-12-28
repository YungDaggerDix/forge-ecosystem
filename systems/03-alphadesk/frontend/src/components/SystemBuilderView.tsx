"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  Copy,
  FlaskConical,
  Plus,
  Radar,
  Save,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wand2,
} from "lucide-react";
import { apiFetch, fmtR } from "@/lib/api";
import type { Direction, IndicatorCondition, StrategySpec, Timeframe } from "@/lib/types";

const BUILDER_CONDITIONS: { kind: string; label: string; defaultParams: Record<string, number | string> }[] = [
  { kind: "KEY_LEVEL_TOUCH", label: "Key Level Touch / Sweep Zone", defaultParams: { lookback: 18, tolerance_atr: 0.65 } },
  { kind: "LIQUIDITY_SWEEP_RECLAIM", label: "Liquidity Sweep & Reclaim", defaultParams: { lookback: 18 } },
  { kind: "MARKET_STRUCTURE_BREAK", label: "Market Structure Break (CHoCH/BOS)", defaultParams: { pivot_window: 2, lookback: 16 } },
  { kind: "EMA_ZONE_RETEST", label: "EMA Ribbon Zone Retest (Reversal/Trend)", defaultParams: { fast: 12, slow: 21, tolerance_pct: 0.005 } },
  { kind: "PULLBACK_TO_EMA", label: "Pullback to Fast EMA", defaultParams: { fast: 12, slow: 21 } },
  { kind: "FVG_IMBALANCE_FILL", label: "Fair Value Gap (FVG) Retest", defaultParams: { max_age_bars: 24 } },
  { kind: "HTF_CLOSE_ABOVE_KEY_LEVEL", label: "HTF Close > Key Resistance", defaultParams: { lookback: 20 } },
  { kind: "HTF_CLOSE_BELOW_KEY_LEVEL", label: "HTF Close < Key Support", defaultParams: { lookback: 20 } },
  { kind: "CONTINUATION_BREAKOUT", label: "Continuation Breakout", defaultParams: { lookback: 6 } },
  { kind: "PRICE_ABOVE_EMA_STACK", label: "Price > EMA Stack", defaultParams: { fast: 12, slow: 21 } },
  { kind: "PRICE_BELOW_EMA_STACK", label: "Price < EMA Stack", defaultParams: { fast: 12, slow: 21 } },
  { kind: "EMA_FAST_ABOVE_SLOW", label: "Fast EMA > Slow EMA", defaultParams: { fast: 12, slow: 21 } },
  { kind: "PRICE_VS_VWAP", label: "Price vs Daily UTC VWAP", defaultParams: { side: "ALIGNED" } },
  { kind: "ADX_TREND_STRENGTH", label: "ADX Trend Strength >=", defaultParams: { period: 14, min_adx: 20 } },
  { kind: "SUPERTREND_ALIGNED", label: "Supertrend Aligned", defaultParams: { period: 10, multiplier: 3.0 } },
  { kind: "BOLLINGER_SQUEEZE_BREAKOUT", label: "Bollinger Squeeze Breakout", defaultParams: { period: 20, max_bandwidth_pct: 6.0 } },
  { kind: "MACD_HISTOGRAM_BIAS", label: "MACD Histogram Momentum", defaultParams: { fast: 12, slow: 26, signal: 9 } },
  { kind: "RSI_RANGE", label: "RSI Bounded Zone", defaultParams: { min: 45, max: 72 } },
  { kind: "VOLUME_SPIKE", label: "Volume Spike Multiplier", defaultParams: { multiplier: 1.35 } },
  { kind: "SESSION_UTC_WINDOW", label: "UTC Session Window", defaultParams: { start_hour: 7, end_hour: 21 } },
  { kind: "AVOID_RED_FOLDER_NEWS", label: "ForexFactory Red-Folder Blackout", defaultParams: { buffer_minutes: 60 } },
];

interface SystemBuilderViewProps {
  onSendToBacktest: (spec: StrategySpec) => void;
  onOpenRadar: () => void;
  onVaultChanged?: () => void;
  vaultRevision?: number;
}

export default function SystemBuilderView({
  onSendToBacktest,
  onOpenRadar,
  onVaultChanged,
  vaultRevision = 0,
}: SystemBuilderViewProps) {
  const [strategies, setStrategies] = useState<StrategySpec[]>([]);
  const [selected, setSelected] = useState<StrategySpec | null>(null);
  const [symbolsText, setSymbolsText] = useState("BTCUSDT, ETHUSDT, SOLUSDT");
  const [newStageKind, setNewStageKind] = useState("MARKET_STRUCTURE_BREAK");
  const [newFilterKind, setNewFilterKind] = useState("AVOID_RED_FOLDER_NEWS");
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadVault = useCallback(async (keepId?: string) => {
    try {
      const res = await apiFetch<{ strategies: StrategySpec[] }>("/api/strategies");
      setStrategies(res.strategies);
      if (res.strategies.length > 0) {
        const target =
          (keepId && res.strategies.find((s) => s.strategy_id === keepId)) ||
          res.strategies[0];
        setSelected(target);
        setSymbolsText((target.symbols || ["BTCUSDT"]).join(", "));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Strategy Vault");
    }
  }, []);

  useEffect(() => {
    loadVault();
  }, [loadVault, vaultRevision]);

  function selectStrategy(spec: StrategySpec) {
    setSelected(spec);
    setSymbolsText((spec.symbols || ["BTCUSDT"]).join(", "));
    setBanner(null);
    setError(null);
  }

  function createBlankReversalDraft() {
    const draft: StrategySpec = {
      strategy_id: `vault_${Date.now().toString(36)}`,
      name: "Custom 4H Bidirectional Reversal System",
      description: "Multi-stage causal reversal pipeline built in System Builder.",
      direction: "BOTH",
      symbols: ["BTCUSDT", "ETHUSDT", "SOLUSDT"],
      execution_timeframe: "4h",
      htf_timeframe: "1d",
      filter_logic: "AND",
      trigger_logic: "SEQUENCE",
      sequence_window_bars: 12,
      strategy_archetype: "SWING_4H_REVERSAL",
      entry_order_type: "MARKET_NEXT_OPEN",
      entry_limit_offset_atr: 0.25,
      entry_limit_expiry_bars: 4,
      trend_filters: [],
      entry_triggers: [
        { kind: "KEY_LEVEL_TOUCH", timeframe: "4h", params: { lookback: 18, tolerance_atr: 0.65 } },
        { kind: "MARKET_STRUCTURE_BREAK", timeframe: "4h", params: { pivot_window: 2, lookback: 16 } },
        { kind: "EMA_ZONE_RETEST", timeframe: "4h", params: { fast: 12, slow: 21, tolerance_pct: 0.005 } },
      ],
      key_level_lookback: 18,
      key_level_pivot_window: 2,
      risk_model: {
        stop_loss_type: "SWING_STRUCTURE",
        stop_loss_value: 1.8,
        take_profit_rr: [1.5, 2.5, 4.0],
        tp_weights: [0.4, 0.35, 0.25],
        risk_per_trade_pct: 1.0,
        sizing_mode: "COMPOUND_PCT",
        fixed_risk_usd: 100,
        move_sl_to_be_at_r: 1.0,
        trailing_stop_mode: "SWING_TRAIL",
        trailing_stop_value: 1.8,
        daily_max_loss_r: 3.0,
        max_bars_in_trade: 48,
      },
      friction: { maker_fee_bps: 2.0, taker_fee_bps: 5.0, slippage_bps: 3.0, funding_bps_per_8h: 1.0 },
      cooldown_bars: 3,
      vault_meta: { in_vault: true, active_in_radar: false, tags: ["4H", "Reversal", "Custom"] },
    };
    setSelected(draft);
    setSymbolsText(draft.symbols.join(", "));
    setBanner("Draft created. Tune stages, auto-fill risk, then Backtest or Save to Vault.");
  }

  function duplicateSelected() {
    if (!selected) return;
    const copy: StrategySpec = {
      ...selected,
      strategy_id: `vault_${Date.now().toString(36)}`,
      name: `${selected.name} (Variant)`,
      vault_meta: {
        ...(selected.vault_meta || { in_vault: true, active_in_radar: false, tags: [] }),
        in_vault: true,
        active_in_radar: false,
      },
    };
    setSelected(copy);
    setBanner("Duplicated variant — customize and Save to Vault.");
  }

  function addCondition(target: "trend_filters" | "entry_triggers", kind: string) {
    if (!selected) return;
    const def = BUILDER_CONDITIONS.find((c) => c.kind === kind);
    const cond: IndicatorCondition = {
      kind,
      timeframe: kind.startsWith("HTF_") ? selected.htf_timeframe : selected.execution_timeframe,
      params: { ...(def?.defaultParams || {}) },
    };
    setSelected({ ...selected, [target]: [...selected[target], cond] });
  }

  function moveStage(idx: number, delta: -1 | 1) {
    if (!selected) return;
    const nextIdx = idx + delta;
    if (nextIdx < 0 || nextIdx >= selected.entry_triggers.length) return;
    const arr = [...selected.entry_triggers];
    const [item] = arr.splice(idx, 1);
    arr.splice(nextIdx, 0, item);
    setSelected({ ...selected, entry_triggers: arr });
  }

  function removeCondition(target: "trend_filters" | "entry_triggers", idx: number) {
    if (!selected) return;
    setSelected({ ...selected, [target]: selected[target].filter((_, i) => i !== idx) });
  }

  function updateParam(target: "trend_filters" | "entry_triggers", idx: number, pk: string, rawVal: string) {
    if (!selected) return;
    const list = selected[target].map((c, i) => {
      if (i !== idx) return c;
      const numVal = Number(rawVal);
      return {
        ...c,
        params: {
          ...c.params,
          [pk]: rawVal !== "" && !Number.isNaN(numVal) && pk !== "side" ? numVal : rawVal,
        },
      };
    });
    setSelected({ ...selected, [target]: list });
  }

  async function handleAutoFill() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      const res = await apiFetch<{ strategy: StrategySpec; recommended_days: number; rationale: string[] }>(
        "/api/strategies/autofill",
        { method: "POST", body: JSON.stringify(selected) }
      );
      setSelected(res.strategy);
      setBanner(res.rationale[0] || `Auto-filled execution & risk criteria (${res.recommended_days}d recommended).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Auto-fill failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveVault(armInRadar?: boolean) {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      const parsedSyms = symbolsText
        .split(",")
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);
      const payload: StrategySpec = {
        ...selected,
        symbols: parsedSyms.length ? parsedSyms : ["BTCUSDT"],
        vault_meta: {
          ...(selected.vault_meta || { in_vault: true, active_in_radar: false, tags: [] }),
          in_vault: true,
          active_in_radar: armInRadar !== undefined ? armInRadar : Boolean(selected.vault_meta?.active_in_radar),
        },
      };
      const saved = await apiFetch<{ strategy: StrategySpec }>("/api/strategies", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (armInRadar !== undefined) {
        await apiFetch(`/api/strategies/${encodeURIComponent(saved.strategy.strategy_id)}/radar`, {
          method: "PATCH",
          body: JSON.stringify({ active_in_radar: armInRadar, symbols: payload.symbols }),
        });
      }
      await loadVault(saved.strategy.strategy_id);
      onVaultChanged?.();
      setBanner(
        armInRadar
          ? `Saved "${saved.strategy.name}" and ARMED it live on Trigger Radar!`
          : `Saved "${saved.strategy.name}" into your Strategy Vault.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleRadar(spec: StrategySpec, e: React.MouseEvent) {
    e.stopPropagation();
    const nextArmed = !spec.vault_meta?.active_in_radar;
    try {
      await apiFetch(`/api/strategies/${encodeURIComponent(spec.strategy_id)}/radar`, {
        method: "PATCH",
        body: JSON.stringify({ active_in_radar: nextArmed }),
      });
      await loadVault(selected?.strategy_id);
      onVaultChanged?.();
      setBanner(
        nextArmed
          ? `ARMED "${spec.name}" on Live Trigger Radar.`
          : `Disarmed "${spec.name}" from Trigger Radar.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Radar toggle failed");
    }
  }

  async function handleDelete(strategyId: string, e: React.MouseEvent) {
    e.stopPropagation();
    try {
      await apiFetch(`/api/strategies/${encodeURIComponent(strategyId)}`, { method: "DELETE" });
      await loadVault();
      onVaultChanged?.();
      setBanner("Removed strategy from Vault.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  const armedCount = strategies.filter((s) => s.vault_meta?.active_in_radar).length;

  return (
    <>
      <div className="page-header">
        <div>
          <h1>System Builder &amp; Verified Strategy Vault</h1>
          <p>
            Architect multi-stage causal trading systems, store high-EV strategies promoted from the Backtest Lab, and arm them in one click on the Live Trigger Radar.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button id="btn-new-system-draft" className="btn" onClick={createBlankReversalDraft}>
            <Plus size={13} /> New 4H Reversal Draft
          </button>
          <button id="btn-open-radar-from-vault" className="btn btn-primary" onClick={onOpenRadar}>
            <Radar size={13} /> Trigger Radar ({armedCount} Armed)
          </button>
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}
      {banner && (
        <div className="panel" style={{ padding: "10px 14px", borderLeft: "3px solid var(--bull)" }}>
          <CheckCircle2 size={13} className="text-bull" style={{ verticalAlign: "middle", marginRight: "6px" }} />
          <span>{banner}</span>
        </div>
      )}

      <div className="split-market">
        {/* Left: Strategy Vault Inventory */}
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">Strategy Vault ({strategies.length})</span>
            <span className="badge bull mono">{armedCount} ARMED</span>
          </div>
          <div style={{ maxHeight: "680px", overflowY: "auto" }}>
            {strategies.map((s) => {
              const isSelected = selected?.strategy_id === s.strategy_id;
              const isArmed = Boolean(s.vault_meta?.active_in_radar);
              const ev = s.vault_meta?.verified_ev_r;
              const grade = s.vault_meta?.verified_grade;
              return (
                <div
                  key={s.strategy_id}
                  id={`vault-card-${s.strategy_id}`}
                  className={`watchlist-item ${isSelected ? "selected" : ""}`}
                  style={{ flexDirection: "column", alignItems: "stretch", gap: "7px", padding: "11px 12px" }}
                  onClick={() => selectStrategy(s)}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "6px" }}>
                    <strong style={{ fontSize: "12.5px", lineHeight: 1.3 }}>{s.name}</strong>
                    {grade && (
                      <span className={`badge mono ${grade.startsWith("A") || grade === "B" ? "bull" : "amber"}`}>
                        {grade}
                      </span>
                    )}
                  </div>
                  <div style={{ display: "flex", gap: "5px", flexWrap: "wrap", alignItems: "center" }}>
                    <span className={`badge mono ${s.direction === "LONG" ? "bull" : s.direction === "SHORT" ? "bear" : "cyan"}`}>
                      {s.direction}
                    </span>
                    <span className="badge mono">{s.execution_timeframe}/{s.htf_timeframe}</span>
                    <span className="badge mono">{s.trigger_logic}</span>
                    {ev !== null && ev !== undefined && (
                      <span className={`mono ${ev >= 0 ? "text-bull" : "text-bear"}`} style={{ fontSize: "11px", fontWeight: 600 }}>
                        EV {fmtR(ev)} · {s.vault_meta?.verified_trades ?? 0}t
                      </span>
                    )}
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "6px" }}>
                    <button
                      className={`btn btn-sm ${isArmed ? "btn-bull" : ""}`}
                      onClick={(e) => handleToggleRadar(s, e)}
                    >
                      <Radar size={11} /> {isArmed ? "ARMED ON RADAR" : "Arm on Radar"}
                    </button>
                    <div style={{ display: "flex", gap: "4px" }}>
                      <button
                        className="btn btn-sm"
                        title="Open in Backtest Lab"
                        onClick={(e) => {
                          e.stopPropagation();
                          onSendToBacktest(s);
                        }}
                      >
                        <FlaskConical size={11} /> Test
                      </button>
                      {strategies.length > 1 && (
                        <button
                          className="btn btn-sm btn-bear"
                          title="Delete strategy"
                          onClick={(e) => handleDelete(s.strategy_id, e)}
                        >
                          <Trash2 size={11} />
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Right: Visual Multi-Stage System Architect */}
        {selected && (
          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <ShieldCheck size={13} /> Visual System Architect
              </span>
              <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                <button className="btn btn-sm" onClick={duplicateSelected}>
                  <Copy size={11} /> Fork
                </button>
                <button className="btn btn-sm" onClick={handleAutoFill} disabled={busy}>
                  <Wand2 size={11} /> Auto-Fill Risk
                </button>
                <button
                  id="btn-send-to-backtest"
                  className="btn btn-sm"
                  onClick={() => onSendToBacktest(selected)}
                >
                  <FlaskConical size={11} /> Backtest This System
                </button>
                <button
                  id="btn-save-vault"
                  className="btn btn-sm btn-primary"
                  onClick={() => handleSaveVault()}
                  disabled={busy}
                >
                  <Save size={11} /> Save Vault
                </button>
                <button
                  id="btn-save-and-arm"
                  className="btn btn-sm btn-bull"
                  onClick={() => handleSaveVault(true)}
                  disabled={busy}
                >
                  <Radar size={11} /> Save &amp; Arm Radar
                </button>
              </div>
            </div>

            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
              {/* System Identity & Core Parameters */}
              <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1fr", gap: "8px" }}>
                <div className="field-group">
                  <label className="field-label">System Name</label>
                  <input
                    className="input"
                    value={selected.name}
                    onChange={(e) => setSelected({ ...selected, name: e.target.value })}
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">Direction</label>
                  <select
                    className="select mono"
                    value={selected.direction}
                    onChange={(e) => setSelected({ ...selected, direction: e.target.value as Direction })}
                  >
                    <option value="BOTH">BOTH (Long + Short)</option>
                    <option value="LONG">LONG Only</option>
                    <option value="SHORT">SHORT Only</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">Execution TF</label>
                  <select
                    className="select mono"
                    value={selected.execution_timeframe}
                    onChange={(e) => setSelected({ ...selected, execution_timeframe: e.target.value as Timeframe })}
                  >
                    {(["5m", "15m", "30m", "1h", "2h", "4h", "1d"] as Timeframe[]).map((tf) => (
                      <option key={tf} value={tf}>{tf}</option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">HTF Context</label>
                  <select
                    className="select mono"
                    value={selected.htf_timeframe}
                    onChange={(e) => setSelected({ ...selected, htf_timeframe: e.target.value as Timeframe })}
                  >
                    {(["1h", "4h", "1d"] as Timeframe[]).map((tf) => (
                      <option key={tf} value={tf}>{tf}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr", gap: "8px" }}>
                <div className="field-group">
                  <label className="field-label">Watched Pairs (CSV for Radar)</label>
                  <input className="input mono" value={symbolsText} onChange={(e) => setSymbolsText(e.target.value)} />
                </div>
                <div className="field-group">
                  <label className="field-label">Trigger Execution Logic</label>
                  <select
                    className="select mono"
                    value={selected.trigger_logic}
                    onChange={(e) =>
                      setSelected({
                        ...selected,
                        trigger_logic: e.target.value as "AND" | "OR" | "SEQUENCE",
                      })
                    }
                  >
                    <option value="SEQUENCE">SEQUENCE (Ordered Stages)</option>
                    <option value="AND">AND (Same Candle)</option>
                    <option value="OR">OR (Any Trigger)</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label">Stage Window (Bars)</label>
                  <input
                    type="number"
                    min={2}
                    max={96}
                    className="input mono"
                    value={selected.sequence_window_bars ?? 12}
                    onChange={(e) =>
                      setSelected({ ...selected, sequence_window_bars: Math.max(2, Number(e.target.value) || 12) })
                    }
                  />
                </div>
              </div>

              {/* Visual Sequential Entry Pipeline */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px", flexWrap: "wrap", gap: "6px" }}>
                  <span className="field-label">
                    {selected.trigger_logic === "SEQUENCE"
                      ? `Causal Multi-Stage Trigger Pipeline (${selected.entry_triggers.length} Stages)`
                      : `Entry Activation Triggers (${selected.entry_triggers.length})`}
                  </span>
                  <div style={{ display: "flex", gap: "6px" }}>
                    <select
                      className="select"
                      style={{ width: "auto", fontSize: "11px", padding: "3px 6px" }}
                      value={newStageKind}
                      onChange={(e) => setNewStageKind(e.target.value)}
                    >
                      {BUILDER_CONDITIONS.map((c) => (
                        <option key={c.kind} value={c.kind}>{c.label}</option>
                      ))}
                    </select>
                    <button className="btn btn-sm" onClick={() => addCondition("entry_triggers", newStageKind)}>
                      <Plus size={11} /> Add Stage
                    </button>
                  </div>
                </div>

                <div className="stage-pipeline">
                  {selected.entry_triggers.map((cond, idx) => (
                    <div key={idx}>
                      <div className="stage-node">
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                            <span className="badge amber mono">
                              {selected.trigger_logic === "SEQUENCE" ? `STAGE ${idx + 1}` : `TRIGGER ${idx + 1}`}
                            </span>
                            <strong className="mono" style={{ fontSize: "12px" }}>{cond.kind}</strong>
                            <span className="text-muted mono" style={{ fontSize: "11px" }}>({cond.timeframe})</span>
                          </div>
                          <div style={{ display: "flex", gap: "4px" }}>
                            <button className="btn btn-sm" disabled={idx === 0} onClick={() => moveStage(idx, -1)}>
                              <ArrowUp size={11} />
                            </button>
                            <button
                              className="btn btn-sm"
                              disabled={idx === selected.entry_triggers.length - 1}
                              onClick={() => moveStage(idx, 1)}
                            >
                              <ArrowDown size={11} />
                            </button>
                            <button className="btn btn-sm btn-bear" onClick={() => removeCondition("entry_triggers", idx)}>
                              <Trash2 size={11} />
                            </button>
                          </div>
                        </div>
                        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                          {Object.entries(cond.params).map(([pk, pv]) => (
                            <label key={pk} className="mono" style={{ display: "inline-flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                              <span className="text-muted">{pk}:</span>
                              <input
                                className="input mono"
                                style={{ width: "68px", padding: "2px 6px", fontSize: "11px" }}
                                value={String(pv)}
                                onChange={(e) => updateParam("entry_triggers", idx, pk, e.target.value)}
                              />
                            </label>
                          ))}
                        </div>
                      </div>
                      {selected.trigger_logic === "SEQUENCE" && idx < selected.entry_triggers.length - 1 && (
                        <div className="stage-connector mono">
                          ↓ THEN within {selected.sequence_window_bars ?? 12} causal {selected.execution_timeframe} bars
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Optional Regime / News Filters */}
              <div style={{ paddingTop: "8px", borderTop: "1px solid var(--border-subtle)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px", flexWrap: "wrap", gap: "6px" }}>
                  <span className="field-label">Optional Regime &amp; Macro Blackout Filters ({selected.trend_filters.length})</span>
                  <div style={{ display: "flex", gap: "6px" }}>
                    <select
                      className="select"
                      style={{ width: "auto", fontSize: "11px", padding: "3px 6px" }}
                      value={newFilterKind}
                      onChange={(e) => setNewFilterKind(e.target.value)}
                    >
                      {BUILDER_CONDITIONS.map((c) => (
                        <option key={c.kind} value={c.kind}>{c.label}</option>
                      ))}
                    </select>
                    <button className="btn btn-sm" onClick={() => addCondition("trend_filters", newFilterKind)}>
                      <Plus size={11} /> Add Filter
                    </button>
                  </div>
                </div>
                {selected.trend_filters.length === 0 ? (
                  <div className="text-muted" style={{ fontSize: "11.5px" }}>
                    No blocking trend filters (ideal for bidirectional reversals). Add ForexFactory Red-Folder Blackout or Session Window if desired.
                  </div>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                    {selected.trend_filters.map((cond, idx) => (
                      <div key={idx} className="hw-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px", padding: "7px 10px" }}>
                        <span className="badge cyan mono">{cond.kind}</span>
                        <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                          {Object.entries(cond.params).map(([pk, pv]) => (
                            <label key={pk} className="mono" style={{ display: "inline-flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                              <span className="text-muted">{pk}:</span>
                              <input
                                className="input mono"
                                style={{ width: "62px", padding: "2px 5px", fontSize: "11px" }}
                                value={String(pv)}
                                onChange={(e) => updateParam("trend_filters", idx, pk, e.target.value)}
                              />
                            </label>
                          ))}
                          <button className="btn btn-sm btn-bear" onClick={() => removeCondition("trend_filters", idx)}>
                            <Trash2 size={11} />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Risk Summary Strip */}
              <div className="hw-card mono" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "8px", fontSize: "11.5px", padding: "9px 12px" }}>
                <span><Sparkles size={11} style={{ verticalAlign: "middle" }} /> Archetype: <strong>{selected.strategy_archetype || "CUSTOM"}</strong></span>
                <span>SL: <strong>{selected.risk_model.stop_loss_type} ({selected.risk_model.stop_loss_value})</strong></span>
                <span>TP: <strong>{selected.risk_model.take_profit_rr.join("/")}R</strong></span>
                <span>Trail: <strong>{selected.risk_model.trailing_stop_mode}</strong></span>
                <span>Cooldown: <strong>{selected.cooldown_bars} bars</strong></span>
              </div>
            </div>
          </section>
        )}
      </div>
    </>
  );
}
