"use client";

import { useEffect, useRef, useState } from "react";
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  LineStyle,
  PriceScaleMode,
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
import { Maximize2 } from "lucide-react";
import type { CandlePoint, KeyLevel, LiqOverlayBand, SimulatedTrade } from "@/lib/types";

type OscMode = "NONE" | "RSI" | "STOCHRSI" | "MACD" | "ADX" | "MFI" | "OBV" | "CVD";

interface MarketChartProps {
  symbol?: string;
  timeframe?: string;
  candles: CandlePoint[];
  keyLevels: KeyLevel[];
  liqOverlayBands?: LiqOverlayBand[];
  trades?: SimulatedTrade[];
  showEmas?: boolean;
  showLevels?: boolean;
  height?: number;
}

export default function MarketChart({
  symbol = "BTCUSDT",
  timeframe = "30m",
  candles,
  keyLevels,
  liqOverlayBands = [],
  trades = [],
  showEmas = true,
  showLevels = true,
  height = 450,
}: MarketChartProps) {
  const mainElRef = useRef<HTMLDivElement | null>(null);
  const oscElRef = useRef<HTMLDivElement | null>(null);

  // Persistent chart & series refs so pan/zoom NEVER resets on polling or indicator toggles
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const ema12Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const ema21Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const ema50Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const ema200Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const bbUpRef = useRef<ISeriesApi<"Line"> | null>(null);
  const bbLowRef = useRef<ISeriesApi<"Line"> | null>(null);
  const stRef = useRef<ISeriesApi<"Line"> | null>(null);
  const vwapRef = useRef<ISeriesApi<"Line"> | null>(null);
  const markersRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null);
  const priceLinesRef = useRef<IPriceLine[]>([]);
  const lastFitKeyRef = useRef<string>("");

  // Oscillator sub-pane refs
  const oscChartRef = useRef<IChartApi | null>(null);
  const oscLine1Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const oscLine2Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const oscHistRef = useRef<ISeriesApi<"Histogram"> | null>(null);

  // Interactive TradingView-class indicator toggles
  const [ema12_21On, setEma12_21On] = useState(showEmas);
  const [ema50_200On, setEma50_200On] = useState(false);
  const [bbOn, setBbOn] = useState(false);
  const [supertrendOn, setSupertrendOn] = useState(false);
  const [vwapOn, setVwapOn] = useState(true);
  const [levelsOn, setLevelsOn] = useState(showLevels);
  const [liqBandsOn, setLiqBandsOn] = useState(true);
  const [heikinAshiOn, setHeikinAshiOn] = useState(false);
  const [logScaleOn, setLogScaleOn] = useState(false);
  const [oscMode, setOscMode] = useState<OscMode>("RSI");

  useEffect(() => {
    setEma12_21On(showEmas);
  }, [showEmas]);

  useEffect(() => {
    setLevelsOn(showLevels);
  }, [showLevels]);

  // 1. Mount main chart ONCE
  useEffect(() => {
    const el = mainElRef.current;
    if (!el) return;

    const chart = createChart(el, {
      width: el.clientWidth || 800,
      height,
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
      timeScale: { borderColor: "rgba(148, 163, 184, 0.16)", timeVisible: true, secondsVisible: false },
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
    volSeries.priceScale().applyOptions({ scaleMargins: { top: 0.85, bottom: 0 } });

    ema12Ref.current = chart.addSeries(LineSeries, { color: "#e2e8f0", lineWidth: 2, priceLineVisible: false, lastValueVisible: false, title: "EMA12" });
    ema21Ref.current = chart.addSeries(LineSeries, { color: "#f59e0b", lineWidth: 2, priceLineVisible: false, lastValueVisible: false, title: "EMA21" });
    ema50Ref.current = chart.addSeries(LineSeries, { color: "#22d3ee", lineWidth: 2, priceLineVisible: false, lastValueVisible: false, title: "EMA50" });
    ema200Ref.current = chart.addSeries(LineSeries, { color: "#a855f7", lineWidth: 2, priceLineVisible: false, lastValueVisible: false, title: "EMA200" });
    bbUpRef.current = chart.addSeries(LineSeries, { color: "rgba(59, 130, 246, 0.75)", lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false, title: "BB+" });
    bbLowRef.current = chart.addSeries(LineSeries, { color: "rgba(59, 130, 246, 0.75)", lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false, title: "BB-" });
    stRef.current = chart.addSeries(LineSeries, { color: "#10b981", lineWidth: 2, priceLineVisible: false, lastValueVisible: false, title: "Supertrend" });
    vwapRef.current = chart.addSeries(LineSeries, { color: "#fbbf24", lineWidth: 2, lineStyle: LineStyle.Dotted, priceLineVisible: false, lastValueVisible: true, title: "VWAP" });

    markersRef.current = createSeriesMarkers(candleSeries, []);
    chartRef.current = chart;
    candleRef.current = candleSeries;
    volRef.current = volSeries;

    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) chart.applyOptions({ width: entry.contentRect.width });
      }
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [height]);

  // 2. Mount / unmount synchronized Oscillator sub-pane when oscMode !== NONE
  useEffect(() => {
    const el = oscElRef.current;
    const mainChart = chartRef.current;
    if (!el || oscMode === "NONE") {
      oscChartRef.current = null;
      return;
    }

    const osc = createChart(el, {
      width: el.clientWidth || 800,
      height: 125,
      layout: {
        background: { type: ColorType.Solid, color: "#03050a" },
        textColor: "#98a6ba",
        fontFamily: "var(--font-mono), monospace",
        fontSize: 10.5,
      },
      grid: {
        vertLines: { color: "rgba(148, 163, 184, 0.05)" },
        horzLines: { color: "rgba(148, 163, 184, 0.07)" },
      },
      rightPriceScale: { borderColor: "rgba(148, 163, 184, 0.16)" },
      timeScale: { borderColor: "rgba(148, 163, 184, 0.16)", timeVisible: true, visible: false },
    });

    oscHistRef.current = osc.addSeries(HistogramSeries, { priceLineVisible: false, lastValueVisible: false });
    oscLine1Ref.current = osc.addSeries(LineSeries, { color: "#a855f7", lineWidth: 2, priceLineVisible: false, lastValueVisible: true });
    oscLine2Ref.current = osc.addSeries(LineSeries, { color: "#22d3ee", lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
    oscChartRef.current = osc;

    let syncing = false;
    const syncMainToOsc = (range: ReturnType<ReturnType<IChartApi["timeScale"]>["getVisibleLogicalRange"]>) => {
      if (syncing || !range || !oscChartRef.current) return;
      syncing = true;
      oscChartRef.current.timeScale().setVisibleLogicalRange(range);
      syncing = false;
    };
    const syncOscToMain = (range: ReturnType<ReturnType<IChartApi["timeScale"]>["getVisibleLogicalRange"]>) => {
      if (syncing || !range || !chartRef.current) return;
      syncing = true;
      chartRef.current.timeScale().setVisibleLogicalRange(range);
      syncing = false;
    };

    mainChart?.timeScale().subscribeVisibleLogicalRangeChange(syncMainToOsc);
    osc.timeScale().subscribeVisibleLogicalRangeChange(syncOscToMain);

    const curRange = mainChart?.timeScale().getVisibleLogicalRange();
    if (curRange) osc.timeScale().setVisibleLogicalRange(curRange);

    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) osc.applyOptions({ width: entry.contentRect.width });
      }
    });
    ro.observe(el);

    return () => {
      mainChart?.timeScale().unsubscribeVisibleLogicalRangeChange(syncMainToOsc);
      ro.disconnect();
      osc.remove();
      oscChartRef.current = null;
    };
  }, [oscMode]);

  // 3. Update series data IN PLACE without destroying chart or resetting user's pan/zoom!
  useEffect(() => {
    const chart = chartRef.current;
    const candleSeries = candleRef.current;
    const volSeries = volRef.current;
    if (!chart || !candleSeries || !volSeries || candles.length === 0) return;

    const seen = new Set<number>();
    const clean = candles.filter((c) => {
      if (seen.has(c.time)) return false;
      seen.add(c.time);
      return true;
    });
    if (clean.length === 0) return;

    // Preserve logical viewport across data refreshes if same symbol+timeframe
    const fitKey = `${symbol}:${timeframe}`;
    const savedRange = chart.timeScale().getVisibleLogicalRange();

    chart.priceScale("right").applyOptions({
      mode: logScaleOn ? PriceScaleMode.Logarithmic : PriceScaleMode.Normal,
    });

    // Optional causal Heikin-Ashi candle transform (#097)
    let prevHaO = clean[0].open;
    let prevHaC = (clean[0].open + clean[0].high + clean[0].low + clean[0].close) / 4;
    candleSeries.setData(
      clean.map((c, idx) => {
        if (!heikinAshiOn) {
          return { time: c.time as UTCTimestamp, open: c.open, high: c.high, low: c.low, close: c.close };
        }
        const haC = (c.open + c.high + c.low + c.close) / 4;
        const haO = idx === 0 ? c.open : (prevHaO + prevHaC) / 2;
        const haH = Math.max(c.high, haO, haC);
        const haL = Math.min(c.low, haO, haC);
        prevHaO = haO;
        prevHaC = haC;
        return { time: c.time as UTCTimestamp, open: haO, high: haH, low: haL, close: haC };
      })
    );

    volSeries.setData(
      clean.map((c) => ({
        time: c.time as UTCTimestamp,
        value: c.volume,
        color: c.close >= c.open ? "rgba(16, 185, 129, 0.2)" : "rgba(244, 63, 94, 0.2)",
      }))
    );

    ema12Ref.current?.setData(ema12_21On ? clean.map((c) => ({ time: c.time as UTCTimestamp, value: c.ema12 })) : []);
    ema21Ref.current?.setData(ema12_21On ? clean.map((c) => ({ time: c.time as UTCTimestamp, value: c.ema21 })) : []);
    ema50Ref.current?.setData(
      ema50_200On ? clean.filter((c) => c.ema50 != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.ema50! })) : []
    );
    ema200Ref.current?.setData(
      ema50_200On ? clean.filter((c) => c.ema200 != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.ema200! })) : []
    );
    bbUpRef.current?.setData(
      bbOn ? clean.filter((c) => c.bb_upper != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.bb_upper! })) : []
    );
    bbLowRef.current?.setData(
      bbOn ? clean.filter((c) => c.bb_lower != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.bb_lower! })) : []
    );
    stRef.current?.setData(
      supertrendOn
        ? clean
            .filter((c) => c.supertrend != null)
            .map((c) => ({
              time: c.time as UTCTimestamp,
              value: c.supertrend!,
              color: (c.supertrend_dir ?? 1) >= 0 ? "#10b981" : "#f43f5e",
            }))
        : []
    );
    vwapRef.current?.setData(
      vwapOn ? clean.filter((c) => c.vwap != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.vwap! })) : []
    );

    // Replace horizontal price lines (HTF key levels + Thermal Liq Heatmap bands)
    for (const pl of priceLinesRef.current) {
      try {
        candleSeries.removePriceLine(pl);
      } catch {
        // ignore
      }
    }
    priceLinesRef.current = [];

    if (levelsOn && keyLevels.length > 0) {
      keyLevels.slice(0, 5).forEach((lvl) => {
        const isRes = lvl.level_type === "RESISTANCE";
        priceLinesRef.current.push(
          candleSeries.createPriceLine({
            price: lvl.price,
            color: isRes ? "rgba(244, 63, 94, 0.72)" : "rgba(16, 185, 129, 0.72)",
            lineWidth: 1,
            lineStyle: LineStyle.Dashed,
            axisLabelVisible: true,
            title: `${lvl.timeframe.toUpperCase()} ${isRes ? "RES" : "SUP"}`,
          })
        );
      });
    }

    if (liqBandsOn && liqOverlayBands.length > 0) {
      liqOverlayBands.slice(0, 6).forEach((b) => {
        const hot = b.intensity >= 0.65;
        priceLinesRef.current.push(
          candleSeries.createPriceLine({
            price: b.price,
            color: hot ? "#facc15" : "#22d3ee",
            lineWidth: hot ? 2 : 1,
            lineStyle: LineStyle.Solid,
            axisLabelVisible: true,
            title: `LIQ ${Math.round(b.intensity * 100)}%`,
          })
        );
      });
    }

    // Backtest trade markers
    const minT = clean[0].time;
    const maxT = clean[clean.length - 1].time;
    const markers: SeriesMarker<Time>[] = [];
    for (const t of trades) {
      const entryS = Math.floor(t.entry_time_ms / 1000);
      if (entryS >= minT && entryS <= maxT) {
        markers.push({
          time: entryS as UTCTimestamp,
          position: t.direction === "LONG" ? "belowBar" : "aboveBar",
          color: t.direction === "LONG" ? "#10b981" : "#f43f5e",
          shape: t.direction === "LONG" ? "arrowUp" : "arrowDown",
          text: `${t.direction === "LONG" ? "L" : "S"} #${t.trade_index}`,
        });
      }
    }
    markers.sort((a, b) => Number(a.time) - Number(b.time));
    markersRef.current?.setMarkers(markers);

    // Oscillator sub-pane data
    if (oscChartRef.current && oscLine1Ref.current && oscLine2Ref.current && oscHistRef.current) {
      if (oscMode === "RSI") {
        oscHistRef.current.setData([]);
        oscLine2Ref.current.setData(clean.map((c) => ({ time: c.time as UTCTimestamp, value: 50 })));
        oscLine1Ref.current.applyOptions({ color: "#a855f7", title: "RSI 14" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.rsi14 != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.rsi14! }))
        );
      } else if (oscMode === "MACD") {
        oscHistRef.current.setData(
          clean
            .filter((c) => c.macd_hist != null)
            .map((c) => ({
              time: c.time as UTCTimestamp,
              value: c.macd_hist!,
              color: (c.macd_hist ?? 0) >= 0 ? "rgba(16, 185, 129, 0.55)" : "rgba(244, 63, 94, 0.55)",
            }))
        );
        oscLine1Ref.current.applyOptions({ color: "#22d3ee", title: "MACD" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.macd != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.macd! }))
        );
        oscLine2Ref.current.applyOptions({ color: "#f59e0b", title: "SIG" });
        oscLine2Ref.current.setData(
          clean.filter((c) => c.macd_signal != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.macd_signal! }))
        );
      } else if (oscMode === "ADX") {
        oscHistRef.current.setData([]);
        oscLine2Ref.current.setData(clean.map((c) => ({ time: c.time as UTCTimestamp, value: 20 })));
        oscLine1Ref.current.applyOptions({ color: "#f59e0b", title: "ADX 14" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.adx14 != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.adx14! }))
        );
      } else if (oscMode === "STOCHRSI") {
        oscHistRef.current.setData([]);
        oscLine2Ref.current.setData(clean.map((c) => ({ time: c.time as UTCTimestamp, value: 50 })));
        oscLine1Ref.current.applyOptions({ color: "#22d3ee", title: "StochRSI" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.stoch_rsi != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.stoch_rsi! }))
        );
      } else if (oscMode === "MFI") {
        oscHistRef.current.setData([]);
        oscLine2Ref.current.setData(clean.map((c) => ({ time: c.time as UTCTimestamp, value: 50 })));
        oscLine1Ref.current.applyOptions({ color: "#10b981", title: "MFI 14" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.mfi14 != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.mfi14! }))
        );
      } else if (oscMode === "OBV") {
        oscHistRef.current.setData([]);
        oscLine2Ref.current.setData([]);
        oscLine1Ref.current.applyOptions({ color: "#3b82f6", title: "OBV" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.obv != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.obv! }))
        );
      } else if (oscMode === "CVD") {
        oscHistRef.current.setData([]);
        oscLine2Ref.current.setData([]);
        oscLine1Ref.current.applyOptions({ color: "#22d3ee", title: "CVD ($)" });
        oscLine1Ref.current.setData(
          clean.filter((c) => c.cvd != null).map((c) => ({ time: c.time as UTCTimestamp, value: c.cvd! }))
        );
      }
    }

    // ONLY auto-fit when symbol or timeframe actually changed; otherwise restore user's exact pan/zoom!
    if (lastFitKeyRef.current !== fitKey) {
      lastFitKeyRef.current = fitKey;
      chart.timeScale().fitContent();
      oscChartRef.current?.timeScale().fitContent();
    } else if (savedRange) {
      chart.timeScale().setVisibleLogicalRange(savedRange);
      oscChartRef.current?.timeScale().setVisibleLogicalRange(savedRange);
    }
  }, [
    symbol,
    timeframe,
    candles,
    keyLevels,
    liqOverlayBands,
    trades,
    ema12_21On,
    ema50_200On,
    bbOn,
    supertrendOn,
    vwapOn,
    levelsOn,
    liqBandsOn,
    heikinAshiOn,
    logScaleOn,
    oscMode,
  ]);

  return (
    <div style={{ display: "flex", flexDirection: "column" }}>
      {/* Vibrant Multi-Indicator TradingView-Style Strip */}
      <div
        style={{
          padding: "7px 12px",
          borderBottom: "1px solid var(--border-subtle)",
          background: "rgba(6, 10, 18, 0.75)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "6px",
        }}
      >
        <div style={{ display: "flex", gap: "5px", flexWrap: "wrap", alignItems: "center" }}>
          <button className={`btn btn-sm mono ${ema12_21On ? "btn-amber" : ""}`} onClick={() => setEma12_21On((v) => !v)}>
            EMA 12/21
          </button>
          <button className={`btn btn-sm mono ${ema50_200On ? "btn-cyan" : ""}`} onClick={() => setEma50_200On((v) => !v)}>
            EMA 50/200
          </button>
          <button className={`btn btn-sm mono ${bbOn ? "btn-primary" : ""}`} onClick={() => setBbOn((v) => !v)}>
            BB (20,2)
          </button>
          <button className={`btn btn-sm mono ${supertrendOn ? "btn-bull" : ""}`} onClick={() => setSupertrendOn((v) => !v)}>
            Supertrend
          </button>
          <button className={`btn btn-sm mono ${vwapOn ? "btn-amber" : ""}`} onClick={() => setVwapOn((v) => !v)}>
            VWAP
          </button>
          <button className={`btn btn-sm mono ${levelsOn ? "btn-primary" : ""}`} onClick={() => setLevelsOn((v) => !v)}>
            HTF Levels
          </button>
          <button
            id="btn-toggle-liq-overlay"
            className={`btn btn-sm mono ${liqBandsOn ? "btn-violet" : ""}`}
            onClick={() => setLiqBandsOn((v) => !v)}
            title="Overlay Coinglass-style high-intensity liquidation magnet levels directly on the chart"
          >
            Liq Magnets ({liqOverlayBands.length})
          </button>
          <button className={`btn btn-sm mono ${heikinAshiOn ? "btn-cyan" : ""}`} onClick={() => setHeikinAshiOn((v) => !v)}>
            Heikin-Ashi
          </button>
          <button className={`btn btn-sm mono ${logScaleOn ? "btn-amber" : ""}`} onClick={() => setLogScaleOn((v) => !v)}>
            Log
          </button>
        </div>

        <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
          <div className="seg-group" role="group" aria-label="Oscillator Sub-Pane">
            {(["NONE", "RSI", "STOCHRSI", "MACD", "ADX", "MFI", "OBV", "CVD"] as OscMode[]).map((m) => (
              <button key={m} className={`seg-btn mono ${oscMode === m ? "active" : ""}`} onClick={() => setOscMode(m)}>
                {m === "NONE" ? "Off" : m}
              </button>
            ))}
          </div>
          <button
            id="btn-chart-reset-zoom"
            className="btn btn-sm mono"
            onClick={() => {
              chartRef.current?.timeScale().fitContent();
              oscChartRef.current?.timeScale().fitContent();
            }}
            title="Fit all loaded bars into view"
          >
            <Maximize2 size={11} /> Reset Zoom
          </button>
        </div>
      </div>

      <div ref={mainElRef} style={{ width: "100%", height: `${height}px` }} />
      {oscMode !== "NONE" && (
        <div style={{ borderTop: "1px solid var(--border-subtle)" }}>
          <div ref={oscElRef} style={{ width: "100%", height: "125px" }} />
        </div>
      )}
    </div>
  );
}
