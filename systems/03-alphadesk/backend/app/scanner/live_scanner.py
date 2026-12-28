"""Live Multi-Timeframe Strategy Trigger Scanner, Position Sizer & Daily Setup Digest."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import numpy as np

from app.backtest.engine import compute_stop_loss, run_backtest
from app.data.lakehouse import ParquetLakehouse
from app.journal.service import evaluate_shadow_outcome_on_bars
from app.journal.store import AlphaDeskStore
from app.ml.quant_brain import QuantMLBrain
from app.scanner.notifier import FreeAlertNotifier
from app.strategy.dsl import evaluate_strategy_signals
from packages.shared_schemas.alphadesk import TradeSetupAlert, TraderProfile


class LiveSetupScanner:
    """Watches user profile symbols/timeframes for trigger activations and computes exact SL/TP/size."""

    def __init__(
        self,
        store: AlphaDeskStore,
        lakehouse: ParquetLakehouse,
        ml_brain: QuantMLBrain,
        notifier: FreeAlertNotifier | None = None,
    ) -> None:
        self.store = store
        self.lakehouse = lakehouse
        self.ml_brain = ml_brain
        self.notifier = notifier or FreeAlertNotifier()

    async def scan_profile(
        self,
        profile: TraderProfile | None = None,
        lookback_trigger_bars: int = 120,
        dispatch_external: bool = False,
    ) -> dict[str, Any]:
        """Scan all watched symbols & active strategies for live readiness + recent/active triggers."""
        prof = profile or self.store.get_profile()
        strategies = [
            s for sid in prof.active_strategy_ids if (s := self.store.get_strategy(sid)) is not None
        ]
        if not strategies:
            strategies = self.store.list_strategies()[:1]

        new_alerts: list[TradeSetupAlert] = []
        radar_rows: list[dict[str, Any]] = []

        for sym in prof.watched_symbols:
            for spec in strategies:
                ltf_df, src = await self.lakehouse.ensure_ohlcv(sym, spec.execution_timeframe, days=60, refresh_tail=True)
                htf_df, _ = await self.lakehouse.ensure_ohlcv(sym, spec.htf_timeframe, days=60, refresh_tail=True)
                if ltf_df.height < 35:
                    continue

                eval_res = evaluate_strategy_signals(ltf_df, htf_df, spec)
                signals: np.ndarray = eval_res["signals"]  # type: ignore[assignment]
                ema_fast: np.ndarray = eval_res["ema_fast"]  # type: ignore[assignment]
                ema_slow: np.ndarray = eval_res["ema_slow"]  # type: ignore[assignment]
                atr14: np.ndarray = eval_res["atr14"]  # type: ignore[assignment]
                regimes: list[str] = eval_res["regimes"]  # type: ignore[assignment]
                htf_res: np.ndarray = eval_res["htf_resistance"]  # type: ignore[assignment]
                htf_sup: np.ndarray = eval_res["htf_support"]  # type: ignore[assignment]

                # Quick strategy EV benchmark from cached data
                bt = run_backtest(
                    ltf_df,
                    htf_df,
                    spec,
                    symbol=sym,
                    exchange_source=src,
                    initial_capital=prof.account_equity_usd,
                    compute_monte_carlo=False,
                )

                # Current live market readiness status (latest bar)
                last_i = ltf_df.height - 1
                last_close = float(ltf_df["close"][last_i])
                last_ef = float(ema_fast[last_i])
                last_es = float(ema_slow[last_i])
                last_res = float(htf_res[last_i]) if not np.isnan(htf_res[last_i]) else None
                last_sup = float(htf_sup[last_i]) if not np.isnan(htf_sup[last_i]) else None
                last_regime = regimes[last_i]
                ml_conf = self.ml_brain.predict_bar_confidence(ltf_df, htf_df, last_i, spec.direction)

                ema_aligned = (
                    (last_close > last_ef > last_es) if spec.direction == "LONG" else (last_close < last_ef < last_es)
                )
                key_level = last_res if spec.direction == "LONG" else last_sup
                dist_to_key_pct = (
                    round(((key_level - last_close) / max(last_close, 1e-9)) * 100.0, 2)
                    if key_level is not None
                    else None
                )

                # Compute live readiness checklist
                checklist = [
                    {
                        "label": f"{spec.execution_timeframe} Price & 12/21 EMA Alignment",
                        "met": bool(ema_aligned),
                        "detail": f"Close ${last_close:,.2f} vs EMA12 ${last_ef:,.2f} / EMA21 ${last_es:,.2f}",
                    },
                    {
                        "label": f"{spec.htf_timeframe} Causal Key Level Confirmation",
                        "met": bool(eval_res["htf_above_key"][last_i] if spec.direction == "LONG" else eval_res["htf_below_key"][last_i]),
                        "detail": (
                            f"Key {'Resistance' if spec.direction == 'LONG' else 'Support'} ${key_level:,.2f} ({dist_to_key_pct:+.2f}%)"
                            if key_level is not None and dist_to_key_pct is not None
                            else "Building HTF pivot structure"
                        ),
                    },
                    {
                        "label": f"Quant ML Regime Confidence (>= {int(prof.min_ml_confidence * 100)}%)",
                        "met": bool(ml_conf >= prof.min_ml_confidence),
                        "detail": f"{ml_conf * 100:.1f}% calibrated probability | Regime: {last_regime}",
                    },
                ]
                met_count = sum(1 for c in checklist if c["met"])
                readiness = "TRIGGERED" if bool(signals[last_i]) else ("ARMED_WATCH" if met_count >= 2 else "MONITORING")

                radar_rows.append(
                    {
                        "symbol": sym,
                        "strategy_id": spec.strategy_id,
                        "strategy_name": spec.name,
                        "direction": spec.direction,
                        "timeframe": spec.execution_timeframe,
                        "htf_timeframe": spec.htf_timeframe,
                        "last_price": round(last_close, 4),
                        "ema_fast": round(last_ef, 4),
                        "ema_slow": round(last_es, 4),
                        "htf_key_level": round(key_level, 4) if key_level is not None else None,
                        "distance_to_key_pct": dist_to_key_pct,
                        "regime": last_regime,
                        "ml_confidence": round(ml_conf, 3),
                        "backtest_ev_r": bt.expected_value_r,
                        "readiness": readiness,
                        "checklist": checklist,
                    }
                )

                # Emit recent trigger activations (last N bars, respecting cooldown) into the alert feed
                start_scan = max(25, ltf_df.height - lookback_trigger_bars)
                ts_arr = ltf_df["timestamp"].to_numpy()
                lows = ltf_df["low"].to_numpy()
                highs = ltf_df["high"].to_numpy()
                closes = ltf_df["close"].to_numpy()

                last_emitted_idx = -999
                for idx in range(start_scan, ltf_df.height):
                    if not signals[idx] or (idx - last_emitted_idx) < max(spec.cooldown_bars, 8):
                        continue
                    candle_ms = int(ts_arr[idx])
                    if self.store.alert_exists_for_candle(spec.strategy_id, sym, candle_ms):
                        last_emitted_idx = idx
                        continue

                    entry = float(closes[idx])
                    atr_v = float(atr14[idx])
                    sl = compute_stop_loss(
                        direction=spec.direction,
                        entry_price=entry,
                        bar_idx=idx,
                        lows=lows,
                        highs=highs,
                        atr=atr_v,
                        ema_slow=float(ema_slow[idx]),
                        sl_type=spec.risk_model.stop_loss_type,
                        sl_val=spec.risk_model.stop_loss_value,
                    )
                    risk_per_unit = abs(entry - sl)
                    if risk_per_unit <= 1e-9:
                        continue

                    tps = [
                        round(entry + rr * risk_per_unit, 4)
                        if spec.direction == "LONG"
                        else round(entry - rr * risk_per_unit, 4)
                        for rr in spec.risk_model.take_profit_rr
                    ]
                    max_risk_usd = prof.account_equity_usd * (prof.risk_per_trade_pct / 100.0)
                    units = max_risk_usd / risk_per_unit
                    notional = units * entry
                    bar_ml = self.ml_brain.predict_bar_confidence(ltf_df, htf_df, idx, spec.direction)
                    lvl = float(htf_res[idx]) if spec.direction == "LONG" and not np.isnan(htf_res[idx]) else (
                        float(htf_sup[idx]) if spec.direction == "SHORT" and not np.isnan(htf_sup[idx]) else None
                    )

                    rationale = [
                        f"{spec.execution_timeframe} close ${entry:,.2f} aligned with 12/21 EMA stack (${float(ema_fast[idx]):,.2f} / ${float(ema_slow[idx]):,.2f}).",
                        f"Causal {spec.htf_timeframe} close confirmed beyond key structure" + (f" (${lvl:,.2f})." if lvl else "."),
                        f"Strategy 60d historical EV: {bt.expected_value_r:+.2f}R (PF {bt.profit_factor:.2f}) | Regime: {regimes[idx]}.",
                    ]

                    alert = TradeSetupAlert(
                        alert_id=f"sig_{uuid.uuid4().hex[:10]}",
                        candle_time_ms=candle_ms,
                        strategy_id=spec.strategy_id,
                        strategy_name=spec.name,
                        symbol=sym.upper(),
                        timeframe=spec.execution_timeframe,
                        htf_timeframe=spec.htf_timeframe,
                        direction=spec.direction,
                        entry_price=round(entry, 4),
                        entry_zone_low=round(entry - atr_v * 0.15, 4),
                        entry_zone_high=round(entry + atr_v * 0.15, 4),
                        stop_loss=round(sl, 4),
                        take_profits=tps,
                        risk_reward_primary=spec.risk_model.take_profit_rr[0],
                        recommended_position_units=round(units, 5),
                        recommended_notional_usd=round(notional, 2),
                        max_risk_usd=round(max_risk_usd, 2),
                        backtest_ev_r=bt.expected_value_r,
                        ml_confidence=round(bar_ml, 3),
                        regime=regimes[idx],  # type: ignore[arg-type]
                        rationale=rationale,
                        status="ALERTED",
                    )

                    # Resolve shadow outcome on any candles after this bar
                    future_bars = ltf_df.slice(idx + 1)
                    s_r, s_stat = evaluate_shadow_outcome_on_bars(alert, future_bars)
                    if s_r is not None:
                        alert.shadow_outcome_r = s_r
                        alert.shadow_status = s_stat  # type: ignore[assignment]

                    self.store.save_alert(alert)
                    new_alerts.append(alert)
                    last_emitted_idx = idx

                    if dispatch_external and idx >= ltf_df.height - 2:
                        await self.notifier.dispatch_alert(alert)

        return {
            "scanned_at": datetime.now(timezone.utc).isoformat(),
            "profile": prof.model_dump(),
            "radar": radar_rows,
            "new_alerts_created": len(new_alerts),
            "active_alerts": [a.model_dump() for a in self.store.list_alerts(limit=40)],
        }

    async def build_daily_digest(self) -> dict[str, Any]:
        """Generate a concise Daily Setup Digest for morning desk review."""
        scan = await self.scan_profile(lookback_trigger_bars=48, dispatch_external=False)
        radar = scan["radar"]
        triggered = [r for r in radar if r["readiness"] == "TRIGGERED"]
        armed = [r for r in radar if r["readiness"] == "ARMED_WATCH"]
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "headline": (
                f"{len(triggered)} live trigger(s) active, {len(armed)} setup(s) armed near key HTF levels "
                f"across {len(radar)} monitored strategy pairs."
            ),
            "triggered_setups": triggered,
            "armed_watchlist": armed,
            "all_radar": radar,
        }
