"""M8 VeloFlow — clean-room velo.xyz-class Cross-Exchange Concatenated Orderflow, Volume Delta, OI, Funding & Divergence Engine.

Aggregates public market data across OKX Perp, OKX Spot, Bybit Linear Perp, and Hyperliquid Perp ($0/mo, keyless):
- Concatenated multi-exchange USD volume (Spot vs Perp share)
- Aggregated Buy-Sell Volume Delta & Cumulative Volume Delta (CVD)
- Synchronized Open Interest (OI) & OI Delta % + Cross-Venue 8h Funding Rate
- Causal Divergence Detector (Bullish CVD Absorption, Bearish CVD Exhaustion, Spot-Led Breakout, Perp Leverage Froth)
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
import numpy as np

from app.strategy.indicators import compute_rsi

OKX_BAR = {"15m": "15m", "30m": "30m", "1h": "1H", "4h": "4H", "1d": "1D"}
BYBIT_BAR = {"15m": "15", "30m": "30", "1h": "60", "4h": "240", "1d": "D"}
TF_SEC = {"15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}


def _bar_delta_usd(o: float, h: float, lo: float, c: float, vol_usd: float) -> float:
    rng = h - lo
    if rng > 1e-12:
        clv = ((c - lo) - (h - c)) / rng
    else:
        clv = 1.0 if c > o else (-1.0 if c < o else 0.0)
    return clv * vol_usd


def detect_veloflow_divergences(series: list[dict[str, Any]], pivot_w: int = 2) -> list[dict[str, Any]]:
    """Strictly causal divergence detector across Price, Aggregated CVD, Spot Share, and OI."""
    n = len(series)
    if n < pivot_w * 2 + 6:
        return []

    highs = np.array([float(r["high"]) for r in series])
    lows = np.array([float(r["low"]) for r in series])
    closes = np.array([float(r["close"]) for r in series])
    cvds = np.array([float(r["agg_cvd_usd"]) for r in series])
    spot_shares = np.array([float(r.get("spot_share_pct") or 0.0) for r in series])
    vols = np.array([float(r["agg_volume_usd"]) for r in series])
    times = [int(r["time"]) for r in series]

    signals: list[dict[str, Any]] = []
    prev_lo: tuple[int, float, float] | None = None  # (idx, low_px, cvd_at_idx)
    prev_hi: tuple[int, float, float] | None = None  # (idx, high_px, cvd_at_idx)

    for i in range(pivot_w * 2, n):
        j = i - pivot_w  # pivot confirmed causally at bar i
        win_l = lows[j - pivot_w : i + 1]
        win_h = highs[j - pivot_w : i + 1]

        if lows[j] <= float(np.min(win_l)):
            if prev_lo is not None and (j - prev_lo[0]) >= 3:
                if lows[j] < prev_lo[1] * 0.999 and cvds[j] > prev_lo[2]:
                    signals.append(
                        {
                            "time": times[i],
                            "pivot_time": times[j],
                            "kind": "BULLISH_CVD_ABSORPTION",
                            "bias": "BULLISH",
                            "price": round(float(lows[j]), 2),
                            "summary": "Price made a lower low while Multi-Exchange CVD made a higher low (passive limit buyers absorbing sell pressure).",
                        }
                    )
            prev_lo = (j, float(lows[j]), float(cvds[j]))

        if highs[j] >= float(np.max(win_h)):
            if prev_hi is not None and (j - prev_hi[0]) >= 3:
                if highs[j] > prev_hi[1] * 1.001 and cvds[j] < prev_hi[2]:
                    signals.append(
                        {
                            "time": times[i],
                            "pivot_time": times[j],
                            "kind": "BEARISH_CVD_EXHAUSTION",
                            "bias": "BEARISH",
                            "price": round(float(highs[j]), 2),
                            "summary": "Price pushed a higher high while Multi-Exchange CVD printed a lower high (buyer exhaustion into limit supply).",
                        }
                    )
            prev_hi = (j, float(highs[j]), float(cvds[j]))

    # Recent bar regime anomalies (last 15 bars)
    base_vol = float(np.median(vols[-30:])) if n >= 10 else 1.0
    base_spot = float(np.median(spot_shares[-30:])) if n >= 10 else 20.0
    for i in range(max(1, n - 12), n):
        ret_pct = (closes[i] - closes[i - 1]) / max(closes[i - 1], 1e-9) * 100.0
        if ret_pct >= 0.45 and vols[i] >= base_vol * 1.4 and spot_shares[i] >= max(25.0, base_spot * 1.25):
            signals.append(
                {
                    "time": times[i],
                    "pivot_time": times[i],
                    "kind": "SPOT_LED_IMPULSE",
                    "bias": "BULLISH",
                    "price": round(float(closes[i]), 2),
                    "summary": f"Spot share surged to {spot_shares[i]:.1f}% on {vols[i] / max(base_vol, 1.0):.1f}x volume — organic spot accumulation.",
                }
            )
        oi_chg = series[i].get("oi_delta_pct")
        if oi_chg is not None and float(oi_chg) >= 1.2 and abs(ret_pct) <= 0.20:
            signals.append(
                {
                    "time": times[i],
                    "pivot_time": times[i],
                    "kind": "PERP_OI_BUILDUP_STALL",
                    "bias": "VOLATILITY_WARN",
                    "price": round(float(closes[i]), 2),
                    "summary": f"Open Interest jumped +{float(oi_chg):.2f}% while price stalled ({ret_pct:+.2f}%) — coiled leverage squeeze setup.",
                }
            )

    signals.sort(key=lambda s: s["time"])
    return signals[-14:]


class VeloFlowEngine:
    """Fetches & concatenates multi-exchange OHLCV, Spot vs Perp volume, CVD, OI, and Funding."""

    def __init__(self, ttl_sec: float = 45.0) -> None:
        self.ttl = ttl_sec
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._lock = asyncio.Lock()

    async def analyze(self, lakehouse: Any, symbol: str = "BTCUSDT", timeframe: str = "1h", limit: int = 120) -> dict[str, Any]:
        sym = symbol.upper()
        tf = timeframe if timeframe in TF_SEC else "1h"
        cache_key = f"{sym}:{tf}:{limit}"
        hit = self._cache.get(cache_key)
        if hit and (time.monotonic() - hit[0]) < self.ttl:
            return hit[1]

        base = sym.replace("USDT", "").replace("-", "")
        step_sec = TF_SEC[tf]
        venues_active: list[str] = []

        # Map bucket_time_sec -> per-venue bar dict
        okx_perp_bars: dict[int, dict[str, float]] = {}
        okx_spot_bars: dict[int, float] = {}
        bybit_perp_bars: dict[int, float] = {}
        oi_by_bucket: dict[int, float] = {}
        venue_funding: dict[str, float] = {}
        venue_oi_now: dict[str, float] = {}

        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "AlphaDesk-VeloFlow/1.0"}) as client:

            async def fetch_okx_perp() -> None:
                try:
                    r = await client.get(
                        "https://www.okx.com/api/v5/market/candles",
                        params={"instId": f"{base}-USDT-SWAP", "bar": OKX_BAR[tf], "limit": str(min(limit, 200))},
                    )
                    if r.status_code == 200:
                        rows = (r.json().get("data")) or []
                        for row in rows:
                            # [ts_ms, o, h, l, c, vol_contracts, volCcy, volCcyQuote, confirm]
                            t_s = (int(row[0]) // 1000 // step_sec) * step_sec
                            vol_quote = float(row[7]) if len(row) > 7 and float(row[7] or 0) > 0 else float(row[6] or 0) * float(row[4])
                            okx_perp_bars[t_s] = {
                                "open": float(row[1]),
                                "high": float(row[2]),
                                "low": float(row[3]),
                                "close": float(row[4]),
                                "vol_usd": vol_quote,
                            }
                        if okx_perp_bars:
                            venues_active.append("OKX_PERP")
                    fr = await client.get("https://www.okx.com/api/v5/public/funding-rate", params={"instId": f"{base}-USDT-SWAP"})
                    if fr.status_code == 200 and fr.json().get("data"):
                        venue_funding["okx"] = round(float(fr.json()["data"][0].get("fundingRate") or 0) * 100.0, 5)
                    oi = await client.get(
                        "https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-volume",
                        params={"ccy": base, "period": OKX_BAR.get(tf, "1H") if tf in ("1h", "4h", "1d") else "1H"},
                    )
                    if oi.status_code == 200:
                        orows = oi.json().get("data") or []
                        for orow in orows:
                            t_s = (int(orow[0]) // 1000 // step_sec) * step_sec
                            oi_by_bucket[t_s] = float(orow[1])
                        if orows:
                            venue_oi_now["okx"] = float(orows[0][1])
                except Exception:
                    pass

            async def fetch_okx_spot() -> None:
                try:
                    r = await client.get(
                        "https://www.okx.com/api/v5/market/candles",
                        params={"instId": f"{base}-USDT", "bar": OKX_BAR[tf], "limit": str(min(limit, 200))},
                    )
                    if r.status_code == 200:
                        for row in r.json().get("data") or []:
                            t_s = (int(row[0]) // 1000 // step_sec) * step_sec
                            okx_spot_bars[t_s] = float(row[7]) if len(row) > 7 else float(row[5]) * float(row[4])
                        if okx_spot_bars:
                            venues_active.append("OKX_SPOT")
                except Exception:
                    pass

            async def fetch_bybit_perp() -> None:
                try:
                    r = await client.get(
                        "https://api.bybit.com/v5/market/kline",
                        params={"category": "linear", "symbol": f"{base}USDT", "interval": BYBIT_BAR[tf], "limit": str(min(limit, 200))},
                    )
                    if r.status_code == 200:
                        for row in ((r.json().get("result") or {}).get("list")) or []:
                            # [startTime, open, high, low, close, volume, turnover]
                            t_s = (int(row[0]) // 1000 // step_sec) * step_sec
                            bybit_perp_bars[t_s] = float(row[6])
                        if bybit_perp_bars:
                            venues_active.append("BYBIT_PERP")
                    tk = await client.get("https://api.bybit.com/v5/market/tickers", params={"category": "linear", "symbol": f"{base}USDT"})
                    if tk.status_code == 200:
                        lst = ((tk.json().get("result") or {}).get("list")) or []
                        if lst:
                            venue_funding["bybit"] = round(float(lst[0].get("fundingRate") or 0) * 100.0, 5)
                            venue_oi_now["bybit"] = float(lst[0].get("openInterestValue") or 0)
                except Exception:
                    pass

            async def fetch_hyperliquid() -> None:
                try:
                    r = await client.post("https://api.hyperliquid.xyz/info", json={"type": "metaAndAssetCtxs"})
                    if r.status_code == 200:
                        data = r.json()
                        for meta, ctx in zip(data[0]["universe"], data[1]):
                            if meta.get("name") == base:
                                mark = float(ctx.get("markPx") or 0)
                                venue_funding["hyperliquid"] = round(float(ctx.get("funding") or 0) * 100.0 * 8.0, 5)
                                venue_oi_now["hyperliquid"] = round(float(ctx.get("openInterest") or 0) * mark, 2)
                                venues_active.append("HYPERLIQUID_PERP")
                                break
                except Exception:
                    pass

            await asyncio.gather(fetch_okx_perp(), fetch_okx_spot(), fetch_bybit_perp(), fetch_hyperliquid())

        # Base price timeline from OKX Perp if populated, otherwise Lakehouse
        if len(okx_perp_bars) >= 30:
            sorted_ts = sorted(okx_perp_bars.keys())[-limit:]
            raw_rows = [(t, okx_perp_bars[t]) for t in sorted_ts]
        else:
            df, src = await lakehouse.ensure_ohlcv(sym, tf, days=max(14, int(limit * step_sec / 86400) + 5), refresh_tail=True)
            venues_active.append(src.upper())
            tail = df.tail(limit)
            raw_rows = [
                (
                    (int(r["timestamp"]) // 1000 // step_sec) * step_sec,
                    {
                        "open": float(r["open"]),
                        "high": float(r["high"]),
                        "low": float(r["low"]),
                        "close": float(r["close"]),
                        "vol_usd": float(r["volume"]) * float(r["close"]),
                    },
                )
                for r in tail.iter_rows(named=True)
            ]

        closes_arr = np.array([b["close"] for _, b in raw_rows], dtype=float)
        rsi_arr = compute_rsi(closes_arr, 14) if len(closes_arr) >= 15 else np.full(len(closes_arr), 50.0)

        series: list[dict[str, Any]] = []
        running_cvd = 0.0
        running_spot_cvd = 0.0
        last_known_oi: float | None = None

        for idx, (t_s, bar) in enumerate(raw_rows):
            perp_vol = bar["vol_usd"] + bybit_perp_bars.get(t_s, 0.0)
            spot_vol = okx_spot_bars.get(t_s, bar["vol_usd"] * 0.22)
            total_vol = perp_vol + spot_vol
            delta_total = _bar_delta_usd(bar["open"], bar["high"], bar["low"], bar["close"], total_vol)
            delta_spot = _bar_delta_usd(bar["open"], bar["high"], bar["low"], bar["close"], spot_vol)
            running_cvd += delta_total
            running_spot_cvd += delta_spot

            oi_val = oi_by_bucket.get(t_s)
            oi_delta_pct: float | None = None
            if oi_val is not None and last_known_oi and last_known_oi > 0:
                oi_delta_pct = round((oi_val / last_known_oi - 1.0) * 100.0, 3)
            if oi_val is not None:
                last_known_oi = oi_val

            series.append(
                {
                    "time": t_s,
                    "open": round(bar["open"], 4),
                    "high": round(bar["high"], 4),
                    "low": round(bar["low"], 4),
                    "close": round(bar["close"], 4),
                    "perp_volume_usd": round(perp_vol, 2),
                    "spot_volume_usd": round(spot_vol, 2),
                    "agg_volume_usd": round(total_vol, 2),
                    "spot_share_pct": round(spot_vol / max(total_vol, 1e-9) * 100.0, 2),
                    "agg_delta_usd": round(delta_total, 2),
                    "agg_cvd_usd": round(running_cvd, 2),
                    "spot_cvd_usd": round(running_spot_cvd, 2),
                    "oi_usd": round(last_known_oi, 2) if last_known_oi else None,
                    "oi_delta_pct": oi_delta_pct,
                    "rsi14": round(float(rsi_arr[idx]), 2),
                }
            )

        divergences = detect_veloflow_divergences(series)
        avg_funding = round(float(np.mean(list(venue_funding.values()))), 5) if venue_funding else 0.0
        total_oi_now = round(sum(venue_oi_now.values()), 2) if venue_oi_now else last_known_oi
        net_delta_24 = sum(r["agg_delta_usd"] for r in series[-24:])
        avg_spot_share = round(float(np.mean([r["spot_share_pct"] for r in series[-24:]])), 1) if series else 0.0

        result = {
            "symbol": sym,
            "timeframe": tf,
            "venues_concatenated": sorted(set(venues_active)),
            "summary": {
                "total_open_interest_usd": total_oi_now,
                "weighted_8h_funding_pct": avg_funding,
                "venue_funding_pct": venue_funding,
                "venue_oi_usd": venue_oi_now,
                "net_24b_volume_delta_usd": round(net_delta_24, 2),
                "avg_spot_share_pct": avg_spot_share,
                "flow_regime": (
                    "SPOT_ACCUMULATION"
                    if net_delta_24 > 0 and avg_spot_share >= 24.0
                    else "PERP_LONG_CHASE"
                    if net_delta_24 > 0 and avg_funding >= 0.018
                    else "AGGRESSIVE_DISTRIBUTION"
                    if net_delta_24 < 0
                    else "BALANCED_ROTATION"
                ),
            },
            "divergences": divergences,
            "series": series,
        }
        self._cache[cache_key] = (time.monotonic(), result)
        return result
