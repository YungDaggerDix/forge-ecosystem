"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, BarChart3, FlaskConical } from "lucide-react";

import { AnimatedNumber, FoundryHeader, useFoundryMode } from "@/components/SpiderWebPrimitives";

interface PulseData {
  total_events: number;
  unique_visitors_today: number;
  beacon_bytes: number;
  cookieless: boolean;
  funnel: { step: string; count: number; conversion_pct: number }[];
  experiments?: Record<string, Record<string, { impressions: number; conversions: number; conversion_pct: number; headline: string }>>;
}

interface MrrData {
  currency: string;
  active_entitlements: number;
  paid_seats: number;
  active_7d_trials: number;
  mrr_usd: number;
  arr_usd: number;
  persistence: string;
}

export default function AnalyticsPage() {
  const [mode, toggleMode] = useFoundryMode();
  const [pulse, setPulse] = useState<PulseData | null>(null);
  const [mrr, setMrr] = useState<MrrData | null>(null);

  useEffect(() => {
    fetch("/api/forgelaunch/pulse/summary").then((r) => (r.ok ? r.json() : null)).then(setPulse).catch(() => {});
    fetch("/api/forgelaunch/revenue/mrr").then((r) => (r.ok ? r.json() : null)).then(setMrr).catch(() => {});
  }, []);

  return (
    <div className="fl-shell" data-fl-theme="foundry_dark" data-fl-mode={mode}>
      <FoundryHeader
        brandSlug="foundry"
        brandName="Foundry Analytics"
        backToSuite
        mode={mode}
        onToggleMode={toggleMode}
        links={[
          { href: "/", label: "Catalog" },
          { href: "/portal", label: "Customer Portal" },
        ]}
      />

      <main className="fl-container" style={{ paddingTop: "44px", paddingBottom: "72px", display: "flex", flexDirection: "column", gap: "28px" }}>
        <div>
          <div className="fl-kicker">Cookieless Telemetry &amp; Conversion Experiments</div>
          <h1 className="fl-h2">PulseMetrics &amp; USD Revenue Dashboard</h1>
        </div>

        {!mrr && !pulse && (
          <div className="fl-card fl-mono" style={{ color: "var(--fl-muted)", fontSize: "13px" }}>
            Loading telemetry &amp; USD revenue metrics...
          </div>
        )}

        {mrr && (
          <div className="fl-metrics-strip">
            <div className="fl-metric-cell">
              <div className="fl-metric-val" style={{ color: "var(--fl-signal)" }}><AnimatedNumber value={mrr.mrr_usd} prefix="$" decimals={mrr.mrr_usd % 1 ? 2 : 0} /></div>
              <div className="fl-metric-lbl">Monthly Recurring Revenue (USD)</div>
            </div>
            <div className="fl-metric-cell">
              <div className="fl-metric-val"><AnimatedNumber value={mrr.arr_usd} prefix="$" /></div>
              <div className="fl-metric-lbl">Annual Run Rate (USD)</div>
            </div>
            <div className="fl-metric-cell">
              <div className="fl-metric-val fl-mono">{mrr.paid_seats} / {mrr.active_7d_trials}</div>
              <div className="fl-metric-lbl">Paid Seats / Active 7d Trials</div>
            </div>
            <div className="fl-metric-cell">
              <div className="fl-metric-val fl-mono">{pulse ? `${pulse.beacon_bytes} B` : "—"}</div>
              <div className="fl-metric-lbl">Cookieless Beacon · {mrr.persistence}</div>
            </div>
          </div>
        )}

        {pulse && (
          <section className="fl-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
              <strong style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}><BarChart3 size={16} /> Conversion Funnel ({pulse.total_events} events · {pulse.unique_visitors_today} visitors)</strong>
              <span className="fl-mono" style={{ fontSize: "11.5px", color: "var(--fl-signal)" }}>ZERO COOKIES</span>
            </div>
            <table className="fl-table fl-mono">
              <thead><tr><th>Funnel Step</th><th>Events</th><th>Conversion %</th></tr></thead>
              <tbody>
                {pulse.funnel.map((f) => (
                  <tr key={f.step}>
                    <td>{f.step}</td>
                    <td>{f.count}</td>
                    <td style={{ color: "var(--fl-signal)", fontWeight: 700 }}>{f.conversion_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {pulse?.experiments && (
          <section className="fl-card">
            <strong style={{ display: "inline-flex", alignItems: "center", gap: "8px", marginBottom: "14px" }}>
              <FlaskConical size={16} /> SplitLab A/B Headline Experiments
            </strong>
            <div className="fl-grid-2">
              {Object.entries(pulse.experiments).map(([expId, variants]) => (
                <div key={expId} className="fl-card-flat">
                  <div className="fl-mono" style={{ fontSize: "12px", fontWeight: 700, marginBottom: "8px" }}>{expId}</div>
                  {Object.entries(variants).map(([v, stat]) => (
                    <div key={v} style={{ padding: "8px 0", borderTop: "1px solid var(--fl-border)", fontSize: "12.5px" }}>
                      <div style={{ display: "flex", justifyContent: "space-between" }} className="fl-mono">
                        <strong>Variant {v}</strong>
                        <span>{stat.impressions} imp · {stat.conversions} conv ({stat.conversion_pct}%)</span>
                      </div>
                      <div style={{ color: "var(--fl-ink-2)", marginTop: "3px" }}>&ldquo;{stat.headline}&rdquo;</div>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
