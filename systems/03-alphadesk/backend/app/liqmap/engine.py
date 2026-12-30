"""M9 LiqMap — Coinglass-style 2D Time × Price Thermal Liquidity Heatmap + Direct Chart Overlay Bands.

Strictly causal forward evolution:
At each bar `t`:
1. New leveraged long & short cohorts (5x, 10x, 25x, 50x, 100x) deposit estimated liquidation liquidity
   weighted by bar USD notional volume.
2. Any prior long liquidation bin with `bin_price >= low[t]` or short liquidation bin with `bin_price <= high[t]`
   is causally SWEPT (wiped to 0) on bar `t` — producing the unmistakable Coinglass bright magnetic bands that
   build up ahead of price and vanish the instant price wicks through them!
"""

from __future__ import annotations

from typing import Any

import numpy as np
import polars as pl

LEVERAGE_COHORTS: tuple[tuple[int, float], ...] = (
    (10, 0.22),
    (25, 0.32),
    (50, 0.26),
    (100, 0.20),
)
MMR = 0.0045


def compute_2d_liquidity_heatmap(
    df: pl.DataFrame,
    price_bins: int = 52,
    max_bars: int = 140,
    decay: float = 0.992,
) -> dict[str, Any]:
    """Return a 2D Time × Price thermal liquidity matrix + active horizontal magnet overlay bands."""
    if df.height < 20:
        return {
            "times": [],
            "price_grid": [],
            "matrix": [],
            "candles": [],
            "overlay_bands": [],
            "current_price": None,
        }

    # Warm up on 80 prior bars before the visible `max_bars` window so left edge already has realistic pools
    warmup = 80
    sub = df.tail(max_bars + warmup)
    ts = (sub["timestamp"].to_numpy() // 1000).astype(np.int64)
    opens = sub["open"].to_numpy().astype(float)
    highs = sub["high"].to_numpy().astype(float)
    lows = sub["low"].to_numpy().astype(float)
    closes = sub["close"].to_numpy().astype(float)
    vols = sub["volume"].to_numpy().astype(float) * closes

    vis_start = max(0, len(closes) - max_bars)
    vis_lo = float(np.min(lows[vis_start:]))
    vis_hi = float(np.max(highs[vis_start:]))
    pad = max((vis_hi - vis_lo) * 0.18, vis_hi * 0.045)
    grid_min = max(1e-6, vis_lo - pad)
    grid_max = vis_hi + pad

    edges = np.linspace(grid_min, grid_max, price_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])

    long_book = np.zeros(price_bins, dtype=float)
    short_book = np.zeros(price_bins, dtype=float)
    vol_scale = float(np.median(vols)) or 1.0

    cols: list[list[float]] = []
    vis_times: list[int] = []
    vis_candles: list[dict[str, float | int]] = []

    for i in range(len(closes)):
        # 1. Sweep any pool touched by bar i's [low, high] range
        long_book[centers >= lows[i]] = 0.0
        short_book[centers <= highs[i]] = 0.0

        # 2. Gentle position aging decay
        long_book *= decay
        short_book *= decay

        # 3. Deposit new cohorts opened on bar i around typical price
        typ = (highs[i] + lows[i] + closes[i]) / 3.0
        w_vol = min(4.5, vols[i] / vol_scale)
        for lev, weight in LEVERAGE_COHORTS:
            lp = typ * (1.0 - 1.0 / lev + MMR)
            sp = typ * (1.0 + 1.0 / lev - MMR)
            if grid_min <= lp < grid_max:
                b_idx = int(np.searchsorted(edges, lp, side="right") - 1)
                if 0 <= b_idx < price_bins:
                    long_book[b_idx] += w_vol * weight
                    if b_idx > 0:
                        long_book[b_idx - 1] += w_vol * weight * 0.35
            if grid_min <= sp < grid_max:
                b_idx = int(np.searchsorted(edges, sp, side="right") - 1)
                if 0 <= b_idx < price_bins:
                    short_book[b_idx] += w_vol * weight
                    if b_idx + 1 < price_bins:
                        short_book[b_idx + 1] += w_vol * weight * 0.35

        if i >= vis_start:
            combined = long_book + short_book
            cols.append(combined.tolist())
            vis_times.append(int(ts[i]))
            vis_candles.append(
                {
                    "time": int(ts[i]),
                    "open": round(float(opens[i]), 4),
                    "high": round(float(highs[i]), 4),
                    "low": round(float(lows[i]), 4),
                    "close": round(float(closes[i]), 4),
                }
            )

    mat = np.array(cols, dtype=float)  # shape: (T_vis, price_bins)
    p98 = float(np.percentile(mat, 98.5)) if mat.size else 1.0
    norm_scale = max(p98, float(mat.max()) * 0.5, 1e-9)
    norm_mat = np.clip(mat / norm_scale, 0.0, 1.0)

    spot = float(closes[-1])
    final_long = long_book / max(float(max(long_book.max(), short_book.max())), 1e-9)
    final_short = short_book / max(float(max(long_book.max(), short_book.max())), 1e-9)

    bands: list[dict[str, Any]] = []
    for b in range(price_bins):
        px = float(centers[b])
        if final_long[b] >= 0.22 and px < spot:
            bands.append(
                {
                    "price": round(px, 4),
                    "band_low": round(float(edges[b]), 4),
                    "band_high": round(float(edges[b + 1]), 4),
                    "side": "LONG_LIQ",
                    "intensity": round(float(final_long[b]), 3),
                    "distance_pct": round((px - spot) / spot * 100.0, 2),
                }
            )
        if final_short[b] >= 0.22 and px > spot:
            bands.append(
                {
                    "price": round(px, 4),
                    "band_low": round(float(edges[b]), 4),
                    "band_high": round(float(edges[b + 1]), 4),
                    "side": "SHORT_LIQ",
                    "intensity": round(float(final_short[b]), 3),
                    "distance_pct": round((px - spot) / spot * 100.0, 2),
                }
            )

    bands.sort(key=lambda x: x["intensity"], reverse=True)
    above = [x for x in bands if x["side"] == "SHORT_LIQ"][:4]
    below = [x for x in bands if x["side"] == "LONG_LIQ"][:4]

    return {
        "current_price": round(spot, 4),
        "times": vis_times,
        "price_grid": [round(float(p), 4) for p in centers],
        "matrix": [[round(float(v), 3) for v in row] for row in norm_mat],
        "candles": vis_candles,
        "overlay_bands": sorted(above + below, key=lambda x: x["price"], reverse=True),
        "top_short_magnet": above[0] if above else None,
        "top_long_magnet": below[0] if below else None,
        "method": "Causal 2D Time×Price leveraged cohort liquidity model (10x–100x, swept pools zeroed on wick contact).",
    }
