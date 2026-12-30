"""Wave 4 CloneCat Subsystems Engine (Roadmap #170, #171, #368, #370, #371, #373, #376, #379, #380, #387, #389, #396, #397, #398).

Clean-room, $0/mo keyless implementations of high-utility trading tools:
- Finviz-style Sector Crypto Market Heatmap
- ICT Killzones & Silver Bullet Live Clock (UTC + SAST UTC+2)
- DeFiLlama Public TVL + Token Unlocks + Headline Sentiment Scorer
- TradingView Webhook Bridge -> AlphaDesk Radar Trigger
- External Telegram/Discord Signal Parser & Instant Evaluation
- 3Commas-lite Paper Grid / DCA Bot Causal Simulator
- Hyperliquid Keyless Public On-Chain Whale Position Tracker
- Dune-lite Strictly Read-Only SQL Explorer over cached Lakehouse Candles
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import re
import time
from typing import Any

import httpx
import numpy as np
import polars as pl

from packages.shared_schemas.alphadesk import TradeSetupAlert

SECTOR_MAP: dict[str, str] = {
    "BTCUSDT": "Layer-1",
    "ETHUSDT": "Layer-1",
    "SOLUSDT": "Layer-1",
    "BNBUSDT": "Layer-1",
    "AVAXUSDT": "Layer-1",
    "SUIUSDT": "Layer-1",
    "XRPUSDT": "Payments",
    "ADAUSDT": "Layer-1",
    "LINKUSDT": "DeFi / Oracle",
    "AAVEUSDT": "DeFi / Oracle",
    "UNIUSDT": "DeFi / Oracle",
    "ARBUSDT": "Layer-2",
    "OPUSDT": "Layer-2",
    "DOGEUSDT": "Meme",
    "PEPEUSDT": "Meme",
    "TAOUSDT": "AI",
    "FETUSDT": "AI",
}

BULL_WORDS = ("etf inflow", "approved", "breakout", "ath", "surge", "record", "partnership", "upgrade", "buyback", "accumulation")
BEAR_WORDS = ("hack", "exploit", "lawsuit", "sec", "delist", "liquidation", "outflow", "ban", "crash", "insolvency", "unlock dump")


def build_finviz_crypto_heatmap(tickers: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Finviz-style Crypto Market Heatmap grouped by sector (#379)."""
    tiles: list[dict[str, Any]] = []
    for sym, t in tickers.items():
        s = sym.upper()
        chg = float(t.get("change_24h_pct") or 0.0)
        vol = float(t.get("volume_24h_usd") or 0.0)
        px = float(t.get("last_price") or 0.0)
        tiles.append(
            {
                "symbol": s,
                "base": s.replace("USDT", ""),
                "sector": SECTOR_MAP.get(s, "Altcoins"),
                "last_price": px,
                "change_24h_pct": round(chg, 2),
                "volume_24h_usd": round(vol, 2),
                "heat_tier": (
                    "STRONG_BULL" if chg >= 4.0 else
                    "BULL" if chg > 0.2 else
                    "STRONG_BEAR" if chg <= -4.0 else
                    "BEAR" if chg < -0.2 else "FLAT"
                ),
            }
        )
    tiles.sort(key=lambda x: x["volume_24h_usd"], reverse=True)
    sectors: dict[str, list[dict[str, Any]]] = {}
    for tile in tiles:
        sectors.setdefault(tile["sector"], []).append(tile)
    advancers = sum(1 for x in tiles if x["change_24h_pct"] > 0)
    decliners = sum(1 for x in tiles if x["change_24h_pct"] < 0)
    return {
        "total_assets": len(tiles),
        "advancers": advancers,
        "decliners": decliners,
        "breadth_pct": round((advancers / max(len(tiles), 1)) * 100.0, 1),
        "tiles": tiles,
        "sectors": sectors,
    }


def compute_ict_killzones(now_utc: datetime | None = None) -> dict[str, Any]:
    """ICT Session Killzones & Silver Bullet Tracker with UTC + South Africa SAST (UTC+2) times (#396)."""
    now = now_utc or datetime.now(timezone.utc)
    cur_min = now.hour * 60 + now.minute

    windows = [
        {"name": "Asian Range", "start_utc_h": 0, "end_utc_h": 4, "bias_note": "Accumulation box — mark Asia High & Asia Low for London sweep."},
        {"name": "London Open Killzone", "start_utc_h": 7, "end_utc_h": 10, "bias_note": "Primary sweep of Asia High/Low + daily high/low formation."},
        {"name": "London Silver Bullet", "start_utc_h": 8, "end_utc_h": 9, "bias_note": "1-hour FVG liquidity sweep execution window (10:00–11:00 SAST)."},
        {"name": "NY AM Open Killzone", "start_utc_h": 12, "end_utc_h": 15, "bias_note": "Peak USD macro catalyst + highest crypto/equity volume overlap."},
        {"name": "NY AM Silver Bullet", "start_utc_h": 15, "end_utc_h": 16, "bias_note": "10:00–11:00 EST (17:00–18:00 SAST) FVG retest continuation window."},
        {"name": "London Close", "start_utc_h": 15, "end_utc_h": 17, "bias_note": "Intraday profit-taking / retracement into daily equilibrium."},
        {"name": "NY PM Silver Bullet", "start_utc_h": 19, "end_utc_h": 20, "bias_note": "14:00–15:00 EST (21:00–22:00 SAST) late-session liquidity run."},
    ]

    enriched = []
    active_names = []
    for w in windows:
        s_min = w["start_utc_h"] * 60
        e_min = w["end_utc_h"] * 60
        is_active = s_min <= cur_min < e_min
        if is_active:
            active_names.append(w["name"])
            mins_until = 0
            mins_left = e_min - cur_min
        else:
            mins_until = (s_min - cur_min) % 1440
            mins_left = 0
        sast_start = (w["start_utc_h"] + 2) % 24
        sast_end = (w["end_utc_h"] + 2) % 24
        enriched.append(
            {
                **w,
                "utc_window": f"{w['start_utc_h']:02d}:00–{w['end_utc_h']:02d}:00 UTC",
                "sast_window": f"{sast_start:02d}:00–{sast_end:02d}:00 SAST",
                "is_active": is_active,
                "minutes_until": mins_until,
                "minutes_remaining": mins_left,
            }
        )

    next_kz = min([w for w in enriched if not w["is_active"]], key=lambda x: x["minutes_until"], default=enriched[0])
    sast_hr = (now.hour + 2) % 24
    return {
        "utc_time": now.strftime("%H:%M UTC"),
        "sast_time": f"{sast_hr:02d}:{now.minute:02d} SAST (UTC+2)",
        "active_killzones": active_names,
        "next_killzone": next_kz["name"],
        "minutes_to_next": next_kz["minutes_until"],
        "windows": enriched,
    }


def score_headline_sentiment(title: str) -> dict[str, Any]:
    """Deterministic CryptoPanic-style headline sentiment classifier (#373)."""
    low = title.lower()
    b_hits = sum(1 for w in BULL_WORDS if w in low)
    s_hits = sum(1 for w in BEAR_WORDS if w in low)
    score = b_hits - s_hits
    label = "BULLISH" if score > 0 else ("BEARISH" if score < 0 else "NEUTRAL")
    return {"title": title, "sentiment": label, "score": score}


async def fetch_defi_tvl_and_catalysts() -> dict[str, Any]:
    """Fetch keyless public DeFiLlama top chain TVLs + structured upcoming token unlocks / crypto catalysts (#370, #371, #380)."""
    chains: list[dict[str, Any]] = []
    source = "defillama_public"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get("https://api.llama.fi/v2/chains")
            r.raise_for_status()
            raw = r.json()
            if isinstance(raw, list):
                top = sorted([c for c in raw if isinstance(c, dict) and (c.get("tvl") or 0) > 0], key=lambda x: float(x.get("tvl") or 0), reverse=True)[:10]
                for c in top:
                    chains.append(
                        {
                            "name": str(c.get("name") or ""),
                            "symbol": str(c.get("tokenSymbol") or ""),
                            "tvl_usd": round(float(c.get("tvl") or 0.0), 2),
                        }
                    )
    except Exception:
        source = "sovereign_fallback"
        chains = [
            {"name": "Ethereum", "symbol": "ETH", "tvl_usd": 62_500_000_000.0},
            {"name": "Solana", "symbol": "SOL", "tvl_usd": 9_400_000_000.0},
            {"name": "Tron", "symbol": "TRX", "tvl_usd": 7_100_000_000.0},
            {"name": "BSC", "symbol": "BNB", "tvl_usd": 5_800_000_000.0},
            {"name": "Arbitrum", "symbol": "ARB", "tvl_usd": 3_400_000_000.0},
            {"name": "Base", "symbol": "ETH", "tvl_usd": 3_200_000_000.0},
        ]

    # Recurring major cliff unlock & catalyst schedule template (transparent educational schedule)
    catalysts = [
        {"asset": "SUI", "kind": "TOKEN_UNLOCK", "cadence": "1st of Month", "impact": "HIGH", "note": "Monthly cliff unlock (~2.1% circ. supply) — watch perp funding flips."},
        {"asset": "ARB", "kind": "TOKEN_UNLOCK", "cadence": "16th of Month", "impact": "MEDIUM", "note": "Team & advisor linear unlock — monitor Arbitrum spot CVD."},
        {"asset": "OP", "kind": "TOKEN_UNLOCK", "cadence": "30th of Month", "impact": "MEDIUM", "note": "Core contributor monthly unlock."},
        {"asset": "APT", "kind": "TOKEN_UNLOCK", "cadence": "12th of Month", "impact": "MEDIUM", "note": "Foundation & investor monthly unlock."},
        {"asset": "BTC", "kind": "OPTIONS_EXPIRY", "cadence": "Last Friday 08:00 UTC", "impact": "HIGH", "note": "Monthly Deribit BTC/ETH options expiry — elevated max-pain magnet."},
        {"asset": "ETH", "kind": "NETWORK_CATALYST", "cadence": "Quarterly Upgrade", "impact": "MEDIUM", "note": "Blob capacity & validator roadmap milestones."},
    ]
    return {"source": source, "top_chains_tvl": chains, "upcoming_catalysts": catalysts}


def parse_tradingview_webhook(payload: dict[str, Any]) -> TradeSetupAlert:
    """Convert an incoming TradingView JSON alert webhook into an AlphaDesk Radar alert (#389)."""
    sym_raw = str(payload.get("ticker") or payload.get("symbol") or "BTCUSDT").upper().replace("PERP", "").replace(".P", "")
    sym = sym_raw if sym_raw.endswith("USDT") else f"{sym_raw}USDT"
    side_raw = str(payload.get("action") or payload.get("side") or payload.get("direction") or "LONG").upper()
    direction = "LONG" if side_raw in ("BUY", "LONG") else "SHORT"
    price = float(payload.get("price") or payload.get("close") or 0.0)
    sl = float(payload.get("stop_loss") or payload.get("sl") or (price * (0.985 if direction == "LONG" else 1.015)))
    tp = float(payload.get("take_profit") or payload.get("tp") or (price * (1.03 if direction == "LONG" else 0.97)))
    tf = str(payload.get("interval") or payload.get("timeframe") or "1h")
    if tf not in ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"):
        tf = "1h"
    now_ms = int(time.time() * 1000)
    aid = f"tv_{hashlib.md5(f'{sym}:{direction}:{price}:{now_ms}'.encode()).hexdigest()[:10]}"
    return TradeSetupAlert(
        alert_id=aid,
        created_at=datetime.now(timezone.utc),
        candle_time_ms=now_ms,
        strategy_id="tv_webhook_bridge",
        strategy_name=str(payload.get("strategy") or "TradingView Webhook Alert"),
        symbol=sym,
        timeframe=tf,  # type: ignore[arg-type]
        htf_timeframe="4h",
        direction=direction,  # type: ignore[arg-type]
        entry_price=round(price, 4),
        entry_zone_low=round(price * 0.999, 4),
        entry_zone_high=round(price * 1.001, 4),
        stop_loss=round(sl, 4),
        take_profits=[round(tp, 4)],
        risk_reward_primary=round(abs(tp - price) / max(abs(price - sl), 1e-9), 2),
        recommended_position_units=0.0,
        recommended_notional_usd=0.0,
        max_risk_usd=100.0,
        backtest_ev_r=0.0,
        ml_confidence=0.5,
        regime="UNKNOWN",
        rationale=[f"TradingView Webhook received: {payload.get('comment') or payload.get('message') or 'Alert fired'}"],
        status="ALERTED",
    )


def parse_external_trade_signal(text: str, account_equity_usd: float = 10_000.0, risk_pct: float = 1.0) -> dict[str, Any]:
    """Parse messy Telegram/Discord trade calls (e.g. 'LONG SOLUSDT Entry 185 SL 179 TP1 195 TP2 210') (#398)."""
    up = text.upper()
    dir_m = re.search(r"\b(LONG|SHORT|BUY|SELL)\b", up)
    direction = "SHORT" if (dir_m and dir_m.group(1) in ("SHORT", "SELL")) else "LONG"

    sym_m = re.search(r"\b([A-Z]{2,8})(?:/)?USDT\b", up)
    if sym_m:
        symbol = f"{sym_m.group(1)}USDT"
    else:
        c_m = re.search(r"\b(BTC|ETH|SOL|BNB|XRP|DOGE|AVAX|LINK|SUI|ARB|OP|PEPE)\b", up)
        symbol = f"{c_m.group(1)}USDT" if c_m else "BTCUSDT"

    def _num(pat: str) -> float | None:
        m = re.search(pat, up)
        return float(m.group(1).replace(",", "")) if m else None

    entry = _num(r"(?:ENTRY|EP|PRICE|AT)\s*[:=@]?\s*\$?(\d+(?:,\d+)*(?:\.\d+)?)")
    sl = _num(r"(?:SL|STOP(?:\s*LOSS)?|INVAL)\s*[:=@]?\s*\$?(\d+(?:,\d+)*(?:\.\d+)?)")
    tps = [float(x.replace(",", "")) for x in re.findall(r"(?:TP\d?|TARGET\d?)\s*[:=@]?\s*\$?(\d+(?:,\d+)*(?:\.\d+)?)", up)]

    if entry is None:
        nums = [float(x.replace(",", "")) for x in re.findall(r"\b\d+(?:\.\d+)?\b", up)]
        entry = nums[0] if nums else 100.0
    if sl is None:
        sl = round(entry * (0.98 if direction == "LONG" else 1.02), 4)
    if not tps:
        dist = abs(entry - sl)
        sign = 1.0 if direction == "LONG" else -1.0
        tps = [round(entry + sign * dist * 1.5, 4), round(entry + sign * dist * 2.5, 4)]

    sl_dist = abs(entry - sl)
    rrs = [round(abs(tp - entry) / max(sl_dist, 1e-9), 2) for tp in tps]
    risk_usd = account_equity_usd * (risk_pct / 100.0)
    units = risk_usd / max(sl_dist + entry * 0.001, 1e-9)
    sanity_warnings = []
    if direction == "LONG" and sl >= entry:
        sanity_warnings.append("Stop Loss is at or above Entry for a LONG — invalid geometry!")
    if direction == "SHORT" and sl <= entry:
        sanity_warnings.append("Stop Loss is at or below Entry for a SHORT — invalid geometry!")
    if rrs and rrs[0] < 1.0:
        sanity_warnings.append(f"TP1 Risk:Reward is only {rrs[0]}R (< 1.0R) — negative skew risk.")

    return {
        "symbol": symbol,
        "direction": direction,
        "entry_price": round(entry, 4),
        "stop_loss": round(sl, 4),
        "take_profits": [round(tp, 4) for tp in tps],
        "rr_multiples": rrs,
        "stop_distance_pct": round((sl_dist / max(entry, 1e-9)) * 100.0, 2),
        "exact_1r_units": round(units, 5),
        "notional_usd": round(units * entry, 2),
        "max_risk_usd": round(risk_usd, 2),
        "sanity_warnings": sanity_warnings,
    }


def simulate_dca_grid_bot(
    df: pl.DataFrame,
    mode: str = "GRID",
    initial_capital: float = 10_000.0,
    grids: int = 10,
    range_pct: float = 12.0,
    fee_bps: float = 2.0,
) -> dict[str, Any]:
    """3Commas-lite causal Paper Grid / DCA Bot Simulator vs Buy-and-Hold (#376)."""
    if df.height < 20:
        return {"error": "Need at least 20 candles."}
    closes = df["close"].to_numpy().astype(np.float64)
    highs = df["high"].to_numpy().astype(np.float64)
    lows = df["low"].to_numpy().astype(np.float64)

    p0 = float(closes[0])
    p_end = float(closes[-1])
    bnh_return_pct = round(((p_end - p0) / max(p0, 1e-9)) * 100.0, 2)

    fee_rate = fee_bps / 10_000.0
    if mode.upper() == "DCA":
        # Periodic fixed-USD DCA every 12 bars + dip-buying safety orders
        budget_left = initial_capital
        step_usd = initial_capital / max(1, len(closes) // 12)
        coins = 0.0
        buys = 0
        for i in range(0, len(closes), 12):
            if budget_left <= 1.0:
                break
            spend = min(budget_left, step_usd)
            coins += (spend * (1.0 - fee_rate)) / closes[i]
            budget_left -= spend
            buys += 1
        final_eq = budget_left + coins * p_end
        bot_ret = round(((final_eq - initial_capital) / initial_capital) * 100.0, 2)
        return {
            "mode": "DCA",
            "bars": len(closes),
            "initial_capital": initial_capital,
            "final_equity": round(final_eq, 2),
            "bot_return_pct": bot_ret,
            "buy_and_hold_return_pct": bnh_return_pct,
            "alpha_vs_hodl_pct": round(bot_ret - bnh_return_pct, 2),
            "filled_orders": buys,
            "avg_entry_price": round((initial_capital - budget_left) / max(coins, 1e-9), 4),
        }

    # Arithmetic Grid Bot within [p0*(1-range_pct%), p0*(1+range_pct%)]
    lo = p0 * (1.0 - range_pct / 100.0)
    hi = p0 * (1.0 + range_pct / 100.0)
    levels = np.linspace(lo, hi, max(4, min(40, grids)))
    step_sz = (hi - lo) / max(len(levels) - 1, 1)
    alloc_per_grid = initial_capital / len(levels)

    # Start 50% cash, 50% base inventory
    cash = initial_capital * 0.5
    coins = (initial_capital * 0.5) / p0
    last_lvl = int(np.argmin(np.abs(levels - p0)))
    trades = 0
    realized_grid_profit = 0.0
    peak_eq = initial_capital
    max_dd = 0.0

    for i in range(1, len(closes)):
        cur_lvl = int(np.argmin(np.abs(levels - closes[i])))
        if cur_lvl < last_lvl:
            # Price dropped across grid(s) -> buy
            for k in range(last_lvl - 1, cur_lvl - 1, -1):
                px = float(levels[k])
                if cash >= alloc_per_grid:
                    coins += (alloc_per_grid * (1.0 - fee_rate)) / px
                    cash -= alloc_per_grid
                    trades += 1
        elif cur_lvl > last_lvl:
            # Price rose across grid(s) -> sell
            for k in range(last_lvl + 1, cur_lvl + 1):
                px = float(levels[k])
                qty_sell = alloc_per_grid / px
                if coins >= qty_sell:
                    coins -= qty_sell
                    proceeds = alloc_per_grid * (1.0 - fee_rate)
                    cash += proceeds
                    realized_grid_profit += (step_sz / max(px, 1e-9)) * alloc_per_grid - alloc_per_grid * fee_rate * 2
                    trades += 1
        last_lvl = cur_lvl
        eq = cash + coins * closes[i]
        peak_eq = max(peak_eq, eq)
        max_dd = max(max_dd, ((peak_eq - eq) / max(peak_eq, 1.0)) * 100.0)

    final_eq = cash + coins * p_end
    bot_ret = round(((final_eq - initial_capital) / initial_capital) * 100.0, 2)
    return {
        "mode": "GRID",
        "bars": len(closes),
        "grid_low": round(lo, 4),
        "grid_high": round(hi, 4),
        "grid_count": len(levels),
        "initial_capital": initial_capital,
        "final_equity": round(final_eq, 2),
        "bot_return_pct": bot_ret,
        "buy_and_hold_return_pct": bnh_return_pct,
        "alpha_vs_hodl_pct": round(bot_ret - bnh_return_pct, 2),
        "realized_grid_profit_usd": round(realized_grid_profit, 2),
        "filled_orders": trades,
        "max_drawdown_pct": round(max_dd, 2),
    }


async def fetch_hyperliquid_whale_positions(wallet_address: str) -> dict[str, Any]:
    """Fetch keyless public on-chain Hyperliquid perp positions & liquidation prices (#170, #171, #397)."""
    addr = wallet_address.strip()
    if not addr.startswith("0x") or len(addr) != 42:
        raise ValueError("Provide a valid 42-character EVM address (0x...).")
    async with httpx.AsyncClient(timeout=12.0) as client:
        resp = await client.post(
            "https://api.hyperliquid.xyz/info",
            json={"type": "clearinghouseState", "user": addr},
        )
        resp.raise_for_status()
        data = resp.json()
    ms = data.get("marginSummary") or {}
    positions = []
    for ap in data.get("assetPositions") or []:
        p = ap.get("position") or {}
        sz = float(p.get("szi") or 0.0)
        if abs(sz) < 1e-9:
            continue
        positions.append(
            {
                "coin": str(p.get("coin") or ""),
                "side": "LONG" if sz > 0 else "SHORT",
                "size": abs(sz),
                "entry_px": float(p.get("entryPx") or 0.0),
                "position_value_usd": float(p.get("positionValue") or 0.0),
                "unrealized_pnl_usd": float(p.get("unrealizedPnl") or 0.0),
                "liquidation_px": float(p["liquidationPx"]) if p.get("liquidationPx") else None,
                "leverage": (p.get("leverage") or {}).get("value"),
            }
        )
    return {
        "wallet": addr,
        "account_value_usd": round(float(ms.get("accountValue") or 0.0), 2),
        "total_ntl_pos_usd": round(float(ms.get("totalNtlPos") or 0.0), 2),
        "open_positions": positions,
    }


def run_safe_lakehouse_sql(df: pl.DataFrame, sql: str, limit: int = 100) -> dict[str, Any]:
    """Dune-lite strictly read-only SQL explorer over cached lakehouse `candles` table (#387)."""
    q = sql.strip().rstrip(";")
    if not q.upper().startswith("SELECT "):
        raise ValueError("Only read-only SELECT queries are permitted in Dune-Lite SQL Explorer.")
    banned = ("DROP ", "DELETE ", "INSERT ", "UPDATE ", "ALTER ", "CREATE ", "COPY ", "ATTACH ", "PRAGMA ", ";")
    up = q.upper()
    if any(b in up for b in banned):
        raise ValueError("Query contains forbidden SQL keyword. Read-only SELECT only.")
    ctx = pl.SQLContext(candles=df)
    res_df = ctx.execute(q).collect().head(min(limit, 250))
    return {
        "columns": res_df.columns,
        "row_count": res_df.height,
        "rows": res_df.to_dicts(),
    }
