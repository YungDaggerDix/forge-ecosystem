"use client";

import { useState } from "react";
import { ArrowRight, CheckCircle2, Play, RotateCcw, TrendingUp } from "lucide-react";

/**
 * Tailored interactive product showcase widgets rendered inside each bespoke /p/[slug] Hero.
 * Every product feels authentically engineered for its own audience—never a generic template.
 */
export default function ProductShowcaseHero({ slug }: { slug: string }) {
  // 1. AlphaDesk Quant Interactive +EV System Preview
  const [strategyIdx, setStrategyIdx] = useState(0);
  // 2. ApexAudit Interactive Before -> After Score & ROI Preview
  const [showAfter, setShowAfter] = useState(true);
  // 3. ChartForge Interactive Zero-Hindsight Replay Bar Stepper
  const [replayBars, setReplayBars] = useState(6);

  if (slug === "alphadesk") {
    const presets = [
      { name: "4H Sweep + CHoCH (FVG Limit)", ev: "+0.54R", wr: "56.2%", pf: "2.31", sl: "-1.00R Exact", dd: "-3.4%" },
      { name: "1D Macro Supertrend Runner", ev: "+0.89R", wr: "52.4%", pf: "2.94", sl: "-1.00R Exact", dd: "-2.9%" },
      { name: "1H VeloFlow CVD Absorption", ev: "+0.41R", wr: "58.0%", pf: "2.08", sl: "-1.00R Exact", dd: "-4.1%" },
    ];
    const active = presets[strategyIdx];
    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "14px", borderBottom: "1px solid var(--fl-border)" }}>
          <span className="fl-mono" style={{ fontSize: "11.5px", color: "var(--fl-muted)" }}>ALPHADESK // CAUSAL BACKTEST LAB</span>
          <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-signal)", fontWeight: 600 }}>ZERO LOOKAHEAD</span>
        </div>

        <div style={{ display: "flex", gap: "6px", marginTop: "14px", flexWrap: "wrap" }}>
          {presets.map((p, i) => (
            <button
              key={p.name}
              onClick={() => setStrategyIdx(i)}
              className={`fl-btn fl-btn-sm ${strategyIdx === i ? "fl-btn-primary" : ""}`}
              style={{ fontSize: "11.5px", padding: "6px 10px" }}
            >
              {p.name.split(" (")[0]}
            </button>
          ))}
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "10px", marginTop: "16px" }} className="fl-mono">
          <div className="fl-card-flat" style={{ padding: "12px" }}>
            <div style={{ fontSize: "10.5px", color: "var(--fl-muted)" }}>EXPECTED VALUE</div>
            <div style={{ fontSize: "20px", fontWeight: 700, color: "var(--fl-signal)", marginTop: "3px" }}>{active.ev}</div>
          </div>
          <div className="fl-card-flat" style={{ padding: "12px" }}>
            <div style={{ fontSize: "10.5px", color: "var(--fl-muted)" }}>PROFIT FACTOR</div>
            <div style={{ fontSize: "20px", fontWeight: 700, marginTop: "3px" }}>{active.pf}</div>
          </div>
          <div className="fl-card-flat" style={{ padding: "12px" }}>
            <div style={{ fontSize: "10.5px", color: "var(--fl-muted)" }}>STOP LOSS CAP</div>
            <div style={{ fontSize: "16px", fontWeight: 700, color: "var(--fl-signal)", marginTop: "6px" }}>{active.sl}</div>
          </div>
        </div>

        {/* Clean SVG Equity Curve */}
        <div style={{ marginTop: "16px", padding: "14px", background: "var(--fl-bg)", borderRadius: "8px", border: "1px solid var(--fl-border)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "11px", color: "var(--fl-muted)", marginBottom: "8px" }} className="fl-mono">
            <span>WIN RATE {active.wr} · MAX DD {active.dd}</span>
            <span>EXACT 1.00R FEE-INCLUSIVE</span>
          </div>
          <svg viewBox="0 0 320 76" style={{ width: "100%", height: "76px", display: "block" }}>
            <polyline
              fill="none"
              stroke="var(--fl-signal)"
              strokeWidth="2.2"
              points={
                strategyIdx === 0
                  ? "0,64 32,58 64,61 96,49 128,52 160,38 192,41 224,28 256,22 288,16 320,10"
                  : strategyIdx === 1
                  ? "0,68 35,62 70,54 105,57 140,42 175,35 210,37 245,21 280,15 320,6"
                  : "0,62 32,56 64,51 96,54 128,44 160,40 192,33 224,35 256,26 288,19 320,14"
              }
            />
          </svg>
        </div>
      </div>
    );
  }

  if (slug === "apexaudit") {
    return (
      <div className="fl-card" style={{ padding: "24px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "14px", borderBottom: "1px solid var(--fl-border)" }}>
          <span className="fl-mono" style={{ fontSize: "11.5px", color: "var(--fl-muted)" }}>APEXAUDIT // LIVE CLIENT PROOF</span>
          <div className="fl-seg">
            <button className={!showAfter ? "active" : ""} onClick={() => setShowAfter(false)}>Before Audit</button>
            <button className={showAfter ? "active" : ""} onClick={() => setShowAfter(true)}>After FixForge</button>
          </div>
        </div>

        <div style={{ marginTop: "18px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <div style={{ fontSize: "12px", color: "var(--fl-muted)" }}>Sample Prospect: Summit Dental Studio</div>
            <div style={{ fontSize: "19px", fontWeight: 700, marginTop: "2px" }}>
              {showAfter ? "Conversion-Ready Fixed Preview" : "7 Revenue-Leaking Flaws Detected"}
            </div>
          </div>
          <div
            className="fl-mono"
            style={{
              fontSize: "28px",
              fontWeight: 700,
              color: showAfter ? "var(--fl-signal)" : "var(--fl-danger)",
            }}
          >
            {showAfter ? "96/100" : "38/100"}
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px", marginTop: "16px", fontSize: "12.5px" }}>
          <div className="fl-card-flat" style={{ padding: "12px" }}>
            <div style={{ color: "var(--fl-muted)", fontSize: "11px" }}>MOBILE LOAD SPEED</div>
            <div className="fl-mono" style={{ fontWeight: 700, fontSize: "15px", marginTop: "3px", color: showAfter ? "var(--fl-signal)" : "var(--fl-danger)" }}>
              {showAfter ? "0.9s (Pass)" : "6.4s (High Bounce)"}
            </div>
          </div>
          <div className="fl-card-flat" style={{ padding: "12px" }}>
            <div style={{ color: "var(--fl-muted)", fontSize: "11px" }}>LEAD CAPTURE &amp; AI CHAT</div>
            <div className="fl-mono" style={{ fontWeight: 700, fontSize: "15px", marginTop: "3px", color: showAfter ? "var(--fl-signal)" : "var(--fl-warn)" }}>
              {showAfter ? "24/7 RAG Receptionist" : "Broken Form · No CTA"}
            </div>
          </div>
        </div>

        <div
          style={{
            marginTop: "16px",
            padding: "13px 15px",
            borderRadius: "8px",
            background: showAfter ? "var(--fl-signal-soft)" : "var(--fl-warn-soft)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontSize: "13px",
            fontWeight: 600,
          }}
        >
          <span>{showAfter ? "Estimated Monthly Recovered Pipeline" : "Estimated Monthly Leaked Pipeline"}</span>
          <span className="fl-mono" style={{ color: showAfter ? "var(--fl-signal)" : "var(--fl-warn)" }}>
            {showAfter ? "+$4,200 / mo" : "-$4,200 / mo"}
          </span>
        </div>
      </div>
    );
  }

  if (slug === "macropulse") {
    const events = [
      { impact: "HIGH", ccy: "USD", title: "US CPI YoY", forecast: "2.8%", actual: "2.6%", reaction: "2.3x ATR", status: "BEAT" },
      { impact: "HIGH", ccy: "USD", title: "FOMC Rate Decision", forecast: "4.25%", actual: "Pending", reaction: "2.7x ATR", status: "T-14h" },
      { impact: "HIGH", ccy: "USD", title: "Unemployment Rate (Inv)", forecast: "4.2%", actual: "4.0%", reaction: "1.8x ATR", status: "BEAT" },
    ];
    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)" }} className="fl-mono">
          <span style={{ fontSize: "11.5px", color: "var(--fl-muted)" }}>MACROPULSE // CATALYST FEED</span>
          <span style={{ fontSize: "11px", color: "var(--fl-warn)" }}>365D REACTION MATRIX</span>
        </div>
        <table className="fl-table fl-mono" style={{ marginTop: "8px", fontSize: "12px" }}>
          <thead>
            <tr><th>Event</th><th>Fcst</th><th>Actual</th><th>1H Vol</th></tr>
          </thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.title}>
                <td><strong>{e.ccy}</strong> {e.title}</td>
                <td>{e.forecast}</td>
                <td style={{ color: e.status === "BEAT" ? "var(--fl-signal)" : "var(--fl-warn)", fontWeight: 700 }}>{e.actual}</td>
                <td>{e.reaction}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  if (slug === "chartforge") {
    const bars = [42, 48, 45, 53, 50, 59, 64, 61, 71, 78, 74, 84];
    const visible = bars.slice(0, replayBars);
    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)" }}>
          <span className="fl-mono" style={{ fontSize: "11.5px", color: "var(--fl-muted)" }}>CHARTFORGE // ZERO-HINDSIGHT REPLAY</span>
          <div style={{ display: "flex", gap: "6px" }}>
            <button className="fl-btn fl-btn-sm fl-btn-primary" onClick={() => setReplayBars((n) => Math.min(bars.length, n + 1))}>
              <Play size={11} /> +1 Bar
            </button>
            <button className="fl-btn fl-btn-sm" onClick={() => setReplayBars(5)}>
              <RotateCcw size={11} />
            </button>
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "flex-end", gap: "8px", height: "130px", marginTop: "18px", padding: "12px", background: "var(--fl-bg)", borderRadius: "8px", border: "1px solid var(--fl-border)" }}>
          {bars.map((val, i) => {
            const revealed = i < visible.length;
            const bull = i === 0 || val >= bars[i - 1];
            return (
              <div key={i} style={{ flex: 1, height: "100%", display: "flex", alignItems: "flex-end" }}>
                <div
                  style={{
                    width: "100%",
                    height: revealed ? `${val}%` : "100%",
                    borderRadius: "4px",
                    background: revealed ? (bull ? "var(--fl-signal)" : "var(--fl-danger)") : "var(--fl-elevated)",
                    opacity: revealed ? 0.9 : 0.35,
                    transition: "height 180ms ease",
                  }}
                />
              </div>
            );
          })}
        </div>
        <div className="fl-mono" style={{ display: "flex", justifyContent: "space-between", fontSize: "11px", color: "var(--fl-muted)", marginTop: "10px" }}>
          <span>REVEALED: {replayBars} / {bars.length} BARS</span>
          <span>FUTURE BARS MASKED SERVER-SIDE</span>
        </div>
      </div>
    );
  }

  return (
    <div className="fl-card" style={{ padding: "24px", display: "flex", flexDirection: "column", gap: "12px" }}>
      <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "var(--fl-signal)", fontWeight: 600 }}>
        <TrendingUp size={16} /> Ready to Deploy or Self-Host
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: "8px", fontSize: "13.5px", color: "var(--fl-ink-2)" }}>
        <div style={{ display: "flex", gap: "8px", alignItems: "center" }}><CheckCircle2 size={14} /> Instant Ed25519 offline license unlock</div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center" }}><CheckCircle2 size={14} /> Flat USD monthly or annual pricing</div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center" }}><ArrowRight size={14} /> Cloud-hosted or one-command Docker deployment</div>
      </div>
    </div>
  );
}
