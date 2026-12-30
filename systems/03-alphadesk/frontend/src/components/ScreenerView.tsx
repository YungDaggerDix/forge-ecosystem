"use client";

import { useCallback, useEffect, useState } from "react";
import { CandlestickChart, Flame, FlaskConical, RefreshCw, Sparkles } from "lucide-react";
import DerivPulsePanel from "@/components/DerivPulsePanel";
import DirectionalRatioBar from "@/components/DirectionalRatioBar";
import TermTip from "@/components/TermTip";
import { apiFetch, fmtPct, fmtPrice, fmtUsd } from "@/lib/api";
import type { ScreenerRow, Timeframe } from "@/lib/types";

interface ScreenerViewProps {
  onOpenChart: (symbol: string) => void;
  onBacktestSymbol: (symbol: string) => void;
  onFocusRow?: (row: ScreenerRow) => void;
}

export default function ScreenerView({ onOpenChart, onBacktestSymbol, onFocusRow }: ScreenerViewProps) {
  const [subTab, setSubTab] = useState<"screener" | "derivpulse">("screener");
  const [timeframe, setTimeframe] = useState<Timeframe>("4h");
  const [filter, setFilter] = useState<"ALL" | "REVERSAL" | "BULL" | "BEAR">("ALL");
  const [rows, setRows] = useState<ScreenerRow[]>([]);
  const [scannedAt, setScannedAt] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadScreener = useCallback(async (tf: Timeframe) => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<{ rows: ScreenerRow[]; scanned_at: string }>(
        `/api/market/screener?timeframe=${tf}`
      );
      setRows(res.rows);
      setScannedAt(res.scanned_at);
      if (res.rows.length > 0 && onFocusRow) {
        onFocusRow(res.rows[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Screener scan failed");
    } finally {
      setLoading(false);
    }
  }, [onFocusRow]);

  useEffect(() => {
    loadScreener(timeframe);
  }, [timeframe, loadScreener]);

  const filtered = rows.filter((r) => {
    if (filter === "REVERSAL") return r.reversal_signal !== "NEUTRAL";
    if (filter === "BULL") return r.long_ratio_pct >= 55;
    if (filter === "BEAR") return r.short_ratio_pct >= 55;
    return true;
  });

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Multi-TF Market Screener &amp; DerivPulse Derivatives Desk</h1>
          <p>
            Scan every pair for 100% causal Long/Short ratios, Sweeps &amp; CHoCH, or switch to DerivPulse (Coinglass alternative) for multi-venue Open Interest, 8h Funding, Squeeze Crowding, and Liquidation Clusters.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
          <div className="seg-group">
            <button
              id="btn-subtab-screener"
              className={`seg-btn ${subTab === "screener" ? "active" : ""}`}
              onClick={() => setSubTab("screener")}
            >
              Multi-TF Screener
            </button>
            <button
              id="btn-subtab-derivpulse"
              className={`seg-btn ${subTab === "derivpulse" ? "active" : ""}`}
              onClick={() => setSubTab("derivpulse")}
            >
              <Flame size={11} /> DerivPulse (OI &amp; Liq)
            </button>
          </div>
          {subTab === "screener" && (
            <>
              <div className="seg-group">
                {(["15m", "30m", "1h", "4h", "1d"] as Timeframe[]).map((tf) => (
                  <button
                    key={tf}
                    className={`seg-btn ${timeframe === tf ? "active" : ""}`}
                    onClick={() => setTimeframe(tf)}
                  >
                    {tf}
                  </button>
                ))}
              </div>
              <button className="btn btn-primary btn-sm" onClick={() => loadScreener(timeframe)} disabled={loading}>
                <RefreshCw size={12} /> {loading ? "Scanning..." : "Refresh Matrix"}
              </button>
            </>
          )}
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}
      {subTab === "derivpulse" && <DerivPulsePanel />}
      {subTab === "screener" && (

      <section className="panel">
        <div className="panel-header">
          <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
            <button className={`btn btn-sm ${filter === "ALL" ? "btn-primary" : ""}`} onClick={() => setFilter("ALL")}>
              All Pairs ({rows.length})
            </button>
            <button className={`btn btn-sm ${filter === "REVERSAL" ? "btn-amber" : ""}`} onClick={() => setFilter("REVERSAL")}>
              <Sparkles size={11} /> Reversal / Sweep / CHoCH
            </button>
            <button className={`btn btn-sm ${filter === "BULL" ? "btn-bull" : ""}`} onClick={() => setFilter("BULL")}>
              Bullish Ratio (&ge;55%)
            </button>
            <button className={`btn btn-sm ${filter === "BEAR" ? "btn-bear" : ""}`} onClick={() => setFilter("BEAR")}>
              Bearish Ratio (&ge;55%)
            </button>
          </div>
          {scannedAt && (
            <span className="text-muted mono" style={{ fontSize: "11px" }}>
              Synced {scannedAt.slice(11, 19)} UTC
            </span>
          )}
        </div>

        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Pair / <TermTip term="regime" label="Regime" /></th>
                <th>Price / 24h</th>
                <th>{timeframe.toUpperCase()} / HTF Bias</th>
                <th style={{ minWidth: "210px" }}>Long / Short Ratio (100%)</th>
                <th><TermTip term="choch" label="Sweep / CHoCH" /></th>
                <th>RSI / ATR%</th>
                <th><TermTip term="funding" label="Funding / Vol" /></th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody className="mono">
              {filtered.map((r) => (
                <tr key={r.symbol} onMouseEnter={() => onFocusRow?.(r)} onClick={() => onFocusRow?.(r)}>
                  <td>
                    <div style={{ fontWeight: 700 }}>{r.symbol}</div>
                    <div className="text-muted" style={{ fontSize: "10.5px" }}>{r.regime}</div>
                  </td>
                  <td>
                    <div>{fmtPrice(r.last_price)}</div>
                    <div className={(r.change_24h_pct ?? 0) >= 0 ? "text-bull" : "text-bear"} style={{ fontSize: "11px" }}>
                      {r.change_24h_pct !== null ? fmtPct(r.change_24h_pct) : "—"}
                    </div>
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "4px", flexWrap: "wrap" }}>
                      <span className={`badge ${r.ltf_bias === "BULLISH" ? "bull" : r.ltf_bias === "BEARISH" ? "bear" : ""}`}>
                        {r.timeframe}: {r.ltf_bias.slice(0, 4)}
                      </span>
                      <span className={`badge ${r.htf_bias === "BULLISH" ? "bull" : r.htf_bias === "BEARISH" ? "bear" : ""}`}>
                        {r.htf_timeframe}: {r.htf_bias.slice(0, 4)}
                      </span>
                    </div>
                  </td>
                  <td>
                    <DirectionalRatioBar
                      longValue={r.long_ratio_pct}
                      shortValue={r.short_ratio_pct}
                      convictionPct={r.conviction_pct}
                      compact
                    />
                  </td>
                  <td>
                    <span
                      className={`badge ${
                        r.reversal_signal === "BULL_REVERSAL_ARMED"
                          ? "bull"
                          : r.reversal_signal === "BEAR_REVERSAL_ARMED"
                          ? "bear"
                          : r.reversal_signal !== "NEUTRAL"
                          ? "amber"
                          : ""
                      }`}
                    >
                      {r.reversal_signal.replace(/_/g, " ")}
                    </span>
                  </td>
                  <td>
                    <div>RSI {r.rsi14}</div>
                    <div className="text-muted" style={{ fontSize: "11px" }}>ATR {r.atr_pct}%</div>
                  </td>
                  <td>
                    <div>{r.funding_rate_pct !== null ? `${r.funding_rate_pct >= 0 ? "+" : ""}${r.funding_rate_pct.toFixed(4)}%` : "—"}</div>
                    <div className="text-muted" style={{ fontSize: "11px" }}>{fmtUsd(r.volume_24h_usd)}</div>
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "5px" }}>
                      <button className="btn btn-sm" onClick={() => onOpenChart(r.symbol)}>
                        <CandlestickChart size={11} /> Chart
                      </button>
                      <button className="btn btn-sm btn-primary" onClick={() => onBacktestSymbol(r.symbol)}>
                        <FlaskConical size={11} /> Test
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!loading && filtered.length === 0 && (
                <tr>
                  <td colSpan={8} className="text-muted" style={{ textAlign: "center", padding: "24px" }}>
                    No pairs matched this confluence filter. Try switching timeframe or filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
      )}
    </>
  );
}
