"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  createSeriesMarkers,
  type IChartApi,
  type IPriceLine,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type SeriesMarker,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import { FastForward, Maximize2, Pause, Play, RotateCcw, SkipBack, SkipForward, Target } from "lucide-react";
import TermTip from "@/components/TermTip";
import { apiFetch, fmtPrice, fmtR } from "@/lib/api";
import type { Timeframe } from "@/lib/types";

interface ReplayCandle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface ReplayResponse {
  symbol: string;
  timeframe: string;
  source: string;
  cursor: number;
  total_bars: number;
  cursor_time: number;
  candles: ReplayCandle[];
  overlays: {
    pivots: { time: number; price: number; kind: string }[];
    structure: { time: number; from_time: number; price: number; kind: "BOS" | "CHoCH"; direction: "BULL" | "BEAR" }[];
    sweeps: { time: number; price: number; direction: string }[];
    fvgs: { time: number; top: number; bottom: number; direction: "BULL" | "BEAR" }[];
    vwap: { time: number; value: number }[];
  };
  trade_markers: { time: number; kind: "ENTRY" | "EXIT"; direction: "LONG" | "SHORT"; price: number; r?: number }[];
}

export default function ChartForgeView({ defaultSymbol = "BTCUSDT" }: { defaultSymbol?: string }) {
  const [symbol, setSymbol] = useState(defaultSymbol);
  const [timeframe, setTimeframe] = useState<Timeframe>("1h");
  const [days, setDays] = useState(45);
  const [cursor, setCursor] = useState<number | null>(null);
  const [data, setData] = useState<ReplayResponse | null>(null);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<1 | 3 | 8>(3);
  const [showVwap, setShowVwap] = useState(true);
  const [showStructure, setShowStructure] = useState(true);
  const [showFvgs, setShowFvgs] = useState(true);
  const [followEdge, setFollowEdge] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Paper order sandbox at cursor
  const [orderSide, setOrderSide] = useState<"LONG" | "SHORT">("LONG");
  const [entryPrice, setEntryPrice] = useState("");
  const [stopPrice, setStopPrice] = useState("");
  const [targetPrice, setTargetPrice] = useState("");
  const [orderAnchorCursor, setOrderAnchorCursor] = useState<number | null>(null);
  const [orderResult, setOrderResult] = useState<{ status: string; r: number | null; note?: string } | null>(null);

  // Persistent chart & series refs so bar-by-bar replay NEVER snaps or destroys user's zoom/pan!
  const chartElRef = useRef<HTMLDivElement | null>(null);
  const chartApiRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const vwapSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const markersPluginRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null);
  const fvgLinesRef = useRef<IPriceLine[]>([]);
  const lastDatasetKeyRef = useRef<string>("");
  const prevBarCountRef = useRef<number>(0);

  const fetchFrame = useCallback(
    async (nextCursor: number | null) => {
      setLoading(true);
      setError(null);
      try {
        const q = new URLSearchParams({
          symbol: symbol.toUpperCase(),
          timeframe,
          days: String(days),
          window: "360",
        });
        if (nextCursor !== null) q.set("cursor", String(nextCursor));
        const res = await apiFetch<ReplayResponse>(`/api/chartforge/replay?${q.toString()}`);
        setData(res);
        setCursor(res.cursor);
        const last = res.candles[res.candles.length - 1];
        if (last && !entryPrice) {
          const p = last.close;
          const d = p * 0.015;
          setEntryPrice(p.toFixed(2));
          setStopPrice((p - d).toFixed(2));
          setTargetPrice((p + d * 2).toFixed(2));
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "ChartForge replay fetch failed");
        setPlaying(false);
      } finally {
        setLoading(false);
      }
    },
    [symbol, timeframe, days, entryPrice]
  );

  useEffect(() => {
    setCursor(null);
    fetchFrame(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [symbol, timeframe, days]);

  useEffect(() => {
    if (!playing || !data) return;
    if (data.cursor >= data.total_bars - 1) {
      setPlaying(false);
      return;
    }
    const ms = speed === 8 ? 220 : speed === 3 ? 480 : 950;
    const t = setTimeout(() => {
      fetchFrame(Math.min(data.total_bars - 1, data.cursor + 1));
    }, ms);
    return () => clearTimeout(t);
  }, [playing, speed, data, fetchFrame]);

  // Mount chart ONCE
  useEffect(() => {
    const el = chartElRef.current;
    if (!el) return;

    const chart = createChart(el, {
      width: el.clientWidth || 800,
      height: 450,
      layout: {
        background: { type: ColorType.Solid, color: "#04060b" },
        textColor: "#98a6ba",
        fontFamily: "var(--font-mono), monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "rgba(148, 163, 184, 0.06)" },
        horzLines: { color: "rgba(148, 163, 184, 0.06)" },
      },
      rightPriceScale: { borderColor: "rgba(148, 163, 184, 0.16)" },
      timeScale: { borderColor: "rgba(148, 163, 184, 0.16)", timeVisible: true, rightOffset: 8 },
      handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true },
      handleScale: { axisPressedMouseMove: true, mouseWheel: true, pinch: true },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#10b981",
      downColor: "#f43f5e",
      borderUpColor: "#10b981",
      borderDownColor: "#f43f5e",
      wickUpColor: "#10b981",
      wickDownColor: "#f43f5e",
    });

    const volSeries = chart.addSeries(HistogramSeries, { priceFormat: { type: "volume" }, priceScaleId: "" });
    volSeries.priceScale().applyOptions({ scaleMargins: { top: 0.86, bottom: 0 } });

    const vwapSeries = chart.addSeries(LineSeries, {
      color: "#f59e0b",
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      title: "DAILY VWAP",
    });

    markersPluginRef.current = createSeriesMarkers(candleSeries, []);
    chartApiRef.current = chart;
    candleSeriesRef.current = candleSeries;
    volSeriesRef.current = volSeries;
    vwapSeriesRef.current = vwapSeries;

    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) chart.applyOptions({ width: entry.contentRect.width });
      }
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
      chartApiRef.current = null;
    };
  }, []);

  // Update candles & causal SMC overlays IN PLACE without snapping user's zoom/pan!
  useEffect(() => {
    const chart = chartApiRef.current;
    const candleSeries = candleSeriesRef.current;
    const volSeries = volSeriesRef.current;
    const vwapSeries = vwapSeriesRef.current;
    if (!chart || !candleSeries || !volSeries || !vwapSeries || !data || data.candles.length === 0) return;

    const seen = new Set<number>();
    const clean = data.candles.filter((c) => {
      if (seen.has(c.time)) return false;
      seen.add(c.time);
      return true;
    });
    if (clean.length === 0) return;

    const datasetKey = `${data.symbol}:${data.timeframe}:${days}`;
    const prevRange = chart.timeScale().getVisibleLogicalRange();
    const deltaBars = clean.length - prevBarCountRef.current;
    prevBarCountRef.current = clean.length;

    candleSeries.setData(
      clean.map((c) => ({
        time: c.time as UTCTimestamp,
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close,
      }))
    );

    volSeries.setData(
      clean.map((c) => ({
        time: c.time as UTCTimestamp,
        value: c.volume,
        color: c.close >= c.open ? "rgba(16, 185, 129, 0.2)" : "rgba(244, 63, 94, 0.2)",
      }))
    );

    if (showVwap && data.overlays.vwap.length > 0) {
      const vSeen = new Set<number>();
      vwapSeries.setData(
        data.overlays.vwap
          .filter((p) => {
            if (vSeen.has(p.time)) return false;
            vSeen.add(p.time);
            return true;
          })
          .map((p) => ({ time: p.time as UTCTimestamp, value: p.value }))
      );
    } else {
      vwapSeries.setData([]);
    }

    for (const pl of fvgLinesRef.current) {
      try {
        candleSeries.removePriceLine(pl);
      } catch {
        // ignore
      }
    }
    fvgLinesRef.current = [];

    if (showFvgs) {
      data.overlays.fvgs.slice(-5).forEach((fvg) => {
        const mid = (fvg.top + fvg.bottom) / 2;
        fvgLinesRef.current.push(
          candleSeries.createPriceLine({
            price: mid,
            color: fvg.direction === "BULL" ? "rgba(16, 185, 129, 0.65)" : "rgba(244, 63, 94, 0.65)",
            lineWidth: 1,
            lineStyle: LineStyle.Dotted,
            axisLabelVisible: true,
            title: `${fvg.direction} FVG`,
          })
        );
      });
    }

    const markers: SeriesMarker<Time>[] = [];
    if (showStructure) {
      const minT = clean[0].time;
      const maxT = clean[clean.length - 1].time;
      for (const s of data.overlays.structure.slice(-18)) {
        if (s.time >= minT && s.time <= maxT) {
          markers.push({
            time: s.time as UTCTimestamp,
            position: s.direction === "BULL" ? "belowBar" : "aboveBar",
            color: s.kind === "CHoCH" ? "#f59e0b" : s.direction === "BULL" ? "#10b981" : "#f43f5e",
            shape: s.direction === "BULL" ? "arrowUp" : "arrowDown",
            text: `${s.kind}`,
          });
        }
      }
      for (const sw of data.overlays.sweeps.slice(-10)) {
        if (sw.time >= minT && sw.time <= maxT) {
          markers.push({
            time: sw.time as UTCTimestamp,
            position: sw.direction === "BUY_SIDE_SWEPT" ? "aboveBar" : "belowBar",
            color: "#22d3ee",
            shape: "circle",
            text: "SWEEP",
          });
        }
      }
    }
    markers.sort((a, b) => Number(a.time) - Number(b.time));
    markersPluginRef.current?.setMarkers(markers);

    // Keep user's exact zoom scale! When stepping forward with Follow Edge ON, glide viewport by +deltaBars!
    if (lastDatasetKeyRef.current !== datasetKey) {
      lastDatasetKeyRef.current = datasetKey;
      // Show a crisp 90-bar zoom window at the live replay edge by default so individual candles are easy to watch
      const total = clean.length;
      chart.timeScale().setVisibleLogicalRange({ from: Math.max(0, total - 90), to: total + 6 });
    } else if (prevRange) {
      const span = Math.max(15, prevRange.to - prevRange.from);
      if (followEdge) {
        const to = clean.length + 5;
        chart.timeScale().setVisibleLogicalRange({ from: to - span, to });
      } else {
        const shift = deltaBars === 1 ? 0 : 0;
        chart.timeScale().setVisibleLogicalRange({ from: prevRange.from + shift, to: prevRange.to + shift });
      }
    }
  }, [data, days, showVwap, showStructure, showFvgs, followEdge]);

  function handleRewind80Bars() {
    if (!data) return;
    setPlaying(false);
    const target = Math.max(40, data.total_bars - 80);
    fetchFrame(target);
  }

  function prefillOrderAtCursor(side: "LONG" | "SHORT") {
    setOrderSide(side);
    const last = data?.candles[data.candles.length - 1];
    if (!last || !data) return;
    const p = last.close;
    const dist = p * 0.015;
    setEntryPrice(p.toFixed(2));
    setStopPrice((side === "LONG" ? p - dist : p + dist).toFixed(2));
    setTargetPrice((side === "LONG" ? p + dist * 2 : p - dist * 2).toFixed(2));
    setOrderAnchorCursor(data.cursor);
    setOrderResult(null);
  }

  async function resolvePaperOrder() {
    if (!data) return;
    const anchor = orderAnchorCursor ?? Math.max(20, data.cursor - 30);
    try {
      const res = await apiFetch<{ status: string; r: number | null; note?: string }>("/api/chartforge/replay/order", {
        method: "POST",
        body: JSON.stringify({
          symbol: symbol.toUpperCase(),
          timeframe,
          days,
          cursor: anchor,
          side: orderSide,
          entry: Number(entryPrice),
          stop: Number(stopPrice),
          target: Number(targetPrice),
        }),
      });
      setOrderResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Order simulation failed");
    }
  }

  const lastBar = data?.candles[data.candles.length - 1];

  return (
    <>
      <div className="page-header">
        <div>
          <h1>ChartForge Zero-Hindsight Bar Replay &amp; Causal SMC Engine</h1>
          <p>
            Zoom and pan stay locked where you put them while new candles print live in Play or +1 Step mode, overlaid with strictly causal{" "}
            <TermTip term="choch" label="BOS / CHoCH" />, Liquidity Sweeps, <TermTip term="fvg" label="Unfilled FVGs" />, and{" "}
            <TermTip term="lookback" label="Daily VWAP" />.
          </p>
        </div>
        <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", alignItems: "center" }}>
          <input
            aria-label="Replay symbol"
            className="input mono"
            style={{ width: "115px" }}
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
          <select
            aria-label="Replay window days"
            className="select mono"
            style={{ width: "116px" }}
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
          >
            <option value={21}>21 Days</option>
            <option value={45}>45 Days</option>
            <option value={90}>90 Days</option>
            <option value={180}>180 Days</option>
          </select>
        </div>
      </div>

      {error && <div className="alert-banner">{error}</div>}

      <section className="panel">
        <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
          <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
            <button id="btn-replay-rewind80" className="btn btn-sm btn-violet" onClick={handleRewind80Bars} disabled={!data || loading}>
              <RotateCcw size={12} /> Rewind -80 Bars
            </button>
            <button
              id="btn-replay-prev"
              className="btn btn-sm"
              onClick={() => data && fetchFrame(Math.max(30, data.cursor - 1))}
              disabled={!data || loading || (data?.cursor ?? 0) <= 30}
            >
              <SkipBack size={12} /> -1
            </button>
            <button
              id="btn-replay-play"
              className={`btn btn-sm ${playing ? "btn-amber" : "btn-bull"}`}
              onClick={() => setPlaying((p) => !p)}
              disabled={!data}
            >
              {playing ? <Pause size={12} /> : <Play size={12} />} {playing ? "Pause" : "Play Live"}
            </button>
            <button
              id="btn-replay-next"
              className="btn btn-sm btn-cyan"
              onClick={() => data && fetchFrame(Math.min(data.total_bars - 1, data.cursor + 1))}
              disabled={!data || loading || (data ? data.cursor >= data.total_bars - 1 : true)}
            >
              +1 <SkipForward size={12} />
            </button>
            <div className="seg-group">
              {([1, 3, 8] as const).map((sp) => (
                <button key={sp} className={`seg-btn mono ${speed === sp ? "active" : ""}`} onClick={() => setSpeed(sp)}>
                  <FastForward size={10} /> {sp}x
                </button>
              ))}
            </div>
          </div>

          <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
            <button
              className={`btn btn-sm mono ${followEdge ? "btn-cyan" : ""}`}
              onClick={() => setFollowEdge((v) => !v)}
              title="Keep your zoom level locked while tracking the newest candle as it prints"
            >
              {followEdge ? "Follow Candle: ON" : "Free Pan: LOCKED"}
            </button>
            <button className={`btn btn-sm ${showStructure ? "btn-primary" : ""}`} onClick={() => setShowStructure((v) => !v)}>
              BOS/CHoCH ({(data?.overlays.structure.length ?? 0) + (data?.overlays.sweeps.length ?? 0)})
            </button>
            <button className={`btn btn-sm ${showFvgs ? "btn-bull" : ""}`} onClick={() => setShowFvgs((v) => !v)}>
              FVGs ({data?.overlays.fvgs.length ?? 0})
            </button>
            <button className={`btn btn-sm ${showVwap ? "btn-amber" : ""}`} onClick={() => setShowVwap((v) => !v)}>
              VWAP
            </button>
            <button
              className="btn btn-sm mono"
              onClick={() => chartApiRef.current?.timeScale().fitContent()}
              title="Fit entire replay window"
            >
              <Maximize2 size={11} /> Fit All
            </button>
          </div>
        </div>

        {data && (
          <div style={{ padding: "8px 14px", borderBottom: "1px solid var(--border-subtle)", display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
            <span className="mono text-secondary" style={{ fontSize: "11.5px" }}>
              Bar <strong className="text-cyan">{data.cursor + 1}</strong> / {data.total_bars} · Close{" "}
              <strong className="text-primary">{lastBar ? fmtPrice(lastBar.close) : "—"}</strong> ·{" "}
              {new Date(data.cursor_time * 1000).toISOString().slice(0, 16).replace("T", " ")} UTC
            </span>
            <input
              aria-label="Replay bar scrub slider"
              type="range"
              min={30}
              max={Math.max(31, data.total_bars - 1)}
              value={cursor ?? data.cursor}
              onChange={(e) => {
                setPlaying(false);
                setCursor(Number(e.target.value));
              }}
              onMouseUp={() => cursor !== null && fetchFrame(cursor)}
              onTouchEnd={() => cursor !== null && fetchFrame(cursor)}
              style={{ flex: 1, minWidth: "160px", accentColor: "var(--cyan)" }}
            />
            <span className="badge cyan mono">ZOOM LOCKED · ZERO-LOOKAHEAD</span>
          </div>
        )}

        <div ref={chartElRef} style={{ width: "100%", height: "450px" }} />
      </section>

      {/* Paper Order Practice Sandbox */}
      <section className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <Target size={13} /> Replay Paper-Order Sandbox (Stop-First Conservative Fill)
          </span>
          <div style={{ display: "flex", gap: "6px" }}>
            <button className="btn btn-sm btn-bull" onClick={() => prefillOrderAtCursor("LONG")}>
              Stage LONG @ Cursor
            </button>
            <button className="btn btn-sm btn-bear" onClick={() => prefillOrderAtCursor("SHORT")}>
              Stage SHORT @ Cursor
            </button>
          </div>
        </div>
        <div className="panel-body" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "10px", alignItems: "end" }}>
          <div className="field-group">
            <label className="field-label">Side</label>
            <select className="select mono" value={orderSide} onChange={(e) => setOrderSide(e.target.value as "LONG" | "SHORT")}>
              <option value="LONG">LONG</option>
              <option value="SHORT">SHORT</option>
            </select>
          </div>
          <div className="field-group">
            <label className="field-label">Entry Price</label>
            <input className="input mono" value={entryPrice} onChange={(e) => setEntryPrice(e.target.value)} />
          </div>
          <div className="field-group">
            <label className="field-label">Stop Loss</label>
            <input className="input mono" value={stopPrice} onChange={(e) => setStopPrice(e.target.value)} />
          </div>
          <div className="field-group">
            <label className="field-label">Target Price</label>
            <input className="input mono" value={targetPrice} onChange={(e) => setTargetPrice(e.target.value)} />
          </div>
          <button id="btn-resolve-replay-order" className="btn btn-primary" onClick={resolvePaperOrder}>
            Resolve Against Future Bars
          </button>
        </div>
        {orderResult && (
          <div style={{ padding: "10px 14px", borderTop: "1px solid var(--border-subtle)" }} className="mono">
            Outcome:{" "}
            <span className={`badge ${orderResult.status === "TARGET" ? "bull" : orderResult.status === "STOPPED" ? "bear" : "amber"}`}>
              {orderResult.status}
            </span>{" "}
            {orderResult.r !== null && (
              <strong className={orderResult.r >= 0 ? "text-bull" : "text-bear"} style={{ marginLeft: "8px" }}>
                {fmtR(orderResult.r)}
              </strong>
            )}
            {orderResult.note && <span className="text-muted" style={{ marginLeft: "8px" }}>{orderResult.note}</span>}
          </div>
        )}
      </section>
    </>
  );
}
