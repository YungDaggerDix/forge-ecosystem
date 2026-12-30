"""M4 EdgeStats — TradeZella-class performance analytics for backtests and the live journal.

Calendar PnL heatmap, MAE/MFE (in R, from candles between entry and exit), session & weekday expectancy,
streaks, tilt guard and a shareable tear-sheet. Pure functions over plain dict trades.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import numpy as np
import polars as pl

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def session_for_hour(hour_utc: int) -> str:
    """Dominant session by entry hour (UTC). Overlap hours attributed to the later-opening session."""
    if 12 <= hour_utc < 21:
        return "NEW_YORK"
    if 7 <= hour_utc < 12:
        return "LONDON"
    if 0 <= hour_utc < 7:
        return "ASIA"
    return "LATE_US"


def _bucket_stats(rs: list[float]) -> dict[str, Any]:
    if not rs:
        return {"n": 0, "expectancy_r": 0.0, "win_rate_pct": 0.0, "total_r": 0.0}
    arr = np.array(rs, dtype=float)
    return {
        "n": int(arr.size),
        "expectancy_r": round(float(arr.mean()), 3),
        "win_rate_pct": round(float((arr > 0).mean() * 100.0), 1),
        "total_r": round(float(arr.sum()), 3),
    }


def compute_mae_mfe(trade: dict[str, Any], candles: pl.DataFrame) -> tuple[float | None, float | None]:
    """Max adverse / favourable excursion in R using bars whose open time ∈ [entry, exit]."""
    entry = float(trade["entry_price"])
    stop = float(trade["stop_loss"])
    risk = abs(entry - stop)
    if risk <= 0 or candles.height == 0:
        return None, None
    win = candles.filter((pl.col("timestamp") >= int(trade["entry_time_ms"])) & (pl.col("timestamp") <= int(trade["exit_time_ms"])))
    if win.height == 0:
        return None, None
    hi = float(win["high"].max())
    lo = float(win["low"].min())
    if trade["direction"] == "LONG":
        mae, mfe = (entry - lo) / risk, (hi - entry) / risk
    else:
        mae, mfe = (hi - entry) / risk, (entry - lo) / risk
    return round(max(0.0, mae), 3), round(max(0.0, mfe), 3)


def tilt_guard(trades_sorted: list[dict[str, Any]], max_consec_losses: int = 3, daily_loss_limit_r: float = -3.0) -> dict[str, Any]:
    """Flag days/sequences where a discretionary trader should stop (revenge-trading guard)."""
    events: list[dict[str, Any]] = []
    streak = 0
    day_r: dict[str, float] = defaultdict(float)
    for tr in trades_sorted:
        d = datetime.fromtimestamp(tr["exit_time_ms"] / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
        day_r[d] += tr["r"]
        streak = streak + 1 if tr["r"] < 0 else 0
        if streak == max_consec_losses:
            events.append({"date": d, "reason": f"{max_consec_losses} consecutive losses", "trade_index": tr.get("trade_index")})
        if day_r[d] <= daily_loss_limit_r and not any(e["date"] == d and "daily" in e["reason"] for e in events):
            events.append({"date": d, "reason": f"daily loss limit {daily_loss_limit_r}R breached", "trade_index": tr.get("trade_index")})
    last = trades_sorted[-1] if trades_sorted else None
    active = bool(last) and (streak >= max_consec_losses)
    return {
        "events": events,
        "active_now": active,
        "rule": f"Stop after {max_consec_losses} straight losses or {daily_loss_limit_r}R on the day",
    }


def compute_edgestats(trades: list[dict[str, Any]], candles: pl.DataFrame | None = None) -> dict[str, Any]:
    """trades: dicts with direction, entry_time_ms, exit_time_ms, entry_price, stop_loss, net_r (or r)."""
    norm = []
    for tr in trades:
        r = tr.get("net_r", tr.get("r"))
        if r is None or tr.get("entry_time_ms") is None:
            continue
        x = dict(tr)
        x["r"] = float(r)
        x["exit_time_ms"] = int(tr.get("exit_time_ms") or tr["entry_time_ms"])
        norm.append(x)
    norm.sort(key=lambda z: z["exit_time_ms"])
    if not norm:
        return {"total_trades": 0, "calendar": [], "by_session": {}, "by_weekday": {}, "by_hour": {}, "mae_mfe": [], "tilt_guard": tilt_guard([]), "tear_sheet": {}}

    cal: dict[str, list[float]] = defaultdict(list)
    sess: dict[str, list[float]] = defaultdict(list)
    wk: dict[str, list[float]] = defaultdict(list)
    hr: dict[int, list[float]] = defaultdict(list)
    dirs: dict[str, list[float]] = defaultdict(list)
    for tr in norm:
        ent = datetime.fromtimestamp(tr["entry_time_ms"] / 1000, tz=timezone.utc)
        ex = datetime.fromtimestamp(tr["exit_time_ms"] / 1000, tz=timezone.utc)
        cal[ex.strftime("%Y-%m-%d")].append(tr["r"])
        sess[session_for_hour(ent.hour)].append(tr["r"])
        wk[WEEKDAYS[ent.weekday()]].append(tr["r"])
        hr[ent.hour].append(tr["r"])
        dirs[str(tr.get("direction", "LONG"))].append(tr["r"])

    calendar = [{"date": d, "r": round(sum(v), 3), "trades": len(v)} for d, v in sorted(cal.items())]

    mae_mfe = []
    if candles is not None and candles.height > 0:
        for tr in norm:
            if tr.get("stop_loss") is None or tr.get("entry_price") is None:
                continue
            mae, mfe = compute_mae_mfe(tr, candles)
            if mae is None:
                continue
            mae_mfe.append({"trade_index": tr.get("trade_index"), "r": round(tr["r"], 3), "mae_r": mae, "mfe_r": mfe, "direction": tr.get("direction")})

    rs = np.array([tr["r"] for tr in norm])
    equity = np.cumsum(rs)
    peak = np.maximum.accumulate(equity)
    max_dd_r = float((peak - equity).max()) if equity.size else 0.0
    wins, losses = rs[rs > 0], rs[rs < 0]
    pf_r = float(wins.sum() / abs(losses.sum())) if losses.size and losses.sum() != 0 else (float("inf") if wins.size else 0.0)
    if all("net_pnl_usd" in tr and tr["net_pnl_usd"] is not None for tr in norm):
        usd = np.array([float(tr["net_pnl_usd"]) for tr in norm])
        u_w, u_l = usd[usd > 0], usd[usd < 0]
        pf = float(u_w.sum() / abs(u_l.sum())) if u_l.size and u_l.sum() != 0 else (float("inf") if u_w.size else 0.0)
    else:
        pf = pf_r
    best_day = max(calendar, key=lambda d: d["r"])
    worst_day = min(calendar, key=lambda d: d["r"])
    by_session = {k: _bucket_stats(v) for k, v in sess.items()}
    best_session = max(by_session.items(), key=lambda kv: kv[1]["expectancy_r"])[0]

    insights: list[str] = []
    if mae_mfe:
        winners_mae = [m["mae_r"] for m in mae_mfe if m["r"] > 0]
        losers_mfe = [m["mfe_r"] for m in mae_mfe if m["r"] < 0]
        if winners_mae:
            insights.append(f"Winners endured a median {np.median(winners_mae):.2f}R heat — stops tighter than that would cut good trades.")
        if losers_mfe and np.median(losers_mfe) >= 1.0:
            insights.append(f"Losers were a median {np.median(losers_mfe):.2f}R in profit first — consider a breakeven move at 1R.")
    worst_sess = min(by_session.items(), key=lambda kv: kv[1]["expectancy_r"])
    if worst_sess[1]["expectancy_r"] < 0 and worst_sess[1]["n"] >= 5:
        insights.append(f"{worst_sess[0]} session is negative ({worst_sess[1]['expectancy_r']:+.2f}R over {worst_sess[1]['n']}) — filter it out.")

    return {
        "total_trades": len(norm),
        "calendar": calendar,
        "by_session": by_session,
        "by_weekday": {k: _bucket_stats(wk[k]) for k in WEEKDAYS if k in wk},
        "by_hour": {str(k): _bucket_stats(v) for k, v in sorted(hr.items())},
        "by_direction": {k: _bucket_stats(v) for k, v in dirs.items()},
        "mae_mfe": mae_mfe,
        "tilt_guard": tilt_guard(norm),
        "insights": insights,
        "tear_sheet": {
            "expectancy_r": round(float(rs.mean()), 3),
            "win_rate_pct": round(float((rs > 0).mean() * 100), 1),
            "profit_factor": round(pf, 2) if np.isfinite(pf) else None,
            "total_r": round(float(rs.sum()), 2),
            "max_drawdown_r": round(max_dd_r, 2),
            "best_day": best_day,
            "worst_day": worst_day,
            "best_session": best_session,
            "trading_days": len(calendar),
            "green_days_pct": round(sum(1 for d in calendar if d["r"] > 0) / len(calendar) * 100, 1),
        },
    }


def tear_sheet_markdown(title: str, stats: dict[str, Any]) -> str:
    ts = stats.get("tear_sheet", {})
    if not ts:
        return f"# {title}\n\nNo trades yet."
    lines = [
        f"# {title} — EdgeStats Tear-Sheet",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| Trades | {stats['total_trades']} |",
        f"| Expectancy | {ts['expectancy_r']:+.3f}R |",
        f"| Win rate | {ts['win_rate_pct']}% |",
        f"| Profit factor | {ts['profit_factor']} |",
        f"| Total | {ts['total_r']:+.2f}R |",
        f"| Max drawdown | {ts['max_drawdown_r']}R |",
        f"| Green days | {ts['green_days_pct']}% of {ts['trading_days']} |",
        f"| Best session | {ts['best_session']} |",
        "",
        "_Educational analytics only — not financial advice. Past performance does not guarantee future results._",
    ]
    return "\n".join(lines)
