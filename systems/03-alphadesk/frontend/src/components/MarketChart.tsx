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
  height = 460,
}: MarketChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || candles.length === 0) return;

    const chart = createChart(el, {
      width: el.clientWidth,
      height,
      layout: {
        background: { type: ColorType.Solid, color: "#040609" },
        textColor: "#8a96a8",
        fontFamily: "var(--font-mono), monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "rgba(212, 224, 240, 0.05)" },
        horzLines: { color: "rgba(212, 224, 240, 0.05)" },
      },
      rightPriceScale: {
        borderColor: "rgba(212, 224, 240, 0.14)",
      },
      timeScale: {
        borderColor: "rgba(212, 224, 240, 0.14)",
        timeVisible: true,
        secondsVisible: false,
      },
      crosshair: {
        vertLine: { color: "rgba(220, 230, 245, 0.38)", labelBackgroundColor: "#0c1017" },
        horzLine: { color: "rgba(220, 230, 245, 0.38)", labelBackgroundColor: "#0c1017" },
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#2dd49b",
      downColor: "#e54d5d",
      borderUpColor: "#2dd49b",
      borderDownColor: "#e54d5d",
      wickUpColor: "#2dd49b",
      wickDownColor: "#e54d5d",
    });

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
      scaleMargins: { top: 0.85, bottom: 0 },
    });
    volumeSeries.setData(
      clean.map((c) => ({
        time: c.time as UTCTimestamp,
        value: c.volume,
        color: c.close >= c.open ? "rgba(45, 212, 155, 0.18)" : "rgba(229, 77, 93, 0.18)",
      }))
    );

    if (showEmas) {
      const ema12Series = chart.addSeries(LineSeries, {
        color: "#e2ebf6",
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: true,
        title: "EMA 12",
      });
      ema12Series.setData(clean.map((c) => ({ time: c.time as UTCTimestamp, value: c.ema12 })));

      const ema21Series = chart.addSeries(LineSeries, {
        color: "#dbb352",
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: true,
        title: "EMA 21",
      });
      ema21Series.setData(clean.map((c) => ({ time: c.time as UTCTimestamp, value: c.ema21 })));
    }

    if (showLevels && keyLevels.length > 0) {
      keyLevels.slice(0, 6).forEach((lvl) => {
        const isRes = lvl.level_type === "RESISTANCE";
        candleSeries.createPriceLine({
          price: lvl.price,
          color: isRes ? "rgba(229, 77, 93, 0.72)" : "rgba(45, 212, 155, 0.72)",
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
            color: t.direction === "LONG" ? "#2dd49b" : "#e54d5d",
            shape: t.direction === "LONG" ? "arrowUp" : "arrowDown",
            text: `${t.direction === "LONG" ? "L" : "S"} #${t.trade_index}`,
          });
        }
      }
      markers.sort((a, b) => Number(a.time) - Number(b.time));
      if (markers.length > 0) createSeriesMarkers(candleSeries, markers);
    }

    chart.timeScale().fitContent();

    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) chart.applyOptions({ width: entry.contentRect.width });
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
