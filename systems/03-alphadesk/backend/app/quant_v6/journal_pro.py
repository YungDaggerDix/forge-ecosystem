"""Wave 3 ExchangeSync & Journal Pro Engine (Roadmap #201, #202, #207, #215-#218, #223-#229, #234, #238, #271, #319, #377, #393, #394)."""

from __future__ import annotations

import base64
from collections import defaultdict, deque
import csv
from datetime import datetime, timezone
import hashlib
import hmac
import io
import time
from typing import Any

import httpx

from app.exchangesync.engine import _alert_from_fill
from packages.shared_schemas.alphadesk import TradeSetupAlert

MISTAKE_TAXONOMY: list[str] = [
    "FOMO_CHASING",
    "MOVED_STOP_LOSS",
    "EARLY_EXIT_FEAR",
    "REVENGE_OVERTRADE",
    "IGNORED_RED_NEWS",
    "OVERSIZED_POSITION",
    "COUNTER_HTF_TREND",
    "NONE_CLEAN_EXECUTION",
]

EMOTION_TAGS: list[str] = ["CALM_DISCIPLINED", "CONFIDENT", "ANXIOUS", "FRUSTRATED", "EUPHORIC", "FATIGUED"]


def reconstruct_round_trips(fills: list[dict[str, Any]], default_risk_usd: float = 100.0) -> list[TradeSetupAlert]:
    """Match raw BUY/SELL execution fills into FIFO round-trip closed trades (#207)."""
    open_lots: dict[str, deque[dict[str, Any]]] = defaultdict(deque)
    alerts: list[TradeSetupAlert] = []
    sorted_fills = sorted(fills, key=lambda x: int(x.get("ts_ms") or 0))

    for idx, f in enumerate(sorted_fills):
        sym = str(f.get("symbol") or "BTCUSDT").upper()
        side = str(f.get("side") or "BUY").upper()
        qty = abs(float(f.get("qty") or 0.0))
        px = float(f.get("price") or 0.0)
        fee = abs(float(f.get("fee") or 0.0))
        ts_ms = int(f.get("ts_ms") or int(time.time() * 1000))
        if qty <= 0 or px <= 0:
            continue

        dir_sign = 1 if side in ("BUY", "LONG", "B") else -1
        q = open_lots[sym]
        if not q or q[0]["sign"] == dir_sign:
            q.append({"sign": dir_sign, "qty": qty, "price": px, "fee": fee, "ts_ms": ts_ms})
            continue

        rem = qty
        realized_pnl = 0.0
        total_fee = fee
        entry_dir = "LONG" if q[0]["sign"] == 1 else "SHORT"
        entry_px_w = 0.0
        matched_qty = 0.0

        while rem > 1e-12 and q:
            lot = q[0]
            m = min(rem, lot["qty"])
            pnl_part = (px - lot["price"]) * m * lot["sign"]
            realized_pnl += pnl_part
            total_fee += lot["fee"] * (m / max(lot["qty"], 1e-9))
            entry_px_w += lot["price"] * m
            matched_qty += m
            lot["qty"] -= m
            rem -= m
            if lot["qty"] <= 1e-12:
                q.popleft()

        if matched_qty > 0:
            avg_entry = entry_px_w / matched_qty
            alerts.append(
                _alert_from_fill(
                    venue=str(f.get("venue") or "ROUNDTRIP"),
                    fill_id=f"rt_{idx}_{ts_ms}",
                    symbol=sym,
                    direction=entry_dir,
                    price=avg_entry,
                    realized_pnl_usd=realized_pnl,
                    fee_usd=total_fee,
                    ts_ms=ts_ms,
                    default_risk_usd=default_risk_usd,
                )
            )
        if rem > 1e-12:
            q.append({"sign": dir_sign, "qty": rem, "price": px, "fee": 0.0, "ts_ms": ts_ms})

    return alerts


async def sync_okx_readonly(
    api_key: str,
    api_secret: str,
    passphrase: str,
    default_risk_usd: float = 100.0,
) -> list[TradeSetupAlert]:
    """Read-only OKX v5 GET /api/v5/trade/fills sync — never stores keys or places orders (#201)."""
    if not api_key or not api_secret or not passphrase:
        raise ValueError("OKX read-only sync requires api_key, api_secret, and passphrase.")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    path = "/api/v5/trade/fills?instType=SWAP&limit=50"
    prehash = f"{ts}GET{path}"
    sig = base64.b64encode(hmac.new(api_secret.encode(), prehash.encode(), hashlib.sha256).digest()).decode()
    headers = {
        "OK-ACCESS-KEY": api_key,
        "OK-ACCESS-SIGN": sig,
        "OK-ACCESS-TIMESTAMP": ts,
        "OK-ACCESS-PASSPHRASE": passphrase,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"https://www.okx.com{path}", headers=headers)
        resp.raise_for_status()
        rows = resp.json().get("data") or []
    alerts: list[TradeSetupAlert] = []
    for row in rows:
        pnl = float(row.get("fillPnl") or 0.0)
        if abs(pnl) < 1e-6:
            continue
        inst = str(row.get("instId") or "BTC-USDT-SWAP").replace("-USDT-SWAP", "USDT").replace("-", "")
        alerts.append(
            _alert_from_fill(
                venue="OKX",
                fill_id=str(row.get("tradeId") or row.get("billId") or ""),
                symbol=inst,
                direction="LONG" if str(row.get("side", "")).lower() == "buy" else "SHORT",
                price=float(row.get("fillPx") or 0.0),
                realized_pnl_usd=pnl,
                fee_usd=abs(float(row.get("fee") or 0.0)),
                ts_ms=int(row.get("ts") or int(time.time() * 1000)),
                default_risk_usd=default_risk_usd,
            )
        )
    return alerts


async def sync_bitget_readonly(
    api_key: str,
    api_secret: str,
    passphrase: str,
    default_risk_usd: float = 100.0,
) -> list[TradeSetupAlert]:
    """Read-only Bitget v2 Mix fills sync — never stores keys or places orders (#202)."""
    if not api_key or not api_secret or not passphrase:
        raise ValueError("Bitget read-only sync requires api_key, api_secret, and passphrase.")
    ts = str(int(time.time() * 1000))
    path = "/api/v2/mix/order/fills?productType=USDT-FUTURES&limit=50"
    prehash = f"{ts}GET{path}"
    sig = base64.b64encode(hmac.new(api_secret.encode(), prehash.encode(), hashlib.sha256).digest()).decode()
    headers = {
        "ACCESS-KEY": api_key,
        "ACCESS-SIGN": sig,
        "ACCESS-TIMESTAMP": ts,
        "ACCESS-PASSPHRASE": passphrase,
        "locale": "en-US",
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"https://api.bitget.com{path}", headers=headers)
        resp.raise_for_status()
        rows = (resp.json().get("data") or {}).get("fillList") or []
    alerts: list[TradeSetupAlert] = []
    for row in rows:
        pnl = float(row.get("profit") or 0.0)
        if abs(pnl) < 1e-6:
            continue
        alerts.append(
            _alert_from_fill(
                venue="BITGET",
                fill_id=str(row.get("tradeId") or ""),
                symbol=str(row.get("symbol") or "BTCUSDT"),
                direction="LONG" if str(row.get("side", "")).lower() == "buy" else "SHORT",
                price=float(row.get("price") or 0.0),
                realized_pnl_usd=pnl,
                fee_usd=abs(float(row.get("feeDetail", [{}])[0].get("totalFee", 0.0))) if isinstance(row.get("feeDetail"), list) and row.get("feeDetail") else 0.0,
                ts_ms=int(row.get("cTime") or int(time.time() * 1000)),
                default_risk_usd=default_risk_usd,
            )
        )
    return alerts


def parse_tradezella_or_tradervue_csv(csv_text: str, default_risk_usd: float = 100.0) -> list[TradeSetupAlert]:
    """Import TradeZella / Tradervue exported journal CSVs directly into AlphaDesk (#238)."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    alerts: list[TradeSetupAlert] = []
    now_ms = int(time.time() * 1000)
    for idx, row in enumerate(reader):
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
        sym = norm.get("symbol") or norm.get("ticker") or norm.get("instrument") or "BTCUSDT"
        side = norm.get("side") or norm.get("direction") or norm.get("type") or "LONG"
        px = float((norm.get("entry price") or norm.get("avg entry") or norm.get("price") or "1").replace("$", "").replace(",", "") or 1.0)
        pnl = float((norm.get("net p&l") or norm.get("net pnl") or norm.get("pnl") or norm.get("return $") or "0").replace("$", "").replace(",", "") or 0.0)
        fee = float((norm.get("commissions") or norm.get("fees") or norm.get("fee") or "0").replace("$", "").replace(",", "") or 0.0)
        dt_str = norm.get("close date") or norm.get("exit time") or norm.get("date") or ""
        ts_ms = now_ms - idx * 3_600_000
        if dt_str:
            try:
                dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                ts_ms = int(dt.timestamp() * 1000)
            except Exception:
                pass
        alerts.append(
            _alert_from_fill(
                venue="TRADEZELLA_IMPORT",
                fill_id=f"tz_{idx}_{sym}_{ts_ms}",
                symbol=sym,
                direction=side,
                price=max(px, 0.0001),
                realized_pnl_usd=pnl,
                fee_usd=fee,
                ts_ms=ts_ms,
                default_risk_usd=default_risk_usd,
            )
        )
    return alerts


def export_sars_fifo_tax_csv(
    alerts: list[TradeSetupAlert],
    usd_to_zar: float = 18.65,
    tax_year_label: str = "2026/2027 (SA SARS 1 Mar – 28 Feb)",
) -> dict[str, Any]:
    """Generate South Africa SARS-friendly FIFO Capital Gains / Crypto Trading CSV export in ZAR (#225, #226, #271)."""
    closed = [a for a in alerts if a.status in ("CLOSED_WIN", "CLOSED_LOSS", "CLOSED_BE")]
    closed.sort(key=lambda a: a.candle_time_ms)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "Tax_Year", "Date_UTC", "Date_SAST_UTC+2", "Asset_Pair", "Direction",
        "Entry_Price_USD", "Exit_Price_USD", "Realized_R", "Realized_PnL_USD",
        "FX_Rate_USDZAR", "Realized_PnL_ZAR", "SARS_Category", "Alert_ID",
    ])
    total_usd = 0.0
    total_zar = 0.0
    for a in closed:
        r_val = float(a.actual_r if a.actual_r is not None else 0.0)
        pnl_usd = round(r_val * float(a.max_risk_usd or 100.0), 2)
        pnl_zar = round(pnl_usd * usd_to_zar, 2)
        total_usd += pnl_usd
        total_zar += pnl_zar
        dt_utc = datetime.fromtimestamp(a.candle_time_ms / 1000.0, tz=timezone.utc)
        dt_sast = datetime.fromtimestamp((a.candle_time_ms / 1000.0) + 7200, tz=timezone.utc)
        w.writerow([
            tax_year_label,
            dt_utc.strftime("%Y-%m-%d %H:%M:%S"),
            dt_sast.strftime("%Y-%m-%d %H:%M:%S"),
            a.symbol,
            a.direction,
            a.entry_price,
            a.actual_exit_price or a.entry_price,
            round(r_val, 3),
            pnl_usd,
            usd_to_zar,
            pnl_zar,
            "Crypto Derivatives Realized Gain/Loss (FIFO)",
            a.alert_id,
        ])
    return {
        "tax_year": tax_year_label,
        "usd_to_zar": usd_to_zar,
        "closed_trades": len(closed),
        "net_pnl_usd": round(total_usd, 2),
        "net_pnl_zar": round(total_zar, 2),
        "csv": buf.getvalue(),
        "disclaimer": "Informational FIFO summary for South Africa SARS review — verify with a registered SA tax practitioner.",
    }


def evaluate_prop_firm_challenge(
    alerts: list[TradeSetupAlert],
    account_size_usd: float = 100_000.0,
    profit_target_pct: float = 8.0,
    daily_loss_limit_pct: float = 5.0,
    max_total_loss_pct: float = 10.0,
    min_trading_days: int = 4,
    risk_per_r_pct: float = 1.0,
) -> dict[str, Any]:
    """Prop-Firm Challenge Tracker (FTMO / FundedNext / MyFundedFX rules) (#227, #394)."""
    closed = [a for a in alerts if a.status in ("CLOSED_WIN", "CLOSED_LOSS", "CLOSED_BE")]
    closed.sort(key=lambda a: a.candle_time_ms)

    eq = account_size_usd
    peak = account_size_usd
    max_dd_pct = 0.0
    worst_daily_pct = 0.0
    daily_pnl: dict[str, float] = defaultdict(float)

    for a in closed:
        r_val = float(a.actual_r if a.actual_r is not None else 0.0)
        pnl_usd = r_val * (account_size_usd * (risk_per_r_pct / 100.0))
        eq += pnl_usd
        peak = max(peak, eq)
        dd_pct = ((account_size_usd - eq) / account_size_usd) * 100.0
        max_dd_pct = max(max_dd_pct, max(0.0, dd_pct))
        day_key = datetime.fromtimestamp(a.candle_time_ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")
        daily_pnl[day_key] += pnl_usd

    for dp in daily_pnl.values():
        if dp < 0:
            worst_daily_pct = max(worst_daily_pct, (abs(dp) / account_size_usd) * 100.0)

    net_pct = round(((eq - account_size_usd) / account_size_usd) * 100.0, 2)
    days_traded = len(daily_pnl)
    daily_breached = worst_daily_pct >= daily_loss_limit_pct
    max_breached = max_dd_pct >= max_total_loss_pct
    passed = (not daily_breached) and (not max_breached) and (net_pct >= profit_target_pct) and (days_traded >= min_trading_days)

    status = "FAILED_BREACH" if (daily_breached or max_breached) else ("PASSED_FUNDED" if passed else "IN_PROGRESS")
    return {
        "status": status,
        "account_size_usd": account_size_usd,
        "current_equity_usd": round(eq, 2),
        "net_return_pct": net_pct,
        "profit_target_pct": profit_target_pct,
        "progress_to_target_pct": round(max(0.0, min(100.0, (net_pct / max(profit_target_pct, 0.1)) * 100.0)), 1),
        "worst_daily_loss_pct": round(worst_daily_pct, 2),
        "daily_loss_limit_pct": daily_loss_limit_pct,
        "daily_loss_breached": daily_breached,
        "max_drawdown_pct": round(max_dd_pct, 2),
        "max_total_loss_pct": max_total_loss_pct,
        "max_loss_breached": max_breached,
        "trading_days_completed": days_traded,
        "min_trading_days": min_trading_days,
        "remaining_buffer_usd": round(max(0.0, eq - account_size_usd * (1.0 - max_total_loss_pct / 100.0)), 2),
    }


def build_weekly_review_and_track_record(
    alerts: list[TradeSetupAlert],
    monthly_goal_r: float = 12.0,
) -> dict[str, Any]:
    """Weekly Auto-Review, Monthly R Goal Tracker, Psychology/Mistake Audit & Myfxbook-style Track Record (#215-#218, #229, #234, #377, #393)."""
    closed = [a for a in alerts if a.status in ("CLOSED_WIN", "CLOSED_LOSS", "CLOSED_BE")]
    total_r = round(sum(float(a.actual_r or 0.0) for a in closed), 2)
    wins = sum(1 for a in closed if (a.actual_r or 0.0) > 0)
    wr = round((wins / max(len(closed), 1)) * 100.0, 1) if closed else 0.0

    # Parse mistake & emotion tags embedded in user_notes (e.g. "[MISTAKE:FOMO_CHASING] [EMO:ANXIOUS]")
    mistakes: dict[str, int] = defaultdict(int)
    emotions: dict[str, list[float]] = defaultdict(list)
    for a in closed:
        notes = (a.user_notes or "").upper()
        matched_m = False
        for m in MISTAKE_TAXONOMY:
            if m in notes:
                mistakes[m] += 1
                matched_m = True
        if not matched_m:
            mistakes["NONE_CLEAN_EXECUTION"] += 1
        matched_e = False
        for e in EMOTION_TAGS:
            if e in notes:
                emotions[e].append(float(a.actual_r or 0.0))
                matched_e = True
        if not matched_e:
            emotions["CALM_DISCIPLINED"].append(float(a.actual_r or 0.0))

    clean_pct = round((mistakes["NONE_CLEAN_EXECUTION"] / max(len(closed), 1)) * 100.0, 1) if closed else 100.0
    emotion_stats = [
        {"emotion": k, "trades": len(v), "avg_r": round(sum(v) / max(len(v), 1), 2)}
        for k, v in sorted(emotions.items(), key=lambda kv: sum(kv[1]), reverse=True)
    ]

    # Public verified track-record fingerprint (Myfxbook-lite SHA-256 integrity hash)
    fingerprint_raw = "|".join(f"{a.alert_id}:{a.symbol}:{a.actual_r}" for a in closed)
    verify_hash = hashlib.sha256(fingerprint_raw.encode()).hexdigest()[:16].upper()

    md = (
        f"# AlphaDesk Verified Track Record & Weekly Review (`#{verify_hash}`)\n"
        f"- **Closed Trades**: `{len(closed)}` | **Win Rate**: `{wr}%` | **Net Expectancy**: `{total_r:+.2f}R`\n"
        f"- **Monthly R Goal Progress**: `{total_r:+.2f}R / {monthly_goal_r:.1f}R` (`{round(max(0.0, min(100.0, (total_r / max(monthly_goal_r, 0.1)) * 100.0)), 1)}%`)\n"
        f"- **Rule Adherence (Clean Executions)**: `{clean_pct}%`\n"
        f"- **Integrity Hash**: `SHA256:{verify_hash}` (Non-custodial read-only audit)\n"
    )
    return {
        "closed_trades": len(closed),
        "win_rate_pct": wr,
        "total_r": total_r,
        "monthly_goal_r": monthly_goal_r,
        "goal_progress_pct": round(max(0.0, min(100.0, (total_r / max(monthly_goal_r, 0.1)) * 100.0)), 1),
        "rule_adherence_pct": clean_pct,
        "mistake_breakdown": dict(mistakes),
        "emotion_performance": emotion_stats,
        "verified_track_record_hash": verify_hash,
        "weekly_review_markdown": md,
    }
