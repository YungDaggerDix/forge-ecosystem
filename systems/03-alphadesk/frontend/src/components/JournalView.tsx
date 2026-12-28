"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import EquityChart from "@/components/EquityChart";
import { apiFetch, fmtPrice, fmtR, fmtShortTime } from "@/lib/api";
import type { ExecutionLeakageReport, SkipReason, TradeSetupAlert, TradeStatus } from "@/lib/types";

const SKIP_REASONS: SkipReason[] = [
  "asleep",
  "away_from_desk",
  "hesitated",
  "news_event",
  "correlated_risk",
  "spread_too_wide",
  "manual_override",
  "other",
];

const STATUSES: TradeStatus[] = [
  "ALERTED",
  "TAKEN",
  "CLOSED_WIN",
  "CLOSED_LOSS",
  "CLOSED_BE",
  "MISSED_TRADE",
  "DIDNT_TAKE",
  "INVALIDATED",
];

export default function JournalView() {
  const [alerts, setAlerts] = useState<TradeSetupAlert[]>([]);
  const [leakage, setLeakage] = useState<ExecutionLeakageReport | null>(null);
  const [filter, setFilter] = useState<string>("ALL");
  const [refreshing, setRefreshing] = useState(false);

  const loadJournal = useCallback(async (refreshShadows = false) => {
    setRefreshing(true);
    try {
      const res = await apiFetch<{ alerts: TradeSetupAlert[]; leakage: ExecutionLeakageReport }>(
        `/api/journal/alerts?refresh_shadows=${refreshShadows}`
      );
      setAlerts(res.alerts);
      setLeakage(res.leakage);
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadJournal(false);
  }, [loadJournal]);

  async function updateRow(alertId: string, patch: { status: TradeStatus; skip_reason?: SkipReason | null; actual_r?: number | null }) {
    const res = await apiFetch<{ alert: TradeSetupAlert; leakage: ExecutionLeakageReport }>(
      `/api/journal/alerts/${alertId}`,
      {
        method: "PATCH",
        body: JSON.stringify(patch),
      }
    );
    setAlerts((prev) => prev.map((a) => (a.alert_id === alertId ? res.alert : a)));
    setLeakage(res.leakage);
  }

  const filtered = alerts.filter((a) => {
    if (filter === "ALL") return true;
    if (filter === "TAKEN") return ["TAKEN", "CLOSED_WIN", "CLOSED_LOSS", "CLOSED_BE"].includes(a.status);
    return a.status === filter;
  });

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Execution Accountability Journal &amp; Missed-Trade Audit</h1>
          <p>
            Track every alerted setup — Taken, Missed Trade, or Didn&apos;t Take — alongside simulated shadow outcomes to quantify execution leakage versus true strategy edge.
          </p>
        </div>
        <button id="btn-refresh-shadows" className="btn btn-primary" onClick={() => loadJournal(true)} disabled={refreshing}>
          <RefreshCw size={13} /> {refreshing ? "Resolving Shadow Bars..." : "Refresh Live Shadow Outcomes"}
        </button>
      </div>

      {leakage && (
        <>
          <div className="kpi-strip">
            <div className="kpi-tile">
              <div className="kpi-label">Theoretical System R</div>
              <div className={`kpi-value mono ${leakage.theoretical_total_r >= 0 ? "text-cyan" : "text-bear"}`}>
                {fmtR(leakage.theoretical_total_r)}
              </div>
              <div className="kpi-sub mono">{leakage.total_alerts} total setups</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Your Executed R</div>
              <div className={`kpi-value mono ${leakage.executed_total_r >= 0 ? "text-bull" : "text-bear"}`}>
                {fmtR(leakage.executed_total_r)}
              </div>
              <div className="kpi-sub mono">{leakage.taken_count} taken · Capture {leakage.execution_capture_pct}%</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Missed Trade Shadow R</div>
              <div className={`kpi-value mono ${leakage.missed_opportunity_r > 0 ? "text-amber" : "text-muted"}`}>
                {fmtR(leakage.missed_opportunity_r)}
              </div>
              <div className="kpi-sub mono">{leakage.missed_count} missed alerts</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Discretionary Skip Delta</div>
              <div className={`kpi-value mono ${leakage.discretionary_skip_delta_r >= 0 ? "text-bull" : "text-bear"}`}>
                {fmtR(leakage.discretionary_skip_delta_r)}
              </div>
              <div className="kpi-sub">
                {leakage.didnt_take_count} skipped ({leakage.discretionary_skip_delta_r >= 0 ? "dodged losers" : "skipped winners"})
              </div>
            </div>
          </div>

          {leakage.equity_comparison.length >= 2 && (
            <div className="split-2col">
              <section className="panel">
                <div className="panel-header">
                  <span className="panel-title">Theoretical System R (Cyan) vs. Your Executed R (Emerald)</span>
                </div>
                <div style={{ padding: "8px", background: "#040609" }}>
                  <EquityChart
                    primary={leakage.equity_comparison.map((pt) => ({
                      time: Math.floor(pt.timestamp / 1000),
                      value: pt.theoretical_cum_r,
                    }))}
                    primaryLabel="System R"
                    secondary={leakage.equity_comparison.map((pt) => ({
                      time: Math.floor(pt.timestamp / 1000),
                      value: pt.executed_cum_r,
                    }))}
                    secondaryLabel="Executed R"
                    height={210}
                  />
                </div>
              </section>

              <section className="panel">
                <div className="panel-header">
                  <span className="panel-title">Leakage by Missed / Skip Reason</span>
                </div>
                <div className="panel-body">
                  {Object.keys(leakage.skip_reason_breakdown).length === 0 ? (
                    <div className="text-muted">Tag any missed or skipped trade below to populate behavioral leakage analytics.</div>
                  ) : (
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Reason Tag</th>
                          <th>Count</th>
                          <th>Shadow Outcome R</th>
                        </tr>
                      </thead>
                      <tbody className="mono">
                        {Object.entries(leakage.skip_reason_breakdown).map(([reason, stat]) => (
                          <tr key={reason}>
                            <td><span className="badge amber">{reason}</span></td>
                            <td>{stat.count}</td>
                            <td className={stat.shadow_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(stat.shadow_r)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </section>
            </div>
          )}
        </>
      )}

      <section className="panel">
        <div className="panel-header">
          <span className="panel-title">Trade &amp; Setup Ledger ({filtered.length})</span>
          <div className="seg-group">
            {["ALL", "ALERTED", "TAKEN", "MISSED_TRADE", "DIDNT_TAKE"].map((f) => (
              <button
                key={f}
                className={`seg-btn ${filter === f ? "active" : ""}`}
                onClick={() => setFilter(f)}
              >
                {f.replace("_", " ")}
              </button>
            ))}
          </div>
        </div>

        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Time UTC</th>
                <th>Pair</th>
                <th>Dir</th>
                <th>Entry / SL / TP1</th>
                <th>Status</th>
                <th>Skip / Missed Reason</th>
                <th>Shadow Outcome</th>
                <th>Actual R</th>
              </tr>
            </thead>
            <tbody className="mono">
              {filtered.map((a) => (
                <tr key={a.alert_id}>
                  <td>{fmtShortTime(a.candle_time_ms)}</td>
                  <td>
                    <strong>{a.symbol}</strong>
                    <div className="text-muted" style={{ fontSize: "10.5px" }}>{a.timeframe}</div>
                  </td>
                  <td><span className={`badge ${a.direction === "LONG" ? "bull" : "bear"}`}>{a.direction}</span></td>
                  <td style={{ fontSize: "11.5px" }}>
                    {fmtPrice(a.entry_price)} / <span className="text-bear">{fmtPrice(a.stop_loss)}</span> /{" "}
                    <span className="text-bull">{fmtPrice(a.take_profits[0])}</span>
                  </td>
                  <td>
                    <select
                      aria-label={`Status for ${a.alert_id}`}
                      className="select mono"
                      style={{ padding: "4px 6px", fontSize: "11.5px", minWidth: "130px" }}
                      value={a.status}
                      onChange={(e) =>
                        updateRow(a.alert_id, {
                          status: e.target.value as TradeStatus,
                          skip_reason: a.skip_reason,
                          actual_r: a.actual_r,
                        })
                      }
                    >
                      {STATUSES.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    {a.status === "MISSED_TRADE" || a.status === "DIDNT_TAKE" ? (
                      <select
                        aria-label={`Skip reason for ${a.alert_id}`}
                        className="select mono"
                        style={{ padding: "4px 6px", fontSize: "11.5px", minWidth: "125px" }}
                        value={a.skip_reason || "other"}
                        onChange={(e) =>
                          updateRow(a.alert_id, {
                            status: a.status,
                            skip_reason: e.target.value as SkipReason,
                            actual_r: a.actual_r,
                          })
                        }
                      >
                        {SKIP_REASONS.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="text-muted">—</span>
                    )}
                  </td>
                  <td className={(a.shadow_outcome_r ?? 0) >= 0 ? "text-bull" : "text-bear"}>
                    {fmtR(a.shadow_outcome_r)} <span className="text-muted">({a.shadow_status})</span>
                  </td>
                  <td>
                    <input
                      aria-label={`Actual R for ${a.alert_id}`}
                      type="number"
                      step="0.1"
                      className="input mono"
                      style={{ width: "74px", padding: "4px 6px", fontSize: "11.5px" }}
                      placeholder={a.shadow_outcome_r !== null ? String(a.shadow_outcome_r) : "0.0"}
                      defaultValue={a.actual_r !== null ? String(a.actual_r) : ""}
                      onBlur={(e) => {
                        const val = e.target.value.trim();
                        updateRow(a.alert_id, {
                          status: a.status,
                          skip_reason: a.skip_reason,
                          actual_r: val === "" ? null : Number(val),
                        });
                      }}
                    />
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ textAlign: "center", padding: "28px", color: "var(--text-muted)" }}>
                    No journal entries match this filter yet. Run a scan on the Live Trigger Radar desk to populate active setups.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
