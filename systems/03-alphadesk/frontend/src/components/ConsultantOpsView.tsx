"use client";

import { useEffect, useState } from "react";
import { Brain, Cpu, FlaskConical, HardDrive, PauseCircle, PlayCircle, Send, Wrench } from "lucide-react";
import { FormattedAIMarkdown } from "@/components/EyeHawkHUD";
import { apiFetch, fmtR } from "@/lib/api";
import type { ConsultantResponse, HealthSnapshot, MLModelStatus, StrategySpec } from "@/lib/types";

interface ChatTurn {
  role: "user" | "assistant";
  content: string;
  recommended?: StrategySpec | null;
  recMetrics?: { expected_value_r: number; win_rate_pct: number; profit_factor: number } | null;
  meta?: {
    provider: string;
    model: string;
    tools: string[];
    citations: string[];
  };
}

const QUICK_PROMPTS = [
  "Give me verified positive EV system ideas and exact Limit FVG / Exact 1R Swing parameters for this pair.",
  "What does 40 RSI with a bullish CHoCH mean on this pair, and how did that setup backtest historically?",
  "Analyze live 12/21 EMA alignment, upcoming MacroPulse red-folder catalysts, and event-adjusted 1% risk size.",
  "Review my missed-trade execution leakage and tell me if discretionary skips are helping or hurting.",
];

export default function ConsultantOpsView({
  symbol,
  health,
  onRefreshHealth,
  incomingPrompt,
  onClearIncomingPrompt,
  onLoadRecommendedStrategy,
}: {
  symbol: string;
  health: HealthSnapshot | null;
  onRefreshHealth: () => Promise<void>;
  incomingPrompt?: string | null;
  onClearIncomingPrompt?: () => void;
  onLoadRecommendedStrategy?: (spec: StrategySpec) => void;
}) {
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      role: "assistant",
      content:
        "### AlphaDesk v5 EyeHawk & Positive-EV Strategy Architect Online\n- Connected to live exchange orderflow, **Empirical +EV Blueprint Discovery**, MacroPulse Calendar, VeloFlow, and your Missed-Trade Journal.\n- Ask **\"ideas for systems and parameters for positive EV system\"** to run live historical validation and load a verified `+EV` strategy in 1 click!",
      meta: {
        provider: "eyehawk_v5_ready",
        model: "alphadesk-v5-ev-architect",
        tools: ["discover_positive_ev_systems", "eyehawk_screen_vision", "macropulse", "journal_leakage"],
        citations: [],
      },
    },
  ]);
  const [sending, setSending] = useState(false);
  const [training, setTraining] = useState(false);
  const [togglingPause, setTogglingPause] = useState(false);
  const [mlStatus, setMlStatus] = useState<MLModelStatus | null>(health?.ml_brain ?? null);
  const [error, setError] = useState<string | null>(null);

  const effectiveMl = mlStatus || health?.ml_brain || null;

  async function sendQuestion(q: string) {
    const trimmed = q.trim();
    if (!trimmed) return;
    setSending(true);
    setError(null);
    const nextHistory = [...turns, { role: "user" as const, content: trimmed }];
    setTurns(nextHistory);
    setInput("");

    try {
      const res = await apiFetch<ConsultantResponse>("/api/consultant/query", {
        method: "POST",
        body: JSON.stringify({
          message: trimmed,
          symbol,
          timeframe: "1h",
          include_journal_context: true,
          include_macro_news: true,
          history: nextHistory.slice(-6).map((t) => ({ role: t.role, content: t.content })),
        }),
      });
      setTurns((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          recommended: (res.structured_data?.recommended_strategy as StrategySpec | undefined) || null,
          recMetrics: (res.structured_data?.recommended_metrics as ChatTurn["recMetrics"]) || null,
          meta: {
            provider: res.provider_used,
            model: res.model_used,
            tools: res.tools_executed,
            citations: res.citations,
          },
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Consultant query failed");
    } finally {
      setSending(false);
    }
  }

  useEffect(() => {
    if (incomingPrompt && !sending) {
      const p = incomingPrompt;
      onClearIncomingPrompt?.();
      sendQuestion(p);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [incomingPrompt]);

  async function handleTrainML() {
    setTraining(true);
    setError(null);
    try {
      const res = await apiFetch<MLModelStatus>("/api/ml/train", {
        method: "POST",
        body: JSON.stringify({
          symbols: ["BTCUSDT", "ETHUSDT", "SOLUSDT"],
          timeframe: "30m",
          htf_timeframe: "4h",
          days: 90,
        }),
      });
      setMlStatus(res);
      await onRefreshHealth();
    } catch (err) {
      setError(err instanceof Error ? err.message : "ML training failed");
    } finally {
      setTraining(false);
    }
  }

  async function handleToggleGamingPause() {
    if (!health) return;
    setTogglingPause(true);
    try {
      await apiFetch("/api/meshgpu/gaming-pause", {
        method: "POST",
        body: JSON.stringify({ paused: !health.meshgpu.gaming_pause_active }),
      });
      await onRefreshHealth();
    } finally {
      setTogglingPause(false);
    }
  }

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Dual-Brain AI Crypto Consultant &amp; MeshGPU Hardware Ops</h1>
          <p>
            Brain 1 (Purged-CV LightGBM) + Brain 2 (ForexFactory Macro &amp; News-Aware Quant Consultant routed via System 4 MeshGPU to your RTX 5060 Ti 16 GB or free cloud fallback).
          </p>
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}

      <div className="split-2col">
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Brain size={14} className="text-cyan" /> Brain 2 — News-Aware AI Quant Consultant ({symbol})
            </span>
            <span className="badge mono">
              {health?.meshgpu.local_ollama_online ? `5060 Ti Ollama (${health.meshgpu.local_ollama_model})` : "Cloud / Deterministic"}
            </span>
          </div>

          <div style={{ padding: "8px 12px", borderBottom: "1px solid var(--border-subtle)", display: "flex", gap: "6px", flexWrap: "wrap" }}>
            {QUICK_PROMPTS.map((qp, idx) => (
              <button
                key={idx}
                id={`quick-prompt-${idx}`}
                className="btn btn-sm"
                onClick={() => sendQuestion(qp)}
                disabled={sending}
                style={{ fontSize: "11px" }}
              >
                {qp.slice(0, 56)}…
              </button>
            ))}
          </div>

          <div className="chat-stream">
            {turns.map((turn, idx) => (
              <div key={idx} className={`chat-bubble ${turn.role}`}>
                {turn.role === "user" ? (
                  <div className="chat-pre">{turn.content}</div>
                ) : (
                  <FormattedAIMarkdown text={turn.content} />
                )}
                {turn.recommended && onLoadRecommendedStrategy && (
                  <div
                    style={{
                      marginTop: "10px",
                      padding: "9px 11px",
                      borderRadius: "6px",
                      background: "var(--bull-dim)",
                      border: "1px solid rgba(16,185,129,0.45)",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: "10px",
                      flexWrap: "wrap",
                    }}
                  >
                    <span className="mono" style={{ fontSize: "11.5px", color: "var(--bull)", fontWeight: 700 }}>
                      {turn.recommended.name}
                      {turn.recMetrics ? ` · EV ${fmtR(turn.recMetrics.expected_value_r)} · WR ${turn.recMetrics.win_rate_pct}%` : ""}
                    </span>
                    <button
                      className="btn btn-sm btn-bull"
                      onClick={() => onLoadRecommendedStrategy(turn.recommended!)}
                    >
                      <FlaskConical size={11} /> Load &amp; Backtest in Lab
                    </button>
                  </div>
                )}
                {turn.meta && (
                  <div style={{ marginTop: "8px", paddingTop: "6px", borderTop: "1px solid var(--border-subtle)", display: "flex", gap: "6px", flexWrap: "wrap", fontSize: "10.5px" }}>
                    <span className="badge mono">{turn.meta.provider}</span>
                    {turn.meta.tools.map((t, i) => (
                      <span key={i} className="badge cyan mono">
                        <Wrench size={10} /> {t}
                      </span>
                    ))}
                    {turn.meta.citations.map((c, i) => (
                      <span key={i} className="badge amber mono">KB: {c}</span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendQuestion(input);
            }}
            style={{
              display: "flex",
              gap: "8px",
              padding: "10px 12px",
              borderTop: "1px solid var(--border-subtle)",
              background: "var(--bg-elevated)",
            }}
          >
            <input
              id="input-consultant-chat"
              className="input"
              placeholder={`Ask about ${symbol} regime, ForexFactory catalysts, news impact, EV, or entered trade risk...`}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
            />
            <button id="btn-send-consultant" className="btn btn-primary" type="submit" disabled={sending || !input.trim()}>
              <Send size={13} /> {sending ? "Analyzing..." : "Ask"}
            </button>
          </form>
        </section>

        <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <Cpu size={14} className="text-bull" /> Brain 1 — Quant ML Engine (Triple-Barrier LightGBM)
              </span>
              <span className={`badge ${effectiveMl?.trained ? "bull" : "amber"}`}>
                {effectiveMl?.trained ? "CALIBRATED" : "UNTRAINED PRIOR"}
              </span>
            </div>
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              <p style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                Trains a strictly causal 21-feature Triple-Barrier classifier using <strong>Purged K-Fold CV with a 24-bar embargo gap</strong> (zero temporal leakage). Scales seamlessly onto your home Ryzen 7 9700X + RTX 5060 Ti 16 GB.
              </p>

              {effectiveMl?.trained && (
                <div className="mono" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px", fontSize: "12px" }}>
                  <div className="hw-card">
                    <div className="text-muted">Purged CV ROC-AUC</div>
                    <strong className="text-bull">{effectiveMl.purged_cv_roc_auc?.toFixed(4)}</strong>
                  </div>
                  <div className="hw-card">
                    <div className="text-muted">Brier Calibration</div>
                    <strong>{effectiveMl.purged_cv_brier_score?.toFixed(4)}</strong>
                  </div>
                  <div className="hw-card">
                    <div className="text-muted">Labeled Samples</div>
                    <strong>{effectiveMl.samples_trained.toLocaleString()}</strong>
                  </div>
                  <div className="hw-card">
                    <div className="text-muted">Accelerator</div>
                    <strong>{effectiveMl.hardware_accelerator}</strong>
                  </div>
                </div>
              )}

              {effectiveMl?.trained && Object.keys(effectiveMl.feature_importances).length > 0 && (
                <div>
                  <div className="kpi-label" style={{ marginBottom: "6px" }}>Top Causal Feature Importances</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                    {Object.entries(effectiveMl.feature_importances).slice(0, 6).map(([feat, imp]) => (
                      <div key={feat} style={{ display: "grid", gridTemplateColumns: "125px 1fr 44px", alignItems: "center", gap: "8px", fontSize: "11.5px" }}>
                        <span className="mono text-secondary">{feat}</span>
                        <div className="meter-track">
                          <div className="meter-fill" style={{ width: `${Math.min(100, Math.round(imp * 450))}%` }} />
                        </div>
                        <span className="mono text-muted" style={{ textAlign: "right" }}>{(imp * 100).toFixed(1)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <button id="btn-train-ml" className="btn btn-bull" onClick={handleTrainML} disabled={training}>
                <Cpu size={13} /> {training ? "Syncing 90d Parquet & Running Purged CV..." : "Train Quant ML Brain (BTC / ETH / SOL 90d)"}
              </button>
            </div>
          </section>

          {health && (
            <section className="panel">
              <div className="panel-header">
                <span className="panel-title">
                  <HardDrive size={14} className="text-amber" /> System 4: MeshGPU Core &amp; NVMe Guard
                </span>
                <span className="badge mono">{health.meshgpu.vram_profile}</span>
              </div>
              <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "10px", fontSize: "12px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <div style={{ fontWeight: 600 }}>Home RTX 5060 Ti 16 GB Ollama Link</div>
                    <div className="text-muted mono" style={{ fontSize: "11px" }}>
                      Model: {health.meshgpu.local_ollama_model} · Ryzen 7 9700X · 32GB DDR5
                    </div>
                  </div>
                  <span className={`badge ${health.meshgpu.local_ollama_online ? "bull" : "amber"}`}>
                    {health.meshgpu.gaming_pause_active
                      ? "GAMING PAUSE"
                      : health.meshgpu.local_ollama_online
                      ? "ONLINE"
                      : "CLOUD FALLBACK"}
                  </span>
                </div>

                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }} className="mono">
                    <span>ZSTD Parquet Lakehouse (1 TB NVMe Cap)</span>
                    <span>{health.storage.used_mb} MB / {health.storage.max_nvme_cap_gb} GB</span>
                  </div>
                  <div className="meter-track">
                    <div className="meter-fill amber" style={{ width: `${Math.max(2, Math.min(100, health.storage.utilization_pct))}%` }} />
                  </div>
                </div>

                <button
                  id="btn-gaming-pause"
                  className={`btn ${health.meshgpu.gaming_pause_active ? "btn-bull" : "btn-amber"}`}
                  onClick={handleToggleGamingPause}
                  disabled={togglingPause}
                >
                  {health.meshgpu.gaming_pause_active ? (
                    <><PlayCircle size={14} /> Resume Local RTX 5060 Ti Workers</>
                  ) : (
                    <><PauseCircle size={14} /> Enable Gaming / Desktop Pause Mode</>
                  )}
                </button>
              </div>
            </section>
          )}
        </div>
      </div>
    </>
  );
}
