"""Trade Accountability Journal & Shadow-Outcome Execution Leakage Analytics.

Tracks TAKEN, MISSED_TRADE, and DIDNT_TAKE setups and simulates their shadow outcome
against real post-alert candles to isolate strategy edge vs. execution discipline.
"""

from __future__ import annotations

from typing import Any

import polars as pl

from app.data.lakehouse import ParquetLakehouse
from app.journal.store import AlphaDeskStore
from packages.shared_schemas.alphadesk import (
    ExecutionLeakageReport,
    JournalUpdateRequest,
    TradeSetupAlert,
)


def evaluate_shadow_outcome_on_bars(alert: TradeSetupAlert, future_df: pl.DataFrame) -> tuple[float | None, str]:
    """Simulate exact shadow R-multiple outcome for an alerted trade on subsequent candles.

    Conservative ordering: checks Stop Loss BEFORE Take Profit on every bar.
    """
    if future_df.height == 0:
        return None, "OPEN"

    entry = alert.entry_price
    sl = alert.stop_loss
    risk = abs(entry - sl)
    if risk <= 1e-9:
        return 0.0, "EXPIRED"

    tps = alert.take_profits or [entry + 1.5 * risk if alert.direction == "LONG" else entry - 1.5 * risk]
    weights = [0.4, 0.35, 0.25] if len(tps) == 3 else ([0.5, 0.5] if len(tps) == 2 else [1.0])
    hit_flags = [False] * len(tps)
    remaining = 1.0
    realized_r = 0.0
    active_sl = sl
    be_moved = False
    highest_tp_hit = 0

    highs = future_df["high"].to_numpy()
    lows = future_df["low"].to_numpy()

    for i in range(len(highs)):
        bh = float(highs[i])
        bl = float(lows[i])

        sl_hit = (bl <= active_sl) if alert.direction == "LONG" else (bh >= active_sl)
        if sl_hit:
            r_rem = (active_sl - entry) / risk if alert.direction == "LONG" else (entry - active_sl) / risk
            realized_r += remaining * r_rem
            remaining = 0.0
            status = f"HIT_TP{highest_tp_hit}" if highest_tp_hit > 0 else "HIT_SL"
            return round(realized_r, 3), status

        for idx, tp in enumerate(tps):
            if hit_flags[idx]:
                continue
            tp_hit = (bh >= tp) if alert.direction == "LONG" else (bl <= tp)
            if tp_hit:
                hit_flags[idx] = True
                highest_tp_hit = idx + 1
                w = min(weights[idx], remaining)
                r_tp = (tp - entry) / risk if alert.direction == "LONG" else (entry - tp) / risk
                realized_r += w * r_tp
                remaining = max(0.0, remaining - w)

        # Move shadow SL to breakeven once +1.0R reached
        if not be_moved:
            be_lvl = entry + risk if alert.direction == "LONG" else entry - risk
            if (alert.direction == "LONG" and bh >= be_lvl) or (alert.direction == "SHORT" and bl <= be_lvl):
                active_sl = entry
                be_moved = True

        if remaining <= 1e-6:
            return round(realized_r, 3), f"HIT_TP{min(highest_tp_hit, 3)}"

    # Still open: mark unrealized shadow R at latest close
    last_close = float(future_df["close"][-1])
    unr = (last_close - entry) / risk if alert.direction == "LONG" else (entry - last_close) / risk
    return round(realized_r + remaining * unr, 3), "OPEN"


class JournalService:
    """Manages trade lifecycle updates, shadow outcome resolution, and execution leakage metrics."""

    def __init__(self, store: AlphaDeskStore, lakehouse: ParquetLakehouse) -> None:
        self.store = store
        self.lakehouse = lakehouse

    def update_alert_journal(self, alert_id: str, update: JournalUpdateRequest) -> TradeSetupAlert:
        alert = self.store.get_alert(alert_id)
        if alert is None:
            raise KeyError(f"Alert {alert_id} not found")

        alert.status = update.status
        alert.skip_reason = update.skip_reason
        if update.user_notes:
            alert.user_notes = update.user_notes
        if update.actual_entry_price is not None:
            alert.actual_entry_price = update.actual_entry_price
        if update.actual_exit_price is not None:
            alert.actual_exit_price = update.actual_exit_price

        # Compute actual_r automatically if actual entry/exit provided and actual_r omitted
        if update.actual_r is not None:
            alert.actual_r = round(update.actual_r, 3)
        elif alert.actual_entry_price is not None and alert.actual_exit_price is not None:
            risk = abs(alert.entry_price - alert.stop_loss)
            if risk > 1e-9:
                diff = (
                    alert.actual_exit_price - alert.actual_entry_price
                    if alert.direction == "LONG"
                    else alert.actual_entry_price - alert.actual_exit_price
                )
                alert.actual_r = round(diff / risk, 3)

        return self.store.save_alert(alert)

    async def refresh_shadow_outcomes(self, limit: int = 60) -> list[TradeSetupAlert]:
        """Resolve post-alert shadow outcomes for every alert using live/cached Parquet candles."""
        alerts = self.store.list_alerts(limit=limit)
        by_sym_tf: dict[tuple[str, str], list[TradeSetupAlert]] = {}
        for a in alerts:
            by_sym_tf.setdefault((a.symbol, a.timeframe), []).append(a)

        updated: list[TradeSetupAlert] = []
        for (sym, tf), group in by_sym_tf.items():
            df, _ = await self.lakehouse.ensure_ohlcv(sym, tf, days=30, refresh_tail=True)
            if df.height == 0:
                updated.extend(group)
                continue
            for alert in group:
                future = df.filter(pl.col("timestamp") > alert.candle_time_ms)
                shadow_r, shadow_status = evaluate_shadow_outcome_on_bars(alert, future)
                if shadow_r is not None:
                    alert.shadow_outcome_r = shadow_r
                    alert.shadow_status = shadow_status  # type: ignore[assignment]
                    self.store.save_alert(alert)
                updated.append(alert)

        updated.sort(key=lambda x: x.candle_time_ms, reverse=True)
        return updated

    def compute_leakage_report(self) -> ExecutionLeakageReport:
        """Compare theoretical system R vs. actual executed R, isolating missed-trade leakage."""
        alerts = list(reversed(self.store.list_alerts(limit=250)))  # chronological order
        taken_statuses = {"TAKEN", "CLOSED_WIN", "CLOSED_LOSS", "CLOSED_BE"}

        taken_count = 0
        missed_count = 0
        didnt_take_count = 0
        invalidated_count = 0

        theo_cum_r = 0.0
        exec_cum_r = 0.0
        missed_opp_r = 0.0
        discretionary_skip_delta_r = 0.0

        skip_breakdown: dict[str, dict[str, float | int]] = {}
        equity_comparison: list[dict[str, Any]] = []

        for a in alerts:
            shadow_r = float(a.shadow_outcome_r) if a.shadow_outcome_r is not None else 0.0
            real_r = float(a.actual_r) if a.actual_r is not None else shadow_r

            if a.status == "INVALIDATED":
                invalidated_count += 1
                continue

            theo_cum_r += shadow_r

            if a.status in taken_statuses:
                taken_count += 1
                exec_cum_r += real_r
            elif a.status == "MISSED_TRADE":
                missed_count += 1
                missed_opp_r += shadow_r
            elif a.status == "DIDNT_TAKE":
                didnt_take_count += 1
                # Positive shadow_r skipped means missed profit (-delta); negative shadow_r skipped means good dodge (+delta)!
                discretionary_skip_delta_r += -shadow_r

            if a.status in ("MISSED_TRADE", "DIDNT_TAKE"):
                reason = a.skip_reason or ("asleep" if a.status == "MISSED_TRADE" else "other")
                bucket = skip_breakdown.setdefault(reason, {"count": 0, "shadow_r": 0.0})
                bucket["count"] = int(bucket["count"]) + 1
                bucket["shadow_r"] = round(float(bucket["shadow_r"]) + shadow_r, 3)

            equity_comparison.append(
                {
                    "timestamp": a.candle_time_ms,
                    "alert_id": a.alert_id,
                    "symbol": a.symbol,
                    "status": a.status,
                    "theoretical_cum_r": round(theo_cum_r, 3),
                    "executed_cum_r": round(exec_cum_r, 3),
                }
            )

        capture_pct = (
            round((exec_cum_r / theo_cum_r) * 100.0, 1)
            if abs(theo_cum_r) > 1e-6
            else (100.0 if taken_count > 0 else 0.0)
        )

        return ExecutionLeakageReport(
            total_alerts=len(alerts),
            taken_count=taken_count,
            missed_count=missed_count,
            didnt_take_count=didnt_take_count,
            invalidated_count=invalidated_count,
            theoretical_total_r=round(theo_cum_r, 3),
            executed_total_r=round(exec_cum_r, 3),
            missed_opportunity_r=round(missed_opp_r, 3),
            discretionary_skip_delta_r=round(discretionary_skip_delta_r, 3),
            execution_capture_pct=capture_pct,
            skip_reason_breakdown=skip_breakdown,
            equity_comparison=equity_comparison,
        )
