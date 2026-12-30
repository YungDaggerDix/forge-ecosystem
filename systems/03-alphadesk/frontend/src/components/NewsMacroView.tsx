"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Brain,
  CalendarClock,
  Clock,
  Download,
  ExternalLink,
  Newspaper,
  PlusCircle,
  RefreshCw,
  ShieldCheck,
  Target,
} from "lucide-react";
import { apiFetch, fmtPct, fmtPrice, fmtR, fmtShortTime, fmtUsd } from "@/lib/api";
import type {
  CryptoNewsItem,
  Direction,
  MacroPulseEvent,
  MacroReactionRow,
  MacroSessionRow,
  Timeframe,
  TradeOutcomeEstimate,
} from "@/lib/types";

type MacroTz = "Africa/Johannesburg" | "UTC" | "America/New_York";

const TZ_LABELS: Record<MacroTz, string> = {
  "Africa/Johannesburg": "SAST (UTC+2)",
  UTC: "UTC",
  "America/New_York": "NY (ET)",
};

interface NewsMacroViewProps {
  defaultSymbol: string;
  onAskAIWithPrompt?: (prompt: string) => void;
  onLoggedManualTrade?: () => void;
}

export default function NewsMacroView({
  defaultSymbol,
  onAskAIWithPrompt,
  onLoggedManualTrade,
}: NewsMacroViewProps) {
  const [events, setEvents] = useState<MacroPulseEvent[]>([]);
  const [sessions, setSessions] = useState<MacroSessionRow[]>([]);
  const [reactionRows, setReactionRows] = useState<MacroReactionRow[]>([]);
  const [macroSource, setMacroSource] = useState<string>("MacroPulse");
  const [tz, setTz] = useState<MacroTz>("Africa/Johannesburg");
  const [news, setNews] = useState<CryptoNewsItem[]>([]);
  const [aggBias, setAggBias] = useState<string>("NEUTRAL");
  const [aggScore, setAggScore] = useState<number>(0);

  const [impactFilter, setImpactFilter] = useState("ALL");
  const [countryFilter, setCountryFilter] = useState("ALL");
  const [assetFilter, setAssetFilter] = useState("ALL");
  const [loadingFeeds, setLoadingFeeds] = useState(false);

  // Manual Entered / Upcoming Trade Estimator Form
  const [symbol, setSymbol] = useState(defaultSymbol || "BTCUSDT");
  const [timeframe, setTimeframe] = useState<Timeframe>("30m");
  const [direction, setDirection] = useState<Direction>("LONG");
  const [tradeState, setTradeState] = useState<"ENTERED_ACTIVE" | "UPCOMING">("ENTERED_ACTIVE");
  const [entryPrice, setEntryPrice] = useState<string>("48850");
  const [stopLoss, setStopLoss] = useState<string>("48100");
  const [tp1, setTp1] = useState<string>("49975");
  const [tp2, setTp2] = useState<string>("50725");
  const [tp3, setTp3] = useState<string>("51500");
  const [equity, setEquity] = useState<number>(10000);
  const [riskPct, setRiskPct] = useState<number>(1.0);
  const [holdHours, setHoldHours] = useState<number>(24);

  const [estimating, setEstimating] = useState(false);
  const [loggingTrade, setLoggingTrade] = useState(false);
  const [loggedBanner, setLoggedBanner] = useState<string | null>(null);
  const [estimate, setEstimate] = useState<TradeOutcomeEstimate | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("macropulse_tz") as MacroTz | null;
      if (saved && saved in TZ_LABELS) setTz(saved);
    } catch {
      // ignore
    }
  }, []);

  const changeTz = (next: MacroTz) => {
    setTz(next);
    try {
      localStorage.setItem("macropulse_tz", next);
    } catch {
      // ignore
    }
  };

  const fmtInZone = (tsMs: number) =>
    new Intl.DateTimeFormat("en-GB", {
      timeZone: tz,
      weekday: "short",
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(new Date(tsMs));

  const loadFeeds = useCallback(
    async (refresh = false) => {
      setLoadingFeeds(true);
      setError(null);
      try {
        const [cal, rx, wire] = await Promise.all([
          apiFetch<{ events: MacroPulseEvent[]; source: string; sessions: MacroSessionRow[] }>(
            `/api/macropulse/calendar?impact=${impactFilter}&currency=${countryFilter}&refresh=${refresh}`
          ),
          apiFetch<{ rows: MacroReactionRow[] }>(`/api/macropulse/reaction-matrix?symbol=${symbol.toUpperCase()}&days=365`),
          apiFetch<{ items: CryptoNewsItem[]; aggregate_sentiment: string; aggregate_score: number }>(
            `/api/news/crypto-feed?asset=${assetFilter}&limit=30&refresh=${refresh}`
          ),
        ]);
        setEvents(cal.events);
        setMacroSource(cal.source);
        setSessions(cal.sessions || []);
        setReactionRows(rx.rows || []);
        setNews(wire.items);
        setAggBias(wire.aggregate_sentiment);
        setAggScore(wire.aggregate_score);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to sync MacroPulse / Crypto news feeds");
      } finally {
        setLoadingFeeds(false);
      }
    },
    [impactFilter, countryFilter, assetFilter, symbol]
  );

  useEffect(() => {
    loadFeeds(false);
  }, [loadFeeds]);

  async function handlePrefillLivePrice() {
    try {
      const w = await apiFetch<{ items: { symbol: string; last_price: number | null }[] }>("/api/watchlist");
      const found = w.items.find((i) => i.symbol === symbol.toUpperCase());
      if (found?.last_price) {
        const p = found.last_price;
        const dist = p * 0.014;
        setEntryPrice(p.toFixed(p >= 100 ? 2 : 4));
        if (direction === "LONG") {
          setStopLoss((p - dist).toFixed(p >= 100 ? 2 : 4));
          setTp1((p + dist * 1.5).toFixed(p >= 100 ? 2 : 4));
          setTp2((p + dist * 2.5).toFixed(p >= 100 ? 2 : 4));
          setTp3((p + dist * 3.5).toFixed(p >= 100 ? 2 : 4));
        } else {
          setStopLoss((p + dist).toFixed(p >= 100 ? 2 : 4));
          setTp1((p - dist * 1.5).toFixed(p >= 100 ? 2 : 4));
          setTp2((p - dist * 2.5).toFixed(p >= 100 ? 2 : 4));
          setTp3((p - dist * 3.5).toFixed(p >= 100 ? 2 : 4));
        }
      }
    } catch {
      // ignore
    }
  }

  async function handleEstimate(e: React.FormEvent) {
    e.preventDefault();
    setEstimating(true);
    setError(null);
    setLoggedBanner(null);
    try {
      const tps = [Number(tp1), Number(tp2), Number(tp3)].filter((n) => Number.isFinite(n) && n > 0);
      const res = await apiFetch<TradeOutcomeEstimate>("/api/news/estimate-trade", {
        method: "POST",
        body: JSON.stringify({
          symbol: symbol.toUpperCase(),
          timeframe,
          direction,
          entry_price: Number(entryPrice),
          stop_loss: Number(stopLoss),
          take_profits: tps,
          account_equity_usd: equity,
          risk_per_trade_pct: riskPct,
          hold_horizon_hours: holdHours,
          trade_state: tradeState,
        }),
      });
      setEstimate(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Trade outcome estimation failed");
    } finally {
      setEstimating(false);
    }
  }

  async function handleLogManualTrade() {
    setLoggingTrade(true);
    setError(null);
    try {
      const tps = [Number(tp1), Number(tp2), Number(tp3)].filter((n) => Number.isFinite(n) && n > 0);
      await apiFetch("/api/journal/manual-trade", {
        method: "POST",
        body: JSON.stringify({
          symbol: symbol.toUpperCase(),
          timeframe,
          htf_timeframe: "4h",
          direction,
          entry_price: Number(entryPrice),
          stop_loss: Number(stopLoss),
          take_profits: tps,
          account_equity_usd: equity,
          risk_per_trade_pct: riskPct,
          strategy_name: `Manual ${tradeState === "ENTERED_ACTIVE" ? "Entered" : "Planned"} Trade`,
          notes: estimate?.ai_executive_brief || "Logged from Macro & Trade Outcome Estimator",
        }),
      });
      setLoggedBanner(`Logged ${symbol.toUpperCase()} ${direction} trade into your Accountability Journal for live tracking.`);
      onLoggedManualTrade?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to log manual trade");
    } finally {
      setLoggingTrade(false);
    }
  }

  const fmtCountdown = (mins: number) => {
    if (mins < -60) return `${Math.abs(Math.round(mins / 60))}h ago`;
    if (mins < 0) return `${Math.abs(mins)}m ago`;
    if (mins < 60) return `in ${mins}m`;
    const h = Math.floor(mins / 60);
    const d = Math.floor(h / 24);
    if (d >= 1) return `in ${d}d ${h % 24}h`;
    return `in ${h}h ${mins % 60}m`;
  };

  return (
    <>
      <div className="page-header">
        <div>
          <h1>ForexFactory Macro Radar, Crypto News Wire &amp; Trade Outcome Estimator</h1>
          <p>
            Live free ForexFactory economic calendar, Federal Reserve &amp; crypto RSS feeds wired directly into stop-sweep vulnerability scoring and 3-scenario outcome projections for entered or upcoming trades.
          </p>
        </div>
        <button id="btn-refresh-macro" className="btn" onClick={() => loadFeeds(true)} disabled={loadingFeeds}>
          <RefreshCw size={13} /> {loadingFeeds ? "Syncing Wires..." : "Sync ForexFactory & News"}
        </button>
      </div>

      {error && <div className="alert-banner">{error}</div>}
      {loggedBanner && (
        <div className="panel" style={{ padding: "10px 14px", borderLeft: "3px solid var(--bull)" }}>
          <ShieldCheck size={14} className="text-bull" style={{ verticalAlign: "middle", marginRight: "6px" }} />
          {loggedBanner}
        </div>
      )}

      {/* Top Panel: Entered / Upcoming Trade News Outcome Estimator */}
      <section className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <Target size={14} /> Entered / Upcoming Trade Outcome &amp; Event-Sweep Estimator
          </span>
          <div style={{ display: "flex", gap: "6px" }}>
            <button id="btn-prefill-live" className="btn btn-sm" type="button" onClick={handlePrefillLivePrice}>
              Sync Live Price Levels
            </button>
          </div>
        </div>

        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <form onSubmit={handleEstimate} style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(128px, 1fr))", gap: "8px" }}>
              <div className="field-group">
                <label className="field-label" htmlFor="est-symbol">Pair</label>
                <input id="est-symbol" className="input mono" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-dir">Direction</label>
                <select id="est-dir" className="select mono" value={direction} onChange={(e) => setDirection(e.target.value as Direction)}>
                  <option value="LONG">LONG</option>
                  <option value="SHORT">SHORT</option>
                </select>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-state">Trade State</label>
                <select
                  id="est-state"
                  className="select"
                  value={tradeState}
                  onChange={(e) => setTradeState(e.target.value as "ENTERED_ACTIVE" | "UPCOMING")}
                >
                  <option value="ENTERED_ACTIVE">Entered / Open</option>
                  <option value="UPCOMING">Upcoming Plan</option>
                </select>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-tf">Timeframe</label>
                <select id="est-tf" className="select mono" value={timeframe} onChange={(e) => setTimeframe(e.target.value as Timeframe)}>
                  <option value="15m">15m</option>
                  <option value="30m">30m</option>
                  <option value="1h">1h</option>
                  <option value="4h">4h</option>
                </select>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-entry">Entry Price</label>
                <input id="est-entry" type="number" step="any" className="input mono" value={entryPrice} onChange={(e) => setEntryPrice(e.target.value)} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-sl">Stop Loss</label>
                <input id="est-sl" type="number" step="any" className="input mono" value={stopLoss} onChange={(e) => setStopLoss(e.target.value)} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-tp1">TP1</label>
                <input id="est-tp1" type="number" step="any" className="input mono" value={tp1} onChange={(e) => setTp1(e.target.value)} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-tp2">TP2</label>
                <input id="est-tp2" type="number" step="any" className="input mono" value={tp2} onChange={(e) => setTp2(e.target.value)} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-tp3">TP3</label>
                <input id="est-tp3" type="number" step="any" className="input mono" value={tp3} onChange={(e) => setTp3(e.target.value)} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-eq">Equity ($)</label>
                <input id="est-eq" type="number" className="input mono" value={equity} onChange={(e) => setEquity(Number(e.target.value))} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-risk">Risk (%)</label>
                <input id="est-risk" type="number" step="0.25" className="input mono" value={riskPct} onChange={(e) => setRiskPct(Number(e.target.value))} />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="est-horizon">Hold Window (h)</label>
                <input id="est-horizon" type="number" min={1} max={168} className="input mono" value={holdHours} onChange={(e) => setHoldHours(Number(e.target.value))} />
              </div>
            </div>

            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
              <button id="btn-run-trade-estimate" className="btn btn-primary" type="submit" disabled={estimating}>
                <Target size={13} /> {estimating ? "Simulating Macro Scenarios..." : "Estimate News & Volatility Outcome"}
              </button>
              <button
                id="btn-log-manual-trade"
                className="btn btn-bull"
                type="button"
                onClick={handleLogManualTrade}
                disabled={loggingTrade}
              >
                <PlusCircle size={13} /> {loggingTrade ? "Logging..." : "Log Entered Trade to Journal"}
              </button>
              {estimate && onAskAIWithPrompt && (
                <button
                  className="btn"
                  type="button"
                  onClick={() =>
                    onAskAIWithPrompt(
                      `Audit my ${estimate.trade_state} ${estimate.symbol} ${estimate.direction} trade (Entry $${estimate.entry_price}, SL $${estimate.stop_loss}, TP1 $${estimate.take_profits[0]}). Stop-sweep risk is ${estimate.stop_sweep_risk} (${estimate.stop_sweep_probability_pct}%). How should I manage risk around upcoming ForexFactory catalysts?`
                    )
                  }
                >
                  <Brain size={13} /> Deep-Dive in AI Consultant
                </button>
              )}
            </div>
          </form>

          {estimate && (
            <div style={{ display: "flex", flexDirection: "column", gap: "12px", paddingTop: "10px", borderTop: "1px solid var(--border-subtle)" }}>
              <div className="hw-card" style={{ borderLeft: "2px solid var(--metal-accent-strong)", color: "var(--text-primary)" }}>
                {estimate.ai_executive_brief}
              </div>

              <div className="kpi-strip">
                <div className="kpi-tile">
                  <div className="kpi-label">Stop-Sweep Risk</div>
                  <div
                    id="estimate-sweep-risk"
                    className={`kpi-value mono ${
                      estimate.stop_sweep_risk === "EXTREME" || estimate.stop_sweep_risk === "HIGH"
                        ? "text-bear"
                        : estimate.stop_sweep_risk === "MODERATE"
                        ? "text-amber"
                        : "text-bull"
                    }`}
                  >
                    {estimate.stop_sweep_risk} ({estimate.stop_sweep_probability_pct}%)
                  </div>
                  <div className="kpi-sub mono">
                    SL {estimate.distance_to_sl_pct}% vs Est. Wick {estimate.expected_event_wick_pct}%
                  </div>
                </div>
                <div className="kpi-tile">
                  <div className="kpi-label">Scenario-Weighted EV</div>
                  <div className={`kpi-value mono ${estimate.composite_expected_r >= 0 ? "text-bull" : "text-bear"}`}>
                    {fmtR(estimate.composite_expected_r)}
                  </div>
                  <div className="kpi-sub mono">Primary TP1 {estimate.primary_rr}R · Max Risk {fmtUsd(estimate.max_risk_usd)}</div>
                </div>
                <div className="kpi-tile">
                  <div className="kpi-label">Exact Position Size</div>
                  <div className="kpi-value mono">{estimate.position_units.toFixed(4)}</div>
                  <div className="kpi-sub mono">Notional {fmtUsd(estimate.notional_usd)} · Live {fmtPrice(estimate.live_price)}</div>
                </div>
                <div className="kpi-tile">
                  <div className="kpi-label">ML &amp; News Alignment</div>
                  <div className="kpi-value mono">{(estimate.ml_directional_confidence * 100).toFixed(1)}%</div>
                  <div className="kpi-sub mono">
                    Regime {estimate.regime} · Wire {estimate.macro_sentiment_bias} ({estimate.news_sentiment_score >= 0 ? "+" : ""}
                    {estimate.news_sentiment_score})
                  </div>
                </div>
              </div>

              {/* 3-Scenario Conditional Outcome Matrix */}
              <div className="data-table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Conditional Macro Scenario</th>
                      <th>Weight</th>
                      <th>Est. Move</th>
                      <th>Projected Price</th>
                      <th>Est. Outcome</th>
                      <th>Catalyst Trigger &amp; Recommended Risk Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {estimate.scenarios.map((s) => (
                      <tr key={s.scenario}>
                        <td><strong>{s.label}</strong></td>
                        <td className="mono">{s.probability_weight_pct}%</td>
                        <td className={`mono ${s.expected_move_pct >= 0 ? "text-bull" : "text-bear"}`}>{fmtPct(s.expected_move_pct)}</td>
                        <td className="mono">{fmtPrice(s.projected_price)}</td>
                        <td className={`mono ${s.estimated_r_outcome >= 0 ? "text-bull" : "text-bear"}`}>
                          {fmtR(s.estimated_r_outcome)} ({fmtUsd(s.estimated_pnl_usd)})
                        </td>
                        <td style={{ fontSize: "11.5px", color: "var(--text-secondary)" }}>
                          <div>{s.trigger_conditions}</div>
                          <div style={{ color: "var(--text-primary)", marginTop: "2px" }}>→ {s.recommended_action}</div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {estimate.risk_recommendations.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
                  {estimate.risk_recommendations.map((rec, i) => (
                    <div key={i} className="hw-card" style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                      <AlertTriangle size={13} className="text-amber" style={{ flexShrink: 0 }} />
                      <span>{rec}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {/* Global FX/Crypto Session Strip */}
      {sessions.length > 0 && (
        <div className="panel" style={{ padding: "8px 14px", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
          <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }} className="mono">
            <Clock size={13} className="text-secondary" />
            <span style={{ fontSize: "11px", color: "var(--text-secondary)" }}>GLOBAL SESSIONS:</span>
            {sessions.map((s) => (
              <span key={s.session} className={`badge ${s.is_open ? "bull" : ""}`}>
                {s.session} · {s.is_open ? "OPEN" : "CLOSED"}
              </span>
            ))}
          </div>
          <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
            <div className="seg-group" role="group" aria-label="MacroPulse Timezone">
              {(Object.keys(TZ_LABELS) as MacroTz[]).map((z) => (
                <button
                  key={z}
                  id={`btn-tz-${z.replace("/", "-")}`}
                  className={`seg-btn mono ${tz === z ? "active" : ""}`}
                  onClick={() => changeTz(z)}
                >
                  {TZ_LABELS[z]}
                </button>
              ))}
            </div>
            <a
              id="btn-download-macropulse-ics"
              href={`/api/macropulse/calendar.ics?impact=${impactFilter}`}
              className="btn btn-sm mono"
              style={{ textDecoration: "none" }}
            >
              <Download size={11} /> .ICS
            </a>
          </div>
        </div>
      )}

      {/* Bottom Split: MacroPulse Sovereign Calendar + Crypto/Fed RSS News Wire */}
      <div className="split-2col">
        {/* M1 MacroPulse Sovereign Economic Calendar */}
        <section className="panel">
          <div className="panel-header" style={{ flexWrap: "wrap", gap: "6px" }}>
            <span className="panel-title">
              <CalendarClock size={14} /> MacroPulse Calendar ({events.length}) · <span className="text-muted">{macroSource}</span>
            </span>
            <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
              <select
                aria-label="Filter impact"
                className="select mono"
                style={{ width: "auto", fontSize: "11px" }}
                value={impactFilter}
                onChange={(e) => setImpactFilter(e.target.value)}
              >
                <option value="ALL">Impact: ALL</option>
                <option value="HIGH">HIGH (RED)</option>
                <option value="MEDIUM">MEDIUM (ORG)</option>
                <option value="LOW">LOW (YLW)</option>
              </select>
              <select
                aria-label="Filter currency"
                className="select mono"
                style={{ width: "auto", fontSize: "11px" }}
                value={countryFilter}
                onChange={(e) => setCountryFilter(e.target.value)}
              >
                <option value="ALL">CCY: ALL</option>
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
                <option value="GBP">GBP</option>
                <option value="JPY">JPY</option>
              </select>
            </div>
          </div>

          <div className="data-table-wrap" style={{ maxHeight: "480px", overflowY: "auto" }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>When ({TZ_LABELS[tz].split(" ")[0]})</th>
                  <th>CCY</th>
                  <th>Folder</th>
                  <th>Event</th>
                  <th>Actual</th>
                  <th>Fcst / Prev</th>
                  <th>Surprise Z</th>
                </tr>
              </thead>
              <tbody className="mono">
                {events.map((ev) => (
                  <tr key={ev.event_id}>
                    <td style={{ whiteSpace: "nowrap" }}>
                      <div>{fmtInZone(ev.timestamp_ms)}</div>
                      <div className="text-muted" style={{ fontSize: "10.5px" }}>{fmtCountdown(ev.minutes_until)}</div>
                    </td>
                    <td><strong>{ev.country}</strong></td>
                    <td>
                      <span
                        className={`badge ${
                          ev.impact === "HIGH" ? "bear" : ev.impact === "MEDIUM" ? "amber" : ev.impact === "HOLIDAY" ? "" : "cyan"
                        }`}
                      >
                        {ev.impact}
                      </span>
                    </td>
                    <td style={{ fontFamily: "var(--font-sans), sans-serif", color: "var(--text-primary)" }}>
                      {ev.title}{" "}
                      {ev.inverse_indicator && (
                        <span className="badge mono" style={{ fontSize: "9.5px" }} title="Inverse indicator: lower print = bullish beat">
                          ↓GOOD
                        </span>
                      )}
                    </td>
                    <td
                      className={
                        ev.beat_miss === "BEAT" ? "text-bull" : ev.beat_miss === "MISS" ? "text-bear" : "text-secondary"
                      }
                      style={{ fontWeight: ev.actual ? 700 : 400 }}
                    >
                      {ev.actual || "—"}{" "}
                      {ev.beat_miss !== "PENDING" && (
                        <span style={{ fontSize: "9.5px" }}>({ev.beat_miss})</span>
                      )}
                    </td>
                    <td className="text-secondary">
                      {ev.forecast || "—"} / {ev.previous || "—"}
                    </td>
                    <td className={(ev.surprise_z ?? 0) > 0 ? "text-bull" : (ev.surprise_z ?? 0) < 0 ? "text-bear" : "text-muted"}>
                      {ev.surprise_z !== null ? `${ev.surprise_z >= 0 ? "+" : ""}${ev.surprise_z.toFixed(2)}σ` : "—"}
                    </td>
                  </tr>
                ))}
                {events.length === 0 && (
                  <tr>
                    <td colSpan={7} style={{ textAlign: "center", padding: "24px", color: "var(--text-muted)" }}>
                      No macro calendar events matched this filter.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Live Crypto & Fed RSS News Wire */}
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Newspaper size={14} /> Crypto &amp; Fed Wire ({news.length})
            </span>
            <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
              <span className={`badge ${aggBias === "BULLISH" ? "bull" : aggBias === "BEARISH" ? "bear" : "cyan"}`}>
                {aggBias} ({aggScore >= 0 ? "+" : ""}{aggScore.toFixed(2)})
              </span>
              <select
                aria-label="Filter news asset"
                className="select mono"
                style={{ width: "auto", padding: "3px 7px", fontSize: "11px" }}
                value={assetFilter}
                onChange={(e) => setAssetFilter(e.target.value)}
              >
                <option value="ALL">Asset: ALL</option>
                <option value="BTC">BTC</option>
                <option value="ETH">ETH</option>
                <option value="SOL">SOL</option>
                <option value="MACRO">MACRO / FED</option>
              </select>
            </div>
          </div>

          <div style={{ maxHeight: "480px", overflowY: "auto", display: "flex", flexDirection: "column" }}>
            {news.map((item) => (
              <article
                key={item.news_id}
                style={{
                  padding: "11px 14px",
                  borderBottom: "1px solid var(--border-subtle)",
                  display: "flex",
                  flexDirection: "column",
                  gap: "6px",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px", flexWrap: "wrap" }}>
                  <div style={{ display: "flex", gap: "5px", alignItems: "center", flexWrap: "wrap" }}>
                    <span className={`badge ${item.sentiment === "BULLISH" ? "bull" : item.sentiment === "BEARISH" ? "bear" : ""}`}>
                      {item.sentiment}
                    </span>
                    <span className="badge cyan">{item.source}</span>
                    {item.affected_assets.slice(0, 3).map((a) => (
                      <span key={a} className="badge mono">{a}</span>
                    ))}
                  </div>
                  <span className="mono text-muted" style={{ fontSize: "10.5px" }}>{fmtShortTime(item.published_at_ms)}</span>
                </div>

                <div style={{ fontWeight: 500, color: "var(--text-primary)", fontSize: "13px" }}>{item.title}</div>
                {item.summary && (
                  <p style={{ fontSize: "11.5px", color: "var(--text-secondary)", lineHeight: 1.45 }}>
                    {item.summary.slice(0, 170)}
                    {item.summary.length > 170 ? "…" : ""}
                  </p>
                )}

                <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                  {onAskAIWithPrompt && (
                    <button
                      className="btn btn-sm"
                      onClick={() =>
                        onAskAIWithPrompt(
                          `Analyze the market impact of this ${item.source} headline on ${symbol} (${item.sentiment}): "${item.title}". How does it affect upcoming or active intraday trades?`
                        )
                      }
                    >
                      <Brain size={11} /> Estimate Impact in AI
                    </button>
                  )}
                  {item.url && (
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noreferrer"
                      className="mono text-muted"
                      style={{ fontSize: "11px", textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "4px" }}
                    >
                      Source <ExternalLink size={10} />
                    </a>
                  )}
                </div>
              </article>
            ))}
          </div>
        </section>
      </div>

      {/* Zero-Lookahead Crypto Post-Release Volatility & Reaction Matrix */}
      {reactionRows.length > 0 && (
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">
              Zero-Lookahead {symbol.toUpperCase()} Post-Release Volatility &amp; Reaction Matrix (365d Lakehouse)
            </span>
            <span className="badge cyan mono">CAUSAL 1H CLOSE ANCHOR</span>
          </div>
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>US Macro Release</th>
                  <th>Samples</th>
                  <th>Avg |1h Move|</th>
                  <th>1h Vol Expansion</th>
                  <th>Mean +1h</th>
                  <th>Mean +4h</th>
                  <th>Mean +24h</th>
                  <th>+4h Up-Rate</th>
                </tr>
              </thead>
              <tbody className="mono">
                {reactionRows.map((r) => (
                  <tr key={r.event}>
                    <td style={{ fontFamily: "var(--font-sans), sans-serif", fontWeight: 600 }}>{r.event}</td>
                    <td>{r.n}</td>
                    <td>{r.mean_abs_1h.toFixed(2)}%</td>
                    <td className={r.vol_expansion_1h >= 1.5 ? "text-amber" : ""}>
                      <strong>{r.vol_expansion_1h.toFixed(2)}x</strong>
                    </td>
                    <td className={r.mean_ret_1h >= 0 ? "text-bull" : "text-bear"}>{fmtPct(r.mean_ret_1h)}</td>
                    <td className={r.mean_ret_4h >= 0 ? "text-bull" : "text-bear"}>{fmtPct(r.mean_ret_4h)}</td>
                    <td className={r.mean_ret_24h >= 0 ? "text-bull" : "text-bear"}>{fmtPct(r.mean_ret_24h)}</td>
                    <td>{r.up_rate_4h}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
