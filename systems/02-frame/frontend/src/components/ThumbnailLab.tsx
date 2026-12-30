"use client";

import { useEffect, useRef, useState } from "react";
import { Download, Smartphone } from "lucide-react";
import type { FrameProject, ThumbnailConcept, ThumbnailGrade } from "@/lib/types";

function drawThumbnail(
  canvas: HTMLCanvasElement,
  opts: {
    headline: string;
    subtext: string;
    metricBadge: string;
    bgHex: string;
    fgHex: string;
    accentHex: string;
    layout: string;
  }
) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const w = 1280;
  const h = 720;

  ctx.fillStyle = opts.bgHex;
  ctx.fillRect(0, 0, w, h);

  // Subtle architectural contrast shape by layout
  if (opts.layout === "split_proof") {
    ctx.fillStyle = opts.accentHex;
    ctx.globalAlpha = 0.14;
    ctx.fillRect(w * 0.62, 0, w * 0.38, h);
    ctx.globalAlpha = 1;
    ctx.fillStyle = opts.accentHex;
    ctx.fillRect(w * 0.62, 0, 8, h);
  } else if (opts.layout === "metric_shock") {
    const grad = ctx.createRadialGradient(w * 0.72, h * 0.5, 40, w * 0.72, h * 0.5, 500);
    grad.addColorStop(0, opts.accentHex + "33");
    grad.addColorStop(1, "transparent");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
  } else {
    ctx.strokeStyle = opts.accentHex;
    ctx.lineWidth = 10;
    ctx.strokeRect(36, 36, w - 72, h - 72);
  }

  // Metric Badge Pill
  if (opts.metricBadge.trim()) {
    const badge = opts.metricBadge.toUpperCase().slice(0, 18);
    ctx.font = "800 44px monospace";
    const bw = ctx.measureText(badge).width + 64;
    ctx.fillStyle = opts.accentHex;
    ctx.beginPath();
    ctx.roundRect(78, 92, bw, 86, 16);
    ctx.fill();
    ctx.fillStyle = opts.bgHex.toLowerCase().startsWith("#f") ? "#ffffff" : "#090a0f";
    ctx.fillText(badge, 110, 150);
  }

  // Main Headline (<= 4 words crisp punch, auto-fit to stay left of Split Proof divider)
  const maxTextW = opts.layout === "split_proof" ? w * 0.52 : w * 0.62;
  const words = opts.headline.toUpperCase().split(/\s+/).filter(Boolean);
  ctx.fillStyle = opts.fgHex;
  const l1 = words.slice(0, 2).join(" ");
  const l2 = words.slice(2, 4).join(" ");
  let fontSize = 104;
  ctx.font = `900 ${fontSize}px Inter, system-ui, sans-serif`;
  const widest = Math.max(ctx.measureText(l1).width, ctx.measureText(l2).width, 1);
  if (widest > maxTextW) {
    fontSize = Math.max(58, Math.floor((fontSize * maxTextW) / widest));
    ctx.font = `900 ${fontSize}px Inter, system-ui, sans-serif`;
  }
  if (l1) ctx.fillText(l1, 78, 355, maxTextW);
  if (l2) ctx.fillText(l2, 78, 355 + fontSize + 18, maxTextW);

  // Subtext line
  if (opts.subtext.trim()) {
    ctx.fillStyle = opts.fgHex;
    ctx.globalAlpha = 0.78;
    ctx.font = "700 40px Inter, system-ui, sans-serif";
    ctx.fillText(opts.subtext, 80, l2 ? 355 + fontSize + 92 : 458, maxTextW);
    ctx.globalAlpha = 1;
  }

  // Right visual sparkline / proof bars
  const bx = w * 0.68;
  const bars = [140, 220, 180, 310, 410];
  bars.forEach((bh, i) => {
    ctx.fillStyle = i === bars.length - 1 ? opts.accentHex : opts.fgHex;
    ctx.globalAlpha = i === bars.length - 1 ? 0.95 : 0.2;
    ctx.beginPath();
    ctx.roundRect(bx + i * 68, h - 105 - bh, 46, bh, 10);
    ctx.fill();
  });
  ctx.globalAlpha = 1;
}

export default function ThumbnailLab({ project }: { project: FrameProject }) {
  const concepts: ThumbnailConcept[] = project.thumbnail_concepts || [];
  const initial = concepts[0];
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const [headline, setHeadline] = useState(initial?.headline || "STOP PAYING");
  const [subtext, setSubtext] = useState(initial?.subtext || "Live 60s test");
  const [metricBadge, setMetricBadge] = useState(initial?.metric_badge || "$0/MO");
  const [bgHex, setBgHex] = useState(initial?.bg_hex || "#090a0f");
  const [fgHex, setFgHex] = useState(initial?.fg_hex || "#f1f5f9");
  const [accentHex, setAccentHex] = useState(initial?.accent_hex || "#f59e0b");
  const [layout, setLayout] = useState<string>(initial?.layout || "split_proof");
  const [previewUrl, setPreviewUrl] = useState<string>("");
  const [grade, setGrade] = useState<ThumbnailGrade | null>(initial?.grade || null);

  useEffect(() => {
    if (!concepts.length) return;
    const c = concepts[0];
    setHeadline(c.headline);
    setSubtext(c.subtext);
    setMetricBadge(c.metric_badge);
    setBgHex(c.bg_hex);
    setFgHex(c.fg_hex);
    setAccentHex(c.accent_hex);
    setLayout(c.layout);
    setGrade(c.grade);
  }, [project.id]);

  useEffect(() => {
    const c = canvasRef.current;
    if (!c) return;
    drawThumbnail(c, { headline, subtext, metricBadge, bgHex, fgHex, accentHex, layout });
    setPreviewUrl(c.toDataURL("image/png"));
  }, [headline, subtext, metricBadge, bgHex, fgHex, accentHex, layout]);

  useEffect(() => {
    const t = setTimeout(() => {
      fetch("/api/frame/thumbnails/grade", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ headline, subtext, metric_badge: metricBadge, bg_hex: bgHex, fg_hex: fgHex, accent_hex: accentHex, layout }),
      })
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (d) setGrade(d);
        })
        .catch(() => {});
    }, 220);
    return () => clearTimeout(t);
  }, [headline, subtext, metricBadge, bgHex, fgHex, accentHex, layout]);

  function applyConcept(c: ThumbnailConcept) {
    setHeadline(c.headline);
    setSubtext(c.subtext);
    setMetricBadge(c.metric_badge);
    setBgHex(c.bg_hex);
    setFgHex(c.fg_hex);
    setAccentHex(c.accent_hex);
    setLayout(c.layout);
    setGrade(c.grade);
  }

  function downloadPng() {
    const c = canvasRef.current;
    if (!c) return;
    const a = document.createElement("a");
    a.href = c.toDataURL("image/png");
    a.download = `${project.id}-thumbnail-1280x720.png`;
    a.click();
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      {/* 3 Concept Switchers */}
      <div className="fr-grid-3">
        {concepts.map((c) => (
          <button
            key={c.id}
            type="button"
            onClick={() => applyConcept(c)}
            className="fr-card"
            style={{
              textAlign: "left",
              cursor: "pointer",
              borderColor: layout === c.layout && headline === c.headline ? "var(--fr-amber)" : "var(--fr-border)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
              <strong style={{ fontSize: "14px" }}>{c.name}</strong>
              <span className="fr-badge fr-badge-emerald">{c.grade.grade} · {c.grade.score}</span>
            </div>
            <div className="fr-mono" style={{ fontSize: "12px", color: "var(--fr-muted)" }}>
              &ldquo;{c.headline}&rdquo; · {c.metric_badge}
            </div>
          </button>
        ))}
      </div>

      <div className="fr-grid-stage">
        {/* Main 1280x720 Canvas */}
        <div className="fr-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "12px" }}>
            <span className="fr-h2">1280×720 Thumbnail Canvas</span>
            <button id="btn-download-thumb" type="button" onClick={downloadPng} className="fr-btn fr-btn-amber fr-btn-sm">
              <Download size={14} /> Download 1280×720 PNG
            </button>
          </div>
          <div className="fr-canvas-frame">
            <canvas ref={canvasRef} width={1280} height={720} style={{ width: "100%", height: "auto" }} />
          </div>

          {/* 168px Mobile Feed Shrink Simulator */}
          <div className="fr-divider" />
          <div style={{ display: "flex", alignItems: "center", gap: "7px", marginBottom: "10px" }}>
            <Smartphone size={15} style={{ color: "var(--fr-amber)" }} />
            <strong style={{ fontSize: "13px" }}>168px Mobile Feed Legibility Check</strong>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "16px", alignItems: "flex-start" }}>
            <div style={{ width: "168px" }}>
              {previewUrl && (
                <img
                  src={previewUrl}
                  alt="168px mobile feed preview"
                  width={168}
                  height={95}
                  style={{ width: "168px", height: "95px", borderRadius: "6px", border: "1px solid var(--fr-amber)", display: "block" }}
                />
              )}
              <div style={{ fontSize: "11px", fontWeight: 700, marginTop: "5px", lineHeight: 1.25 }}>
                {project.title.slice(0, 48)}
              </div>
              <div style={{ fontSize: "10px", color: "var(--fr-muted)" }}>Your Channel · 18K views</div>
            </div>
            <div style={{ width: "168px", opacity: 0.65 }}>
              <div style={{ width: "168px", height: "95px", borderRadius: "6px", background: "var(--fr-elevated)", border: "1px solid var(--fr-border)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "11px", fontWeight: 700, color: "var(--fr-muted)" }}>
                COMPETING VIDEO
              </div>
              <div style={{ fontSize: "11px", marginTop: "5px", lineHeight: 1.25 }}>Generic tutorial talking head...</div>
              <div style={{ fontSize: "10px", color: "var(--fr-muted)" }}>Other Channel · 4.2K views</div>
            </div>
          </div>
        </div>

        {/* Controls & Contrast Grader */}
        <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
          <div className="fr-card">
            <div className="fr-h2" style={{ marginBottom: "12px" }}>Copy &amp; Palette</div>
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div>
                <label className="fr-label">Headline (&le; 4 words optimal)</label>
                <input className="fr-input" value={headline} onChange={(e) => setHeadline(e.target.value)} />
              </div>
              <div>
                <label className="fr-label">Metric Badge</label>
                <input className="fr-input" value={metricBadge} onChange={(e) => setMetricBadge(e.target.value)} />
              </div>
              <div>
                <label className="fr-label">Subtext</label>
                <input className="fr-input" value={subtext} onChange={(e) => setSubtext(e.target.value)} />
              </div>
              <div className="fr-grid-3" style={{ gap: "8px" }}>
                <div>
                  <label className="fr-label">BG</label>
                  <input type="color" value={bgHex} onChange={(e) => setBgHex(e.target.value)} style={{ width: "100%", height: "34px", border: "none", background: "transparent", cursor: "pointer" }} />
                </div>
                <div>
                  <label className="fr-label">Text</label>
                  <input type="color" value={fgHex} onChange={(e) => setFgHex(e.target.value)} style={{ width: "100%", height: "34px", border: "none", background: "transparent", cursor: "pointer" }} />
                </div>
                <div>
                  <label className="fr-label">Accent</label>
                  <input type="color" value={accentHex} onChange={(e) => setAccentHex(e.target.value)} style={{ width: "100%", height: "34px", border: "none", background: "transparent", cursor: "pointer" }} />
                </div>
              </div>
              <div>
                <label className="fr-label">Composition</label>
                <select className="fr-select" value={layout} onChange={(e) => setLayout(e.target.value)}>
                  <option value="split_proof">Split Proof</option>
                  <option value="metric_shock">Metric Focus</option>
                  <option value="dark_editorial">Framed Editorial</option>
                </select>
              </div>
            </div>
          </div>

          {grade && (
            <div className="fr-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" }}>
                <span className="fr-h2">CTR Contrast Grader</span>
                <span className={`fr-badge ${grade.score >= 80 ? "fr-badge-emerald" : "fr-badge-amber"}`}>
                  {grade.grade} · {grade.score}/100
                </span>
              </div>
              <div className="fr-grid-2" style={{ gap: "8px", marginBottom: "12px" }}>
                <div className="fr-card-flat">
                  <div className="fr-label" style={{ marginBottom: "2px" }}>FG / BG Ratio</div>
                  <div className="fr-mono" style={{ fontSize: "18px", fontWeight: 800 }}>{grade.contrast_fg_bg}:1</div>
                </div>
                <div className="fr-card-flat">
                  <div className="fr-label" style={{ marginBottom: "2px" }}>168px Clarity</div>
                  <div className="fr-mono" style={{ fontSize: "18px", fontWeight: 800, color: "var(--fr-emerald)" }}>{grade.mobile_legibility}</div>
                </div>
              </div>
              <ul style={{ paddingLeft: "18px", fontSize: "12.5px", color: "var(--fr-ink-2)", display: "flex", flexDirection: "column", gap: "4px" }}>
                {grade.tips.map((tip, i) => (
                  <li key={i}>{tip}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
