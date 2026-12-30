"""Brain 2: EyeHawk Screen-Aware & Positive-EV Strategy Architect AI Consultant (v5).

Capabilities:
- EyeHawk Screen-Context Awareness: reads the user's active tab, visible Screener row (e.g., RSI 40 + Bull CHoCH),
  VeloFlow orderflow divergences, active chart indicators, or Backtest diagnostics.
- Empirical Positive-EV Strategy Discovery: when asked for +EV system ideas, high win-rate parameters, or how an
  on-screen setup performed historically, runs live causal backtests on the lakehouse and returns verified +EV
  StrategySpecs ready for 1-click loading into Backtest Lab or Strategy Vault.
- Live market, ForexFactory/MacroPulse calendar, crypto RSS wire, and accountability journal integration.
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np

from app.backtest.engine import run_backtest
from app.consultant.knowledge_base import QuantKnowledgeBase
from app.data.lakehouse import ParquetLakehouse
from app.journal.service import JournalService
from app.journal.store import AlphaDeskStore
from app.ml.quant_brain import QuantMLBrain
from app.news.feeds import MacroNewsAggregator
from app.strategy.indicators import (
    classify_regime_series,
    compute_atr,
    compute_ema,
    compute_rsi,
    detect_causal_key_levels,
)
from app.strategy.positive_ev_finder import evaluate_and_rank_ev_templates, optimize_spec_for_positive_ev
from packages.shared_llm.router import MeshGPURouter
from packages.shared_schemas.alphadesk import (
    ConsultantQueryRequest,
    ConsultantResponse,
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
    Timeframe,
)


class CryptoQuantConsultant:
    """Grounded quantitative assistant + EyeHawk screen interpreter + empirical +EV strategy synthesizer."""

    def __init__(
        self,
        store: AlphaDeskStore,
        lakehouse: ParquetLakehouse,
        journal: JournalService,
        ml_brain: QuantMLBrain,
        router: MeshGPURouter,
        news_aggregator: MacroNewsAggregator | None = None,
        kb: QuantKnowledgeBase | None = None,
    ) -> None:
        self.store = store
        self.lakehouse = lakehouse
        self.journal = journal
        self.ml_brain = ml_brain
        self.router = router
        self.news = news_aggregator or MacroNewsAggregator()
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

        split = self.ml_brain.predict_directional_split(ltf_df, htf_df, ltf_df.height - 1)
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
            "ml_long_probability": split["long_ratio_pct"],
            "ml_short_probability": split["short_ratio_pct"],
        }

    async def _gather_macro_and_news_tool(self, symbol: str) -> dict[str, Any]:
        try:
            events = await self.news.get_macro_calendar()
            upcoming_hi = [
                e
                for e in events
                if -30 <= e.minutes_until <= 72 * 60
                and (e.impact in ("HIGH", "MEDIUM") or e.crypto_sensitivity in ("CRITICAL", "HIGH"))
            ][:5]
            headlines = await self.news.get_crypto_news(asset_filter=symbol, limit=5)
            avg_sent = round(sum(h.sentiment_score for h in headlines) / max(len(headlines), 1), 3) if headlines else 0.0
            bias = "BULLISH" if avg_sent >= 0.14 else ("BEARISH" if avg_sent <= -0.14 else "NEUTRAL")
            return {
                "upcoming_macro_catalysts": [
                    {
                        "title": e.title,
                        "country": e.country,
                        "impact": e.impact,
                        "minutes_until": e.minutes_until,
                        "expected_atr_multiplier": e.expected_atr_multiplier,
                        "forecast": e.forecast,
                        "previous": e.previous,
                    }
                    for e in upcoming_hi
                ],
                "news_sentiment_bias": bias,
                "news_sentiment_score": avg_sent,
                "top_headlines": [
                    {"source": h.source, "title": h.title, "sentiment": h.sentiment} for h in headlines[:4]
                ],
            }
        except Exception:
            return {
                "upcoming_macro_catalysts": [],
                "news_sentiment_bias": "NEUTRAL",
                "news_sentiment_score": 0.0,
                "top_headlines": [],
            }

    async def _synthesize_screen_setup_backtest(
        self, question: str, symbol: str, timeframe: Timeframe, screen_ctx: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        """Build & empirically test a custom StrategySpec matching the user's question + EyeHawk screen state."""
        q = question.lower()
        htf: Timeframe = "1d" if timeframe in ("4h", "1d") else "4h"
        rsi_match = re.search(r"(\d{2})\s*rsi|rsi\s*(?:of|at|around|=|<|>)?\s*(\d{2})", q)
        screen_rsi = None
        if rsi_match:
            screen_rsi = int(rsi_match.group(1) or rsi_match.group(2))
        elif screen_ctx and isinstance(screen_ctx.get("focus_rsi"), (int, float)):
            screen_rsi = int(round(float(screen_ctx["focus_rsi"])))

        mentions_choch = any(k in q for k in ("choch", "bos", "structure", "sweep", "reversal", "fvg"))
        wants_short_only = "short potential" in q or ("short" in q and "long" not in q)
        wants_long_only = "long potential" in q or ("long" in q and "short" not in q)
        direction = "LONG" if wants_long_only else ("SHORT" if wants_short_only else "BOTH")

        filters: list[IndicatorCondition] = []
        triggers: list[IndicatorCondition] = []

        if screen_rsi is not None:
            lo = max(20, screen_rsi - 10)
            hi = min(80, screen_rsi + 10)
            filters.append(IndicatorCondition(kind="RSI_RANGE", timeframe=timeframe, params={"min": lo, "max": hi}))

        if mentions_choch:
            triggers.append(
                IndicatorCondition(kind="MARKET_STRUCTURE_BREAK", timeframe=timeframe, params={"pivot_window": 2, "lookback": 14})
            )
        else:
            triggers.append(
                IndicatorCondition(kind="EMA_ZONE_RETEST", timeframe=timeframe, params={"fast": 12, "slow": 21, "tolerance_pct": 0.008})
            )

        spec = StrategySpec(
            strategy_id="eyehawk_live_hypothesis",
            name=f"EyeHawk {symbol} {timeframe.upper()} {'RSI ' + str(screen_rsi) + ' + ' if screen_rsi else ''}{'CHoCH' if mentions_choch else 'Structure'} Limit Setup",
            description=f"Synthesized by EyeHawk AI from your screen inquiry: {question[:120]}",
            natural_language_prompt=question,
            direction=direction,  # type: ignore[arg-type]
            symbols=[symbol],
            execution_timeframe=timeframe,
            htf_timeframe=htf,
            trigger_logic="AND",
            entry_order_type="LIMIT_FVG_RETEST" if "fvg" in q else "LIMIT_SWING_RETEST",
            entry_limit_expiry_bars=6,
            trend_filters=filters,
            entry_triggers=triggers,
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.25,
                swing_lookback_bars=12,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[1.5, 2.8, 4.5],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.2,
                trailing_stop_mode="SWING_TRAIL",
            ),
            cooldown_bars=2,
        )
        opt_spec, metrics = await optimize_spec_for_positive_ev(self.lakehouse, spec, symbol=symbol)
        if metrics is None:
            days = 365 if timeframe in ("4h", "1d") else 180
            ltf_df, _ = await self.lakehouse.ensure_ohlcv(symbol, timeframe, days=days, refresh_tail=False)
            htf_df, _ = await self.lakehouse.ensure_ohlcv(symbol, htf, days=max(days, 180), refresh_tail=False)
            if ltf_df.height >= 40:
                rep = run_backtest(ltf_df, htf_df, spec, symbol=symbol, compute_monte_carlo=False)
                metrics = {
                    "window_days": days,
                    "total_trades": rep.total_trades,
                    "expected_value_r": round(rep.expected_value_r, 3),
                    "win_rate_pct": round(rep.win_rate_pct, 1),
                    "profit_factor": round(rep.profit_factor, 2),
                    "max_drawdown_pct": round(rep.max_drawdown_pct, 2),
                    "ev_grade": rep.ev_grade,
                }
        return {"strategy": opt_spec, "metrics": metrics, "screen_rsi": screen_rsi, "mentions_choch": mentions_choch}

    def _build_deterministic_reply(
        self,
        question: str,
        market: dict[str, Any],
        macro_ctx: dict[str, Any],
        latest_bt: dict[str, Any] | None,
        leakage: dict[str, Any],
        ev_templates: list[dict[str, Any]],
        hypothesis: dict[str, Any] | None,
        screen_ctx: dict[str, Any] | None,
    ) -> str:
        q = question.lower()
        sym = market.get("symbol", "BTCUSDT")
        tf = market.get("timeframe", "30m")
        lines: list[str] = []

        # 1. EyeHawk On-Screen Context & Indicator Explanation (e.g., "what does 40 RSI + CHoCH mean?")
        if screen_ctx or (hypothesis and (hypothesis.get("screen_rsi") is not None or hypothesis.get("mentions_choch"))):
            active_tab = (screen_ctx or {}).get("active_tab", "Terminal")
            rsi_val = hypothesis.get("screen_rsi") if hypothesis and hypothesis.get("screen_rsi") is not None else market.get("rsi_14")
            lines.append(f"### EyeHawk Screen Analysis — {sym} ({tf.upper()} · {active_tab})")
            if rsi_val is not None:
                val = float(rsi_val)
                if 35 <= val <= 46:
                    rsi_interp = (
                        f"**RSI `{val:.1f}` (Momentum Reset Zone)**: Price has cooled off into the `35–45` institutional pullback pocket "
                        "without breaking down into `<25` capitulation. Buyers have ample headroom before `70+` overbought exhaustion."
                    )
                elif val < 35:
                    rsi_interp = (
                        f"**RSI `{val:.1f}` (Oversold Compression)**: Stretched downside momentum — high snap-back risk if paired with a liquidity sweep or bullish CHoCH, "
                        "but avoid blind knife-catching until structure breaks."
                    )
                elif val > 65:
                    rsi_interp = (
                        f"**RSI `{val:.1f}` (Extended Impulse)**: Strong upside momentum, though late market-order longs face pullback risk — prefer limit FVG/EMA retests."
                    )
                else:
                    rsi_interp = f"**RSI `{val:.1f}` (Balanced Equilibrium)**: Neutral oscillator reading; defer to HTF structure and CVD/OI flow."
                lines.append(f"- {rsi_interp}")

            if "choch" in q or "structure" in q:
                lines.append(
                    "- **CHoCH (Change of Character) Confluence**: A confirmed causal close beyond the prior swing high/low signals that counter-trend absorption has shifted local control. "
                    "When a **Bullish CHoCH** prints while RSI sits near `38–45`, it historically indicates **higher short-term long continuation potential** *provided* you enter on the **Limit Swing / FVG Retest** rather than chasing the breakout wick."
                )

            if screen_ctx and screen_ctx.get("summary"):
                lines.append(f"- **Visible Screen Telemetry**: `{screen_ctx['summary']}`")

            if hypothesis and hypothesis.get("metrics"):
                m = hypothesis["metrics"]
                st: StrategySpec = hypothesis["strategy"]
                lines.append(
                    f"\n### Historical Backtest of This Exact Setup on {sym} ({m['window_days']}d)\n"
                    f"- **System**: **{st.name}** (`{st.entry_order_type}` · `{st.risk_model.stop_loss_type}` · Exact 1.00R Fee-Inclusive)\n"
                    f"- **Verified Result**: **`{m['expected_value_r']:+.3f}R` EV** | **Win Rate `{m['win_rate_pct']}%`** | **Profit Factor `{m['profit_factor']}`** across **`{m['total_trades']}` trades** (Grade `{m['ev_grade']}`)\n"
                    f"- **TP Ladder**: `{', '.join(str(x) + 'R' for x in st.risk_model.take_profit_rr)}` — click **Load & Backtest Recommended System** below to inspect every trade on the chart."
                )

        # 2. Positive-EV Systems & Parameter Blueprints (directly answers Screenshot_2026-12-29_083949!)
        if ev_templates:
            lines.append(f"\n### Verified Positive-EV (`+EV`) Systems & Parameters on {sym}")
            lines.append(
                "Why earlier market-order backtests bled `-1.3R` to `-1.4R` on losses: entering at market next-open pays **taker fees + slippage twice** on tight stops. "
                "Switching to **Maker Limit Retests (`LIMIT_FVG_RETEST` / `LIMIT_SWING_RETEST`)** + **Relevant Swing Stop (`Exact 1.00R Fee-Inclusive`)** caps pure stop-outs at **`-1.00R`** and flips expectancy positive:"
            )
            for idx, item in enumerate(ev_templates[:3], start=1):
                st = item["strategy"]
                lines.append(
                    f"{idx}. **{st.name}** (`{st.execution_timeframe}/{st.htf_timeframe}` · `{st.direction}`)\n"
                    f"   - **Verified Edge ({item['window_days']}d)**: **`{item['expected_value_r']:+.3f}R` EV** · **`{item['win_rate_pct']}%` Win Rate** · **PF `{item['profit_factor']}`** · `{item['total_trades']}` trades\n"
                    f"   - **Exact Parameters**: Entry `{st.entry_order_type}` | Stop `{st.risk_model.stop_loss_type}` (Lookback `{st.risk_model.swing_lookback_bars}`, Exact 1R `{st.risk_model.exact_1r_fee_inclusive}`) | TPs `{', '.join(str(x) + 'R' for x in st.risk_model.take_profit_rr)}`"
                )

        # 3. Live Market & Macro Context
        if "price" in market:
            ema_state = "Bullish Stack (Price > 12 EMA > 21 EMA)" if market.get("above_12_21_ema") else "Below / Mixed 12/21 EMA Stack"
            lines.append(
                f"\n### Live {sym} ({tf.upper()}) Snapshot\n"
                f"- **Price**: `${market['price']:,.2f}` | **Regime**: `{market['regime']}` | **RSI(14)**: `{market['rsi_14']}` | **ATR**: `${market['atr_14']:,.2f}` (`{market['atr_pct']}%`)\n"
                f"- **EMA Ribbon**: 12 EMA `${market['ema_12']:,.2f}` / 21 EMA `${market['ema_21']:,.2f}` / 50 EMA `${market['ema_50']:,.2f}` — **{ema_state}**\n"
                f"- **Directional Conviction Ratio**: Long `{market['ml_long_probability']}%` / Short `{market['ml_short_probability']}%` | **4H Levels**: Sup `${market['htf_4h_key_support'] or 'N/A'}` · Res `${market['htf_4h_key_resistance'] or 'N/A'}`"
            )

        if any(w in q for w in ("size", "risk", "position", "sl", "stop", "outcome", "news", "cpi", "fomc", "trade")):
            profile = self.store.get_profile()
            risk_usd = profile.account_equity_usd * (profile.risk_per_trade_pct / 100.0)
            atr = float(market.get("atr_14", 0.0) or 0.0)
            price = float(market.get("price", 0.0) or 0.0)
            cats0 = macro_ctx.get("upcoming_macro_catalysts") or []
            peak_mult = max((c["expected_atr_multiplier"] for c in cats0), default=1.0)
            if atr > 0 and price > 0:
                sl_dist = atr * 1.5 * (1.25 if peak_mult >= 1.8 else 1.0)
                units = risk_usd / sl_dist
                lines.append(
                    f"\n### Event-Adjusted Risk & Position Sizing (`${profile.account_equity_usd:,.0f}` @ `{profile.risk_per_trade_pct}%` = `${risk_usd:,.2f}` risk)\n"
                    f"- Volatility-adjusted stop distance (`{sl_dist / price * 100:.2f}%`, `{peak_mult:.2f}x` macro multiplier): max size **`{units:.4f}` units** (`${units * price:,.2f}` notional)."
                )

        cats = macro_ctx.get("upcoming_macro_catalysts") or []
        if cats:
            c = cats[0]
            eta = f"in {c['minutes_until'] / 60.0:.1f}h" if c["minutes_until"] >= 60 else f"in {c['minutes_until']}m"
            lines.append(f"- **Next Macro Catalyst**: `[{c['impact']} {c['country']}] {c['title']}` ({eta}, Est. `{c['expected_atr_multiplier']}x` ATR expansion)")

        if latest_bt and not ev_templates:
            lines.append(
                f"- **Last Lab Run (`{latest_bt['strategy_name']}`)**: EV `{latest_bt['expected_value_r']:+.3f}R` · WR `{latest_bt['win_rate_pct']}%` · PF `{latest_bt['profit_factor']}`"
            )

        lines.append("\n*Quantitative research & historical simulation only — never financial advice.*")
        return "\n".join(lines)

    async def answer(self, req: ConsultantQueryRequest) -> ConsultantResponse:
        symbol = (req.symbol or "BTCUSDT").upper()
        # Look for explicit pair mention inside message (e.g., ETHUSDT, SOLUSDT, SOL, ETH)
        pair_m = re.search(r"\b(BTC|ETH|SOL|BNB|XRP|DOGE|AVAX|LINK|SUI)(?:USDT)?\b", req.message.upper())
        if pair_m:
            base = pair_m.group(1)
            symbol = base if base.endswith("USDT") else f"{base}USDT"

        tf_m = re.search(r"\b(5m|15m|30m|1h|2h|4h|1d)\b", req.message.lower())
        timeframe: Timeframe = (tf_m.group(1) if tf_m else (req.timeframe or "1h"))  # type: ignore[assignment]

        tools_executed: list[str] = []
        market_ctx = await self._gather_live_market_tool(symbol, timeframe)
        tools_executed.append(f"get_live_market_snapshot({symbol}, {timeframe})")

        macro_ctx: dict[str, Any] = {}
        if req.include_macro_news:
            macro_ctx = await self._gather_macro_and_news_tool(symbol)
            tools_executed.append(f"get_macropulse_and_news({symbol})")

        q_low = req.message.lower()
        wants_ev_ideas = any(
            k in q_low
            for k in ("ev", "system", "strategy", "parameter", "paramater", "win rate", "idea", "template", "backtest", "profitable", "fvg", "limit")
        )
        wants_screen_setup = bool(req.eyehawk_screen_context) or any(
            k in q_low for k in ("rsi", "choch", "bos", "screen", "divergence", "potential", "mean for this", "evaluate")
        )

        ev_templates: list[dict[str, Any]] = []
        if wants_ev_ideas:
            ev_templates = await evaluate_and_rank_ev_templates(
                self.lakehouse, symbol=symbol, preferred_timeframe=tf_m.group(1) if tf_m else None
            )
            tools_executed.append(f"discover_positive_ev_systems({symbol})")

        hypothesis: dict[str, Any] | None = None
        if wants_screen_setup:
            hypothesis = await self._synthesize_screen_setup_backtest(
                req.message, symbol, timeframe, req.eyehawk_screen_context
            )
            tools_executed.append(f"eyehawk_backtest_hypothesis({symbol}, {timeframe})")
            if not ev_templates:
                ev_templates = await evaluate_and_rank_ev_templates(self.lakehouse, symbol=symbol, preferred_timeframe=timeframe)

        latest_bt_obj = self.store.get_latest_backtest(symbol) or self.store.get_latest_backtest()
        latest_bt_ctx = None
        if latest_bt_obj:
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
            }

        leakage_ctx = self.journal.compute_leakage_report().model_dump() if req.include_journal_context else {}
        kb_hits = self.kb.search(req.message, top_k=2)
        citations = [str(h["source"]) for h in kb_hits]

        recommended_spec: StrategySpec | None = None
        recommended_metrics: dict[str, Any] | None = None
        if hypothesis and hypothesis.get("metrics") and hypothesis["metrics"]["expected_value_r"] > 0:
            recommended_spec = hypothesis["strategy"]
            recommended_metrics = hypothesis["metrics"]
        elif ev_templates:
            recommended_spec = ev_templates[0]["strategy"]
            recommended_metrics = {k: v for k, v in ev_templates[0].items() if k != "strategy"}
        elif hypothesis:
            recommended_spec = hypothesis["strategy"]
            recommended_metrics = hypothesis.get("metrics")

        ev_summary_for_llm = [
            {
                "name": it["strategy"].name,
                "tf": it["strategy"].execution_timeframe,
                "entry": it["strategy"].entry_order_type,
                "sl": it["strategy"].risk_model.stop_loss_type,
                "tps": it["strategy"].risk_model.take_profit_rr,
                "ev_r": it["expected_value_r"],
                "win_rate_pct": it["win_rate_pct"],
                "pf": it["profit_factor"],
                "trades": it["total_trades"],
            }
            for it in ev_templates[:3]
        ]

        sys_prompt = (
            "You are EyeHawk — AlphaDesk Quant's screen-aware quantitative crypto strategist. "
            "Answer the user's exact question directly first in plain, intuitive language. "
            "When recommending systems or interpreting indicators (like RSI + CHoCH), cite ONLY the empirically "
            "backtested figures from VERIFIED_POSITIVE_EV_SYSTEMS and EYEHAWK_HYPOTHESIS below. Explain why Maker Limit "
            "Retests (FVG / Swing) + Exact 1.00R Fee-Inclusive Swing Stops eliminate -1.4R fee bleed. Never give financial advice."
        )
        context_msg = (
            f"EYEHAWK_SCREEN_CONTEXT: {req.eyehawk_screen_context}\n"
            f"LIVE_MARKET: {market_ctx}\n"
            f"EYEHAWK_HYPOTHESIS: { ({'name': hypothesis['strategy'].name, 'metrics': hypothesis['metrics']} if hypothesis else None) }\n"
            f"VERIFIED_POSITIVE_EV_SYSTEMS: {ev_summary_for_llm}\n"
            f"MACRO_NEWS: {macro_ctx}\n\n"
            f"USER QUESTION: {req.message}"
        )
        llm_res = await self.router.complete(sys_prompt, [*req.history[-4:], {"role": "user", "content": context_msg}], temperature=0.2)

        if llm_res.content:
            reply_text = llm_res.content
        else:
            reply_text = self._build_deterministic_reply(
                question=req.message,
                market=market_ctx,
                macro_ctx=macro_ctx,
                latest_bt=latest_bt_ctx,
                leakage=leakage_ctx,
                ev_templates=ev_templates,
                hypothesis=hypothesis,
                screen_ctx=req.eyehawk_screen_context,
            )

        return ConsultantResponse(
            reply=reply_text,
            provider_used=llm_res.provider,
            model_used=llm_res.model,
            tools_executed=tools_executed,
            citations=citations,
            structured_data={
                "market": market_ctx,
                "macro_news": macro_ctx,
                "latest_backtest": latest_bt_ctx,
                "recommended_strategy": recommended_spec.model_dump(mode="json") if recommended_spec else None,
                "recommended_metrics": recommended_metrics,
                "ev_templates": [
                    {**{k: v for k, v in it.items() if k != "strategy"}, "strategy": it["strategy"].model_dump(mode="json")}
                    for it in ev_templates[:4]
                ],
            },
        )
