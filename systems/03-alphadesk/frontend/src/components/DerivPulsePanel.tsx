"use client";

import { useCallback, useEffect, useState } from "react";
import { Flame, RefreshCw } from "lucide-react";
import DirectionalRatioBar from "@/components/DirectionalRatioBar";
import { apiFetch, fmtPct, fmtPrice, fmtUsd } from "@/lib/api";

interface OverviewRow {
  symbol: string;
  funding_rate_pct_avg: number | null;
  funding_regime: string;
  open_interest_usd_total: number | null;
  long_account_pct: number | null;
  short_account_pct: number | null;
  oi_change_24h_pct: number | null;
  squeeze: { score: number; label: string };
  errors: string[];
}

interface LiqBucket {
  price: number;
  long_liq_intensity: number;
  short_liq_intensity: number;
}

interface LiqMap {
  symbol: string;
  current_price: number | null;
  nearest_long_cluster: { price: number; intensity: number; distance_pct: number } | null;
  nearest_short_cluster: { price: number; intensity: number; distance_pct: number } | null;
  buckets: LiqBucket[];
  method: string;
}

export default function DerivPulsePanel({ defaultSymbol = "BTCUSDT" }: { defaultSymbol?: string }) {
  const [rows, setRows] = useState<OverviewRow[]>([]);
  const [focusSymbol, setFocusSymbol] = useState(defaultSymbol);
  const [liq, setLiq] = useState<LiqMap | null>(null);
  const [cvdDelta, setCvdDelta] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async (sym: string) => {
    setLoading(true);
    setError(null);
    try {
      const [ov, lq, cvd] = await Promise.all([
        apiFetch<{ rows: OverviewRow[] }>("/api/derivpulse/overview?symbols=BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,BNBUSDT"),
        apiFetch<LiqMap>(`/api/derivpulse/liquidations/${sym}?timeframe=1h&days=21`),
        apiFetch<{ series: { time: number; delta: number; cvd: number }[] }>(`/api/derivpulse/cvd/${sym}?timeframe=1h&days=7`),
      ]);
      setRows(ov.rows);
      setLiq(lq);
      if (cvd.series.length >= 2) {
        setCvdDelta(cvd.series[cvd.series.length - 1].cvd - cvd.series[0].cvd);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "DerivPulse fetch failed");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll(focusSymbol);
  }, [focusSymbol, loadAll]);

  const topBuckets = (liq?.buckets || [])
    .filter((b) => b.long_liq_intensity >= 0.18 || b.short_liq_intensity >= 0.18)
    .slice(0, 18);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      {error && <div className="alert-banner">{error}</div>}

      <section className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <Flame size={14} /> DerivPulse Multi-Venue OI, 8h Funding &amp; Squeeze Crowding (OKX + Bybit + Hyperliquid)
          </span>
          <button id="btn-refresh-derivpulse" className="btn btn-sm" onClick={() => loadAll(focusSymbol)} disabled={loading}>
            <RefreshCw size={12} /> {loading ? "Syncing..." : "Refresh Venues"}
          </button>
        </div>

        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Pair</th>
                <th>Agg Open Interest</th>
                <th>24h OI Change</th>
                <th>Avg 8h Funding</th>
                <th>Funding Regime</th>
                <th style={{ minWidth: "200px" }}>Accounts Long / Short</th>
                <th>Squeeze Crowding</th>
              </tr>
            </thead>
            <tbody className="mono">
              {rows.map((r) => (
                <tr
                  key={r.symbol}
                  style={{ cursor: "pointer", background: r.symbol === focusSymbol ? "var(--bg-elevated)" : undefined }}
                  onClick={() => setFocusSymbol(r.symbol)}
                >
                  <td>
                    <strong>{r.symbol}</strong>
                  </td>
                  <td>{r.open_interest_usd_total ? fmtUsd(r.open_interest_usd_total) : "—"}</td>
                  <td className={(r.oi_change_24h_pct ?? 0) >= 0 ? "text-bull" : "text-bear"}>
                    {r.oi_change_24h_pct !== null ? fmtPct(r.oi_change_24h_pct) : "—"}
                  </td>
                  <td className={(r.funding_rate_pct_avg ?? 0) >= 0.02 ? "text-amber" : (r.funding_rate_pct_avg ?? 0) < 0 ? "text-cyan" : ""}>
                    {r.funding_rate_pct_avg !== null ? `${r.funding_rate_pct_avg.toFixed(4)}%` : "—"}
                  </td>
                  <td>
                    <span className={`badge ${r.funding_regime.includes("EUPHORIC") ? "bear" : r.funding_regime.includes("CAPIT") ? "bull" : ""}`}>
                      {r.funding_regime}
                    </span>
                  </td>
                  <td>
                    {r.long_account_pct !== null && r.short_account_pct !== null ? (
                      <DirectionalRatioBar longValue={r.long_account_pct} shortValue={r.short_account_pct} compact />
                    ) : (
                      <span className="text-muted">—</span>
                    )}
                  </td>
                  <td>
                    <span
                      className={`badge ${
                        r.squeeze.label === "LONG_SQUEEZE_RISK" ? "bear" : r.squeeze.label === "SHORT_SQUEEZE_RISK" ? "bull" : "cyan"
                      }`}
                    >
                      {r.squeeze.label} ({r.squeeze.score >= 0 ? "+" : ""}{r.squeeze.score})
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {liq && (
        <section className="panel">
          <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
            <span className="panel-title">
              Estimated Liquidation Cluster Map — {liq.symbol} (Spot {liq.current_price ? fmtPrice(liq.current_price) : "—"})
            </span>
            <span className="mono text-muted" style={{ fontSize: "11px" }}>
              7d Est. CVD Net: <strong className={(cvdDelta ?? 0) >= 0 ? "text-bull" : "text-bear"}>{cvdDelta !== null ? cvdDelta.toFixed(1) : "—"}</strong>
            </span>
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <div className="kpi-strip">
              <div className="kpi-tile">
                <div className="kpi-label">Nearest Long Liquidation Magnet</div>
                <div className="kpi-value mono text-bear">
                  {liq.nearest_long_cluster ? fmtPrice(liq.nearest_long_cluster.price) : "None nearby"}
                </div>
                <div className="kpi-sub mono">
                  {liq.nearest_long_cluster ? `${liq.nearest_long_cluster.distance_pct}% below spot` : "—"}
                </div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Nearest Short Liquidation Magnet</div>
                <div className="kpi-value mono text-bull">
                  {liq.nearest_short_cluster ? fmtPrice(liq.nearest_short_cluster.price) : "None nearby"}
                </div>
                <div className="kpi-sub mono">
                  {liq.nearest_short_cluster ? `+${liq.nearest_short_cluster.distance_pct}% above spot` : "—"}
                </div>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: "5px" }} className="mono">
              {topBuckets.map((b) => (
                <div key={b.price} style={{ display: "grid", gridTemplateColumns: "110px 1fr 1fr", gap: "8px", alignItems: "center", fontSize: "11px" }}>
                  <span>{fmtPrice(b.price)}</span>
                  <div style={{ background: "var(--bg-inset)", height: "10px", borderRadius: "2px", overflow: "hidden" }}>
                    <div style={{ width: `${Math.round(b.long_liq_intensity * 100)}%`, height: "100%", background: "var(--bear)" }} title="Long liq pool" />
                  </div>
                  <div style={{ background: "var(--bg-inset)", height: "10px", borderRadius: "2px", overflow: "hidden" }}>
                    <div style={{ width: `${Math.round(b.short_liq_intensity * 100)}%`, height: "100%", background: "var(--bull)" }} title="Short liq pool" />
                  </div>
                </div>
              ))}
            </div>
            <div className="text-muted" style={{ fontSize: "11px" }}>{liq.method}</div>
          </div>
        </section>
      )}
    </div>
  );
}
