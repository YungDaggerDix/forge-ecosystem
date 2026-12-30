"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertOctagon, BarChart3, Copy, RefreshCw } from "lucide-react";
import { apiFetch, fmtR } from "@/lib/api";

interface BucketStat {
  n: number;
  expectancy_r: number;
  win_rate_pct: number;
  total_r: number;
}

interface EdgeStatsResponse {
  run_id?: string;
  title: string;
  tear_sheet_markdown: string;
  stats: {
    total_trades: number;
    calendar: { date: string; r: number; trades: number }[];
    by_session: Record<string, BucketStat>;
    by_weekday: Record<string, BucketStat>;
    mae_mfe: { trade_index: number; r: number; mae_r: number; mfe_r: number; direction: string }[];
    tilt_guard: { events: { date: string; reason: string; trade_index?: number }[]; active_now: boolean; rule: string };
    insights: string[];
    tear_sheet: {
      expectancy_r?: number;
      win_rate_pct?: number;
      profit_factor?: number | null;
      total_r?: number;
      max_drawdown_r?: number;
      best_session?: string;
      trading_days?: number;
      green_days_pct?: number;
    };
  };
}

export default function EdgeStatsPanel() {
  const [source, setSource] = useState<"backtest" | "journal">("backtest");
  const [data, setData] = useState<EdgeStatsResponse | null>(null);
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStats = useCallback(async (src: "backtest" | "journal") => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<EdgeStatsResponse>(`/api/edgestats/${src}`);
      setData(res);
    } catch (err) {
      setData(null);
      setError(err instanceof Error ? err.message : "No trades available yet — run a Backtest or log Journal trades first.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStats(source);
  }, [source, loadStats]);

  async function copyTearSheet() {
    if (!data) return;
    try {
      await navigator.clipboard.writeText(data.tear_sheet_markdown);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // ignore clipboard errors
    }
  }

  const ts = data?.stats.tear_sheet;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
        <div className="seg-group">
          <button className={`seg-btn ${source === "backtest" ? "active" : ""}`} onClick={() => setSource("backtest")}>
            Latest Backtest Run
          </button>
          <button className={`seg-btn ${source === "journal" ? "active" : ""}`} onClick={() => setSource("journal")}>
            Live Journal Trades
          </button>
        </div>
        <div style={{ display: "flex", gap: "6px" }}>
          <button className="btn btn-sm" onClick={() => loadStats(source)} disabled={loading}>
            <RefreshCw size={12} /> {loading ? "Computing..." : "Refresh Analytics"}
          </button>
          {data && (
            <button id="btn-copy-tearsheet" className="btn btn-sm btn-primary" onClick={copyTearSheet}>
              <Copy size={12} /> {copied ? "Copied Tear-Sheet!" : "Copy Markdown Tear-Sheet"}
            </button>
          )}
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}

      {data && data.stats.total_trades === 0 && (
        <div className="panel" style={{ padding: "20px", textAlign: "center", color: "var(--text-muted)" }}>
          No closed or shadow-resolved trades in {data.title} yet. Switch to &ldquo;Latest Backtest Run&rdquo; or log setups in Trigger Radar.
        </div>
      )}

      {data && data.stats.total_trades > 0 && ts && (
        <>
          <div className="kpi-strip">
            <div className="kpi-tile">
              <div className="kpi-label">Expectancy / Trade</div>
              <div className={`kpi-value mono ${(ts.expectancy_r ?? 0) >= 0 ? "text-bull" : "text-bear"}`}>
                {fmtR(ts.expectancy_r ?? 0)}
              </div>
              <div className="kpi-sub mono">{data.stats.total_trades} trades · {data.title}</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Profit Factor / Win%</div>
              <div className="kpi-value mono">{ts.profit_factor ?? "∞"}</div>
              <div className="kpi-sub mono">{ts.win_rate_pct}% win rate</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Green Trading Days</div>
              <div className="kpi-value mono text-cyan">{ts.green_days_pct}%</div>
              <div className="kpi-sub mono">{ts.trading_days} active days · Best: {ts.best_session}</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Tilt Guard Status</div>
              <div className={`kpi-value mono ${data.stats.tilt_guard.active_now ? "text-bear" : "text-bull"}`}>
                {data.stats.tilt_guard.active_now ? "LOCKOUT" : "CLEAR"}
              </div>
              <div className="kpi-sub mono">{data.stats.tilt_guard.events.length} historical trigger(s)</div>
            </div>
          </div>

          {data.stats.insights.length > 0 && (
            <section className="panel" style={{ padding: "12px 14px", borderLeft: "3px solid var(--metal-accent-strong)" }}>
              <div className="mono" style={{ fontSize: "11px", color: "var(--metal-accent-strong)", marginBottom: "6px" }}>
                EDGESTATS COACHING DIAGNOSTICS
              </div>
              <ul style={{ margin: 0, paddingLeft: "18px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "12.5px" }}>
                {data.stats.insights.map((ins, i) => (
                  <li key={i}>{ins}</li>
                ))}
              </ul>
            </section>
          )}

          {/* Calendar PnL Heatmap */}
          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <BarChart3 size={14} /> Daily Realized R Calendar Heatmap ({data.stats.calendar.length} Trading Days)
              </span>
            </div>
            <div className="panel-body" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(92px, 1fr))", gap: "6px" }}>
              {data.stats.calendar.slice(-42).map((d) => (
                <div
                  key={d.date}
                  className="mono"
                  style={{
                    padding: "7px 8px",
                    borderRadius: "var(--radius-sm)",
                    border: "1px solid var(--border-subtle)",
                    background: d.r > 0 ? "var(--bull-dim)" : d.r < 0 ? "var(--bear-dim)" : "var(--bg-inset)",
                    fontSize: "11px",
                  }}
                >
                  <div className="text-muted" style={{ fontSize: "10px" }}>{d.date.slice(5)}</div>
                  <div className={d.r >= 0 ? "text-bull" : "text-bear"} style={{ fontWeight: 700 }}>{fmtR(d.r)}</div>
                  <div className="text-muted" style={{ fontSize: "9.5px" }}>{d.trades}t</div>
                </div>
              ))}
            </div>
          </section>

          <div className="grid-2">
            {/* Session & Weekday Expectancy */}
            <section className="panel">
              <div className="panel-header">
                <span className="panel-title">Session &amp; Weekday Expectancy</span>
              </div>
              <div className="data-table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Bucket</th>
                      <th>Trades</th>
                      <th>Win%</th>
                      <th>Expectancy</th>
                      <th>Net R</th>
                    </tr>
                  </thead>
                  <tbody className="mono">
                    {Object.entries(data.stats.by_session).map(([sess, st]) => (
                      <tr key={sess}>
                        <td><strong>{sess}</strong></td>
                        <td>{st.n}</td>
                        <td>{st.win_rate_pct}%</td>
                        <td className={st.expectancy_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(st.expectancy_r)}</td>
                        <td className={st.total_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(st.total_r)}</td>
                      </tr>
                    ))}
                    {Object.entries(data.stats.by_weekday).map(([wd, st]) => (
                      <tr key={wd}>
                        <td className="text-secondary">{wd}</td>
                        <td>{st.n}</td>
                        <td>{st.win_rate_pct}%</td>
                        <td className={st.expectancy_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(st.expectancy_r)}</td>
                        <td className={st.total_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(st.total_r)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {/* MAE / MFE + Tilt Guard */}
            <section className="panel">
              <div className="panel-header">
                <span className="panel-title">
                  <AlertOctagon size={13} /> MAE / MFE Excursion &amp; Tilt Guard Log
                </span>
              </div>
              <div className="data-table-wrap" style={{ maxHeight: "300px", overflowY: "auto" }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Side</th>
                      <th>MAE (Heat)</th>
                      <th>MFE (Peak)</th>
                      <th>Realized</th>
                    </tr>
                  </thead>
                  <tbody className="mono">
                    {data.stats.mae_mfe.slice(-20).map((m, idx) => (
                      <tr key={idx}>
                        <td>#{m.trade_index ?? idx + 1}</td>
                        <td>{m.direction}</td>
                        <td className="text-bear">-{m.mae_r.toFixed(2)}R</td>
                        <td className="text-bull">+{m.mfe_r.toFixed(2)}R</td>
                        <td className={m.r >= 0 ? "text-bull" : "text-bear"}>{fmtR(m.r)}</td>
                      </tr>
                    ))}
                    {data.stats.mae_mfe.length === 0 && (
                      <tr>
                        <td colSpan={5} className="text-muted" style={{ textAlign: "center", padding: "16px" }}>
                          MAE/MFE populates automatically from backtest candle excursions.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
