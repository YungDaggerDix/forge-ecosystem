"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Code2,
  Copy,
  Download,
  FileText,
  Layers,
  ShieldAlert,
  Sparkles,
  Zap,
} from "lucide-react";
import TermTip from "@/components/TermTip";
import { apiFetch, fmtPct, fmtR } from "@/lib/api";
import type { BacktestReport, StrategySpec } from "@/lib/types";

interface QuantV6Diagnostics {
  deflated_sharpe: {
    sample_size: number;
    raw_sharpe_per_trade: number;
    deflated_sharpe_prob: number;
    pbo_overfit_risk_pct: number;
    verdict: string;
  };
  significance: {
    t_stat: number;
    p_value: number;
    significant_95: boolean;
    min_sample_warning: boolean;
    badge: string;
  };
  quarter_kelly: {
    full_kelly_pct: number;
    quarter_kelly_pct: number;
    recommended_risk_pct: number;
    edge_positive: boolean;
  };
  health_cusum: {
    traffic_light: "GREEN" | "AMBER" | "RED";
    cusum_current_r: number;
    recent_10_ev_r: number;
    decay_alarm: boolean;
    note: string;
  };
  why_ev: {
    headline: string;
    by_direction: { group: string; trades: number; win_rate_pct: number; ev_r: number; total_r: number }[];
    by_regime: { group: string; trades: number; win_rate_pct: number; ev_r: number; total_r: number }[];
    by_session: { group: string; trades: number; win_rate_pct: number; ev_r: number; total_r: number }[];
  };
  r_histogram: {
    bins: { label: string; count: number }[];
    p10_r: number;
    p50_r: number;
    p90_r: number;
    tail_ratio: number;
  };
  benchmarks_and_stress: {
    strategy_return_pct: number;
    buy_and_hold_return_pct: number;
    alpha_vs_bnh_pct: number;
    beats_random_entry_pct: number;
    double_fee_stress: {
      stressed_ev_r: number;
      stressed_return_pct: number;
      survives_2x_fees: boolean;
    };
    block_bootstrap_stress: {
      p05_total_r: number;
      median_total_r: number;
      p95_total_r: number;
      prob_profitable_pct: number;
    };
  };
  funnel_advisor: string[];
  devils_advocate: {
    readiness_score: number;
    verdict: string;
    risks: string[];
    strengths: string[];
  };
  loss_autopsies: { trade_index: number; root_cause: string; explanation: string }[];
}

interface BatchResult {
  pairs_tested: number;
  positive_ev_pairs: number;
  verified_multi_symbol: boolean;
  robustness_badge: string;
  mean_ev_r: number;
  results: { symbol: string; trades: number; win_rate_pct: number; expected_value_r: number; profit_factor: number; total_return_pct: number }[];
}

export default function QuantV6AnalyticsPanel({
  report,
  onApplyOptimizedSpec,
}: {
  report: BacktestReport;
  onApplyOptimizedSpec?: (spec: StrategySpec) => void;
}) {
  const [diag, setDiag] = useState<QuantV6Diagnostics | null>(null);
  const [loading, setLoading] = useState(false);
  const [pineCode, setPineCode] = useState<string | null>(null);
  const [rulebook, setRulebook] = useState<string | null>(null);
  const [batchRes, setBatchRes] = useState<BatchResult | null>(null);
  const [batchBusy, setBatchBusy] = useState(false);
  const [optBusy, setOptBusy] = useState(false);
  const [optNote, setOptNote] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setLoading(true);
    setPineCode(null);
    setRulebook(null);
    setBatchRes(null);
    setOptNote(null);
    apiFetch<QuantV6Diagnostics>("/api/v6/backtest/diagnostics", {
      method: "POST",
      body: JSON.stringify(report),
    })
      .then(setDiag)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [report]);

  async function handleExportPine() {
    const res = await apiFetch<{ code: string }>("/api/v6/pinescript/export", {
      method: "POST",
      body: JSON.stringify(report.strategy),
    });
    setPineCode(res.code);
  }

  async function handleRulebook() {
    const res = await apiFetch<{ markdown: string }>("/api/v6/strategy/rulebook", {
      method: "POST",
      body: JSON.stringify(report.strategy),
    });
    setRulebook(res.markdown);
  }

  async function handleBatchScan() {
    setBatchBusy(true);
    try {
      const res = await apiFetch<BatchResult>("/api/v6/backtest/batch-robustness", {
        method: "POST",
        body: JSON.stringify({ strategy: report.strategy, window_days: 120 }),
      });
      setBatchRes(res);
    } finally {
      setBatchBusy(false);
    }
  }

  async function handleOptimize() {
    setOptBusy(true);
    setOptNote(null);
    try {
      const res = await apiFetch<{
        optimized_strategy: StrategySpec;
        oos_holdout: { trades: number; expected_value_r: number; win_rate_pct: number; profit_factor: number; passed_oos: boolean };
      }>("/api/v6/backtest/optimize", {
        method: "POST",
        body: JSON.stringify({ strategy: report.strategy, symbol: report.symbol, window_days: 180 }),
      });
      setOptNote(
        `Anti-Overfit 30% OOS Holdout: EV ${fmtR(res.oos_holdout.expected_value_r)} · WR ${res.oos_holdout.win_rate_pct}% · PF ${res.oos_holdout.profit_factor} (${res.oos_holdout.trades} trades)`
      );
      if (onApplyOptimizedSpec && res.optimized_strategy) {
        onApplyOptimizedSpec(res.optimized_strategy);
      }
    } finally {
      setOptBusy(false);
    }
  }

  async function handleDownloadCsv() {
    const res = await fetch("/api/v6/backtest/export-csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(report),
    });
    const text = await res.text();
    const blob = new Blob([text], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `alphadesk_${report.symbol}_trades.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  if (loading && !diag) {
    return (
      <section className="panel">
        <div className="panel-body text-muted mono">Computing Quant v6 institutional diagnostics (DSR, PBO, t-stat, Quarter-Kelly, 2x Fee Stress)...</div>
      </section>
    );
  }
  if (!diag) return null;

  const lightColor =
    diag.health_cusum.traffic_light === "GREEN"
      ? "bull"
      : diag.health_cusum.traffic_light === "AMBER"
      ? "amber"
      : "bear";

  return (
    <section className="panel" style={{ borderColor: "rgba(34, 211, 238, 0.28)" }}>
      <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
        <span className="panel-title" style={{ display: "inline-flex", alignItems: "center", gap: "7px", color: "var(--cyan)" }}>
          <Sparkles size={14} /> Quant v6 Institutional Audit &amp; Anti-Overfit Suite
        </span>
        <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
          <button id="btn-v6-batch-robust" className="btn btn-sm btn-primary" onClick={handleBatchScan} disabled={batchBusy}>
            <Layers size={11} /> {batchBusy ? "Scanning 6 Pairs..." : "6-Pair Robustness"}
          </button>
          <button id="btn-v6-optimize" className="btn btn-sm" onClick={handleOptimize} disabled={optBusy}>
            <Zap size={11} /> {optBusy ? "Optimizing IS/OOS..." : "IS/OOS Optimize"}
          </button>
          <button id="btn-v6-pine-export" className="btn btn-sm" onClick={handleExportPine}>
            <Code2 size={11} /> Pine Script v6
          </button>
          <button className="btn btn-sm" onClick={handleRulebook}>
            <FileText size={11} /> Rulebook
          </button>
          <button className="btn btn-sm" onClick={handleDownloadCsv}>
            <Download size={11} /> CSV
          </button>
        </div>
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {optNote && <div className="alert-banner" style={{ borderColor: "var(--bull)", background: "var(--bull-dim)", color: "var(--text-primary)" }}>{optNote}</div>}

        {/* Top v6 KPI Strip */}
        <div className="kpi-strip">
          <div className="kpi-tile">
            <div className="kpi-label">Deflated Sharpe / PBO</div>
            <div className={`kpi-value mono ${diag.deflated_sharpe.pbo_overfit_risk_pct <= 40 ? "text-bull" : "text-amber"}`}>
              DSR {(diag.deflated_sharpe.deflated_sharpe_prob * 100).toFixed(0)}%
            </div>
            <div className="kpi-sub mono">PBO Overfit Risk: {diag.deflated_sharpe.pbo_overfit_risk_pct}%</div>
          </div>

          <div className="kpi-tile">
            <div className="kpi-label">Stat Significance (t-stat)</div>
            <div className={`kpi-value mono ${diag.significance.significant_95 ? "text-bull" : "text-amber"}`}>
              t={diag.significance.t_stat} · p={diag.significance.p_value}
            </div>
            <div className="kpi-sub mono">{diag.significance.badge}</div>
          </div>

          <div className="kpi-tile">
            <div className="kpi-label">¼-Kelly Risk Sizing</div>
            <div className="kpi-value mono text-cyan">{diag.quarter_kelly.recommended_risk_pct}% / trade</div>
            <div className="kpi-sub mono">Full Kelly {diag.quarter_kelly.full_kelly_pct}%</div>
          </div>

          <div className="kpi-tile">
            <div className="kpi-label">CUSUM Strategy Health</div>
            <div className="kpi-value mono">
              <span className={`badge ${lightColor}`}>{diag.health_cusum.traffic_light}</span>
            </div>
            <div className="kpi-sub mono">Recent 10t EV: {fmtR(diag.health_cusum.recent_10_ev_r)}</div>
          </div>

          <div className="kpi-tile">
            <div className="kpi-label">2x Fee Stress &amp; Alpha</div>
            <div className={`kpi-value mono ${diag.benchmarks_and_stress.double_fee_stress.survives_2x_fees ? "text-bull" : "text-bear"}`}>
              {fmtR(diag.benchmarks_and_stress.double_fee_stress.stressed_ev_r)}
            </div>
            <div className="kpi-sub mono">
              vs B&amp;H: {fmtPct(diag.benchmarks_and_stress.alpha_vs_bnh_pct)} · Beats Rand {diag.benchmarks_and_stress.beats_random_entry_pct}%
            </div>
          </div>
        </div>

        {/* Why +EV Attribution + Devil's Advocate Audit */}
        <div className="split-2col">
          <div className="hw-card" style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <div style={{ fontWeight: 700, fontSize: "12px", color: "var(--cyan)" }}>
              <Activity size={12} style={{ verticalAlign: "-2px" }} /> Why Is This System +EV / -EV? (Session &amp; <TermTip term="regime" label="Regime" /> Attribution)
            </div>
            <div className="text-secondary" style={{ fontSize: "11.5px" }}>{diag.why_ev.headline}</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px", fontSize: "11px" }} className="mono">
              <div>
                <div className="text-muted" style={{ marginBottom: "3px" }}>BY SESSION (UTC)</div>
                {diag.why_ev.by_session.map((r) => (
                  <div key={r.group} style={{ display: "flex", justifyContent: "space-between" }}>
                    <span>{r.group} ({r.trades}t)</span>
                    <span className={r.total_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(r.total_r)}</span>
                  </div>
                ))}
              </div>
              <div>
                <div className="text-muted" style={{ marginBottom: "3px" }}>BY REGIME</div>
                {diag.why_ev.by_regime.map((r) => (
                  <div key={r.group} style={{ display: "flex", justifyContent: "space-between" }}>
                    <span>{r.group} ({r.trades}t)</span>
                    <span className={r.total_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(r.total_r)}</span>
                  </div>
                ))}
              </div>
            </div>
            {diag.funnel_advisor.length > 0 && (
              <div style={{ fontSize: "11px", color: "var(--amber)", borderTop: "1px solid var(--border-subtle)", paddingTop: "6px" }}>
                <strong>Funnel Advisor:</strong> {diag.funnel_advisor.join(" ")}
              </div>
            )}
          </div>

          <div className="hw-card" style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontWeight: 700, fontSize: "12px", color: "var(--violet)" }}>
                <ShieldAlert size={12} style={{ verticalAlign: "-2px" }} /> AI Devil&apos;s Advocate Pre-Promotion Audit
              </span>
              <span className={`badge ${diag.devils_advocate.readiness_score >= 70 ? "bull" : diag.devils_advocate.readiness_score >= 45 ? "amber" : "bear"}`}>
                {diag.devils_advocate.readiness_score}/100 · {diag.devils_advocate.verdict}
              </span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "4px", fontSize: "11.5px" }}>
              {diag.devils_advocate.strengths.slice(0, 3).map((s, i) => (
                <div key={`p-${i}`} className="text-bull" style={{ display: "flex", gap: "5px" }}>
                  <CheckCircle2 size={12} style={{ flexShrink: 0, marginTop: "2px" }} /> {s}
                </div>
              ))}
              {diag.devils_advocate.risks.slice(0, 3).map((r, i) => (
                <div key={`r-${i}`} className="text-amber" style={{ display: "flex", gap: "5px" }}>
                  <ShieldAlert size={12} style={{ flexShrink: 0, marginTop: "2px" }} /> {r}
                </div>
              ))}
            </div>
            {diag.loss_autopsies.length > 0 && (
              <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: "5px", fontSize: "11px" }} className="text-secondary">
                <strong>Top Loss Cause:</strong> <code>{diag.loss_autopsies[0].root_cause}</code> — {diag.loss_autopsies[0].explanation}
              </div>
            )}
          </div>
        </div>

        {/* Multi-Pair Robustness Results */}
        {batchRes && (
          <div className="hw-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
              <strong style={{ fontSize: "12px" }}>6-Pair Multi-Symbol Robustness Scan</strong>
              <span className={`badge ${batchRes.verified_multi_symbol ? "bull" : "amber"}`}>{batchRes.robustness_badge}</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "6px" }} className="mono">
              {batchRes.results.map((r) => (
                <div key={r.symbol} style={{ padding: "6px 8px", border: "1px solid var(--border-subtle)", borderRadius: "4px", fontSize: "11px" }}>
                  <div style={{ fontWeight: 700 }}>{r.symbol}</div>
                  <div className={r.expected_value_r >= 0 ? "text-bull" : "text-bear"}>
                    EV {fmtR(r.expected_value_r)} · PF {r.profit_factor}
                  </div>
                  <div className="text-muted">{r.trades}t · WR {r.win_rate_pct}%</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Pine Script v6 Export Box */}
        {pineCode && (
          <div className="hw-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
              <strong style={{ fontSize: "12px", color: "var(--cyan)" }}>TradingView Pine Script v6 (Ready to Paste)</strong>
              <button
                className="btn btn-sm btn-primary"
                onClick={() => {
                  navigator.clipboard?.writeText(pineCode);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1800);
                }}
              >
                <Copy size={11} /> {copied ? "Copied!" : "Copy Pine v6"}
              </button>
            </div>
            <pre className="mono" style={{ fontSize: "11px", maxHeight: "220px", overflow: "auto", background: "var(--bg-inset)", padding: "8px", borderRadius: "4px" }}>
              {pineCode}
            </pre>
          </div>
        )}

        {/* Rulebook Preview */}
        {rulebook && (
          <div className="hw-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
              <strong style={{ fontSize: "12px" }}>Plain-English Strategy Rulebook</strong>
              <button className="btn btn-sm" onClick={() => window.print()}>Print / Save PDF</button>
            </div>
            <pre className="mono" style={{ fontSize: "11px", whiteSpace: "pre-wrap", maxHeight: "200px", overflow: "auto", background: "var(--bg-inset)", padding: "8px", borderRadius: "4px" }}>
              {rulebook}
            </pre>
          </div>
        )}
      </div>
    </section>
  );
}
