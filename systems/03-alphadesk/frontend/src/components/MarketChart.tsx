"use client";

import { useEffect, useRef } from "react";
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  createSeriesMarkers,
  type SeriesMarker,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import type { CandlePoint, KeyLevel, SimulatedTrade } from "@/lib/types";

interface MarketChartProps {
  candles: CandlePoint[];
  keyLevels: KeyLevel[];
  trades?: SimulatedTrade[];
  showEmas?: boolean;
  showLevels?: boolean;
  height?: number;
}

export default function MarketChart({
  candles,
  keyLevels,
  trades = [],
  showEmas = true,
  showLevels = true,
  height = 430,
}: MarketChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || candles.length === 0) return;

    const chart = createChart(el, {
      width: el.clientWidth,
      height,
      layout: {
        background: { type: ColorType.Solid, color: "#0c1117" },
        textColor: "#93a3b8",
        fontFamily: "var(--font-mono), monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "rgba(34, 47, 64, 0.45)" },
        horzLines: { color: "rgba(34, 47, 64, 0.45)" },
      },
      rightPriceScale: {
        borderColor: "#222f40",
      },
      timeScale: {
        borderColor: "#222f40",
        timeVisible: true,
        secondsVisible: false,
      },
      crosshair: {
        vertLine: { color: "rgba(56, 189, 248, 0.45)", labelBackgroundColor: "#151d28" },
        horzLine: { color: "rgba(56, 189, 248, 0.45)", labelBackgroundColor: "#151d28" },
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#22c58b",
      downColor: "#ef4f5e",
      borderUpColor: "#22c58b",
      borderDownColor: "#ef4f5e",
      wickUpColor: "#22c58b",
      wickDownColor: "#ef4f5e",
    });

    // Ensure strictly ascending unique timestamps
    const seen = new Set<number>();
    const clean = candles.filter((c) => {
      if (seen.has(c.time)) return false;
      seen.add(c.time);
      return true;
    });

    candleSeries.setData(
      clean.map((c) => ({
        time: c.time as UTCTimestamp,
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close,
      }))
    );

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" },
      priceScaleId: "",
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: { top: 0.84, bottom: 0 },
    });
    volumeSeries.setData(
      clean.map((c) => ({
        time: c.time as UTCTimestamp,
        value: c.volume,
        color: c.close >= c.open ? "rgba(34, 197, 139, 0.22)" : "rgba(239, 79, 94, 0.22)",
      }))
    );

    if (showEmas) {
      const ema12Series = chart.addSeries(LineSeries, {
        color: "#38bdf8",
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: true,
        title: "EMA 12",
      });
      ema12Series.setData(
        clean.map((c) => ({
          time: c.time as UTCTimestamp,
          value: c.ema12,
        }))
      );

      const ema21Series = chart.addSeries(LineSeries, {
        color: "#e5b84b",
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: true,
        title: "EMA 21",
      });
      ema21Series.setData(
        clean.map((c) => ({
          time: c.time as UTCTimestamp,
          value: c.ema21,
        }))
      );
    }

    if (showLevels && keyLevels.length > 0) {
      keyLevels.slice(0, 6).forEach((lvl) => {
        const isRes = lvl.level_type === "RESISTANCE";
        candleSeries.createPriceLine({
          price: lvl.price,
          color: isRes ? "rgba(239, 79, 94, 0.72)" : "rgba(34, 197, 139, 0.72)",
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          axisLabelVisible: true,
          title: `${lvl.timeframe.toUpperCase()} ${isRes ? "KEY RES" : "KEY SUP"}`,
        });
      });
    }

    if (trades.length > 0) {
      const minT = clean[0].time;
      const maxT = clean[clean.length - 1].time;
      const markers: SeriesMarker<Time>[] = [];
      for (const t of trades) {
        const entryS = Math.floor(t.entry_time_ms / 1000);
        if (entryS >= minT && entryS <= maxT) {
          markers.push({
            time: entryS as UTCTimestamp,
            position: t.direction === "LONG" ? "belowBar" : "aboveBar",
            color: t.direction === "LONG" ? "#22c58b" : "#ef4f5e",
            shape: t.direction === "LONG" ? "arrowUp" : "arrowDown",
            text: `${t.direction === "LONG" ? "L" : "S"} #${t.trade_index}`,
          });
        }
      }
      markers.sort((a, b) => Number(a.time) - Number(b.time));
      if (markers.length > 0) {
        createSeriesMarkers(candleSeries, markers);
      }
    }

    chart.timeScale().fitContent();

    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) {
          chart.applyOptions({ width: entry.contentRect.width });
        }
      }
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, [candles, keyLevels, trades, showEmas, showLevels, height]);

  return <div ref={containerRef} style={{ width: "100%", height: `${height}px` }} />;
}
