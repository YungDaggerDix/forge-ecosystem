"use client";

import React, { useEffect, useRef, useState } from "react";
import type { AuditRecord, SpiderWebAudit } from "@/lib/types";

export function OutreachAuditLogo({ size = 34 }: { size?: number }) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width={size} height={size} fill="none" aria-label="OutreachAudit logo" style={{ flexShrink: 0 }}>
      <rect width="64" height="64" rx="14" fill="#121722" stroke="rgba(255,255,255,0.12)" strokeWidth="1.5" />
      <path d="M32 13a19 19 0 0 0-16.5 9.6" stroke="#f59e0b" strokeWidth="3.5" strokeLinecap="round" strokeDasharray="4 4" />
      <path d="M13 32a19 19 0 0 0 19 19" stroke="#f43f5e" strokeWidth="3.5" strokeLinecap="round" strokeDasharray="5 5" />
      <path d="M32 13a19 19 0 0 1 0 38" stroke="#10b981" strokeWidth="4" strokeLinecap="round" />
      <path d="M32 21l11 11-11 11V21z" fill="#10b981" />
      <circle cx="26" cy="32" r="4" fill="#f1f5f9" />
      <path d="M32 10v44" stroke="#f1f5f9" strokeOpacity="0.24" strokeWidth="1.5" />
    </svg>
  );
}

export function AnimatedCounter({
  value,
  prefix = "",
  suffix = "",
  decimals = 0,
  durationMs = 700,
}: {
  value: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  durationMs?: number;
}) {
  const [display, setDisplay] = useState(0);
  const prevRef = useRef(0);

  useEffect(() => {
    const start = prevRef.current;
    const t0 = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const p = Math.min(1, (now - t0) / durationMs);
      const eased = 1 - Math.pow(1 - p, 3);
      const next = start + (value - start) * eased;
      setDisplay(next);
      if (p < 1) {
        raf = requestAnimationFrame(tick);
      } else {
        prevRef.current = value;
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value, durationMs]);

  const formatted = decimals > 0 ? display.toFixed(decimals) : Math.round(display).toLocaleString();
  return (
    <span className="mono">
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
}

const RADAR_AXES = [
  { key: "lead_conversion", label: "Leads" },
  { key: "mobile_ux", label: "Mobile" },
  { key: "speed_performance", label: "Speed" },
  { key: "technical_seo", label: "SEO" },
  { key: "security_compliance", label: "Security" },
  { key: "trust_authority", label: "Trust" },
  { key: "tech_freshness", label: "Stack" },
];

export function SevenVectorRadarChart({
  scores,
  afterScore = 96,
}: {
  scores: Record<string, number>;
  afterScore?: number;
}) {
  const [hoverKey, setHoverKey] = useState<string | null>(null);
  const cx = 150;
  const cy = 136;
  const rMax = 76;
  const n = RADAR_AXES.length;

  const pt = (idx: number, val: number) => {
    const angle = (Math.PI * 2 * idx) / n - Math.PI / 2;
    const rad = (Math.max(8, Math.min(100, val)) / 100) * rMax;
    return [cx + Math.cos(angle) * rad, cy + Math.sin(angle) * rad];
  };

  const poly = (vals: number[]) => vals.map((v, i) => pt(i, v).map((x) => x.toFixed(1)).join(",")).join(" ");
  const beforePoly = poly(RADAR_AXES.map((a) => scores[a.key] ?? 40));
  const afterPoly = poly(RADAR_AXES.map(() => Math.min(99, afterScore)));

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
      <svg viewBox="0 0 300 272" style={{ width: "100%", maxWidth: 320, height: "auto" }}>
        {[25, 50, 75, 100].map((lvl) => (
          <polygon
            key={lvl}
            points={poly(RADAR_AXES.map(() => lvl))}
            fill="none"
            stroke="var(--border-strong)"
            strokeWidth={lvl === 100 ? 1.2 : 0.7}
            strokeDasharray={lvl === 100 ? undefined : "3 3"}
          />
        ))}
        {RADAR_AXES.map((a, i) => {
          const [ex, ey] = pt(i, 100);
          const [lx, ly] = pt(i, 128);
          return (
            <g key={a.key} onMouseEnter={() => setHoverKey(a.key)} onMouseLeave={() => setHoverKey(null)} style={{ cursor: "pointer" }}>
              <line x1={cx} y1={cy} x2={ex} y2={ey} stroke="var(--border)" strokeWidth="1" />
              <text
                x={lx}
                y={ly + 3}
                textAnchor="middle"
                fontSize="10.5"
                fontWeight={hoverKey === a.key ? "800" : "600"}
                fill={hoverKey === a.key ? "var(--emerald)" : "var(--muted)"}
                fontFamily="var(--font-mono), monospace"
              >
                {a.label}
              </text>
            </g>
          );
        })}
        <polygon points={afterPoly} fill="rgba(16,185,129,0.16)" stroke="var(--emerald)" strokeWidth="2" strokeDasharray="5 3" />
        <polygon points={beforePoly} fill="rgba(244,63,94,0.22)" stroke="var(--crimson)" strokeWidth="2.2" />
        {RADAR_AXES.map((a, i) => {
          const [px, py] = pt(i, scores[a.key] ?? 40);
          return (
            <circle
              key={`dot-${a.key}`}
              cx={px}
              cy={py}
              r={hoverKey === a.key ? 5 : 3.2}
              fill="var(--crimson)"
              stroke="var(--surface)"
              strokeWidth="1.5"
              onMouseEnter={() => setHoverKey(a.key)}
              onMouseLeave={() => setHoverKey(null)}
            />
          );
        })}
      </svg>
      <div style={{ display: "flex", gap: 16, fontSize: 11.5 }} className="mono">
        <span style={{ color: "var(--crimson)", fontWeight: 700 }}>● Before Audit</span>
        <span style={{ color: "var(--emerald)", fontWeight: 700 }}>┄ WebRebuild Target ({afterScore})</span>
      </div>
      {hoverKey && (
        <div className="mono" style={{ fontSize: 12, color: "var(--ink-2)" }}>
          {RADAR_AXES.find((x) => x.key === hoverKey)?.label}: <strong>{scores[hoverKey] ?? 0}/100</strong> → <strong>{afterScore}/100</strong>
        </div>
      )}
    </div>
  );
}

const SW_LABELS: Record<string, string> = {
  visual_depth_surface: "Visual Depth & Dark/Light",
  header_nav_ergonomics: "Sticky Header & Mobile Nav",
  interactive_conversion_hooks: "Interactive Calculators & AI",
  motion_scroll_choreography: "Scroll, Hover & Counter Motion",
  anti_template_authenticity: "Anti-AI Visual Authenticity",
};

export function SpiderWebAuditCard({ sw }: { sw: SpiderWebAudit }) {
  return (
    <div className="aa-card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
        <div>
          <div className="mono" style={{ fontSize: 11, fontWeight: 700, color: "var(--amber)", letterSpacing: "0.08em" }}>
            SPIDERWEB // UI &amp; ANTI-AI VISUAL AUDIT LAYER
          </div>
          <h3 style={{ fontSize: 16, fontWeight: 700, marginTop: 2 }}>Design, Motion &amp; Conversion Ergonomics</h3>
        </div>
        <div style={{ display: "flex", alignItems: "baseline", gap: 8 }} className="mono">
          <span style={{ fontSize: 28, fontWeight: 800, color: sw.spiderweb_score < 60 ? "var(--crimson)" : "var(--emerald)" }}>
            <AnimatedCounter value={sw.spiderweb_score} />
          </span>
          <span style={{ fontSize: 13, color: "var(--muted)" }}>/ 100 → </span>
          <span style={{ fontSize: 16, fontWeight: 800, color: "var(--emerald)" }}>{sw.projected_webrebuild_score}/100</span>
        </div>
      </div>

      <div className="aa-grid-2" style={{ gap: 14 }}>
        <div style={{ display: "grid", gap: 10 }}>
          {Object.entries(sw.vector_scores).map(([k, v]) => (
            <div key={k}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 4 }}>
                <span style={{ fontWeight: 600 }}>{SW_LABELS[k] || k}</span>
                <span className="mono" style={{ fontWeight: 700, color: v >= 80 ? "var(--emerald)" : v >= 55 ? "var(--amber)" : "var(--crimson)" }}>
                  {v}/100
                </span>
              </div>
              <div style={{ height: 6, background: "var(--surface-alt)", borderRadius: 999, overflow: "hidden" }}>
                <div
                  style={{
                    width: `${v}%`,
                    height: "100%",
                    borderRadius: 999,
                    background: v >= 80 ? "var(--emerald)" : v >= 55 ? "var(--amber)" : "var(--crimson)",
                    transition: "width 0.6s var(--ease)",
                  }}
                />
              </div>
            </div>
          ))}
        </div>

        <div style={{ display: "grid", gap: 8, maxHeight: 220, overflowY: "auto" }}>
          {sw.ui_flaws.slice(0, 4).map((f, i) => (
            <div key={i} className="aa-card-alt" style={{ padding: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                <span className={`aa-badge ${f.severity === "CRITICAL" ? "badge-critical" : "badge-high"}`}>{f.severity}</span>
                <span className="mono" style={{ fontSize: 10.5, color: "var(--muted)" }}>{f.axis}</span>
              </div>
              <div style={{ fontSize: 12.8, fontWeight: 700, marginTop: 4 }}>{f.title}</div>
              <div style={{ fontSize: 11.8, color: "var(--muted)", marginTop: 1 }}>{f.recommendation}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function SplitCurtainPreview({
  audit,
  iframeSrc,
  viewportWidth,
  presetLabel,
  afterSwScore,
}: {
  audit: AuditRecord;
  iframeSrc: string;
  viewportWidth: number | "100%";
  presetLabel: string;
  afterSwScore: number;
}) {
  const [split, setSplit] = useState(38);
  const [mode, setMode] = useState<"interactive" | "curtain">("interactive");

  return (
    <div style={{ display: "grid", gap: 10, userSelect: "none" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div style={{ display: "flex", gap: 6 }}>
          <button
            type="button"
            className={`aa-tab ${mode === "interactive" ? "active" : ""}`}
            style={{ border: "1px solid var(--border)" }}
            onClick={() => setMode("interactive")}
          >
            Full Interactive Site
          </button>
          <button
            type="button"
            className={`aa-tab ${mode === "curtain" ? "active" : ""}`}
            style={{ border: "1px solid var(--border)" }}
            onClick={() => setMode("curtain")}
          >
            Before / After Split Curtain
          </button>
        </div>
        {mode === "curtain" && (
          <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 12 }} className="mono">
            <span style={{ color: "var(--crimson)" }}>Before ({audit.overall_score})</span>
            <input
              type="range"
              min={10}
              max={90}
              value={split}
              onChange={(e) => setSplit(Number(e.target.value))}
              aria-label="Before and After split curtain divider"
              style={{ width: 130, accentColor: "var(--emerald)" }}
            />
            <span style={{ color: "var(--emerald)" }}>After ({afterSwScore})</span>
          </div>
        )}
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "center",
          background: "var(--bg-subtle)",
          border: "1px solid var(--border)",
          borderRadius: 12,
          padding: viewportWidth === "100%" ? 0 : 16,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "relative",
            width: viewportWidth,
            maxWidth: "100%",
            height: 580,
            borderRadius: 10,
            overflow: "hidden",
            border: "1px solid var(--border-strong)",
            background: "#0d1119",
          }}
        >
          <iframe
            key={iframeSrc}
            title={`WebRebuild Preview — ${presetLabel}`}
            src={iframeSrc}
            style={{ width: "100%", height: "100%", border: "none", background: "#0b0f16" }}
          />

          {mode === "curtain" && (
            <>
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  width: `${split}%`,
                  background: "linear-gradient(180deg, rgba(16,18,24,0.96), rgba(20,12,16,0.96))",
                  borderRight: "2px solid var(--emerald)",
                  overflow: "hidden",
                  padding: 24,
                  color: "#f8fafc",
                  pointerEvents: "none",
                }}
              >
                <div style={{ minWidth: 340 }}>
                  <div className="aa-badge badge-critical mono" style={{ marginBottom: 12 }}>
                    BEFORE · LEGACY SITE X-RAY
                  </div>
                  <div style={{ fontSize: 22, fontWeight: 800, marginBottom: 6 }}>{audit.brand_profile.business_name}</div>
                  <div className="mono" style={{ fontSize: 13, color: "#fca5a5", marginBottom: 16 }}>
                    Score {audit.overall_score}/100 · Est. -${audit.roi_usd.estimated_monthly_leak_usd.toLocaleString()}/mo leak
                  </div>
                  <div style={{ display: "grid", gap: 9 }}>
                    {audit.flaws.slice(0, 5).map((f, i) => (
                      <div
                        key={i}
                        style={{
                          background: "rgba(244,63,94,0.1)",
                          border: "1px solid rgba(244,63,94,0.28)",
                          borderRadius: 8,
                          padding: "9px 12px",
                          fontSize: 12.5,
                        }}
                      >
                        <div style={{ fontWeight: 700 }}>{f.title}</div>
                        <div className="mono" style={{ fontSize: 11, color: "#fca5a5", marginTop: 2 }}>
                          -${f.est_monthly_leak_usd}/mo leaked inquiries
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
              <div
                style={{
                  position: "absolute",
                  top: "50%",
                  left: `${split}%`,
                  transform: "translate(-50%, -50%)",
                  background: "var(--emerald)",
                  color: "var(--accent-fg)",
                  padding: "6px 10px",
                  borderRadius: 999,
                  fontSize: 11.5,
                  fontWeight: 800,
                  pointerEvents: "none",
                  boxShadow: "0 8px 24px rgba(0,0,0,0.4)",
                }}
                className="mono"
              >
                ↔ {split}%
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
