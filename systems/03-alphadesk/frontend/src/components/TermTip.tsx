"use client";

import { useState } from "react";

export const QUANT_GLOSSARY: Record<string, { title: string; plain: string; tip: string }> = {
  regime: {
    title: "Market Regime",
    plain: "The current personality of the market: Trending Up, Trending Down, Ranging (sideways), or High-Vol Chop.",
    tip: "Trend strategies work best in Trending regimes; mean-reversion works best in Ranging regimes.",
  },
  lookback: {
    title: "Lookback Bars",
    plain: "How many past candles the engine scans backward to find a recent swing high, swing low, or Fair Value Gap.",
    tip: "12–20 bars captures clean local swings without anchoring on stale month-old prices.",
  },
  pivot: {
    title: "Pivot Window",
    plain: "How many candles must close lower on both sides of a peak before it counts as a confirmed swing high/low.",
    tip: "Prevents hindsight cheating — a pivot window of 2 waits for 2 right-side bars to close.",
  },
  choch: {
    title: "CHoCH / BOS (Structure Break)",
    plain: "Change of Character (CHoCH) means price closed past the last swing high/low, flipping local trend control. BOS means Break of Structure continuing the trend.",
    tip: "Entering on a Limit Retest after a CHoCH avoids buying the top of the breakout candle.",
  },
  fvg: {
    title: "FVG (Fair Value Gap)",
    plain: "A 3-candle price jump so fast that candle 1 and candle 3 wicks don't overlap, leaving an unfilled imbalance pocket.",
    tip: "Price frequently pulls back to fill 50% of an FVG — ideal for low-fee Maker Limit entries.",
  },
  exact_1r: {
    title: "Exact 1.00R Fee-Inclusive Stop",
    plain: "Automatically sizes your position slightly smaller so that even if stopped out with exchange fees + slippage, you lose at most 1.00R (never -1.4R).",
    tip: "Keep this ON to stop fee drag from destroying tight intraday setups.",
  },
  relevant_swing: {
    title: "Relevant Swing Level Stop",
    plain: "Places your Stop Loss directly behind the actual swing low (for Longs) or swing high (for Shorts) used by your setup.",
    tip: "Keeps your invalidation anchored to real market structure instead of arbitrary percentages.",
  },
  ev: {
    title: "Expected Value (EV in R)",
    plain: "Your average net profit or loss per trade measured in units of risk (R). +0.30R means risking $100 earns +$30 on average per trade.",
    tip: "Any system above +0.15R across 30+ trades has a genuine statistical edge.",
  },
  pf: {
    title: "Profit Factor (PF)",
    plain: "Total dollars won divided by total dollars lost. PF 1.50 means your winners make 1.5x more than your losers lose.",
    tip: "PF > 1.0 is profitable; institutional quant systems target PF >= 1.35.",
  },
  cvd: {
    title: "CVD (Cumulative Volume Delta)",
    plain: "Running total of aggressive buying volume minus aggressive selling volume across exchanges.",
    tip: "If price drops to a new low while CVD makes a higher low, big buyers are quietly absorbing the dip.",
  },
  oi: {
    title: "Open Interest (OI)",
    plain: "Total USD value of active leveraged futures contracts currently open across exchanges.",
    tip: "Rising OI + stalled price means leveraged traders are piling in — expect a sharp squeeze move.",
  },
  funding: {
    title: "8h Funding Rate",
    plain: "Periodic fee paid between Longs and Shorts every 8 hours. Positive = Longs pay Shorts; Negative = Shorts pay Longs.",
    tip: "Extreme positive funding (>0.03%) warns that Longs are overcrowded and vulnerable to a flush.",
  },
  liq_magnet: {
    title: "Liquidity Magnet / Cluster",
    plain: "Price zones packed with estimated 10x–100x leveraged liquidation orders.",
    tip: "Markets often gravitate toward dense yellow/gold liquidity bands to sweep stops before reversing.",
  },
  mae_mfe: {
    title: "MAE / MFE Excursion",
    plain: "MAE = worst drawdown heat a trade suffered while open; MFE = best unrealized profit peak it reached.",
    tip: "If losing trades often reach +1.2R MFE first, moving your stop to breakeven at 1.0R saves them.",
  },
};

export default function TermTip({
  term,
  label,
}: {
  term: keyof typeof QUANT_GLOSSARY;
  label?: string;
}) {
  const [open, setOpen] = useState(false);
  const entry = QUANT_GLOSSARY[term];
  if (!entry) return <span>{label || term}</span>;

  return (
    <span
      className="termtip-wrap"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
      tabIndex={0}
    >
      <span>{label || entry.title}</span>
      <span className="termtip-q">?</span>
      {open && (
        <span className="termtip-box" role="tooltip">
          <strong style={{ color: "var(--cyan)", display: "block", marginBottom: "3px" }}>{entry.title}</strong>
          <span style={{ display: "block", color: "var(--text-primary)" }}>{entry.plain}</span>
          <span style={{ display: "block", marginTop: "5px", color: "var(--amber)", fontSize: "10.5px" }}>
            Tip: {entry.tip}
          </span>
        </span>
      )}
    </span>
  );
}
