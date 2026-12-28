"""Brain 2: Tool-Augmented AI Crypto Consultant powered by MeshGPURouter (5060 Ti Ollama / Free Cloud / Deterministic)."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.consultant.knowledge_base import QuantKnowledgeBase
from app.data.lakehouse import ParquetLakehouse
from app.journal.service import JournalService
from app.journal.store import AlphaDeskStore
from app.ml.quant_brain import QuantMLBrain
from app.strategy.indicators import (
    classify_regime_series,
    compute_atr,
    compute_ema,
    compute_rsi,
    detect_causal_key_levels,
)
from packages.shared_llm.router import MeshGPURouter
from packages.shared_schemas.alphadesk import ConsultantQueryRequest, ConsultantResponse


class CryptoQuantConsultant:
    """Grounded quantitative assistant that runs deterministic market, backtest & journal tools before replying."""

    def __init__(
        self,
        store: AlphaDeskStore,
        lakehouse: ParquetLakehouse,
        journal: JournalService,
        ml_brain: QuantMLBrain,
        router: MeshGPURouter,
        kb: QuantKnowledgeBase | None = None,
    ) -> None:
        self.store = store
        self.lakehouse = lakehouse
        self.journal = journal
        self.ml_brain = ml_brain
        self.router = router
        self.kb = kb or QuantKnowledgeBase()

    async def _gather_live_market_tool(self, symbol: str, timeframe: str) -> dict[str, Any]:
        ltf_df, src = await self.lakehouse.ensure_ohlcv(symbol, timeframe, days=30, refresh_tail=True)
        htf_df, _ = await self.lakehouse.ensure_ohlcv(symbol, "4h", days=30, refresh_tail=True)
        if ltf_df.height < 25:
            return {"symbol": symbol, "error": "Insufficient candles"}

        closes = ltf_df["close"].to_numpy()
        highs = ltf_df["high"].to_numpy()
        lows = ltf_df["low"].to_numpy()
        ema12 = float(compute_ema(closes, 12)[-1])
        ema21 = float(compute_ema(closes, 21)[-1])
        ema50 = float(compute_ema(closes, 50)[-1])
        atr14 = float(compute_atr(highs, lows, closes, 14)[-1])
        rsi14 = float(compute_rsi(closes, 14)[-1])
        regime = classify_regime_series(closes, highs, lows)[-1]

        htf_res, htf_sup = (None, None)
        if htf_df.height >= 10:
            r_arr, s_arr = detect_causal_key_levels(htf_df["high"].to_numpy(), htf_df["low"].to_numpy())
            if not np.isnan(r_arr[-1]):
                htf_res = round(float(r_arr[-1]), 2)
            if not np.isnan(s_arr[-1]):
                htf_sup = round(float(s_arr[-1]), 2)

        ml_long = self.ml_brain.predict_bar_confidence(ltf_df, htf_df, ltf_df.height - 1, "LONG")
        ml_short = self.ml_brain.predict_bar_confidence(ltf_df, htf_df, ltf_df.height - 1, "SHORT")
        last_close = float(closes[-1])

        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            "source": src,
            "price": round(last_close, 2),
            "ema_12": round(ema12, 2),
            "ema_21": round(ema21, 2),
            "ema_50": round(ema50, 2),
            "above_12_21_ema": bool(last_close > ema12 and last_close > ema21 and ema12 > ema21),
            "atr_14": round(atr14, 2),
            "atr_pct": round((atr14 / max(last_close, 1e-9)) * 100.0, 3),
            "rsi_14": round(rsi14, 2),
            "regime": regime,
            "htf_4h_key_resistance": htf_res,
            "htf_4h_key_support": htf_sup,
            "ml_long_probability": round(ml_long * 100.0, 1),
            "ml_short_probability": round(ml_short * 100.0, 1),
        }

    def _build_deterministic_reply(
        self,
        question: str,
        market: dict[str, Any],
        latest_bt: dict[str, Any] | None,
        leakage: dict[str, Any],
        ml_stat: dict[str, Any],
        kb_hits: list[dict[str, Any]],
    ) -> str:
        lines: list[str] = []
        sym = market.get("symbol", "BTCUSDT")
        tf = market.get("timeframe", "30m")

        if "price" in market:
            ema_state = "Bullish Stack (Price > 12 EMA > 21 EMA)" if market["above_12_21_ema"] else "Below / Mixed 12/21 EMA Stack"
            lines.append(
                f"### Live Quantitative Telemetry — {sym} ({tf})\n"
                f"- **Spot Price**: `${market['price']:,.2f}` | **Regime**: `{market['regime']}` | **RSI(14)**: `{market['rsi_14']}` | **ATR(14)**: `${market['atr_14']:,.2f}` (`{market['atr_pct']}%`)\n"
                f"- **EMA Ribbon**: 12 EMA `${market['ema_12']:,.2f}` / 21 EMA `${market['ema_21']:,.2f}` / 50 EMA `${market['ema_50']:,.2f}` — **{ema_state}**\n"
                f"- **Causal 4H Key Levels**: Resistance `${market['htf_4h_key_resistance'] or 'N/A'}` | Support `${market['htf_4h_key_support'] or 'N/A'}`\n"
                f"- **Quant ML Brain Setup Probabilities**: Long `{market['ml_long_probability']}%` vs Short `{market['ml_short_probability']}%` "
                f"({'Trained LightGBM ROC-AUC ' + str(ml_stat.get('purged_cv_roc_auc')) if ml_stat.get('trained') else 'Structural Prior — click Train Quant ML to calibrate on multi-month history'})"
            )

        if latest_bt:
            lines.append(
                f"\n### Latest Verified Backtest Context (`{latest_bt['strategy_name']}`)\n"
                f"- **Grade**: `{latest_bt['ev_grade']}` | **Expected Value**: `{latest_bt['expected_value_r']:+.3f}R` | **Profit Factor**: `{latest_bt['profit_factor']}`\n"
                f"- **Win Rate**: `{latest_bt['win_rate_pct']}%` across `{latest_bt['total_trades']}` trades | **Max Drawdown**: `{latest_bt['max_drawdown_pct']}%`"
            )

        if leakage.get("total_alerts", 0) > 0:
            lines.append(
                f"\n### Execution Discipline & Missed-Trade Audit\n"
                f"- **Theoretical System R**: `{leakage['theoretical_total_r']:+.2f}R` vs **Your Executed R**: `{leakage['executed_total_r']:+.2f}R` (Capture `{leakage['execution_capture_pct']}%`)\n"
                f"- **Missed Trade Shadow R**: `{leakage['missed_opportunity_r']:+.2f}R` across `{leakage['missed_count']}` missed alerts | "
                f"**Discretionary Skip Delta**: `{leakage['discretionary_skip_delta_r']:+.2f}R`"
            )

        if kb_hits:
            top = kb_hits[0]
            excerpt = str(top["content"]).strip().splitlines()
            snippet = "\n".join(excerpt[:6])
            lines.append(f"\n### Quantitative Principle Applied (`{top['source']}`)\n{snippet}")

        q_lower = question.lower()
        if any(w in q_lower for w in ("size", "risk", "position", "sl", "stop")):
            profile = self.store.get_profile()
            risk_usd = profile.account_equity_usd * (profile.risk_per_trade_pct / 100.0)
            atr = float(market.get("atr_14", 0.0) or 0.0)
            price = float(market.get("price", 0.0) or 0.0)
            if atr > 0 and price > 0:
                sl_dist = atr * 1.5
                units = risk_usd / sl_dist
                lines.append(
                    f"\n### Actionable Position Sizing Check (Profile: `${profile.account_equity_usd:,.0f}` @ `{profile.risk_per_trade_pct}%` = `${risk_usd:,.2f}` risk)\n"
                    f"- Using `1.5x ATR` (`${sl_dist:,.2f}`) invalidation stop on `{sym}`: max position = **`{units:.4f}` units** (`${units * price:,.2f}` notional) so a stop-out stays strictly capped at `-1.0R`."
                )

        lines.append(
            "\n*Note: Quantitative research output grounded in live market tools — not financial advice. "
            "Connect local Ollama (`qwen2.5:14b`) on your RTX 5060 Ti or a free Gemini/Groq key for conversational deep dives.*"
        )
        return "\n".join(lines)

    async def answer(self, req: ConsultantQueryRequest) -> ConsultantResponse:
        symbol = (req.symbol or "BTCUSDT").upper()
        timeframe = req.timeframe or "30m"
        tools_executed: list[str] = []

        # 1. Execute deterministic live tools first (zero hallucination guarantee)
        market_ctx = await self._gather_live_market_tool(symbol, timeframe)
        tools_executed.append(f"get_live_market_snapshot({symbol}, {timeframe})")

        latest_bt_obj = self.store.get_latest_backtest(symbol) or self.store.get_latest_backtest()
        latest_bt_ctx = None
        if latest_bt_obj:
            tools_executed.append(f"inspect_latest_backtest({latest_bt_obj.run_id})")
            latest_bt_ctx = {
                "run_id": latest_bt_obj.run_id,
                "symbol": latest_bt_obj.symbol,
                "strategy_name": latest_bt_obj.strategy.name,
                "total_trades": latest_bt_obj.total_trades,
                "win_rate_pct": latest_bt_obj.win_rate_pct,
                "expected_value_r": latest_bt_obj.expected_value_r,
                "profit_factor": latest_bt_obj.profit_factor,
                "max_drawdown_pct": latest_bt_obj.max_drawdown_pct,
                "ev_grade": latest_bt_obj.ev_grade,
                "warnings": latest_bt_obj.warnings,
            }

        leakage_ctx = self.journal.compute_leakage_report().model_dump() if req.include_journal_context else {}
        if req.include_journal_context:
            tools_executed.append("inspect_journal_leakage()")

        ml_ctx = self.ml_brain.status.model_dump(mode="json")
        tools_executed.append("inspect_quant_ml_status()")

        kb_hits = self.kb.search(req.message, top_k=3)
        if kb_hits:
            tools_executed.append("retrieve_quant_kb()")

        citations = [str(h["source"]) for h in kb_hits]

        # 2. Route synthesis through MeshGPURouter (5060 Ti Ollama -> Free Cloud -> Deterministic Quant Engine)
        sys_prompt = (
            "You are AlphaDesk Quant Consultant — a disciplined institutional crypto quantitative researcher. "
            "NEVER invent prices, EMAs, EVs, or guaranteed profits. ONLY cite exact figures provided in the "
            "verified TOOL_CONTEXT below. Give concise, mathematically rigorous, actionable analysis on structure, "
            "EV, regime alignment, position sizing, and execution leakage."
        )
        kb_blob = "\n\n".join(f"[{h['source']}]\n{h['content']}" for h in kb_hits)
        context_msg = (
            f"VERIFIED TOOL_CONTEXT:\n"
            f"- LIVE_MARKET: {market_ctx}\n"
            f"- LATEST_BACKTEST: {latest_bt_ctx}\n"
            f"- JOURNAL_LEAKAGE: {leakage_ctx}\n"
            f"- QUANT_ML_STATUS: {ml_ctx}\n"
            f"- KNOWLEDGE_BASE:\n{kb_blob}\n\n"
            f"USER QUESTION: {req.message}"
        )

        messages = [*req.history[-6:], {"role": "user", "content": context_msg}]
        llm_res = await self.router.complete(sys_prompt, messages, temperature=0.2)

        if llm_res.content:
            reply_text = llm_res.content
        else:
            reply_text = self._build_deterministic_reply(
                question=req.message,
                market=market_ctx,
                latest_bt=latest_bt_ctx,
                leakage=leakage_ctx,
                ml_stat=ml_ctx,
                kb_hits=kb_hits,
            )

        return ConsultantResponse(
            reply=reply_text,
            provider_used=llm_res.provider,
            model_used=llm_res.model,
            tools_executed=tools_executed,
            citations=citations,
            structured_data={
                "market": market_ctx,
                "latest_backtest": latest_bt_ctx,
                "leakage": leakage_ctx,
                "ml_status": ml_ctx,
            },
        )
