"use client";

import { useState } from "react";
import type { OutlierItem, RetentionPoint } from "@/lib/types";

export function RetentionCurveChart({
  points,
  height = 200,
}: {
  points: RetentionPoint[];
  height?: number;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!points || points.length < 2) return null;

  const w = 520;
  const h = height;
  const padL = 36;
  const padR = 14;
  const padT = 16;
  const padB = 26;
  const innerW = w - padL - padR;
  const innerH = h - padT - padB;

  const xOf = (pct: number) => padL + (pct / 100) * innerW;
  const yOf = (val: number) => padT + (1 - Math.max(0, Math.min(100, val)) / 100) * innerH;

  const projPts = points.map((p) => `${xOf(p.pct_time).toFixed(1)},${yOf(p.projected_pct).toFixed(1)}`).join(" ");
  const benchPts = points.map((p) => `${xOf(p.pct_time).toFixed(1)},${yOf(p.niche_top10_pct).toFixed(1)}`).join(" ");
  const areaPts = `${padL},${padT + innerH} ${projPts} ${padL + innerW},${padT + innerH}`;

  const active = hoverIdx !== null ? points[hoverIdx] : points[Math.min(3, points.length - 1)];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px", marginBottom: "8px" }}>
        <div style={{ display: "flex", gap: "14px", fontSize: "11.5px" }} className="fr-mono">
          <span style={{ color: "var(--fr-amber)", fontWeight: 700 }}>● Projected Hold</span>
          <span style={{ color: "var(--fr-emerald)" }}>-- Niche Top-10%</span>
        </div>
        {active && (
          <div className="fr-mono" style={{ fontSize: "11.5px", color: "var(--fr-ink-2)" }}>
            @{active.sec}s ({active.pct_time}%):{" "}
            <strong style={{ color: "var(--fr-amber)" }}>{active.projected_pct}%</strong> vs {active.niche_top10_pct}%
          </div>
        )}
      </div>

      <svg
        viewBox={`0 0 ${w} ${h}`}
        style={{ width: "100%", height: "auto", display: "block" }}
        role="img"
        aria-label="Projected viewer retention curve versus niche benchmark"
      >
        <defs>
          <linearGradient id="frRetGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--fr-amber)" stopOpacity="0.28" />
            <stop offset="100%" stopColor="var(--fr-amber)" stopOpacity="0.02" />
          </linearGradient>
        </defs>

        {/* Hook zone shading (0-30%) */}
        <rect x={padL} y={padT} width={innerW * 0.3} height={innerH} fill="var(--fr-amber)" fillOpacity="0.06" />
        <text x={padL + 6} y={padT + innerH - 7} fontSize="9.5" fill="var(--fr-amber)" opacity="0.85" fontFamily="monospace">
          HOOK ZONE
        </text>

        {/* Horizontal gridlines */}
        {[25, 50, 75, 100].map((v) => (
          <g key={v}>
            <line x1={padL} y1={yOf(v)} x2={w - padR} y2={yOf(v)} stroke="var(--fr-border)" strokeDasharray="3 4" />
            <text x={padL - 6} y={yOf(v) + 3} fontSize="9.5" textAnchor="end" fill="var(--fr-muted)" fontFamily="monospace">
              {v}%
            </text>
          </g>
        ))}

        <polygon points={areaPts} fill="url(#frRetGrad)" />
        <polyline points={benchPts} fill="none" stroke="var(--fr-emerald)" strokeWidth="1.8" strokeDasharray="5 4" />
        <polyline points={projPts} fill="none" stroke="var(--fr-amber)" strokeWidth="2.6" strokeLinejoin="round" />

        {points.map((p, i) => {
          const cx = xOf(p.pct_time);
          const cy = yOf(p.projected_pct);
          const isSel = active === p;
          return (
            <g
              key={p.pct_time}
              onMouseEnter={() => setHoverIdx(i)}
              onMouseLeave={() => setHoverIdx(null)}
              style={{ cursor: "pointer" }}
            >
              <circle cx={cx} cy={cy} r="10" fill="transparent" />
              <circle
                cx={cx}
                cy={cy}
                r={isSel ? 5 : 3}
                fill={isSel ? "var(--fr-amber)" : "var(--fr-surface)"}
                stroke="var(--fr-amber)"
                strokeWidth="2"
              />
              {p.pct_time % 25 === 0 || p.pct_time === 100 ? (
                <text x={cx} y={h - 7} fontSize="9.5" textAnchor="middle" fill="var(--fr-muted)" fontFamily="monospace">
                  {p.pct_time}%
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function OutlierVelocityChart({ items }: { items: OutlierItem[] }) {
  const top = items.slice(0, 6);
  if (!top.length) return null;
  const maxMult = Math.max(...top.map((i) => i.outlier_multiplier), 2);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
      {top.map((item, idx) => {
        const pct = Math.max(8, (item.outlier_multiplier / maxMult) * 100);
        const color = item.outlier_multiplier >= 4 ? "var(--fr-amber)" : item.outlier_multiplier >= 2.5 ? "var(--fr-emerald)" : "var(--fr-muted)";
        return (
          <div key={`${item.title}-${idx}`} style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "12px", fontSize: "12px" }}>
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", color: "var(--fr-ink-2)" }}>
                {item.title}
              </span>
              <span className="fr-mono" style={{ color, fontWeight: 700, flexShrink: 0 }}>
                {item.outlier_multiplier.toFixed(2)}x
              </span>
            </div>
            <div style={{ height: "7px", borderRadius: "99px", background: "var(--fr-elevated)", overflow: "hidden" }}>
              <div style={{ width: `${pct}%`, height: "100%", borderRadius: "99px", background: color, transition: "width 0.35s ease" }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
