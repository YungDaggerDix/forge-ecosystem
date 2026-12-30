"""M2 DerivPulse — free Coinglass-class derivatives intelligence (OI, funding, L/S ratio, liquidation map, CVD).

Data: OKX public REST (primary), Bybit v5 public, Hyperliquid info API. All key-less, $0/mo.
Liquidation clusters and candle CVD are ESTIMATES (clearly labelled), computed from public OHLCV.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
import numpy as np
import polars as pl

LEVERAGE_TIERS: tuple[tuple[int, float], ...] = ((5, 0.10), (10, 0.25), (25, 0.30), (50, 0.20), (100, 0.15))
MAINT_MARGIN = 0.005


def estimate_liquidation_price(entry: float, leverage: int, side: str, mmr: float = MAINT_MARGIN) -> float:
    """Isolated-margin liquidation approximation used by public heatmaps.

    LONG:  entry × (1 − 1/lev + mmr)    SHORT: entry × (1 + 1/lev − mmr)
    """
    if side == "LONG":
        return entry * (1.0 - 1.0 / leverage + mmr)
    return entry * (1.0 + 1.0 / leverage - mmr)


def estimate_liquidation_clusters(df: pl.DataFrame, buckets: int = 60, lookback: int = 300) -> dict[str, Any]:
    """Volume-weighted estimated liquidation map from recent bars.

    Each bar's typical price is treated as a cohort entry; long + short liquidation prices are projected for
    weighted leverage tiers. A level is removed ("swept") if ANY subsequent bar traded through it — strictly causal.
    """
    if df.height < 20:
        return {"buckets": [], "current_price": None, "nearest_long_cluster": None, "nearest_short_cluster": None}
    sub = df.tail(lookback)
    highs = sub["high"].to_numpy().astype(float)
    lows = sub["low"].to_numpy().astype(float)
    closes = sub["close"].to_numpy().astype(float)
    vols = sub["volume"].to_numpy().astype(float)
    typical = (highs + lows + closes) / 3.0
    n = len(closes)
    # Suffix extremes after bar i (exclusive) → whether a level was later traded through.
    fut_min = np.full(n, np.inf)
    fut_max = np.full(n, -np.inf)
    for i in range(n - 2, -1, -1):
        fut_min[i] = min(fut_min[i + 1], lows[i + 1])
        fut_max[i] = max(fut_max[i + 1], highs[i + 1])

    price = float(closes[-1])
    lo, hi = price * 0.80, price * 1.20
    edges = np.linspace(lo, hi, buckets + 1)
    long_liq = np.zeros(buckets)
    short_liq = np.zeros(buckets)
    vnorm = vols / (vols.mean() or 1.0)
    for i in range(n):
        for lev, w in LEVERAGE_TIERS:
            lp = estimate_liquidation_price(typical[i], lev, "LONG")
            sp = estimate_liquidation_price(typical[i], lev, "SHORT")
            if lp < fut_min[i] and lo <= lp < hi:  # not yet swept by later lows
                long_liq[int(np.searchsorted(edges, lp, side="right") - 1)] += vnorm[i] * w
            if sp > fut_max[i] and lo <= sp < hi:  # not yet swept by later highs
                short_liq[int(np.searchsorted(edges, sp, side="right") - 1)] += vnorm[i] * w

    peak = max(long_liq.max(initial=0), short_liq.max(initial=0)) or 1.0
    rows = []
    for b in range(buckets):
        mid = (edges[b] + edges[b + 1]) / 2.0
        rows.append(
            {
                "price": round(float(mid), 2),
                "long_liq_intensity": round(float(long_liq[b] / peak), 4),
                "short_liq_intensity": round(float(short_liq[b] / peak), 4),
            }
        )

    def _nearest(side: str) -> dict[str, Any] | None:
        arr = long_liq if side == "LONG" else short_liq
        cand = [
            (b, arr[b]) for b in range(buckets)
            if arr[b] > 0.25 * peak and ((edges[b + 1] <= price) if side == "LONG" else (edges[b] >= price))
        ]
        if not cand:
            return None
        b, v = (max(cand, key=lambda x: x[0]) if side == "LONG" else min(cand, key=lambda x: x[0]))
        mid = (edges[b] + edges[b + 1]) / 2.0
        return {"price": round(float(mid), 2), "intensity": round(float(v / peak), 3), "distance_pct": round((mid - price) / price * 100, 2)}

    return {
        "buckets": rows,
        "current_price": round(price, 2),
        "nearest_long_cluster": _nearest("LONG"),
        "nearest_short_cluster": _nearest("SHORT"),
        "method": "estimated: volume-weighted cohort entries × leverage tiers (5–100x), swept levels removed causally",
    }


def candle_cvd(df: pl.DataFrame, limit: int = 200) -> list[dict[str, Any]]:
    """Approximate cumulative volume delta from OHLCV (close-location value × volume). Labelled as estimate."""
    sub = df.tail(limit)
    h = sub["high"].to_numpy().astype(float)
    lo = sub["low"].to_numpy().astype(float)
    c = sub["close"].to_numpy().astype(float)
    o = sub["open"].to_numpy().astype(float)
    v = sub["volume"].to_numpy().astype(float)
    rng = np.where((h - lo) > 0, h - lo, np.nan)
    clv = np.nan_to_num(((c - lo) - (h - c)) / rng, nan=np.sign(c - o))
    delta = clv * v
    cvd = np.cumsum(delta)
    ts = sub["timestamp"].to_numpy()
    return [{"time": int(ts[i] // 1000), "delta": round(float(delta[i]), 4), "cvd": round(float(cvd[i]), 4)} for i in range(len(c))]


def funding_regime(rate_pct: float | None) -> str:
    """Classify an 8h funding print (in %)."""
    if rate_pct is None:
        return "UNKNOWN"
    if rate_pct >= 0.05:
        return "EUPHORIC_LONGS"
    if rate_pct >= 0.015:
        return "LONG_BIAS"
    if rate_pct <= -0.03:
        return "CAPITULATING_SHORTS"
    if rate_pct <= -0.005:
        return "SHORT_BIAS"
    return "NEUTRAL"


def squeeze_risk(funding_pct: float | None, long_ratio_pct: float | None, oi_change_pct: float | None) -> dict[str, Any]:
    """Crowding score 0–100: positive → long-squeeze risk, negative → short-squeeze risk."""
    f = (funding_pct or 0.0) / 0.05
    r = ((long_ratio_pct or 50.0) - 50.0) / 15.0
    o = max(0.0, (oi_change_pct or 0.0)) / 5.0
    raw = (0.5 * f + 0.5 * r) * (1.0 + 0.5 * min(o, 2.0))
    score = float(max(-1.0, min(1.0, raw)) * 100.0)
    label = "LONG_SQUEEZE_RISK" if score >= 40 else "SHORT_SQUEEZE_RISK" if score <= -40 else "BALANCED"
    return {"score": round(score, 1), "label": label}


class DerivPulseClient:
    """Cached async client for public derivatives endpoints. Never raises — returns partial data + errors."""

    def __init__(self, ttl_sec: float = 60.0) -> None:
        self.ttl = ttl_sec
        self._cache: dict[str, tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def _get_json(self, client: httpx.AsyncClient, url: str, **kw: Any) -> Any:
        key = url + str(sorted(kw.get("params", {}).items()))
        hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < self.ttl:
            return hit[1]
        resp = await client.get(url, **kw)
        resp.raise_for_status()
        data = resp.json()
        self._cache[key] = (time.monotonic(), data)
        return data

    async def snapshot(self, symbol: str) -> dict[str, Any]:
        base = symbol.upper().replace("USDT", "").replace("-", "")
        inst = f"{base}-USDT-SWAP"
        out: dict[str, Any] = {"symbol": symbol.upper(), "venues": {}, "errors": []}
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "DerivPulse/1.0"}) as client:

            async def okx() -> None:
                try:
                    fr = await self._get_json(client, "https://www.okx.com/api/v5/public/funding-rate", params={"instId": inst})
                    oi = await self._get_json(client, "https://www.okx.com/api/v5/public/open-interest", params={"instType": "SWAP", "instId": inst})
                    ls = await self._get_json(
                        client, "https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio", params={"ccy": base, "period": "1H"}
                    )
                    oih = await self._get_json(
                        client, "https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-volume", params={"ccy": base, "period": "1H"}
                    )
                    f0 = (fr.get("data") or [{}])[0]
                    o0 = (oi.get("data") or [{}])[0]
                    ls_rows = ls.get("data") or []
                    ratio = float(ls_rows[0][1]) if ls_rows else None
                    long_pct = round(ratio / (1.0 + ratio) * 100.0, 2) if ratio else None
                    oi_rows = oih.get("data") or []  # [ts, oi_usd, vol_usd] newest first
                    oi_hist = [{"time": int(int(r[0]) // 1000), "oi_usd": float(r[1])} for r in reversed(oi_rows[:48])]
                    oi_chg = None
                    if len(oi_rows) > 24 and float(oi_rows[24][1]) > 0:
                        oi_chg = round((float(oi_rows[0][1]) / float(oi_rows[24][1]) - 1.0) * 100.0, 2)
                    out["venues"]["okx"] = {
                        "funding_rate_pct": round(float(f0.get("fundingRate", 0) or 0) * 100.0, 5),
                        "next_funding_ms": int(f0.get("nextFundingTime") or f0.get("fundingTime") or 0),
                        "open_interest_usd": float(o0.get("oiUsd") or 0) or None,
                        "long_account_pct": long_pct,
                        "short_account_pct": round(100.0 - long_pct, 2) if long_pct is not None else None,
                        "oi_change_24h_pct": oi_chg,
                        "oi_history": oi_hist,
                    }
                except Exception as exc:
                    out["errors"].append(f"okx: {exc.__class__.__name__}")

            async def bybit() -> None:
                try:
                    t = await self._get_json(
                        client, "https://api.bybit.com/v5/market/tickers", params={"category": "linear", "symbol": f"{base}USDT"}
                    )
                    row = ((t.get("result") or {}).get("list") or [{}])[0]
                    out["venues"]["bybit"] = {
                        "funding_rate_pct": round(float(row.get("fundingRate") or 0) * 100.0, 5),
                        "open_interest_usd": float(row.get("openInterestValue") or 0) or None,
                        "next_funding_ms": int(row.get("nextFundingTime") or 0),
                    }
                except Exception as exc:
                    out["errors"].append(f"bybit: {exc.__class__.__name__}")

            async def hyperliquid() -> None:
                try:
                    hk = "hl_meta"
                    hit = self._cache.get(hk)
                    if hit and time.monotonic() - hit[0] < self.ttl:
                        data = hit[1]
                    else:
                        resp = await client.post("https://api.hyperliquid.xyz/info", json={"type": "metaAndAssetCtxs"})
                        resp.raise_for_status()
                        data = resp.json()
                        self._cache[hk] = (time.monotonic(), data)
                    universe = data[0]["universe"]
                    ctxs = data[1]
                    for meta, ctx in zip(universe, ctxs):
                        if meta.get("name") == base:
                            mark = float(ctx.get("markPx") or 0)
                            out["venues"]["hyperliquid"] = {
                                # Hyperliquid funding is hourly → ×8 for 8h comparability.
                                "funding_rate_pct": round(float(ctx.get("funding") or 0) * 100.0 * 8, 5),
                                "open_interest_usd": round(float(ctx.get("openInterest") or 0) * mark, 2) or None,
                            }
                            break
                except Exception as exc:
                    out["errors"].append(f"hyperliquid: {exc.__class__.__name__}")

            await asyncio.gather(okx(), bybit(), hyperliquid())

        venues = out["venues"]
        fr = [v["funding_rate_pct"] for v in venues.values() if v.get("funding_rate_pct") is not None]
        ois = [v["open_interest_usd"] for v in venues.values() if v.get("open_interest_usd")]
        okx_v = venues.get("okx", {})
        agg_funding = round(float(np.mean(fr)), 5) if fr else None
        out["aggregate"] = {
            "funding_rate_pct_avg": agg_funding,
            "funding_regime": funding_regime(agg_funding),
            "open_interest_usd_total": round(float(sum(ois)), 2) if ois else None,
            "long_account_pct": okx_v.get("long_account_pct"),
            "short_account_pct": okx_v.get("short_account_pct"),
            "oi_change_24h_pct": okx_v.get("oi_change_24h_pct"),
            "squeeze": squeeze_risk(agg_funding, okx_v.get("long_account_pct"), okx_v.get("oi_change_24h_pct")),
        }
        return out
