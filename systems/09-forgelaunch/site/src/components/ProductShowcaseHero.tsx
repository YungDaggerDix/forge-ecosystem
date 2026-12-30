"use client";

import { useEffect, useState } from "react";
import { Pause, Play, RotateCcw } from "lucide-react";
import { AnimatedNumber } from "@/components/SpiderWebPrimitives";

/**
 * Tailored interactive product showcase instruments for every Foundry /p/[slug] Hero.
 * Built with SpiderWeb principles: real graphs, rising tabular numbers, draggable split curtains,
 * breathing live orderflow deltas, and interactive bar replay.
 */
export default function ProductShowcaseHero({ slug }: { slug: string }) {
  // 1. AlphaDesk Interactive Equity + Crosshair + CVD Orderflow
  const [strategyIdx, setStrategyIdx] = useState(0);
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  // 2. OutreachAudit Draggable Before/After Split Curtain + Preset Switcher
  const [split, setSplit] = useState(34);
  const [oaPreset, setOaPreset] = useState<"Signature" | "Obsidian" | "Atelier" | "Kinetic">("Obsidian");

  // 3. MacroPulse Live Catalyst Countdown
  const [countdownSec, setCountdownSec] = useState(50820);

  // 4. ChartForge Interactive Candlestick Replay + Auto-Play
  const [replayBars, setReplayBars] = useState(7);
  const [autoPlay, setAutoPlay] = useState(false);

  // 5. Frame Interactive Timeline & Aspect Switcher
  const [frameAspect, setFrameAspect] = useState<"16:9" | "9:16">("16:9");
  const [framePlaying, setFramePlaying] = useState(true);
  const [frameHead, setFrameHead] = useState(28);

  useEffect(() => {
    if (slug !== "macropulse") return;
    const t = setInterval(() => setCountdownSec((s) => (s > 0 ? s - 1 : 50820)), 1000);
    return () => clearInterval(t);
  }, [slug]);

  useEffect(() => {
    if (slug !== "chartforge" || !autoPlay) return;
    const t = setInterval(() => {
      setReplayBars((n) => (n >= 12 ? 5 : n + 1));
    }, 850);
    return () => clearInterval(t);
  }, [slug, autoPlay]);

  useEffect(() => {
    if (slug !== "frame" || !framePlaying) return;
    const t = setInterval(() => {
      setFrameHead((p) => (p >= 96 ? 4 : p + 2));
    }, 240);
    return () => clearInterval(t);
  }, [slug, framePlaying]);

  if (slug === "alphadesk") {
    const presets = [
      {
        name: "4H Sweep + CHoCH",
        ev: 0.54,
        wr: 56.2,
        pf: 2.31,
        oi: 8.14,
        dd: "-3.4%",
        curve: [0, 1.1, 0.7, 2.3, 1.9, 3.6, 3.2, 5.1, 6.2, 7.0, 8.1, 9.4],
        draw: [0, 0, -0.8, 0, -0.6, 0, -0.5, 0, 0, 0, 0, 0],
        cvd: [18, 32, -14, 41, -12, 48, 22, 55, 36, 44, 62, 51],
      },
      {
        name: "1D Supertrend Runner",
        ev: 0.89,
        wr: 52.4,
        pf: 2.94,
        oi: 8.14,
        dd: "-2.9%",
        curve: [0, 0.8, 2.1, 3.0, 2.4, 4.9, 6.3, 5.9, 8.2, 9.8, 11.4, 13.1],
        draw: [0, 0, 0, 0, -0.9, 0, 0, -0.6, 0, 0, 0, 0],
        cvd: [14, 29, 36, 22, -18, 52, 44, -10, 58, 66, 49, 71],
      },
      {
        name: "1H VeloFlow CVD",
        ev: 0.41,
        wr: 58.0,
        pf: 2.08,
        oi: 8.14,
        dd: "-4.1%",
        curve: [0, 0.9, 1.5, 1.2, 2.2, 2.9, 2.6, 3.8, 4.4, 4.9, 5.7, 6.6],
        draw: [0, 0, 0, -0.7, 0, 0, -0.8, 0, 0, 0, 0, 0],
        cvd: [25, -15, 31, -22, 38, 29, -11, 46, 34, 41, 39, 52],
      },
    ];
    const active = presets[strategyIdx];
    const maxC = Math.max(...active.curve);
    const pts = active.curve
      .map((v, i) => `${((i / (active.curve.length - 1)) * 320).toFixed(1)},${(78 - (v / maxC) * 66).toFixed(1)}`)
      .join(" ");
    const areaPts = `0,84 ${pts} 320,84`;
    const hi = hoverIdx !== null ? hoverIdx : active.curve.length - 1;
    const hx = (hi / (active.curve.length - 1)) * 320;
    const hy = 78 - (active.curve[hi] / maxC) * 66;

    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)" }}>
          <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)" }}>ALPHADESK // EQUITY &amp; ORDERFLOW</span>
          <span className="fl-mono" style={{ fontSize: "10.5px", color: "var(--fl-signal)", fontWeight: 700 }}>● LIVE CAUSAL SIM</span>
        </div>

        <div style={{ display: "flex", gap: "6px", marginTop: "12px", flexWrap: "wrap" }}>
          {presets.map((p, i) => (
            <button
              key={p.name}
              type="button"
              onClick={() => {
                setStrategyIdx(i);
                setHoverIdx(null);
              }}
              className={`fl-btn fl-btn-sm ${strategyIdx === i ? "fl-btn-primary" : ""}`}
              style={{ fontSize: "11.5px", padding: "5px 10px" }}
            >
              {p.name}
            </button>
          ))}
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "10px", marginTop: "14px" }}>
          <div className="fl-card-flat" style={{ padding: "11px" }}>
            <div className="fl-mono" style={{ fontSize: "10px", color: "var(--fl-muted)" }}>EXPECTED VALUE</div>
            <div style={{ fontSize: "20px", fontWeight: 800, color: "var(--fl-signal)", marginTop: "2px" }}>
              <AnimatedNumber value={active.ev} prefix="+" suffix="R" decimals={2} />
            </div>
          </div>
          <div className="fl-card-flat" style={{ padding: "11px" }}>
            <div className="fl-mono" style={{ fontSize: "10px", color: "var(--fl-muted)" }}>PROFIT FACTOR</div>
            <div style={{ fontSize: "20px", fontWeight: 800, marginTop: "2px" }}>
              <AnimatedNumber value={active.pf} decimals={2} />
            </div>
          </div>
          <div className="fl-card-flat" style={{ padding: "11px" }}>
            <div className="fl-mono" style={{ fontSize: "10px", color: "var(--fl-muted)" }}>COMBINED OI</div>
            <div style={{ fontSize: "20px", fontWeight: 800, color: "var(--fl-signal)", marginTop: "2px" }}>
              <AnimatedNumber value={active.oi} prefix="$" suffix="B" decimals={2} />
            </div>
          </div>
        </div>

        {/* Interactive Equity Curve + Crosshair */}
        <div style={{ marginTop: "14px", padding: "12px", background: "var(--fl-bg)", borderRadius: "10px", border: "1px solid var(--fl-border)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "10.5px", color: "var(--fl-muted)", marginBottom: "6px" }} className="fl-mono">
            <span>WK {hi + 1} · CUMULATIVE <strong style={{ color: "var(--fl-signal)" }}>+{active.curve[hi].toFixed(1)}R</strong></span>
            <span>WR {active.wr}% · DD {active.dd}</span>
          </div>
          <svg
            viewBox="0 0 320 88"
            style={{ width: "100%", height: "94px", display: "block", cursor: "crosshair" }}
            onMouseMove={(e) => {
              const r = e.currentTarget.getBoundingClientRect();
              const ratio = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
              setHoverIdx(Math.round(ratio * (active.curve.length - 1)));
            }}
            onMouseLeave={() => setHoverIdx(null)}
          >
            <defs>
              <linearGradient id="eqFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="var(--fl-signal)" stopOpacity="0.28" />
                <stop offset="100%" stopColor="var(--fl-signal)" stopOpacity="0.01" />
              </linearGradient>
            </defs>
            <polygon points={areaPts} fill="url(#eqFill)" />
            <polyline fill="none" stroke="var(--fl-signal)" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" points={pts} />
            <line x1={hx} y1="6" x2={hx} y2="84" stroke="var(--fl-border-strong)" strokeDasharray="3 3" />
            <circle cx={hx} cy={hy} r="4.2" fill="var(--fl-signal)" stroke="var(--fl-bg)" strokeWidth="2" />
          </svg>
        </div>

        {/* Live Breathing VeloFlow CVD Orderflow Bars */}
        <div style={{ marginTop: "12px" }}>
          <div className="fl-mono" style={{ display: "flex", justifyContent: "space-between", fontSize: "10px", color: "var(--fl-muted)", marginBottom: "6px" }}>
            <span>VELOFLOW MULTI-EXCHANGE CVD DELTA</span>
            <span>EXACT -1.00R STOP CAP</span>
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", gap: "4px", height: "34px" }}>
            {active.cvd.map((v, i) => (
              <div
                key={i}
                className="cvd-bar"
                style={{
                  flex: 1,
                  height: `${Math.max(18, Math.abs(v))}%`,
                  background: v >= 0 ? "var(--fl-signal)" : "var(--fl-danger)",
                  borderRadius: "3px 3px 0 0",
                  animationDelay: `${i * 0.14}s`,
                }}
              />
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (slug === "outreachaudit" || slug === "apexaudit") {
    const presetColors: Record<string, { bg: string; accent: string; score: number; lift: number }> = {
      Signature: { bg: "#f6f5f0", accent: "#0f766e", score: 96, lift: 4200 },
      Obsidian: { bg: "#0a0f17", accent: "#10b981", score: 98, lift: 4850 },
      Atelier: { bg: "#f3f1ea", accent: "#b45309", score: 97, lift: 4480 },
      Kinetic: { bg: "#0c1220", accent: "#f59e0b", score: 97, lift: 4620 },
    };
    const pc = presetColors[oaPreset];

    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)", flexWrap: "wrap", gap: "8px" }}>
          <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)" }}>OUTREACHAUDIT // DRAG TO COMPARE</span>
          <div style={{ display: "flex", gap: "4px" }}>
            {(["Signature", "Obsidian", "Atelier", "Kinetic"] as const).map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setOaPreset(p)}
                className={`fl-btn fl-btn-sm ${oaPreset === p ? "fl-btn-primary" : ""}`}
                style={{ fontSize: "10.5px", padding: "4px 8px" }}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        {/* Interactive Before / After Split Curtain */}
        <div
          style={{
            position: "relative",
            height: "205px",
            marginTop: "14px",
            borderRadius: "10px",
            overflow: "hidden",
            border: "1px solid var(--fl-border-strong)",
            background: pc.bg,
            color: pc.bg.startsWith("#0") ? "#f1f5f9" : "#111827",
            userSelect: "none",
          }}
        >
          {/* AFTER WEBREBUILD LAYER */}
          <div style={{ padding: "18px", paddingLeft: "40%", display: "flex", flexDirection: "column", justifyContent: "space-between", alignItems: "flex-end", textAlign: "right", height: "100%" }}>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
              <span className="fl-mono" style={{ fontSize: "10px", fontWeight: 700, color: pc.accent }}>
                AFTER · WEBREBUILD ({oaPreset.toUpperCase()})
              </span>
              <span className="fl-mono" style={{ fontSize: "22px", fontWeight: 800, color: pc.accent }}>
                {pc.score}/100
              </span>
            </div>
            <div>
              <div style={{ fontSize: "16px", fontWeight: 800, letterSpacing: "-0.02em" }}>Summit Solar &amp; Storage</div>
              <div style={{ fontSize: "11.5px", opacity: 0.78, marginTop: "2px" }}>Live Bill Slider · 0.8s Load · 24/7 AI</div>
            </div>
            <div style={{ display: "flex", gap: "6px", justifyContent: "flex-end", flexWrap: "wrap" }}>
              <span style={{ background: pc.accent, color: "#05110d", fontSize: "11px", fontWeight: 700, padding: "5px 9px", borderRadius: "6px" }}>
                Est. +${pc.lift.toLocaleString()}/mo
              </span>
            </div>
          </div>

          {/* BEFORE LEGACY LAYER */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              width: `${split}%`,
              background: "#1c1317",
              color: "#fee2e2",
              borderRight: "2px solid var(--fl-signal)",
              overflow: "hidden",
              padding: "18px",
            }}
          >
            <div style={{ minWidth: "280px" }}>
              <div className="fl-mono" style={{ fontSize: "10px", fontWeight: 700, color: "#f43f5e" }}>
                BEFORE · LEGACY SITE
              </div>
              <div className="fl-mono" style={{ fontSize: "22px", fontWeight: 800, color: "#f43f5e", marginTop: "6px" }}>
                31 / 100
              </div>
              <div style={{ fontSize: "12px", color: "#fecdd3", marginTop: "6px" }}>
                • No mobile viewport · 6.4s TTFB
              </div>
              <div style={{ fontSize: "12px", color: "#fecdd3", marginTop: "2px" }}>
                • Zero quote tool or AI capture
              </div>
              <div className="fl-mono" style={{ fontSize: "11px", color: "#fda4af", marginTop: "14px" }}>
                LEAKING -${pc.lift.toLocaleString()}/mo
              </div>
            </div>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "12px" }}>
          <span className="fl-mono" style={{ fontSize: "10.5px", color: "var(--fl-danger)" }}>BEFORE</span>
          <input
            type="range"
            min={12}
            max={88}
            value={split}
            onChange={(e) => setSplit(Number(e.target.value))}
            aria-label="Drag Before and After comparison"
            style={{ flex: 1, accentColor: "var(--fl-signal)", cursor: "pointer" }}
          />
          <span className="fl-mono" style={{ fontSize: "10.5px", color: "var(--fl-signal)" }}>AFTER</span>
        </div>

        <div style={{ marginTop: "12px", padding: "12px 14px", borderRadius: "9px", background: "var(--fl-signal-soft)", display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "13px", fontWeight: 600 }}>
          <span>Recovered Monthly Pipeline</span>
          <span style={{ color: "var(--fl-signal)", fontWeight: 800 }}>
            <AnimatedNumber value={pc.lift} prefix="+$" suffix="/mo" />
          </span>
        </div>
      </div>
    );
  }

  if (slug === "macropulse") {
    const hrs = Math.floor(countdownSec / 3600);
    const mins = Math.floor((countdownSec % 3600) / 60);
    const secs = countdownSec % 60;
    const events = [
      { ccy: "USD", title: "US CPI YoY", forecast: "2.8%", actual: "2.6%", atr: 2.3, status: "BEAT" },
      { ccy: "USD", title: "FOMC Rate Decision", forecast: "4.25%", actual: `${hrs}h ${String(mins).padStart(2, "0")}m ${String(secs).padStart(2, "0")}s`, atr: 2.7, status: "NEXT" },
      { ccy: "USD", title: "Unemployment (Inv)", forecast: "4.2%", actual: "4.0%", atr: 1.8, status: "BEAT" },
    ];
    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)" }} className="fl-mono">
          <span style={{ fontSize: "11px", color: "var(--fl-muted)" }}>MACROPULSE // CATALYST CLOCK</span>
          <span style={{ fontSize: "11px", color: "var(--fl-warn)", fontWeight: 700 }}>LIVE T-{hrs}h {mins}m</span>
        </div>
        <div style={{ display: "grid", gap: "10px", marginTop: "14px" }}>
          {events.map((e) => (
            <div key={e.title} className="fl-card-flat" style={{ padding: "12px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px" }}>
                <strong>{e.ccy} · {e.title}</strong>
                <span className="fl-mono" style={{ color: e.status === "BEAT" ? "var(--fl-signal)" : "var(--fl-warn)", fontWeight: 700 }}>{e.actual}</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginTop: "8px" }}>
                <div style={{ flex: 1, height: "6px", background: "var(--fl-bg)", borderRadius: "999px", overflow: "hidden" }}>
                  <div style={{ width: `${(e.atr / 3.0) * 100}%`, height: "100%", background: e.status === "BEAT" ? "var(--fl-signal)" : "var(--fl-warn)" }} />
                </div>
                <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)" }}>{e.atr}x ATR</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (slug === "frame") {
    const tracks = [
      { label: "HOOK", start: 0, width: 22, color: "var(--fl-warn)" },
      { label: "PROOF", start: 23, width: 32, color: "var(--fl-signal)" },
      { label: "CAPTIONS", start: 5, width: 88, color: "rgba(245, 158, 11, 0.55)" },
      { label: "UTM CTA", start: 72, width: 26, color: "#38bdf8" },
    ];
    return (
      <div className="fl-card" style={{ padding: "22px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)", flexWrap: "wrap", gap: "8px" }}>
          <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)" }}>FRAME // STUDIO COMPOSITOR</span>
          <div style={{ display: "flex", gap: "6px" }}>
            <button type="button" onClick={() => setFrameAspect("16:9")} className={`fl-btn fl-btn-sm ${frameAspect === "16:9" ? "fl-btn-primary" : ""}`} style={{ padding: "4px 9px", fontSize: "11px" }}>16:9</button>
            <button type="button" onClick={() => setFrameAspect("9:16")} className={`fl-btn fl-btn-sm ${frameAspect === "9:16" ? "fl-btn-primary" : ""}`} style={{ padding: "4px 9px", fontSize: "11px" }}>9:16</button>
            <button type="button" onClick={() => setFramePlaying((p) => !p)} className="fl-btn fl-btn-sm" style={{ padding: "4px 9px", fontSize: "11px" }}>
              {framePlaying ? <Pause size={11} /> : <Play size={11} />}
            </button>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "10px", marginTop: "14px" }}>
          <div className="fl-card-flat" style={{ padding: "11px" }}>
            <div className="fl-mono" style={{ fontSize: "10px", color: "var(--fl-muted)" }}>RPM-SAAS</div>
            <div style={{ fontSize: "19px", fontWeight: 800, color: "var(--fl-warn)", marginTop: "2px" }}>
              <AnimatedNumber value={48.5} prefix="$" decimals={2} />
            </div>
          </div>
          <div className="fl-card-flat" style={{ padding: "11px" }}>
            <div className="fl-mono" style={{ fontSize: "10px", color: "var(--fl-muted)" }}>30S HOLD</div>
            <div style={{ fontSize: "19px", fontWeight: 800, color: "var(--fl-signal)", marginTop: "2px" }}>
              <AnimatedNumber value={74.2} suffix="%" decimals={1} />
            </div>
          </div>
          <div className="fl-card-flat" style={{ padding: "11px" }}>
            <div className="fl-mono" style={{ fontSize: "10px", color: "var(--fl-muted)" }}>CLOUD RENDER</div>
            <div style={{ fontSize: "19px", fontWeight: 800, marginTop: "2px" }}>$0/mo</div>
          </div>
        </div>

        {/* Live aspect frame + retention curve */}
        <div className="fl-card-flat" style={{ marginTop: "14px", padding: "12px", display: "flex", alignItems: "center", gap: "12px" }}>
          <div
            style={{
              width: frameAspect === "9:16" ? "44px" : "92px",
              height: frameAspect === "9:16" ? "76px" : "52px",
              borderRadius: "7px",
              border: "2px solid var(--fl-warn)",
              background: "var(--fl-bg)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              flexShrink: 0,
              transition: "all 0.22s ease",
              fontSize: "10px",
              fontWeight: 800,
              color: "var(--fl-warn)",
            }}
            className="fl-mono"
          >
            {frameAspect}
          </div>
          <svg viewBox="0 0 220 62" style={{ width: "100%", height: "62px", display: "block" }}>
            <polyline points="0,8 40,16 80,22 130,30 180,36 220,42" fill="none" stroke="var(--fl-signal)" strokeWidth="1.5" strokeDasharray="4 4" />
            <polyline points="0,8 40,13 80,17 130,22 180,28 220,31" fill="none" stroke="var(--fl-warn)" strokeWidth="2.4" strokeLinejoin="round" />
            <circle cx={(frameHead / 100) * 220} cy={8 + (frameHead / 100) * 23} r="4" fill="var(--fl-warn)" />
          </svg>
        </div>

        {/* 4-Track Animated Timeline */}
        <div className="fl-card-flat" style={{ marginTop: "12px", padding: "12px", position: "relative", overflow: "hidden" }}>
          <div style={{ display: "grid", gap: "7px" }}>
            {tracks.map((tr) => (
              <div key={tr.label} style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <span className="fl-mono" style={{ width: "58px", fontSize: "9.5px", color: "var(--fl-muted)", flexShrink: 0 }}>{tr.label}</span>
                <div style={{ flex: 1, height: "12px", borderRadius: "4px", background: "var(--fl-bg)", position: "relative", overflow: "hidden" }}>
                  <div style={{ position: "absolute", left: `${tr.start}%`, width: `${tr.width}%`, top: 0, bottom: 0, background: tr.color, borderRadius: "4px", opacity: 0.85 }} />
                </div>
              </div>
            ))}
          </div>
          <div style={{ position: "absolute", top: 0, bottom: 0, left: `calc(78px + (100% - 90px) * ${frameHead / 100})`, width: "2px", background: "var(--fl-ink)", opacity: 0.85, transition: "left 0.2s linear", pointerEvents: "none" }} />
        </div>
      </div>
    );
  }

  const bars = [
    { o: 38, h: 52, l: 34, c: 48 },
    { o: 48, h: 55, l: 42, c: 45 },
    { o: 45, h: 58, l: 41, c: 54 },
    { o: 54, h: 61, l: 48, c: 50 },
    { o: 50, h: 66, l: 49, c: 62 },
    { o: 62, h: 69, l: 55, c: 58 },
    { o: 58, h: 74, l: 56, c: 71 },
    { o: 71, h: 80, l: 66, c: 76 },
    { o: 76, h: 82, l: 68, c: 72 },
    { o: 72, h: 87, l: 70, c: 84 },
    { o: 84, h: 90, l: 78, c: 81 },
    { o: 81, h: 95, l: 79, c: 92 },
  ];
  const simR = ((bars[replayBars - 1].c - bars[0].o) / 14).toFixed(2);

  return (
    <div className="fl-card" style={{ padding: "22px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "12px", borderBottom: "1px solid var(--fl-border)", flexWrap: "wrap", gap: "8px" }}>
        <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)" }}>CHARTFORGE // CANDLE REPLAY</span>
        <div style={{ display: "flex", gap: "6px" }}>
          <button type="button" className="fl-btn fl-btn-sm fl-btn-primary" onClick={() => setAutoPlay((p) => !p)}>
            {autoPlay ? <Pause size={11} /> : <Play size={11} />} {autoPlay ? "Pause" : "Auto"}
          </button>
          <button type="button" className="fl-btn fl-btn-sm" onClick={() => setReplayBars((n) => Math.min(bars.length, n + 1))}>+1 Bar</button>
          <button type="button" className="fl-btn fl-btn-sm" onClick={() => { setAutoPlay(false); setReplayBars(5); }}><RotateCcw size={11} /></button>
        </div>
      </div>

      <div style={{ marginTop: "14px", padding: "12px", background: "var(--fl-bg)", borderRadius: "10px", border: "1px solid var(--fl-border)" }}>
        <svg viewBox="0 0 320 120" style={{ width: "100%", height: "130px", display: "block" }}>
          {bars.map((b, i) => {
            const x = 14 + i * 26;
            const revealed = i < replayBars;
            const bull = b.c >= b.o;
            const col = revealed ? (bull ? "var(--fl-signal)" : "var(--fl-danger)") : "var(--fl-elevated)";
            const yTop = 108 - Math.max(b.o, b.c);
            const hBody = Math.max(5, Math.abs(b.c - b.o));
            return (
              <g key={i} opacity={revealed ? 1 : 0.25}>
                <line x1={x} y1={108 - b.h} x2={x} y2={108 - b.l} stroke={col} strokeWidth="2" />
                <rect x={x - 7} y={yTop} width="14" height={hBody} rx="2" fill={col} />
              </g>
            );
          })}
        </svg>
      </div>
      <div className="fl-mono" style={{ display: "flex", justifyContent: "space-between", fontSize: "11px", color: "var(--fl-muted)", marginTop: "10px" }}>
        <span>BAR {replayBars} / {bars.length}</span>
        <span style={{ color: "var(--fl-signal)", fontWeight: 700 }}>SIM P&amp;L: +{simR}R</span>
      </div>
    </div>
  );
}
