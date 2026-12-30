"use client";

import { useState } from "react";
import { Eye, FlaskConical, Send, Sparkles, X } from "lucide-react";
import { apiFetch, fmtR } from "@/lib/api";
import type { ConsultantResponse, EyeHawkScreenContext, StrategySpec } from "@/lib/types";

export function FormattedAIMarkdown({ text }: { text: string }) {
  const lines = text.split("\n");
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "5px", fontSize: "12.5px", lineHeight: 1.5 }}>
      {lines.map((raw, li) => {
        const line = raw.trim();
        if (!line) return null;
        if (line.startsWith("### ")) {
          return (
            <div key={li} style={{ fontWeight: 700, color: "var(--cyan)", fontSize: "13px", marginTop: li > 0 ? "6px" : 0 }}>
              {line.slice(4)}
            </div>
          );
        }
        const bullet = line.startsWith("- ") ? line.slice(2) : line;
        const isBullet = line.startsWith("- ");
        const parts = bullet.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
        return (
          <div key={li} style={{ paddingLeft: isBullet ? "10px" : 0, borderLeft: isBullet ? "2px solid rgba(168,85,247,0.4)" : undefined }}>
            {parts.map((tok, ti) => {
              if (tok.startsWith("**") && tok.endsWith("**")) {
                return <strong key={ti} style={{ color: "var(--text-primary)" }}>{tok.slice(2, -2)}</strong>;
              }
              if (tok.startsWith("`") && tok.endsWith("`")) {
                return (
                  <code
                    key={ti}
                    className="mono"
                    style={{
                      background: "var(--bg-inset)",
                      border: "1px solid var(--border-subtle)",
                      padding: "1px 5px",
                      borderRadius: "3px",
                      color: "var(--amber)",
                      fontSize: "11.5px",
                    }}
                  >
                    {tok.slice(1, -1)}
                  </code>
                );
              }
              return <span key={ti}>{tok}</span>;
            })}
          </div>
        );
      })}
    </div>
  );
}

interface EyeHawkHUDProps {
  screenContext: EyeHawkScreenContext;
  onLoadRecommendedStrategy: (spec: StrategySpec) => void;
}

interface ChatMsg {
  role: "user" | "assistant";
  text: string;
  recommended?: StrategySpec | null;
  metrics?: { expected_value_r: number; win_rate_pct: number; profit_factor: number; total_trades: number } | null;
}

export default function EyeHawkHUD({ screenContext, onLoadRecommendedStrategy }: EyeHawkHUDProps) {
  const [open, setOpen] = useState(false);
  const [visionEnabled, setVisionEnabled] = useState(true);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: "assistant",
      text: "### EyeHawk Vision Co-Pilot Ready\n- I can see your active screen tab, pair, RSI/CHoCH signals, and backtest settings.\n- Ask me **\"Give me a verified +EV system for this pair\"** or **\"What does 40 RSI + CHoCH mean here and how did it backtest?\"**",
    },
  ]);

  async function askEyeHawk(promptText: string) {
    const q = promptText.trim();
    if (!q || busy) return;
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setInput("");
    setBusy(true);
    try {
      const res = await apiFetch<ConsultantResponse>("/api/consultant/query", {
        method: "POST",
        body: JSON.stringify({
          message: q,
          symbol: screenContext.selected_symbol,
          timeframe: screenContext.timeframe || "1h",
          include_journal_context: true,
          include_macro_news: true,
          eyehawk_screen_context: visionEnabled ? screenContext : null,
        }),
      });
      const recSpec = (res.structured_data?.recommended_strategy as StrategySpec | undefined) || null;
      const recMetrics = (res.structured_data?.recommended_metrics as ChatMsg["metrics"]) || null;
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          recommended: recSpec,
          metrics: recMetrics,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Error: ${err instanceof Error ? err.message : "Consultant query failed"}` },
      ]);
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <button
        id="btn-eyehawk-fab"
        className="eyehawk-fab"
        onClick={() => setOpen(true)}
        title="Open EyeHawk Screen-Aware AI Co-Pilot on any tab"
      >
        <Eye size={15} style={{ color: "#c084fc" }} />
        <span>EyeHawk AI</span>
        <span className="badge violet mono" style={{ fontSize: "9.5px" }}>
          {screenContext.active_tab} · {screenContext.selected_symbol}
        </span>
      </button>
    );
  }

  return (
    <aside id="eyehawk-drawer" className="eyehawk-drawer" aria-label="EyeHawk AI Co-Pilot">
      <div
        style={{
          padding: "10px 13px",
          background: "linear-gradient(90deg, rgba(168,85,247,0.22), rgba(34,211,238,0.1))",
          borderBottom: "1px solid var(--border-subtle)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "8px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "7px" }}>
          <Eye size={15} style={{ color: "#c084fc" }} />
          <div>
            <div style={{ fontWeight: 700, fontSize: "12.5px" }}>EyeHawk Screen-Aware AI</div>
            <div className="mono" style={{ fontSize: "10px", color: "var(--cyan)" }}>
              WATCHING: {screenContext.active_tab.toUpperCase()} · {screenContext.selected_symbol}
            </div>
          </div>
        </div>
        <div style={{ display: "flex", gap: "5px", alignItems: "center" }}>
          <button
            className={`btn btn-sm mono ${visionEnabled ? "btn-violet" : ""}`}
            onClick={() => setVisionEnabled((v) => !v)}
            title="Toggle EyeHawk live screen telemetry reading"
          >
            {visionEnabled ? "VISION ON" : "VISION OFF"}
          </button>
          <button id="btn-eyehawk-close" className="btn btn-sm" onClick={() => setOpen(false)} aria-label="Close EyeHawk">
            <X size={13} />
          </button>
        </div>
      </div>

      {/* Quick Context Chips */}
      <div style={{ padding: "7px 10px", borderBottom: "1px solid var(--border-subtle)", display: "flex", gap: "5px", flexWrap: "wrap" }}>
        <button
          className="btn btn-sm btn-violet"
          disabled={busy}
          onClick={() =>
            askEyeHawk(`Recommend a verified positive EV system and exact parameters for ${screenContext.selected_symbol}`)
          }
        >
          <Sparkles size={11} /> Find +EV System
        </button>
        <button
          className="btn btn-sm btn-cyan"
          disabled={busy}
          onClick={() =>
            askEyeHawk(
              `What does ${screenContext.focus_rsi ?? 40} RSI and CHoCH mean for ${screenContext.selected_symbol}, does this indicate higher short-term long potential, and how did it backtest?`
            )
          }
        >
          Explain RSI + CHoCH on Screen
        </button>
      </div>

      {/* Messages */}
      <div style={{ padding: "11px", overflowY: "auto", flex: 1, display: "flex", flexDirection: "column", gap: "10px" }}>
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              alignSelf: m.role === "user" ? "flex-end" : "flex-start",
              maxWidth: "94%",
              padding: "9px 11px",
              borderRadius: "6px",
              background: m.role === "user" ? "var(--violet-dim)" : "var(--bg-elevated)",
              border: m.role === "user" ? "1px solid rgba(168,85,247,0.45)" : "1px solid var(--border-subtle)",
            }}
          >
            {m.role === "user" ? <div style={{ fontSize: "12.5px" }}>{m.text}</div> : <FormattedAIMarkdown text={m.text} />}
            {m.recommended && (
              <div
                style={{
                  marginTop: "9px",
                  padding: "8px 10px",
                  borderRadius: "5px",
                  background: "var(--bull-dim)",
                  border: "1px solid rgba(16,185,129,0.45)",
                  display: "flex",
                  flexDirection: "column",
                  gap: "6px",
                }}
              >
                <div className="mono" style={{ fontSize: "11px", color: "var(--bull)", fontWeight: 700 }}>
                  {m.recommended.name}
                  {m.metrics ? ` · EV ${fmtR(m.metrics.expected_value_r)} · WR ${m.metrics.win_rate_pct}%` : ""}
                </div>
                <button
                  id={`btn-eyehawk-load-${idx}`}
                  className="btn btn-sm btn-bull"
                  onClick={() => onLoadRecommendedStrategy(m.recommended!)}
                >
                  <FlaskConical size={11} /> Load &amp; Backtest This System in Lab
                </button>
              </div>
            )}
          </div>
        ))}
        {busy && <div className="mono text-violet" style={{ fontSize: "11.5px" }}>EyeHawk running causal lakehouse verification...</div>}
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          askEyeHawk(input);
        }}
        style={{ padding: "9px 10px", borderTop: "1px solid var(--border-subtle)", display: "flex", gap: "6px" }}
      >
        <input
          id="input-eyehawk-query"
          className="input"
          placeholder={`Ask EyeHawk about ${screenContext.active_tab} or +EV setups...`}
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button id="btn-eyehawk-send" type="submit" className="btn btn-violet" disabled={busy}>
          <Send size={13} />
        </button>
      </form>
    </aside>
  );
}
