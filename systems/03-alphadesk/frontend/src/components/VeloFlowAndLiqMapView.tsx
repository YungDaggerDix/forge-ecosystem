"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Activity, AlertTriangle, Eye, Flame, Layers, RefreshCw } from "lucide-react";
import CloneCatHubView from "@/components/CloneCatHubView";
import TermTip from "@/components/TermTip";
import { apiFetch, fmtPrice, fmtUsd } from "@/lib/api";
import type { Timeframe } from "@/lib/types";

interface VeloBar {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  perp_volume_usd: number;
  spot_volume_usd: number;
  agg_volume_usd: number;
  spot_share_pct: number;
  agg_delta_usd: number;
  agg_cvd_usd: number;
  spot_cvd_usd: number;
  oi_usd: number | null;
  oi_delta_pct: number | null;
  rsi14: number;
}

interface VeloDivergence {
  time: number;
  pivot_time: number;
  kind: string;
  bias: "BULLISH" | "BEARISH" | "VOLATILITY_WARN";
  price: number;
  summary: string;
}

interface VeloResponse {
  symbol: string;
  timeframe: string;
  venues_concatenated: string[];
  summary: {
    total_open_interest_usd: number | null;
    weighted_8h_funding_pct: number;
    venue_funding_pct: Record<string, number>;
    venue_oi_usd: Record<string, number>;
    net_24b_volume_delta_usd: number;
    avg_spot_share_pct: number;
    flow_regime: string;
  };
  divergences: VeloDivergence[];
  series: VeloBar[];
}

interface LiqMap2DResponse {
  symbol: string;
  timeframe: string;
  current_price: number | null;
  times: number[];
  price_grid: number[];
  matrix: number[][];
  candles: { time: number; open: number; high: number; low: number; close: number }[];
  top_short_magnet: { price: number; intensity: number; distance_pct: number } | null;
  top_long_magnet: { price: number; intensity: number; distance_pct: number } | null;
  method: string;
}

/** Coinglass-inspired Thermal Color LUT: Deep Indigo -> Purple -> Teal -> Emerald -> Bright Neon Yellow */
function thermalRgba(v: number): [number, number, number] {
  const x = Math.max(0, Math.min(1, v));
  if (x < 0.08) return [7, 11, 24];
  if (x < 0.28) {
    const t = (x - 0.08) / 0.2;
    return [Math.round(15 + t * 55), Math.round(14 + t * 12), Math.round(42 + t * 88)];
  }
  if (x < 0.52) {
    const t = (x - 0.28) / 0.24;
    return [Math.round(70 - t * 52), Math.round(26 + t * 125), Math.round(130 + t * 35)];
  }
  if (x < 0.78) {
    const t = (x - 0.52) / 0.26;
    return [Math.round(18 + t * 120), Math.round(151 + t * 65), Math.round(165 - t * 90)];
  }
  const t = (x - 0.78) / 0.22;
  return [Math.round(138 + t * 117), Math.round(216 + t * 34), Math.round(75 - t * 55)];
}

export default function VeloFlowAndLiqMapView({
  defaultSymbol = "BTCUSDT",
  onAskEyeHawk,
}: {
  defaultSymbol?: string;
  onAskEyeHawk?: (prompt: string) => void;
}) {
  const [subMode, setSubMode] = useState<"veloflow" | "liqmap" | "clonecat">("veloflow");
  const [symbol, setSymbol] = useState(defaultSymbol);
  const [timeframe, setTimeframe] = useState<Timeframe>("1h");
  const [velo, setVelo] = useState<VeloResponse | null>(null);
  const [liq2d, setLiq2d] = useState<LiqMap2DResponse | null>(null);
  const [hoverInfo, setHoverInfo] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hmCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const veloCanvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    if (defaultSymbol) setSymbol(defaultSymbol);
  }, [defaultSymbol]);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [vRes, lRes] = await Promise.all([
        apiFetch<VeloResponse>(`/api/veloflow/${encodeURIComponent(symbol)}?timeframe=${timeframe}&limit=110`),
        apiFetch<LiqMap2DResponse>(
          `/api/liqmap/${encodeURIComponent(symbol)}?timeframe=${timeframe}&days=${timeframe === "4h" ? 35 : 14}&price_bins=56&max_bars=120`
        ),
      ]);
      setVelo(vRes);
      setLiq2d(lRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load VeloFlow / LiqMap feeds");
    } finally {
      setLoading(false);
    }
  }, [symbol, timeframe]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Draw VeloFlow Multi-Pane Synchronized Canvas (Price + Multi-Exchange Aggregated CVD + Spot/Perp Volume Delta)
  useEffect(() => {
    const canvas = veloCanvasRef.current;
    if (!canvas || !velo || velo.series.length < 5 || subMode !== "veloflow") return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth || 900;
    const h = 380;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    ctx.scale(dpr, dpr);

    ctx.fillStyle = "#04070d";
    ctx.fillRect(0, 0, w, h);

    const padL = 12;
    const padR = 78;
    const plotW = w - padL - padR;
    const rows = velo.series;
    const n = rows.length;

    // Pane 1 (Price): y = 12..175; Pane 2 (Agg CVD + Spot CVD): y = 192..285; Pane 3 (Delta Bars): y = 300..368
    const pMin = Math.min(...rows.map((r) => r.low));
    const pMax = Math.max(...rows.map((r) => r.high));
    const py = (px: number) => 172 - ((px - pMin) / Math.max(pMax - pMin, 1e-9)) * 155;

    // Divider lines
    ctx.strokeStyle = "rgba(148,163,184,0.14)";
    ctx.beginPath();
    ctx.moveTo(0, 182);
    ctx.lineTo(w, 182);
    ctx.moveTo(0, 294);
    ctx.lineTo(w, 294);
    ctx.stroke();

    const stepX = plotW / Math.max(n, 1);

    // Candlesticks
    rows.forEach((r, i) => {
      const cx = padL + i * stepX + stepX * 0.5;
      const up = r.close >= r.open;
      ctx.strokeStyle = up ? "#10b981" : "#f43f5e";
      ctx.fillStyle = up ? "#10b981" : "#f43f5e";
      ctx.beginPath();
      ctx.moveTo(cx, py(r.high));
      ctx.lineTo(cx, py(r.low));
      ctx.stroke();
      const top = Math.min(py(r.open), py(r.close));
      const bh = Math.max(1.5, Math.abs(py(r.close) - py(r.open)));
      ctx.fillRect(cx - Math.max(1.2, stepX * 0.32), top, Math.max(2.4, stepX * 0.64), bh);
    });

    // Pane 2: Aggregated Multi-Exchange CVD (Cyan) vs Spot CVD (Violet)
    const cvdVals = rows.flatMap((r) => [r.agg_cvd_usd, r.spot_cvd_usd]);
    const cMin = Math.min(...cvdVals);
    const cMax = Math.max(...cvdVals);
    const cy = (val: number) => 282 - ((val - cMin) / Math.max(cMax - cMin, 1e-9)) * 84;

    ctx.strokeStyle = "#22d3ee";
    ctx.lineWidth = 2;
    ctx.beginPath();
    rows.forEach((r, i) => {
      const cx = padL + i * stepX + stepX * 0.5;
      if (i === 0) ctx.moveTo(cx, cy(r.agg_cvd_usd));
      else ctx.lineTo(cx, cy(r.agg_cvd_usd));
    });
    ctx.stroke();

    ctx.strokeStyle = "#a855f7";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    rows.forEach((r, i) => {
      const cx = padL + i * stepX + stepX * 0.5;
      if (i === 0) ctx.moveTo(cx, cy(r.spot_cvd_usd));
      else ctx.lineTo(cx, cy(r.spot_cvd_usd));
    });
    ctx.stroke();
    ctx.lineWidth = 1;

    // Pane 3: Net Buy/Sell Volume Delta Histogram
    const maxAbsDelta = Math.max(...rows.map((r) => Math.abs(r.agg_delta_usd)), 1);
    const midDeltaY = 334;
    rows.forEach((r, i) => {
      const cx = padL + i * stepX + stepX * 0.15;
      const barH = (Math.abs(r.agg_delta_usd) / maxAbsDelta) * 30;
      ctx.fillStyle = r.agg_delta_usd >= 0 ? "rgba(16, 185, 129, 0.85)" : "rgba(244, 63, 94, 0.85)";
      if (r.agg_delta_usd >= 0) ctx.fillRect(cx, midDeltaY - barH, Math.max(2, stepX * 0.7), barH);
      else ctx.fillRect(cx, midDeltaY, Math.max(2, stepX * 0.7), barH);
    });

    // Labels
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "11px monospace";
    ctx.fillText(`PRICE (${fmtPrice(rows[n - 1].close)})`, 14, 22);
    ctx.fillStyle = "#22d3ee";
    ctx.fillText("AGG PERP+SPOT CVD (CYAN) vs SPOT CVD (VIOLET)", 14, 200);
    ctx.fillStyle = "#f59e0b";
    ctx.fillText("CONCATENATED BUY-SELL VOLUME DELTA ($)", 14, 310);
  }, [velo, subMode]);

  // Draw Coinglass-Style 2D Time x Price Thermal Liquidity Heatmap Canvas
  useEffect(() => {
    const canvas = hmCanvasRef.current;
    if (!canvas || !liq2d || liq2d.matrix.length === 0 || subMode !== "liqmap") return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth || 900;
    const h = 440;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    ctx.scale(dpr, dpr);

    const padR = 76;
    const plotW = w - padR;
    const T = liq2d.matrix.length;
    const B = liq2d.price_grid.length;
    const cellW = plotW / Math.max(T, 1);
    const cellH = h / Math.max(B, 1);

    // Paint 2D thermal grid (b=0 is lowest price -> bottom of canvas)
    for (let t = 0; t < T; t++) {
      const col = liq2d.matrix[t];
      const x = t * cellW;
      for (let b = 0; b < B; b++) {
        const [r, g, bl] = thermalRgba(col[b]);
        ctx.fillStyle = `rgb(${r},${g},${bl})`;
        const y = h - (b + 1) * cellH;
        ctx.fillRect(x, y, Math.ceil(cellW) + 0.5, Math.ceil(cellH) + 0.5);
      }
    }

    // Overlay candlesticks directly over the thermal liquidation bands
    const pMin = liq2d.price_grid[0];
    const pMax = liq2d.price_grid[B - 1];
    const py = (px: number) => h - ((px - pMin) / Math.max(pMax - pMin, 1e-9)) * h;

    liq2d.candles.forEach((c, t) => {
      const cx = t * cellW + cellW * 0.5;
      const up = c.close >= c.open;
      ctx.strokeStyle = up ? "#ffffff" : "#fb7185";
      ctx.fillStyle = up ? "#10b981" : "#f43f5e";
      ctx.beginPath();
      ctx.moveTo(cx, py(c.high));
      ctx.lineTo(cx, py(c.low));
      ctx.stroke();
      const top = Math.min(py(c.open), py(c.close));
      const bh = Math.max(1.5, Math.abs(py(c.close) - py(c.open)));
      ctx.fillRect(cx - Math.max(1.2, cellW * 0.3), top, Math.max(2.4, cellW * 0.6), bh);
    });

    // Right price scale axis
    ctx.fillStyle = "#060911";
    ctx.fillRect(plotW, 0, padR, h);
    ctx.fillStyle = "#cbd5e1";
    ctx.font = "10.5px monospace";
    for (let k = 0; k <= 8; k++) {
      const bIdx = Math.min(B - 1, Math.floor((k / 8) * (B - 1)));
      const y = h - (bIdx + 0.5) * cellH;
      ctx.fillText(fmtPrice(liq2d.price_grid[bIdx]), plotW + 6, Math.max(12, Math.min(h - 4, y)));
    }
  }, [liq2d, subMode]);

  function handleHeatmapMouseMove(e: React.MouseEvent<HTMLCanvasElement>) {
    if (!liq2d || !hmCanvasRef.current || liq2d.matrix.length === 0) return;
    const rect = hmCanvasRef.current.getBoundingClientRect();
    const plotW = rect.width - 76;
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    if (mx < 0 || mx > plotW || my < 0 || my > rect.height) {
      setHoverInfo("");
      return;
    }
    const tIdx = Math.min(liq2d.matrix.length - 1, Math.max(0, Math.floor((mx / plotW) * liq2d.matrix.length)));
    const bIdx = Math.min(
      liq2d.price_grid.length - 1,
      Math.max(0, Math.floor(((rect.height - my) / rect.height) * liq2d.price_grid.length))
    );
    const intensity = Math.round((liq2d.matrix[tIdx]?.[bIdx] ?? 0) * 100);
    const dt = new Date((liq2d.times[tIdx] || 0) * 1000).toISOString().slice(5, 16).replace("T", " ");
    setHoverInfo(`${dt} UTC · Level ${fmtPrice(liq2d.price_grid[bIdx])} · Liquidation Density ${intensity}%`);
  }

  return (
    <>
      <div className="page-header">
        <div>
          <h1>VeloFlow Multi-Exchange Orderflow &amp; Coinglass 2D Liquidity Heatmap</h1>
          <p>
            Concatenated <TermTip term="cvd" label="Perp + Spot CVD" />, <TermTip term="oi" label="Open Interest" />,{" "}
            <TermTip term="funding" label="8h Funding" /> &amp; divergence detection across OKX + Bybit + Hyperliquid, paired with a 2D Time &times; Price{" "}
            <TermTip term="liq_magnet" label="Liquidity Heatmap" />.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
          <div className="seg-group">
            <button
              id="btn-mode-veloflow"
              className={`seg-btn ${subMode === "veloflow" ? "active" : ""}`}
              onClick={() => setSubMode("veloflow")}
            >
              <Layers size={11} /> VeloFlow (Orderflow &amp; Divergences)
            </button>
            <button
              id="btn-mode-liqmap"
              className={`seg-btn ${subMode === "liqmap" ? "active" : ""}`}
              onClick={() => setSubMode("liqmap")}
            >
              <Flame size={11} /> 2D Liquidity Heatmap
            </button>
            <button
              id="btn-mode-clonecat"
              className={`seg-btn ${subMode === "clonecat" ? "active" : ""}`}
              onClick={() => setSubMode("clonecat")}
            >
              <Activity size={11} /> CloneCat Hub (7 Tools)
            </button>
          </div>
          <input
            aria-label="VeloFlow symbol"
            className="input mono"
            style={{ width: "112px" }}
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
          />
          <div className="seg-group">
            {(["15m", "30m", "1h", "4h"] as Timeframe[]).map((tf) => (
              <button key={tf} className={`seg-btn ${timeframe === tf ? "active" : ""}`} onClick={() => setTimeframe(tf)}>
                {tf}
              </button>
            ))}
          </div>
          <button className="btn btn-cyan btn-sm" onClick={loadData} disabled={loading}>
            <RefreshCw size={12} /> {loading ? "Syncing..." : "Sync All Venues"}
          </button>
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}
      {subMode === "clonecat" && <CloneCatHubView defaultSymbol={symbol} />}

      {subMode === "veloflow" && velo && (
        <>
          <div className="kpi-strip">
            <div className="kpi-tile">
              <div className="kpi-label">Concatenated Venues</div>
              <div className="kpi-value mono text-cyan" style={{ fontSize: "15px" }}>
                {velo.venues_concatenated.join(" + ")}
              </div>
              <div className="kpi-sub mono">Flow Regime: {velo.summary.flow_regime}</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Aggregated Open Interest</div>
              <div className="kpi-value mono text-violet">
                {velo.summary.total_open_interest_usd ? fmtUsd(velo.summary.total_open_interest_usd) : "—"}
              </div>
              <div className="kpi-sub mono">Spot Volume Share: {velo.summary.avg_spot_share_pct}%</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Net 24-Bar Volume Delta</div>
              <div className={`kpi-value mono ${velo.summary.net_24b_volume_delta_usd >= 0 ? "text-bull" : "text-bear"}`}>
                {velo.summary.net_24b_volume_delta_usd >= 0 ? "+" : ""}
                {fmtUsd(velo.summary.net_24b_volume_delta_usd)}
              </div>
              <div className="kpi-sub mono">Aggressive Buy minus Sell</div>
            </div>
            <div className="kpi-tile">
              <div className="kpi-label">Weighted 8h Funding</div>
              <div className={`kpi-value mono ${velo.summary.weighted_8h_funding_pct >= 0.02 ? "text-amber" : "text-bull"}`}>
                {velo.summary.weighted_8h_funding_pct >= 0 ? "+" : ""}
                {velo.summary.weighted_8h_funding_pct.toFixed(4)}%
              </div>
              <div className="kpi-sub mono">
                {Object.entries(velo.summary.venue_funding_pct)
                  .map(([k, v]) => `${k.toUpperCase()} ${v.toFixed(3)}%`)
                  .join(" · ")}
              </div>
            </div>
          </div>

          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <Activity size={14} className="text-cyan" /> Synchronized Multi-Exchange Price, Perp+Spot CVD &amp; Net Delta ({velo.symbol} · {velo.timeframe})
              </span>
              <span className="badge cyan mono">{velo.series.length} BARS CONCATENATED</span>
            </div>
            <canvas ref={veloCanvasRef} style={{ width: "100%", height: "380px", display: "block" }} />
          </section>

          <section className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <AlertTriangle size={14} className="text-amber" /> Causal Price vs Orderflow / CVD / OI Divergences ({velo.divergences.length})
              </span>
            </div>
            <div className="panel-body" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "10px" }}>
              {velo.divergences.map((d, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: "10px 12px",
                    borderRadius: "var(--radius-md)",
                    background: "var(--bg-elevated)",
                    borderLeft: `3px solid ${d.bias === "BULLISH" ? "var(--bull)" : d.bias === "BEARISH" ? "var(--bear)" : "var(--amber)"}`,
                    display: "flex",
                    flexDirection: "column",
                    gap: "5px",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span className={`badge mono ${d.bias === "BULLISH" ? "bull" : d.bias === "BEARISH" ? "bear" : "amber"}`}>
                      {d.kind}
                    </span>
                    <span className="mono text-muted" style={{ fontSize: "10.5px" }}>
                      @ {fmtPrice(d.price)}
                    </span>
                  </div>
                  <div style={{ fontSize: "12.5px", color: "var(--text-primary)" }}>{d.summary}</div>
                  {onAskEyeHawk && (
                    <button
                      className="btn btn-sm btn-violet"
                      style={{ alignSelf: "flex-start", marginTop: "2px" }}
                      onClick={() =>
                        onAskEyeHawk(
                          `VeloFlow detected ${d.kind} on ${velo.symbol} (${velo.timeframe}) at ${d.price}: "${d.summary}". How should I backtest or trade this divergence with an Exact 1R stop?`
                        )
                      }
                    >
                      <Eye size={11} /> Evaluate in EyeHawk AI
                    </button>
                  )}
                </div>
              ))}
              {velo.divergences.length === 0 && (
                <div className="text-muted" style={{ padding: "12px" }}>
                  No major CVD or OI divergences on the most recent {velo.timeframe} pivots — price and orderflow are moving in confirmation.
                </div>
              )}
            </div>
          </section>
        </>
      )}

      {subMode === "liqmap" && liq2d && (
        <section className="panel">
          <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
            <span className="panel-title">
              <Flame size={14} style={{ color: "var(--amber)" }} /> Coinglass-Style 2D Time &times; Price Liquidity Heatmap ({liq2d.symbol} · {liq2d.timeframe})
            </span>
            <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }} className="mono">
              {liq2d.top_short_magnet && (
                <span className="badge amber">
                  TOP SHORT MAGNET: {fmtPrice(liq2d.top_short_magnet.price)} (+{liq2d.top_short_magnet.distance_pct}%)
                </span>
              )}
              {liq2d.top_long_magnet && (
                <span className="badge cyan">
                  TOP LONG MAGNET: {fmtPrice(liq2d.top_long_magnet.price)} ({liq2d.top_long_magnet.distance_pct}%)
                </span>
              )}
            </div>
          </div>

          <div
            style={{
              padding: "6px 14px",
              borderBottom: "1px solid var(--border-subtle)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: "8px",
              fontSize: "11.5px",
            }}
            className="mono"
          >
            <span className="text-secondary">{hoverInfo || "Hover over thermal bands to inspect exact price level & liquidation density %"}</span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
              <span>LOW</span>
              <span
                style={{
                  display: "inline-block",
                  width: "110px",
                  height: "10px",
                  borderRadius: "3px",
                  background: "linear-gradient(90deg, #070b18, #461a82, #1297a5, #8ad84b, #facc15)",
                }}
              />
              <span style={{ color: "#facc15", fontWeight: 700 }}>SUPER-MAGNET</span>
            </span>
          </div>

          <canvas
            id="canvas-2d-liqmap"
            ref={hmCanvasRef}
            onMouseMove={handleHeatmapMouseMove}
            onMouseLeave={() => setHoverInfo("")}
            style={{ width: "100%", height: "440px", display: "block", cursor: "crosshair" }}
          />

          <div style={{ padding: "8px 14px", fontSize: "11.5px", color: "var(--text-muted)" }}>
            {liq2d.method} Tip: Toggle <strong>Liq Magnets</strong> on the Chart Desk to overlay these active yellow/cyan bands directly on your trading chart.
          </div>
        </section>
      )}
    </>
  );
}
