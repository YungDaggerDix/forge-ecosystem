"use client";

import { useEffect, useState } from "react";
import { Play, Sparkles, ShieldCheck } from "lucide-react";
import EquityChart from "@/components/EquityChart";
import { apiFetch, fmtPct, fmtPrice, fmtR, fmtShortTime, fmtUsd } from "@/lib/api";
import type { BacktestReport, StrategySpec } from "@/lib/types";

export default function BacktestLabView({ defaultSymbol }: { defaultSymbol: string }) {
  const [presets, setPresets] = useState<StrategySpec[]>([]);
  const [prompt, setPrompt] = useState(
    "Price trending above 12/21 EMA on 30m with a 4H close above key resistance level for continuation long trade on BTCUSDT"
  );
  const [activeSpec, setActiveSpec] = useState<StrategySpec | null>(null);
  const [compilerNotes, setCompilerNotes] = useState<string[]>([]);
  const [compilerUsed, setCompilerUsed] = useState<string>("");

  const [symbol, setSymbol] = useState(defaultSymbol || "BTCUSDT");
  const [days, setDays] = useState(90);
  const [capital, setCapital] = useState(10000);
  const [compiling, setCompiling] = useState(false);
  const [running, setRunning] = useState(false);
  const [report, setReport] = useState<BacktestReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ strategies: StrategySpec[] }>("/api/strategies")
      .then((res) => {
        setPresets(res.strategies);
        if (res.strategies.length > 0 && !activeSpec) {
          setActiveSpec(res.strategies[0]);
        }
      })
      .catch(() => {});
  }, [activeSpec]);

  async function handleCompile() {
    setCompiling(true);
    setError(null);
    try {
      const res = await apiFetch<{
        strategy: StrategySpec;
        compiler_used: string;
        audit_notes: string[];
      }>("/api/strategies/compile", {
        method: "POST",
        body: JSON.stringify({ prompt, default_symbol: symbol }),
      });
      setActiveSpec(res.strategy);
      setCompilerNotes(res.audit_notes);
      setCompilerUsed(res.compiler_used);
      if (res.strategy.symbols.length > 0) setSymbol(res.strategy.symbols[0]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Compilation failed");
    } finally {
      setCompiling(false);
    }
  }

  async function handleRunBacktest() {
    if (!activeSpec) return;
    setRunning(true);
    setError(null);
    try {
      const res = await apiFetch<BacktestReport>("/api/backtest/run", {
        method: "POST",
        body: JSON.stringify({
          strategy: activeSpec,
          symbol,
          days,
          initial_capital: capital,
          run_monte_carlo: true,
          monte_carlo_runs: 500,
        }),
      });
      setReport(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backtest failed");
    } finally {
      setRunning(false);
    }
  }

  const gradeClass = (g: string) => (g === "A+" || g === "A" || g === "B" ? "good" : g === "C" ? "mid" : "bad");

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Strategy Compiler &amp; Anti-Lookahead Backtest Lab</h1>
          <p>
            Translate natural-language trading systems into auditable causal AST rules and evaluate Expected Value (EV), Walk-Forward Out-of-Sample stability, and Monte Carlo drawdowns.
          </p>
        </div>
        <span className="badge bull">
          <ShieldCheck size={12} /> Strict Zero-Lookahead HTF Close Alignment
        </span>
      </div>

      {error && <div className="alert-banner">{error}</div>}

      <div className="split-2col">
        {/* Left: NL Compiler + Presets */}
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">1. Natural-Language Strategy Specification</span>
            <select
              id="select-strategy-preset"
              className="select"
              style={{ width: "auto", maxWidth: "280px", padding: "4px 8px", fontSize: "11.5px" }}
              value={activeSpec?.strategy_id || ""}
              onChange={(e) => {
                const found = presets.find((p) => p.strategy_id === e.target.value);
                if (found) {
                  setActiveSpec(found);
                  if (found.natural_language_prompt) setPrompt(found.natural_language_prompt);
                  setCompilerNotes(["Loaded audited built-in strategy preset."]);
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
              placeholder="Describe your trading system: e.g. Price trending above 12/21 EMA with a 4H close above key level for continuation on 30m BTCUSDT..."
            />
            <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
              <button id="btn-compile-strategy" className="btn" onClick={handleCompile} disabled={compiling}>
                <Sparkles size={13} /> {compiling ? "Compiling AST..." : "Compile to Deterministic AST"}
              </button>
              {compilerUsed && <span className="badge mono">Compiler: {compilerUsed}</span>}
            </div>
            {compilerNotes.length > 0 && (
              <div style={{ fontSize: "12px", color: "var(--text-secondary)", display: "flex", flexDirection: "column", gap: "3px" }}>
                {compilerNotes.map((n, i) => (
                  <div key={i}>• {n}</div>
                ))}
              </div>
            )}

            {/* Simulation Parameters */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
                gap: "8px",
                paddingTop: "8px",
                borderTop: "1px solid var(--border-subtle)",
              }}
            >
              <div className="field-group">
                <label className="field-label" htmlFor="bt-symbol">Pair</label>
                <input
                  id="bt-symbol"
                  className="input mono"
                  value={symbol}
                  onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="bt-days">History Window</label>
                <select
                  id="bt-days"
                  className="select mono"
                  value={days}
                  onChange={(e) => setDays(Number(e.target.value))}
                >
                  <option value={30}>30 Days</option>
                  <option value={60}>60 Days</option>
                  <option value={90}>90 Days</option>
                  <option value={180}>180 Days</option>
                  <option value={365}>365 Days (1 Yr)</option>
                </select>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="bt-capital">Account Capital ($)</label>
                <input
                  id="bt-capital"
                  type="number"
                  className="input mono"
                  value={capital}
                  onChange={(e) => setCapital(Number(e.target.value))}
                />
              </div>
            </div>

            <button
              id="btn-run-backtest"
              className="btn btn-primary"
              onClick={handleRunBacktest}
              disabled={running || !activeSpec}
              style={{ width: "100%", padding: "10px" }}
            >
              <Play size={14} /> {running ? "Simulating Causal Bars & Monte Carlo..." : "Run Anti-Lookahead Backtest"}
            </button>
          </div>
        </section>

        {/* Right: Compiled Deterministic AST Inspector */}
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">2. Auditable Strategy AST (Verified Rules)</span>
            {activeSpec && (
              <span className={`badge mono ${activeSpec.direction === "LONG" ? "bull" : "bear"}`}>
                {activeSpec.direction} · {activeSpec.execution_timeframe} / {activeSpec.htf_timeframe}
              </span>
            )}
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            {activeSpec ? (
              <>
                <div style={{ fontWeight: 600 }}>{activeSpec.name}</div>
                <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                  {activeSpec.trend_filters.map((c, idx) => (
                    <span key={`tf-${idx}`} className="badge cyan mono">
                      FILTER: {c.kind} ({c.timeframe})
                    </span>
                  ))}
                  {activeSpec.entry_triggers.map((c, idx) => (
                    <span key={`tr-${idx}`} className="badge amber mono">
                      TRIGGER: {c.kind} ({c.timeframe})
                    </span>
                  ))}
                </div>
                <div className="mono" style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                  SL: {activeSpec.risk_model.stop_loss_type} ({activeSpec.risk_model.stop_loss_value}) · TPs:{" "}
                  {activeSpec.risk_model.take_profit_rr.map((r) => `${r}R`).join(" / ")} · BE @{" "}
                  {activeSpec.risk_model.move_sl_to_be_at_r ?? "Off"}R · Risk {activeSpec.risk_model.risk_per_trade_pct}%
                </div>
                <pre className="code-block">{JSON.stringify(activeSpec, null, 2)}</pre>
              </>
            ) : (
              <div className="text-muted">Compile or choose a strategy preset to inspect its deterministic AST.</div>
            )}
          </div>
        </section>
      </div>

      {/* Backtest Report Output */}
      {report && (
        <>
          {report.warnings.length > 0 && (
            <div className="alert-banner">
              <strong>Quant Audit Warnings:</strong> {report.warnings.join(" ")}
            </div>
          )}

          {/* KPI Strip */}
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
              <div style={{ padding: "8px", background: "#0c1117" }}>
                <EquityChart
                  primary={report.equity_curve.map((pt) => ({
                    time: Math.floor(pt.timestamp / 1000),
                    value: pt.equity,
                  }))}
                  primaryLabel="Equity ($)"
                  height={235}
                />
              </div>
            </section>

            <section className="panel">
              <div className="panel-header">
                <span className="panel-title">Walk-Forward OOS &amp; Monte Carlo Stress Test</span>
              </div>
              <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                {report.walk_forward ? (
                  <div>
                    <div className="kpi-label" style={{ marginBottom: "6px" }}>Walk-Forward Split (65% In-Sample vs 35% Out-of-Sample)</div>
                    <div className="split-even">
                      <div className="hw-card">
                        <div className="text-muted">In-Sample ({report.walk_forward.in_sample_trades} trades)</div>
                        <div className="mono" style={{ fontSize: "15px", fontWeight: 600 }}>
                          EV {fmtR(report.walk_forward.in_sample_ev_r)} · PF {report.walk_forward.in_sample_profit_factor}
                        </div>
                      </div>
                      <div className="hw-card">
                        <div className="text-muted">Out-of-Sample ({report.walk_forward.out_of_sample_trades} trades)</div>
                        <div className={`mono ${report.walk_forward.out_of_sample_ev_r >= 0 ? "text-bull" : "text-bear"}`} style={{ fontSize: "15px", fontWeight: 600 }}>
                          EV {fmtR(report.walk_forward.out_of_sample_ev_r)} · PF {report.walk_forward.out_of_sample_profit_factor}
                        </div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-muted">Need at least 6 trades for Walk-Forward split.</div>
                )}

                {report.monte_carlo && (
                  <div>
                    <div className="kpi-label" style={{ marginBottom: "6px" }}>
                      Monte Carlo Bootstrap ({report.monte_carlo.simulations} Resampled Equity Paths)
                    </div>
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
                  </div>
                )}

                {Object.keys(report.regime_breakdown).length > 0 && (
                  <div>
                    <div className="kpi-label" style={{ marginBottom: "4px" }}>Expectancy by Market Regime</div>
                    <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                      {Object.entries(report.regime_breakdown).map(([reg, st]) => (
                        <span key={reg} className={`badge mono ${st.ev_r >= 0 ? "bull" : "bear"}`}>
                          {reg}: {fmtR(st.ev_r)} ({st.trades}t, {st.win_rate_pct}%)
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </section>
          </div>

          {/* Trade Ledger */}
          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">Simulated Trade Ledger ({report.trades.length} trades — net of fees, slippage &amp; funding)</span>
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
