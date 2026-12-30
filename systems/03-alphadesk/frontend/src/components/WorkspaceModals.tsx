"use client";

import { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, Compass, ListChecks, X } from "lucide-react";
import { apiFetch } from "@/lib/api";

const GLOSSARY_ITEMS: { term: string; def: string }[] = [
  { term: "Regime", def: "Current market state: TRENDING_UP, TRENDING_DOWN, RANGING, or HIGH_VOL_CHOP." },
  { term: "Lookback", def: "Number of prior closed candles scanned for swing highs, swing lows, or sweeps (strictly causal — zero future bars)." },
  { term: "CHoCH", def: "Change of Character: first candle close breaking the prior opposing swing, signaling a potential reversal." },
  { term: "FVG (Fair Value Gap)", def: "3-candle liquidity imbalance gap. Entering via Limit FVG Retest (50% fill) pays lower maker fees and improves R:R." },
  { term: "Exact 1.00R Fee-Inclusive", def: "Sizes positions including round-trip fees, slippage, and funding so pure stop-outs never exceed -1.00R (stops -1.4R bleed)." },
  { term: "DSR & PBO", def: "Deflated Sharpe Ratio & Probability of Backtest Overfitting — checks if an edge survives multiple-testing bias." },
  { term: "Quarter-Kelly (¼ Kelly)", def: "Conservative mathematical fraction of account equity to risk per trade based on win rate and payoff ratio." },
  { term: "CUSUM Decay Alarm", def: "Cumulative sum detector that flashes RED when a strategy's live/recent expectancy degrades below baseline." },
  { term: "CVD (Cumulative Volume Delta)", def: "Running sum of aggressive buy minus sell volume across venues. Price Lower-Low + CVD Higher-Low = Bullish Absorption." },
  { term: "VPVR (POC / VAH / VAL)", def: "Visible-Range Volume Profile: Point of Control (highest traded price) and 70% Value Area High/Low." },
  { term: "2D LiqMap Magnet", def: "Estimated resting leveraged liquidation clusters (10x–100x) that disappear causally the instant price sweeps them." },
  { term: "ICT Killzones (SAST)", def: "High-volatility institutional execution sessions mapped directly to South Africa Standard Time (UTC+2)." },
];

const TOUR_STEPS = [
  { title: "1. Pick or Compile a +EV System", body: "Open Backtest Lab, click any Verified +EV Blueprint or pick from the 50-prompt library, and keep Exact 1.00R Fee-Inclusive ON." },
  { title: "2. Audit Edge Before Trading", body: "Review the Quant v6 Panel below your backtest: check DSR/PBO, t-stat, 6-Pair Robustness, 2x Fee Stress, and Devil's Advocate Audit." },
  { title: "3. Inspect Orderflow & Liquidity", body: "Switch to Velo & Liq for multi-exchange CVD divergences, Coinglass-style 2D Liquidity Heatmap, Finviz Heatmap & ICT SAST Killzones." },
  { title: "4. Ask Global EyeHawk AI Anywhere", body: "Click the purple/cyan EyeHawk AI button on any tab — it reads your live screen (pair, RSI, CHoCH) and loads verified +EV setups in 1 click." },
  { title: "5. Auto-Track & Export for SARS", body: "In Journal, sync your Hyperliquid 0x wallet or CSV fills to track Prop-Firm rules, Psychology adherence, and export SARS FIFO ZAR CSVs." },
];

interface RoadmapSummary {
  total_items: number;
  shipped_in_v6: number;
  local_5060ti_scripted: number;
  external_creds_pending: number;
  domains: { code: string; name: string; range: string; total: number; shipped: number; local_5060ti: number; ext_key_pending: number }[];
  highlights: { ids: string; domain: string; title: string; location: string }[];
}

export default function WorkspaceModals({
  activeModal,
  onClose,
}: {
  activeModal: "glossary" | "tour" | "roadmap" | null;
  onClose: () => void;
}) {
  const [tourIdx, setTourIdx] = useState(0);
  const [roadmap, setRoadmap] = useState<RoadmapSummary | null>(null);

  useEffect(() => {
    if (activeModal === "roadmap" && !roadmap) {
      apiFetch<RoadmapSummary>("/api/roadmap/400").then(setRoadmap).catch(() => {});
    }
  }, [activeModal, roadmap]);

  if (!activeModal) return null;

  return (
    <div className="cmd-backdrop" onClick={onClose} style={{ zIndex: 240 }}>
      <div
        className="cmd-modal"
        onClick={(e) => e.stopPropagation()}
        style={{ maxWidth: "740px", width: "94vw", maxHeight: "84vh", overflow: "auto", padding: "16px" }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "10px", borderBottom: "1px solid var(--border-subtle)" }}>
          <strong style={{ display: "inline-flex", alignItems: "center", gap: "8px", fontSize: "14px", color: "var(--cyan)" }}>
            {activeModal === "glossary" && <><BookOpen size={15} /> AlphaDesk Plain-English Quant Glossary</>}
            {activeModal === "tour" && <><Compass size={15} /> 5-Step Quick-Start Onboarding Tour</>}
            {activeModal === "roadmap" && <><ListChecks size={15} /> 400-Item Next-Gen Roadmap Live Implementation Ledger</>}
          </strong>
          <button className="btn btn-sm" onClick={onClose} aria-label="Close modal"><X size={13} /></button>
        </div>

        {activeModal === "glossary" && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "10px", marginTop: "12px" }}>
            {GLOSSARY_ITEMS.map((g) => (
              <div key={g.term} className="hw-card">
                <div style={{ fontWeight: 700, color: "var(--amber)", fontSize: "12px" }}>{g.term}</div>
                <div className="text-secondary" style={{ fontSize: "11.5px", marginTop: "3px" }}>{g.def}</div>
              </div>
            ))}
          </div>
        )}

        {activeModal === "tour" && (
          <div style={{ marginTop: "14px", display: "flex", flexDirection: "column", gap: "12px" }}>
            <div className="hw-card" style={{ borderColor: "var(--cyan)" }}>
              <div style={{ fontWeight: 700, fontSize: "14px", color: "var(--text-primary)" }}>{TOUR_STEPS[tourIdx].title}</div>
              <p className="text-secondary" style={{ marginTop: "6px", fontSize: "12.5px" }}>{TOUR_STEPS[tourIdx].body}</p>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span className="mono text-muted" style={{ fontSize: "11px" }}>Step {tourIdx + 1} / {TOUR_STEPS.length}</span>
              <div style={{ display: "flex", gap: "6px" }}>
                <button className="btn btn-sm" disabled={tourIdx === 0} onClick={() => setTourIdx((v) => v - 1)}>Back</button>
                {tourIdx < TOUR_STEPS.length - 1 ? (
                  <button className="btn btn-sm btn-primary" onClick={() => setTourIdx((v) => v + 1)}>Next Step →</button>
                ) : (
                  <button className="btn btn-sm btn-bull" onClick={onClose}><CheckCircle2 size={12} /> Ready to Trade</button>
                )}
              </div>
            </div>
          </div>
        )}

        {activeModal === "roadmap" && roadmap && (
          <div style={{ marginTop: "12px", display: "flex", flexDirection: "column", gap: "12px" }}>
            <div className="kpi-strip">
              <div className="kpi-tile">
                <div className="kpi-label">Shipped Live in v6</div>
                <div className="kpi-value mono text-bull">{roadmap.shipped_in_v6} / {roadmap.total_items}</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">RTX 5060 Ti Local Scripted</div>
                <div className="kpi-value mono text-cyan">{roadmap.local_5060ti_scripted}</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">External API / KYC Pending</div>
                <div className="kpi-value mono text-amber">{roadmap.external_creds_pending}</div>
              </div>
            </div>

            <table className="data-table mono">
              <thead>
                <tr><th>Domain</th><th>IDs</th><th>Shipped</th><th>5060Ti Local</th><th>Ext Creds</th></tr>
              </thead>
              <tbody>
                {roadmap.domains.map((d) => (
                  <tr key={d.code}>
                    <td><strong>{d.code}. {d.name}</strong></td>
                    <td>{d.range}</td>
                    <td className="text-bull">{d.shipped}/{d.total}</td>
                    <td className="text-cyan">{d.local_5060ti}</td>
                    <td className="text-amber">{d.ext_key_pending}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
              <strong style={{ fontSize: "12px", color: "var(--violet)" }}>Major v6 Shipped Milestones</strong>
              {roadmap.highlights.map((h, i) => (
                <div key={i} className="hw-card" style={{ fontSize: "11.5px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "8px" }}>
                    <strong>{h.title}</strong>
                    <span className="mono text-cyan" style={{ fontSize: "10.5px" }}>{h.ids}</span>
                  </div>
                  <div className="mono text-muted" style={{ fontSize: "10.5px" }}>{h.location}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
