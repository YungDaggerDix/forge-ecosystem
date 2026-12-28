"""Live Multi-Timeframe Strategy Trigger Scanner, Multi-Stage Radar, Position Sizer & Daily Digest (v3)."""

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
from packages.shared_schemas.alphadesk import StrategySpec, TradeSetupAlert, TraderProfile


class LiveSetupScanner:
    """Watches armed vaulted strategies & user profile pairs for trigger activations (LONG, SHORT, BOTH, SEQUENCE)."""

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

    def _resolve_active_strategies(self, prof: TraderProfile) -> list[StrategySpec]:
        seen: set[str] = set()
        out: list[StrategySpec] = []
        # Include strategies explicitly armed in Strategy Vault OR listed in profile.active_strategy_ids
        for sid in prof.active_strategy_ids:
            spec = self.store.get_strategy(sid)
            if spec and spec.strategy_id not in seen:
                seen.add(spec.strategy_id)
                out.append(spec)
        for spec in self.store.list_strategies():
            if spec.vault_meta.active_in_radar and spec.strategy_id not in seen:
                seen.add(spec.strategy_id)
                out.append(spec)
        if not out:
            all_s = self.store.list_strategies()
            if all_s:
                out.append(all_s[0])
        return out

    async def scan_profile(
        self,
        profile: TraderProfile | None = None,
        lookback_trigger_bars: int = 120,
        dispatch_external: bool = False,
    ) -> dict[str, Any]:
        """Scan all watched symbols & armed strategies for live readiness, stage progress & triggers."""
        prof = profile or self.store.get_profile()
        strategies = self._resolve_active_strategies(prof)

        new_alerts: list[TradeSetupAlert] = []
        radar_rows: list[dict[str, Any]] = []

        for spec in strategies:
            # Scan union of profile watched symbols (or strategy's custom symbols if explicitly scoped)
            scan_syms = prof.watched_symbols or spec.symbols or ["BTCUSDT"]
            days_needed = 180 if spec.execution_timeframe in ("4h", "1d") else 60

            for sym in scan_syms[:8]:
                ltf_df, src = await self.lakehouse.ensure_ohlcv(
                    sym, spec.execution_timeframe, days=days_needed, refresh_tail=True
                )
                htf_df, _ = await self.lakehouse.ensure_ohlcv(
                    sym, spec.htf_timeframe, days=days_needed + 20, refresh_tail=True
                )
                if ltf_df.height < 35:
                    continue

                eval_res = evaluate_strategy_signals(ltf_df, htf_df, spec)
                long_signals: np.ndarray = eval_res["long_signals"]
                short_signals: np.ndarray = eval_res["short_signals"]
                union_signals: np.ndarray = eval_res["signals"]
                stage_progress: dict[str, Any] = eval_res.get("stage_progress", {})
                ema_fast: np.ndarray = eval_res["ema_fast"]
                ema_slow: np.ndarray = eval_res["ema_slow"]
                atr14: np.ndarray = eval_res["atr14"]
                regimes: list[str] = eval_res["regimes"]
                htf_res: np.ndarray = eval_res["htf_resistance"]
                htf_sup: np.ndarray = eval_res["htf_support"]

                bt = run_backtest(
                    ltf_df,
                    htf_df,
                    spec,
                    symbol=sym,
                    exchange_source=src,
                    initial_capital=prof.account_equity_usd,
                    compute_monte_carlo=False,
                )

                last_i = ltf_df.height - 1
                last_close = float(ltf_df["close"][last_i])
                last_ef = float(ema_fast[last_i])
                last_es = float(ema_slow[last_i])
                last_res = float(htf_res[last_i]) if not np.isnan(htf_res[last_i]) else None
                last_sup = float(htf_sup[last_i]) if not np.isnan(htf_sup[last_i]) else None
                last_regime = regimes[last_i]

                split = self.ml_brain.predict_directional_split(ltf_df, htf_df, last_i)
                long_pct = float(split["long_ratio_pct"])
                short_pct = float(split["short_ratio_pct"])
                conviction_pct = float(split["conviction_pct"])

                # Choose active display direction for BOTH strategies based on latest trigger/stage/ML tilt
                if spec.direction == "BOTH":
                    if bool(long_signals[last_i]):
                        active_side = "LONG"
                    elif bool(short_signals[last_i]):
                        active_side = "SHORT"
                    else:
                        lp = stage_progress.get("LONG", {}).get("current_stage", 0)
                        sp = stage_progress.get("SHORT", {}).get("current_stage", 0)
                        if lp > sp:
                            active_side = "LONG"
                        elif sp > lp:
                            active_side = "SHORT"
                        else:
                            active_side = "LONG" if long_pct >= short_pct else "SHORT"
                else:
                    active_side = spec.direction

                ml_conf = float(split["ml_long_confidence"] if active_side == "LONG" else split["ml_short_confidence"])
                key_level = last_res if active_side == "LONG" else last_sup
                dist_to_key_pct = (
                    round(((key_level - last_close) / max(last_close, 1e-9)) * 100.0, 2)
                    if key_level is not None
                    else None
                )

                # Build tailored live checklist (Sequence stages OR standard EMA/HTF/ML checklist)
                checklist: list[dict[str, Any]] = []
                active_stage_info = stage_progress.get(active_side, {})
                cur_stage = int(active_stage_info.get("current_stage", 0))
                tot_stages = int(active_stage_info.get("total_stages", len(spec.entry_triggers)))
                bars_ago = active_stage_info.get("bars_since_last_stage")

                if spec.trigger_logic == "SEQUENCE" and tot_stages >= 2:
                    for idx_st, cond in enumerate(spec.entry_triggers):
                        step_num = idx_st + 1
                        met = cur_stage >= step_num
                        checklist.append(
                            {
                                "label": f"Stage {step_num}/{tot_stages}: {cond.kind} ({active_side})",
                                "met": met,
                                "detail": (
                                    f"Confirmed ({bars_ago} bars ago)"
                                    if met and step_num == cur_stage and bars_ago is not None
                                    else ("Completed in active window" if met else f"Awaiting within {spec.sequence_window_bars}-bar window")
                                ),
                            }
                        )
                else:
                    ema_aligned = (
                        (last_close > last_ef > last_es) if active_side == "LONG" else (last_close < last_ef < last_es)
                    )
                    checklist.append(
                        {
                            "label": f"{spec.execution_timeframe} Price & 12/21 EMA Alignment ({active_side})",
                            "met": bool(ema_aligned),
                            "detail": f"Close ${last_close:,.2f} vs EMA12 ${last_ef:,.2f} / EMA21 ${last_es:,.2f}",
                        }
                    )
                    checklist.append(
                        {
                            "label": f"{spec.htf_timeframe} Causal Key Level Confirmation",
                            "met": bool(
                                eval_res["htf_above_key"][last_i]
                                if active_side == "LONG"
                                else eval_res["htf_below_key"][last_i]
                            ),
                            "detail": (
                                f"Key {'Resistance' if active_side == 'LONG' else 'Support'} ${key_level:,.2f} ({dist_to_key_pct:+.2f}%)"
                                if key_level is not None and dist_to_key_pct is not None
                                else "Building HTF pivot structure"
                            ),
                        }
                    )

                checklist.append(
                    {
                        "label": f"Causal Directional Bias ({active_side} >= {int(prof.min_ml_confidence * 100)}%)",
                        "met": bool(ml_conf >= prof.min_ml_confidence),
                        "detail": f"LONG {long_pct:.1f}% / SHORT {short_pct:.1f}% (Conviction {conviction_pct:.0f}%) | {last_regime}",
                    }
                )

                met_count = sum(1 for c in checklist if c["met"])
                if bool(union_signals[last_i]):
                    readiness = "TRIGGERED"
                elif (spec.trigger_logic == "SEQUENCE" and cur_stage >= 1) or met_count >= 2:
                    readiness = "ARMED_WATCH"
                else:
                    readiness = "MONITORING"

                stage_badge = (
                    f"STAGE {cur_stage}/{tot_stages} ({active_side})"
                    if spec.trigger_logic == "SEQUENCE" and tot_stages >= 2
                    else None
                )

                radar_rows.append(
                    {
                        "symbol": sym,
                        "strategy_id": spec.strategy_id,
                        "strategy_name": spec.name,
                        "direction": spec.direction,
                        "active_side": active_side,
                        "timeframe": spec.execution_timeframe,
                        "htf_timeframe": spec.htf_timeframe,
                        "trigger_logic": spec.trigger_logic,
                        "stage_badge": stage_badge,
                        "last_price": round(last_close, 4),
                        "ema_fast": round(last_ef, 4),
                        "ema_slow": round(last_es, 4),
                        "htf_key_level": round(key_level, 4) if key_level is not None else None,
                        "distance_to_key_pct": dist_to_key_pct,
                        "regime": last_regime,
                        "ml_confidence": round(ml_conf, 3),
                        "long_ratio_pct": long_pct,
                        "short_ratio_pct": short_pct,
                        "conviction_pct": conviction_pct,
                        "backtest_ev_r": bt.expected_value_r,
                        "backtest_trades": bt.total_trades,
                        "readiness": readiness,
                        "checklist": checklist,
                    }
                )

                # Emit recent trigger activations (last N bars, respecting cooldown & BOTH directions)
                start_scan = max(25, ltf_df.height - lookback_trigger_bars)
                ts_arr = ltf_df["timestamp"].to_numpy()
                lows = ltf_df["low"].to_numpy()
                highs = ltf_df["high"].to_numpy()
                closes = ltf_df["close"].to_numpy()

                last_emitted_idx = -999
                for idx in range(start_scan, ltf_df.height):
                    is_l = bool(long_signals[idx])
                    is_s = bool(short_signals[idx])
                    if (not is_l and not is_s) or (idx - last_emitted_idx) < max(spec.cooldown_bars, 4):
                        continue
                    sig_dir = "LONG" if is_l else "SHORT"
                    candle_ms = int(ts_arr[idx])
                    if self.store.alert_exists_for_candle(spec.strategy_id, sym, candle_ms):
                        last_emitted_idx = idx
                        continue

                    entry = float(closes[idx])
                    atr_v = float(atr14[idx])
                    sl = compute_stop_loss(
                        direction=sig_dir,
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
                        if sig_dir == "LONG"
                        else round(entry - rr * risk_per_unit, 4)
                        for rr in spec.risk_model.take_profit_rr
                    ]
                    max_risk_usd = prof.account_equity_usd * (prof.risk_per_trade_pct / 100.0)
                    units = max_risk_usd / risk_per_unit
                    notional = units * entry
                    bar_ml = self.ml_brain.predict_bar_confidence(ltf_df, htf_df, idx, sig_dir)
                    lvl = (
                        float(htf_res[idx])
                        if sig_dir == "LONG" and not np.isnan(htf_res[idx])
                        else (float(htf_sup[idx]) if sig_dir == "SHORT" and not np.isnan(htf_sup[idx]) else None)
                    )

                    rationale = [
                        f"{spec.execution_timeframe} {sig_dir} activation at ${entry:,.2f} (mode: {spec.trigger_logic}, EMA12 ${float(ema_fast[idx]):,.2f} / EMA21 ${float(ema_slow[idx]):,.2f}).",
                        f"Causal {spec.htf_timeframe} structure context" + (f" (${lvl:,.2f})." if lvl else "."),
                        f"Rolling {days_needed}d EV: {bt.expected_value_r:+.2f}R ({bt.total_trades} trades, PF {bt.profit_factor:.2f}) | Regime: {regimes[idx]}.",
                    ]

                    alert = TradeSetupAlert(
                        alert_id=f"sig_{uuid.uuid4().hex[:10]}",
                        candle_time_ms=candle_ms,
                        strategy_id=spec.strategy_id,
                        strategy_name=spec.name,
                        symbol=sym.upper(),
                        timeframe=spec.execution_timeframe,
                        htf_timeframe=spec.htf_timeframe,
                        direction=sig_dir,  # type: ignore[arg-type]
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
            "armed_strategies": [{"strategy_id": s.strategy_id, "name": s.name, "direction": s.direction, "execution_timeframe": s.execution_timeframe} for s in strategies],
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
            "generated_at": scan["scanned_at"],
            "triggered_count": len(triggered),
            "armed_count": len(armed),
            "headline": (
                f"{len(triggered)} live trigger(s) active and {len(armed)} setup(s) armed across "
                f"{len(radar)} monitored strategy tracks."
            ),
            "triggered": triggered,
            "armed": armed,
            "all_radar": radar,
        }
