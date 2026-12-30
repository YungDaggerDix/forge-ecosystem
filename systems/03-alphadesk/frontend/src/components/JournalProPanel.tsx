"use client";

import { useEffect, useState } from "react";
import { Award, Download, FileSpreadsheet, ShieldCheck, Trophy } from "lucide-react";
import { apiFetch, fmtUsd } from "@/lib/api";

interface PropFirmResp {
  status: string;
  account_size_usd: number;
  current_equity_usd: number;
  net_return_pct: number;
  profit_target_pct: number;
  progress_to_target_pct: number;
  worst_daily_loss_pct: number;
  daily_loss_limit_pct: number;
  max_drawdown_pct: number;
  max_total_loss_pct: number;
  trading_days_completed: number;
  min_trading_days: number;
  remaining_buffer_usd: number;
}

interface WeeklyReviewResp {
  closed_trades: number;
  win_rate_pct: number;
  total_r: number;
  monthly_goal_r: number;
  goal_progress_pct: number;
  rule_adherence_pct: number;
  mistake_breakdown: Record<string, number>;
  verified_track_record_hash: string;
  weekly_review_markdown: string;
}

export default function JournalProPanel() {
  const [propSize, setPropSize] = useState(100000);
  const [propRes, setPropRes] = useState<PropFirmResp | null>(null);
  const [weekly, setWeekly] = useState<WeeklyReviewResp | null>(null);
  const [usdZar, setUsdZar] = useState(18.65);
  const [sarsNote, setSarsNote] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<PropFirmResp>("/api/v6/journal/prop-firm", {
      method: "POST",
      body: JSON.stringify({ account_size_usd: propSize }),
    })
      .then(setPropRes)
      .catch(() => {});
    apiFetch<WeeklyReviewResp>("/api/v6/journal/weekly-review?monthly_goal_r=12")
      .then(setWeekly)
      .catch(() => {});
  }, [propSize]);

  async function downloadSarsCsv() {
    const res = await apiFetch<{ closed_trades: number; net_pnl_zar: number; csv: string }>(
      `/api/v6/journal/sars-tax-export?usd_to_zar=${usdZar}`
    );
    setSarsNote(`Exported ${res.closed_trades} closed trades (Net R ${res.net_pnl_zar.toLocaleString()} ZAR @ R${usdZar}/USD).`);
    const blob = new Blob([res.csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "alphadesk_sars_fifo_tax_zar.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function downloadPopiaExport() {
    const data = await apiFetch<Record<string, unknown>>("/api/privacy/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "alphadesk_popia_gdpr_export.json";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="panel" style={{ borderColor: "rgba(59, 130, 246, 0.32)" }}>
      <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
        <span className="panel-title" style={{ color: "var(--sapphire)", display: "inline-flex", alignItems: "center", gap: "7px" }}>
          <Trophy size={14} /> Journal Pro — SARS ZAR Tax Export, Prop-Firm Tracker &amp; Verified Track Record
        </span>
        <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
          <label className="mono text-muted" style={{ fontSize: "11px" }}>USD/ZAR:</label>
          <input
            type="number"
            step="0.05"
            className="input mono"
            style={{ width: "74px", padding: "3px 6px" }}
            value={usdZar}
            onChange={(e) => setUsdZar(Number(e.target.value) || 18.65)}
          />
          <button id="btn-sars-export" className="btn btn-sm btn-primary" onClick={downloadSarsCsv}>
            <FileSpreadsheet size={11} /> SARS FIFO CSV (ZAR)
          </button>
          <button className="btn btn-sm" onClick={downloadPopiaExport}>
            <Download size={11} /> POPIA Backup
          </button>
        </div>
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {sarsNote && <div className="text-bull mono" style={{ fontSize: "11.5px" }}>{sarsNote}</div>}

        <div className="split-2col">
          {/* Prop-Firm Challenge Tracker (#227, #394) */}
          {propRes && (
            <div className="hw-card" style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong style={{ fontSize: "12px", color: "var(--amber)" }}>
                  <Award size={12} style={{ verticalAlign: "-2px" }} /> Prop-Firm Challenge Tracker (5% Daily / 10% Max DD)
                </strong>
                <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                  <select
                    className="select mono"
                    style={{ width: "92px", padding: "2px 4px", fontSize: "11px" }}
                    value={propSize}
                    onChange={(e) => setPropSize(Number(e.target.value))}
                  >
                    <option value={25000}>$25k</option>
                    <option value={50000}>$50k</option>
                    <option value={100000}>$100k</option>
                    <option value={200000}>$200k</option>
                  </select>
                  <span className={`badge ${propRes.status === "PASSED_FUNDED" ? "bull" : propRes.status === "FAILED_BREACH" ? "bear" : "amber"}`}>
                    {propRes.status}
                  </span>
                </div>
              </div>
              <div className="mono" style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "6px", fontSize: "11.5px" }}>
                <div>
                  <div className="text-muted">Target (8%)</div>
                  <strong className={propRes.net_return_pct >= 0 ? "text-bull" : "text-bear"}>{propRes.net_return_pct}%</strong> ({propRes.progress_to_target_pct}%)
                </div>
                <div>
                  <div className="text-muted">Worst Day / 5%</div>
                  <strong className="text-amber">-{propRes.worst_daily_loss_pct}%</strong>
                </div>
                <div>
                  <div className="text-muted">Buffer Left</div>
                  <strong>{fmtUsd(propRes.remaining_buffer_usd)}</strong>
                </div>
              </div>
            </div>
          )}

          {/* Weekly Review & Myfxbook-lite Verified Track Record (#218, #229, #234, #377) */}
          {weekly && (
            <div className="hw-card" style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong style={{ fontSize: "12px", color: "var(--bull)" }}>
                  <ShieldCheck size={12} style={{ verticalAlign: "-2px" }} /> Verified Track Record &amp; Psychology Audit
                </strong>
                <span className="badge mono">SHA256:{weekly.verified_track_record_hash}</span>
              </div>
              <div className="mono" style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "6px", fontSize: "11.5px" }}>
                <div>
                  <div className="text-muted">Monthly Goal (12R)</div>
                  <strong className="text-cyan">{weekly.total_r}R ({weekly.goal_progress_pct}%)</strong>
                </div>
                <div>
                  <div className="text-muted">Rule Adherence</div>
                  <strong className="text-bull">{weekly.rule_adherence_pct}%</strong>
                </div>
                <div>
                  <div className="text-muted">Closed Trades</div>
                  <strong>{weekly.closed_trades} ({weekly.win_rate_pct}% WR)</strong>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
