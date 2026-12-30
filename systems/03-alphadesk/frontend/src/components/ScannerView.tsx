"use client";

import { useCallback, useEffect, useState } from "react";
import { Bell, CheckCircle2, Clock, Radar, Save, ShieldAlert } from "lucide-react";
import DirectionalRatioBar from "@/components/DirectionalRatioBar";
import SignalRelayPanel from "@/components/SignalRelayPanel";
import { apiFetch, fmtPrice, fmtR, fmtShortTime, fmtUsd } from "@/lib/api";
import type { RadarRow, SkipReason, StrategySpec, TradeSetupAlert, TraderProfile, TradeStatus } from "@/lib/types";

export default function ScannerView({
  onJournalChanged,
  vaultRevision = 0,
}: {
  onJournalChanged?: () => void;
  vaultRevision?: number;
}) {
  const [profile, setProfile] = useState<TraderProfile | null>(null);
  const [strategies, setStrategies] = useState<StrategySpec[]>([]);
  const [radar, setRadar] = useState<RadarRow[]>([]);
  const [alerts, setAlerts] = useState<TradeSetupAlert[]>([]);
  const [digestHeadline, setDigestHeadline] = useState<string>("");
  const [scanning, setScanning] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [symbolsInput, setSymbolsInput] = useState("");

  const loadInitial = useCallback(async () => {
    try {
      const [prof, strats, journalRes] = await Promise.all([
        apiFetch<TraderProfile>("/api/profile"),
        apiFetch<{ strategies: StrategySpec[] }>("/api/strategies"),
        apiFetch<{ alerts: TradeSetupAlert[] }>("/api/journal/alerts"),
      ]);
      setProfile(prof);
      setSymbolsInput(prof.watched_symbols.join(", "));
      setStrategies(strats.strategies);
      setAlerts(journalRes.alerts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load scanner profile");
    }
  }, []);

  useEffect(() => {
    loadInitial();
  }, [loadInitial, vaultRevision]);

  async function handleSaveProfile() {
    if (!profile) return;
    setSavingProfile(true);
    setError(null);
    try {
      const parsedSymbols = symbolsInput
        .split(",")
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);
      const updated = await apiFetch<TraderProfile>("/api/profile", {
        method: "PUT",
        body: JSON.stringify({ ...profile, watched_symbols: parsedSymbols.length ? parsedSymbols : ["BTCUSDT"] }),
      });
      setProfile(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile");
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleScanNow() {
    setScanning(true);
    setError(null);
    try {
      const res = await apiFetch<{
        radar: RadarRow[];
        new_alerts_created: number;
        active_alerts: TradeSetupAlert[];
        macro_warning?: string | null;
      }>("/api/scanner/scan?lookback_bars=180", { method: "POST" });
      setRadar(res.radar);
      setAlerts(res.active_alerts);
      const triggered = res.radar.filter((r) => r.readiness === "TRIGGERED").length;
      const armed = res.radar.filter((r) => r.readiness === "ARMED_WATCH").length;
      setDigestHeadline(
        `Scanned ${res.radar.length} pair/strategy tracks: ${triggered} live trigger(s), ${armed} armed near HTF key structure, ${res.new_alerts_created} new setup(s) logged.` +
          (res.macro_warning ? ` | ${res.macro_warning}` : "")
      );
      onJournalChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setScanning(false);
    }
  }

  async function handleQuickLog(alertId: string, status: TradeStatus, skipReason?: SkipReason) {
    try {
      const res = await apiFetch<{ alert: TradeSetupAlert }>(`/api/journal/alerts/${alertId}`, {
        method: "PATCH",
        body: JSON.stringify({ status, skip_reason: skipReason || null }),
      });
      setAlerts((prev) => prev.map((a) => (a.alert_id === alertId ? res.alert : a)));
      onJournalChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update alert status");
    }
  }

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Recommended Trades &amp; Live Trigger Radar</h1>
          <p>
            Configure your intraday trading profile, monitor live proximity to 12/21 EMA + 4H key-level activation triggers, and log Taken, Missed, or Skipped trades in one click.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px" }}>
          <button id="btn-run-live-scan" className="btn btn-primary" onClick={handleScanNow} disabled={scanning}>
            <Radar size={14} /> {scanning ? "Scanning Markets..." : "Scan Setups & Daily Digest"}
          </button>
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}
      {digestHeadline && (
        <div className="panel" style={{ padding: "10px 14px", borderLeft: "3px solid var(--accent-primary)" }}>
          <strong style={{ fontSize: "12px", textTransform: "uppercase", letterSpacing: "0.05em" }} className="text-cyan">
            Daily Setup Digest ·{" "}
          </strong>
          <span>{digestHeadline}</span>
        </div>
      )}

      {/* Trader Profile Configurator */}
      {profile && (
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">Trader Profile &amp; Position-Sizing Parameters</span>
            <button id="btn-save-profile" className="btn btn-sm" onClick={handleSaveProfile} disabled={savingProfile}>
              <Save size={12} /> {savingProfile ? "Saving..." : "Save Profile"}
            </button>
          </div>
          <div
            className="panel-body"
            style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(165px, 1fr))", gap: "10px" }}
          >
            <div className="field-group">
              <label className="field-label" htmlFor="prof-style">Style</label>
              <select
                id="prof-style"
                className="select"
                value={profile.trading_style}
                onChange={(e) => setProfile({ ...profile, trading_style: e.target.value as TraderProfile["trading_style"] })}
              >
                <option value="SCALP">Scalp (5m / 15m)</option>
                <option value="INTRADAY">Intraday (30m / 4h)</option>
                <option value="SWING">Swing (4h / 1d)</option>
              </select>
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-symbols">Watched Pairs (CSV)</label>
              <input
                id="prof-symbols"
                className="input mono"
                value={symbolsInput}
                onChange={(e) => setSymbolsInput(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-equity">Account Equity ($)</label>
              <input
                id="prof-equity"
                type="number"
                className="input mono"
                value={profile.account_equity_usd}
                onChange={(e) => setProfile({ ...profile, account_equity_usd: Number(e.target.value) })}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-risk">Risk Per Trade (%)</label>
              <input
                id="prof-risk"
                type="number"
                step="0.25"
                className="input mono"
                value={profile.risk_per_trade_pct}
                onChange={(e) => setProfile({ ...profile, risk_per_trade_pct: Number(e.target.value) })}
              />
            </div>
            <div className="field-group" style={{ gridColumn: "span 2" }}>
              <label className="field-label">Armed Vaulted Strategies ({profile.active_strategy_ids.length} Active)</label>
              <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", paddingTop: "4px" }}>
                {strategies.map((s) => {
                  const armed = profile.active_strategy_ids.includes(s.strategy_id) || Boolean(s.vault_meta?.active_in_radar);
                  return (
                    <button
                      key={s.strategy_id}
                      type="button"
                      className={`btn btn-sm mono ${armed ? "btn-bull" : ""}`}
                      onClick={async () => {
                        await apiFetch(`/api/strategies/${encodeURIComponent(s.strategy_id)}/radar`, {
                          method: "PATCH",
                          body: JSON.stringify({ active_in_radar: !armed }),
                        });
                        await loadInitial();
                      }}
                    >
                      {armed ? "● " : "○ "}
                      {s.name.slice(0, 32)} ({s.execution_timeframe} · {s.direction})
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Live Trigger Readiness Radar */}
      {radar.length > 0 && (
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">Live Activation Trigger Readiness ({radar.length})</span>
          </div>
          <div
            className="panel-body"
            style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "12px" }}
          >
            {radar.map((row) => (
              <div key={`${row.symbol}-${row.strategy_id}`} className="hw-card" style={{ padding: "12px", display: "flex", flexDirection: "column", gap: "8px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
                  <div>
                    <strong className="mono" style={{ fontSize: "14px" }}>{row.symbol}</strong>
                    <span className="text-muted mono" style={{ marginLeft: "6px", fontSize: "11.5px" }}>
                      {row.timeframe}/{row.htf_timeframe} · {row.direction}
                    </span>
                  </div>
                  <div style={{ display: "flex", gap: "4px", alignItems: "center" }}>
                    {row.stage_badge && <span className="badge cyan mono">{row.stage_badge}</span>}
                    <span
                      className={`badge ${
                        row.readiness === "TRIGGERED" ? "bull" : row.readiness === "ARMED_WATCH" ? "amber" : ""
                      }`}
                    >
                      {row.readiness}
                    </span>
                  </div>
                </div>
                <div className="text-muted" style={{ fontSize: "11px" }}>{row.strategy_name}</div>
                <div className="mono" style={{ fontSize: "12px", display: "flex", justifyContent: "space-between" }}>
                  <span>Price {fmtPrice(row.last_price)}</span>
                  <span className={row.backtest_ev_r >= 0 ? "text-bull" : "text-bear"}>
                    Rolling EV {fmtR(row.backtest_ev_r)} {row.backtest_trades !== undefined ? `(${row.backtest_trades}t)` : ""}
                  </span>
                </div>
                {row.long_ratio_pct !== undefined && row.short_ratio_pct !== undefined && (
                  <DirectionalRatioBar
                    longValue={row.long_ratio_pct}
                    shortValue={row.short_ratio_pct}
                    convictionPct={row.conviction_pct}
                    compact
                  />
                )}
                <div style={{ display: "flex", flexDirection: "column", gap: "5px", fontSize: "11.5px" }}>
                  {row.checklist.map((chk, idx) => (
                    <div key={idx} style={{ display: "flex", alignItems: "flex-start", gap: "6px" }}>
                      {chk.met ? (
                        <CheckCircle2 size={13} className="text-bull" style={{ flexShrink: 0, marginTop: "2px" }} />
                      ) : (
                        <Clock size={13} className="text-muted" style={{ flexShrink: 0, marginTop: "2px" }} />
                      )}
                      <div>
                        <div style={{ color: chk.met ? "var(--text-primary)" : "var(--text-secondary)" }}>{chk.label}</div>
                        <div className="text-muted mono" style={{ fontSize: "11px" }}>{chk.detail}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Triggered / Recommended Trade Alerts Feed */}
      <section className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <Bell size={13} /> Recommended Trade Setups &amp; Execution Queue ({alerts.length})
          </span>
          <span className="badge mono">
            <ShieldAlert size={11} /> Alert Co-Pilot Only (Live Auto-Order Disabled)
          </span>
        </div>

        {alerts.length === 0 ? (
          <div className="panel-body" style={{ textAlign: "center", padding: "36px", color: "var(--text-secondary)" }}>
            Click <strong>Scan Setups &amp; Daily Digest</strong> above to scan live and recent candles for strategy activations matching your profile.
          </div>
        ) : (
          <div className="panel-body" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(340px, 1fr))", gap: "12px" }}>
            {alerts.slice(0, 12).map((a) => (
              <div key={a.alert_id} className="hw-card" style={{ padding: "12px", display: "flex", flexDirection: "column", gap: "8px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px" }}>
                  <div>
                    <strong className="mono" style={{ fontSize: "14px" }}>{a.symbol}</strong>{" "}
                    <span className={`badge ${a.direction === "LONG" ? "bull" : "bear"}`}>{a.direction}</span>{" "}
                    <span className="badge mono">{a.timeframe}/{a.htf_timeframe}</span>
                  </div>
                  <span
                    className={`badge ${
                      a.status === "TAKEN" || a.status === "CLOSED_WIN"
                        ? "bull"
                        : a.status === "MISSED_TRADE"
                        ? "amber"
                        : a.status === "DIDNT_TAKE"
                        ? "cyan"
                        : ""
                    }`}
                  >
                    {a.status}
                  </span>
                </div>

                <div className="text-muted mono" style={{ fontSize: "11px" }}>
                  {a.strategy_name} · {fmtShortTime(a.candle_time_ms)}
                </div>

                <div
                  className="mono"
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 1fr",
                    gap: "6px",
                    padding: "8px",
                    background: "var(--bg-surface)",
                    borderRadius: "var(--radius-sm)",
                    border: "1px solid var(--border-subtle)",
                    fontSize: "12px",
                  }}
                >
                  <div>Entry: <strong>{fmtPrice(a.entry_price)}</strong></div>
                  <div className="text-bear">SL: <strong>{fmtPrice(a.stop_loss)}</strong></div>
                  <div className="text-bull">TP1: <strong>{fmtPrice(a.take_profits[0])}</strong></div>
                  <div className="text-bull">TP2/3: <strong>{fmtPrice(a.take_profits[1])}</strong></div>
                  <div>Size: <strong>{a.recommended_position_units.toFixed(4)}</strong></div>
                  <div>Notional: <strong>{fmtUsd(a.recommended_notional_usd)}</strong></div>
                  <div>ML Conf: <strong>{(a.ml_confidence * 100).toFixed(0)}%</strong></div>
                  <div>
                    Shadow:{" "}
                    <strong className={(a.shadow_outcome_r ?? 0) >= 0 ? "text-bull" : "text-bear"}>
                      {fmtR(a.shadow_outcome_r)} ({a.shadow_status})
                    </strong>
                  </div>
                </div>

                <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                  <button
                    id={`btn-take-${a.alert_id}`}
                    className="btn btn-sm btn-bull"
                    onClick={() => handleQuickLog(a.alert_id, "TAKEN")}
                  >
                    Took Trade
                  </button>
                  <button
                    id={`btn-missed-${a.alert_id}`}
                    className="btn btn-sm btn-amber"
                    onClick={() => handleQuickLog(a.alert_id, "MISSED_TRADE", "away_from_desk")}
                  >
                    Missed Trade
                  </button>
                  <button
                    id={`btn-skip-${a.alert_id}`}
                    className="btn btn-sm"
                    onClick={() => handleQuickLog(a.alert_id, "DIDNT_TAKE", "hesitated")}
                  >
                    Didn&apos;t Take
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <SignalRelayPanel />
    </>
  );
}
