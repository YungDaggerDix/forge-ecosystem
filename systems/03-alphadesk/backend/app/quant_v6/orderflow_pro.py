"""Wave 2 Orderflow & Derivatives Pro Engine (Roadmap #128, #140, #143, #152, #154, #156, #158, #166, #167, #169, #177, #191, #200)."""

from __future__ import annotations

import asyncio
from typing import Any

import numpy as np
import polars as pl

from app.data.lakehouse import ParquetLakehouse
from app.derivpulse.engine import DerivPulseClient
from app.liqmap.engine import compute_2d_liquidity_heatmap
from app.veloflow.engine import VeloFlowEngine


LIQMAP_RANGE_CONFIG: dict[str, tuple[str, int, int]] = {
    "12h": ("15m", 3, 48),
    "24h": ("15m", 4, 96),
    "3d": ("1h", 7, 72),
    "1w": ("1h", 14, 168),
    "1m": ("4h", 40, 180),
}


def compute_normalized_cvd_zscore(series: list[dict[str, Any]], window: int = 24) -> list[float]:
    """Cross-asset comparable rolling Z-score of Aggregated CVD (#152)."""
    if not series:
        return []
    cvds = np.array([float(r.get("agg_cvd_usd", 0.0)) for r in series], dtype=np.float64)
    out = np.zeros(len(cvds), dtype=np.float64)
    for i in range(1, len(cvds)):
        start = max(0, i - window + 1)
        seg = cvds[start : i + 1]
        std = float(np.std(seg))
        out[i] = (cvds[i] - float(np.mean(seg))) / max(std, 1e-6)
    return [round(float(x), 2) for x in out]


def classify_orderflow_regime(velo: dict[str, Any]) -> dict[str, Any]:
    """Classify current flow into ABSORPTION, INITIATIVE_BUY, INITIATIVE_SELL, EXHAUSTION, or LEVERAGE_FROTH (#143, #158)."""
    summary = velo.get("summary") or {}
    series = velo.get("series") or []
    divs = velo.get("divergences") or []
    net_delta = float(summary.get("net_24b_volume_delta_usd") or 0.0)
    spot_share = float(summary.get("avg_spot_share_pct") or 0.0)
    funding = float(summary.get("weighted_8h_funding_pct") or 0.0)
    zscores = compute_normalized_cvd_zscore(series)
    last_z = zscores[-1] if zscores else 0.0

    price_chg = 0.0
    if len(series) >= 12:
        p0 = float(series[-12]["close"])
        p1 = float(series[-1]["close"])
        price_chg = ((p1 - p0) / max(p0, 1e-9)) * 100.0

    if abs(funding) >= 0.035:
        regime = "LEVERAGE_FROTH"
        plain = f"Extreme funding ({funding:+.4f}%/8h) signals crowded perp leverage; high squeeze/flush probability."
    elif any(d.get("kind") == "BULLISH_CVD_ABSORPTION" for d in divs[-3:]):
        regime = "ABSORPTION_BULL"
        plain = f"Passive limit bids absorbing sells (Bullish CVD divergence, CVD Z={last_z:+.2f}); watch for upside sweep reclaim."
    elif any(d.get("kind") == "BEARISH_CVD_EXHAUSTION" for d in divs[-3:]):
        regime = "EXHAUSTION_BEAR"
        plain = f"Upside push lacks aggressive follow-through (Bearish CVD exhaustion, CVD Z={last_z:+.2f}); high mean-reversion risk."
    elif net_delta > 0 and price_chg > 0.3 and spot_share >= 32.0:
        regime = "INITIATIVE_BUY_SPOT_LED"
        plain = f"Spot-led initiative buying ({spot_share:.1f}% spot share, CVD Z={last_z:+.2f}) confirming upward trend continuation."
    elif net_delta < 0 and price_chg < -0.3:
        regime = "INITIATIVE_SELL"
        plain = f"Aggressive market selling across venues (CVD Z={last_z:+.2f}, 12-bar {price_chg:+.2f}%)."
    else:
        regime = "BALANCED_ROTATION"
        plain = f"Two-way rotational orderflow (Spot share {spot_share:.1f}%, Funding {funding:+.4f}%/8h, CVD Z={last_z:+.2f})."

    return {
        "orderflow_regime": regime,
        "cvd_zscore": last_z,
        "price_12bar_chg_pct": round(price_chg, 2),
        "ai_plain_summary": plain,
    }


async def scan_funding_heatmap_and_arb(
    symbols: list[str] | None = None,
) -> dict[str, Any]:
    """Cross-Exchange Funding Heatmap, Funding Arb Opportunities & Leverage Rank Table (#128, #154, #156, #191)."""
    syms = [s.upper() for s in (symbols or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "AVAXUSDT", "LINKUSDT"])]
    client = DerivPulseClient()

    async def _one(sym: str) -> dict[str, Any]:
        try:
            snap = await client.snapshot(sym)
            venues = snap.get("venues") or []
            funding_by_venue: dict[str, float] = {}
            prices_by_venue: dict[str, float] = {}
            total_oi = float(snap.get("total_open_interest_usd") or 0.0)
            for v in venues:
                vname = str(v.get("venue") or "unknown")
                if v.get("funding_rate_pct") is not None:
                    funding_by_venue[vname] = round(float(v["funding_rate_pct"]), 5)
                if v.get("mark_price") is not None and float(v["mark_price"]) > 0:
                    prices_by_venue[vname] = float(v["mark_price"])
            weighted_f = float(snap.get("weighted_funding_8h_pct") or 0.0)
            ann_carry = round(weighted_f * 3.0 * 365.0, 2)
            spread_bps = 0.0
            arb_desc = "Neutral"
            if len(funding_by_venue) >= 2:
                hi_v = max(funding_by_venue.items(), key=lambda kv: kv[1])
                lo_v = min(funding_by_venue.items(), key=lambda kv: kv[1])
                spread_bps = round((hi_v[1] - lo_v[1]) * 100.0, 3)
                if spread_bps >= 0.4:
                    arb_desc = f"Short {hi_v[0]} / Long {lo_v[0]} (+{spread_bps:.2f} bps/8h)"
            disloc_bps = 0.0
            if len(prices_by_venue) >= 2:
                pvals = list(prices_by_venue.values())
                disloc_bps = round(((max(pvals) - min(pvals)) / max(min(pvals), 1e-9)) * 10_000.0, 2)
            return {
                "symbol": sym,
                "weighted_8h_funding_pct": round(weighted_f, 5),
                "annualized_carry_pct": ann_carry,
                "total_oi_usd": round(total_oi, 2),
                "squeeze_risk": snap.get("squeeze_risk", "LOW"),
                "venue_funding_pct": funding_by_venue,
                "funding_arb_spread_bps_8h": spread_bps,
                "arb_trade": arb_desc,
                "price_dislocation_bps": disloc_bps,
            }
        except Exception:
            return {
                "symbol": sym,
                "weighted_8h_funding_pct": 0.0,
                "annualized_carry_pct": 0.0,
                "total_oi_usd": 0.0,
                "squeeze_risk": "LOW",
                "venue_funding_pct": {},
                "funding_arb_spread_bps_8h": 0.0,
                "arb_trade": "Unavailable",
                "price_dislocation_bps": 0.0,
            }

    rows = await asyncio.gather(*(_one(s) for s in syms))
    rows_sorted = sorted(rows, key=lambda r: abs(r["annualized_carry_pct"]), reverse=True)
    arb_opps = sorted([r for r in rows if r["funding_arb_spread_bps_8h"] >= 0.25], key=lambda r: r["funding_arb_spread_bps_8h"], reverse=True)
    return {
        "rows": rows_sorted,
        "funding_arb_opportunities": arb_opps[:6],
        "max_dislocation_pair": max(rows, key=lambda r: r["price_dislocation_bps"])["symbol"] if rows else None,
    }


async def scan_veloflow_divergences_all_pairs(
    lakehouse: ParquetLakehouse,
    symbols: list[str] | None = None,
    timeframe: str = "1h",
) -> dict[str, Any]:
    """Scan watchlist pairs for active VeloFlow orderflow divergences (#140)."""
    syms = [s.upper() for s in (symbols or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "LINKUSDT"])]
    vf = VeloFlowEngine(lakehouse)

    async def _scan(sym: str) -> dict[str, Any]:
        try:
            data = await vf.fetch(sym, timeframe=timeframe, limit=100)
            reg = classify_orderflow_regime(data)
            divs = data.get("divergences") or []
            latest = divs[-1] if divs else None
            return {
                "symbol": sym,
                "timeframe": timeframe,
                "orderflow_regime": reg["orderflow_regime"],
                "cvd_zscore": reg["cvd_zscore"],
                "spot_share_pct": (data.get("summary") or {}).get("avg_spot_share_pct", 0.0),
                "weighted_8h_funding_pct": (data.get("summary") or {}).get("weighted_8h_funding_pct", 0.0),
                "latest_divergence": latest,
                "divergence_count": len(divs),
                "summary": reg["ai_plain_summary"],
            }
        except Exception:
            return {
                "symbol": sym,
                "timeframe": timeframe,
                "orderflow_regime": "UNKNOWN",
                "cvd_zscore": 0.0,
                "spot_share_pct": 0.0,
                "weighted_8h_funding_pct": 0.0,
                "latest_divergence": None,
                "divergence_count": 0,
                "summary": "Feed unavailable",
            }

    results = await asyncio.gather(*(_scan(s) for s in syms))
    results.sort(key=lambda r: (r["divergence_count"] > 0, abs(r["cvd_zscore"])), reverse=True)
    return {"timeframe": timeframe, "rows": results}


def compute_liqmap_pro_analytics(
    df: pl.DataFrame,
    range_preset: str = "3d",
    proximity_pct: float = 1.5,
) -> dict[str, Any]:
    """Compute Coinglass-range LiqMap + 1D Bar Profile + Magnet Proximity Alerts + Historical Magnet Hit-Rate (#166, #167, #169, #177, #200)."""
    _, _, max_bars = LIQMAP_RANGE_CONFIG.get(range_preset, ("1h", 7, 140))
    hm = compute_2d_liquidity_heatmap(df, price_bins=52, max_bars=max_bars)
    if not hm.get("matrix") or hm.get("current_price") is None:
        return {**hm, "range_preset": range_preset, "bar_profile": [], "proximity_alerts": [], "magnet_hit_rate": {"tested_bars": 0, "hit_rate_pct": 0.0}}

    cur = float(hm["current_price"])
    pgrid = hm["price_grid"]
    last_col = hm["matrix"][-1]
    bar_profile = []
    for p, intensity in zip(pgrid, last_col):
        if intensity >= 0.08:
            side = "SHORT_LIQ" if p > cur else "LONG_LIQ"
            bar_profile.append(
                {
                    "price": round(float(p), 4),
                    "intensity": round(float(intensity), 3),
                    "side": side,
                    "distance_pct": round(((p - cur) / max(cur, 1e-9)) * 100.0, 2),
                    "est_notional_m": round(float(intensity) * 18.5, 2),
                }
            )

    alerts = []
    for b in hm.get("overlay_bands") or []:
        if abs(float(b["distance_pct"])) <= proximity_pct:
            alerts.append(
                f"Price within {abs(float(b['distance_pct'])):.2f}% of {b['side'].replace('_', ' ')} magnet at ${float(b['price']):,.2f} (intensity {int(float(b['intensity'])*100)}%)."
            )

    # Causal historical magnet hit-rate over the visible matrix (did price visit peak band within next 12 bars?)
    mat = hm["matrix"]
    candles = hm["candles"]
    hits = 0
    tested = 0
    horizon = 12
    for t in range(10, max(10, len(mat) - horizon)):
        col = mat[t]
        peak_idx = int(np.argmax(col))
        if col[peak_idx] < 0.55:
            continue
        target_p = float(pgrid[peak_idx])
        tested += 1
        fut_hi = max(float(candles[k]["high"]) for k in range(t + 1, t + 1 + horizon))
        fut_lo = min(float(candles[k]["low"]) for k in range(t + 1, t + 1 + horizon))
        if fut_lo <= target_p <= fut_hi:
            hits += 1

    hit_rate = round((hits / max(tested, 1)) * 100.0, 1) if tested > 0 else 0.0
    return {
        **hm,
        "range_preset": range_preset,
        "bar_profile": bar_profile,
        "proximity_alerts": alerts,
        "magnet_hit_rate": {
            "tested_signals": tested,
            "hits_within_12_bars": hits,
            "hit_rate_pct": hit_rate,
        },
        "methodology": (
            "Causal multi-cohort leverage liquidation estimator (10x/25x/50x/100x cohorts weighted by bar USD volume, "
            "MMR 0.45%, exponential decay 0.992/bar, zero-out on causal wick sweep). Never uses future candles."
        ),
    }
