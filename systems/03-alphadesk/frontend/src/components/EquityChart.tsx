"use client";

import { useEffect, useRef } from "react";
import {
  AreaSeries,
  ColorType,
  LineSeries,
  createChart,
  type UTCTimestamp,
} from "lightweight-charts";

interface SeriesPoint {
  time: number;
  value: number;
}

interface EquityChartProps {
  primary: SeriesPoint[];
  primaryLabel: string;
  secondary?: SeriesPoint[];
  secondaryLabel?: string;
  height?: number;
}

export default function EquityChart({
  primary,
  primaryLabel,
  secondary,
  secondaryLabel,
  height = 220,
}: EquityChartProps) {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || primary.length === 0) return;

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
        vertLines: { color: "rgba(34, 47, 64, 0.35)" },
        horzLines: { color: "rgba(34, 47, 64, 0.35)" },
      },
      rightPriceScale: { borderColor: "#222f40" },
      timeScale: { borderColor: "#222f40", timeVisible: true },
    });

    const dedupeSort = (pts: SeriesPoint[]) => {
      const m = new Map<number, number>();
      for (const p of pts) m.set(p.time, p.value);
      return Array.from(m.entries())
        .sort((a, b) => a[0] - b[0])
        .map(([t, v]) => ({ time: t as UTCTimestamp, value: v }));
    };

    if (secondary && secondary.length > 0) {
      const s1 = chart.addSeries(LineSeries, {
        color: "#38bdf8",
        lineWidth: 2,
        title: primaryLabel,
      });
      s1.setData(dedupeSort(primary));

      const s2 = chart.addSeries(LineSeries, {
        color: "#22c58b",
        lineWidth: 2,
        title: secondaryLabel || "Executed",
      });
      s2.setData(dedupeSort(secondary));
    } else {
      const area = chart.addSeries(AreaSeries, {
        lineColor: "#22c58b",
        topColor: "rgba(34, 197, 139, 0.25)",
        bottomColor: "rgba(34, 197, 139, 0.01)",
        lineWidth: 2,
        title: primaryLabel,
      });
      area.setData(dedupeSort(primary));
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
  }, [primary, primaryLabel, secondary, secondaryLabel, height]);

  return <div ref={ref} style={{ width: "100%", height: `${height}px` }} />;
}
