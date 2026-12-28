"""AlphaDesk Quant v2 — FastAPI REST & Live WebSocket Backend."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.backtest.engine import run_backtest, run_parameter_sweep, run_portfolio_backtest
from app.config import settings
from app.consultant.agent import CryptoQuantConsultant
from app.data.lakehouse import ParquetLakehouse
from app.journal.service import JournalService
from app.journal.store import AlphaDeskStore
from app.ml.quant_brain import QuantMLBrain
from app.news.feeds import MacroNewsAggregator
from app.news.impact_estimator import TradeImpactEstimatorService
from app.scanner.live_scanner import LiveSetupScanner
from app.strategy.indicators import (
    classify_regime_series,
    compute_ema,
    extract_recent_confirmed_levels,
)
from app.strategy.nl_compiler import compile_natural_language_strategy
from packages.shared_llm.router import MeshGPURouter
from packages.shared_schemas.alphadesk import (
    BacktestRequest,
    ConsultantQueryRequest,
    JournalUpdateRequest,
    ManualTradeCreateRequest,
    ManualTradeEvalRequest,
    ParameterSweepRequest,
    PortfolioBacktestRequest,
    StrategySpec,
    Timeframe,
    TradeSetupAlert,
    TraderProfile,
    WatchlistItem,
)


app = FastAPI(
    title="AlphaDesk Quant v2 API",
    description=(
        "Free & Open-Source Institutional Crypto Quant Terminal: ForexFactory Macro & Crypto News Intelligence, "
        "Anti-Lookahead Multi-Criteria Backtester, Portfolio & Parameter Sweep Engine, Live Trigger Scanner, "
        "Missed-Trade Journal & Dual-Brain AI Consultant."
    ),
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared singletons
store = AlphaDeskStore()
lakehouse = ParquetLakehouse()
ml_brain = QuantMLBrain()
mesh_router = MeshGPURouter()
news_aggregator = MacroNewsAggregator()
impact_estimator = TradeImpactEstimatorService(lakehouse, ml_brain, news_aggregator)
journal_service = JournalService(store, lakehouse)
scanner = LiveSetupScanner(store, lakehouse, ml_brain)
consultant = CryptoQuantConsultant(store, lakehouse, journal_service, ml_brain, mesh_router, news_aggregator=news_aggregator)


class CompilePromptRequest(BaseModel):
    prompt: str
    default_symbol: str = "BTCUSDT"


class TrainMLRequest(BaseModel):
    symbols: list[str] = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    timeframe: Timeframe = "30m"
    htf_timeframe: Timeframe = "4h"
    days: int = 90


class GamingPauseRequest(BaseModel):
    paused: bool


@app.get("/api/health")
async def health() -> dict[str, Any]:
    await mesh_router.probe_local_ollama()
    next_red = await news_aggregator.get_next_high_impact_event()
    return {
        "status": "ok",
        "version": "0.2.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "env": settings.env,
        "live_execution_enabled": settings.live_execution_enabled,
        "active_exchange": lakehouse.client.active_exchange,
        "storage": lakehouse.get_storage_stats(),
        "meshgpu": mesh_router.status_snapshot(),
        "ml_brain": ml_brain.status.model_dump(mode="json"),
        "next_macro_event": next_red.model_dump(mode="json") if next_red else None,
    }


@app.post("/api/meshgpu/gaming-pause")
async def toggle_gaming_pause(req: GamingPauseRequest) -> dict[str, Any]:
    return mesh_router.set_gaming_pause(req.paused)


# --- S3.8 ForexFactory Macro Calendar, Crypto News Wire & Trade Outcome Estimator ---
@app.get("/api/news/macro-calendar")
async def get_macro_calendar(
    impact: str = Query(default="ALL"),
    country: str = Query(default="ALL"),
    refresh: bool = Query(default=False),
) -> dict[str, Any]:
    events = await news_aggregator.get_macro_calendar(
        force_refresh=refresh,
        impact_filter=impact,
        country_filter=country,
    )
    next_red = await news_aggregator.get_next_high_impact_event()
    return {
        "events": [e.model_dump(mode="json") for e in events],
        "next_high_impact": next_red.model_dump(mode="json") if next_red else None,
        "total": len(events),
    }


@app.get("/api/news/crypto-feed")
async def get_crypto_news_feed(
    asset: str = Query(default="ALL"),
    limit: int = Query(default=35, ge=5, le=100),
    refresh: bool = Query(default=False),
) -> dict[str, Any]:
    items = await news_aggregator.get_crypto_news(force_refresh=refresh, asset_filter=asset, limit=limit)
    avg_score = round(sum(i.sentiment_score for i in items) / max(len(items), 1), 3) if items else 0.0
    bias = "BULLISH" if avg_score >= 0.14 else ("BEARISH" if avg_score <= -0.14 else "NEUTRAL")
    return {
        "items": [i.model_dump(mode="json") for i in items],
        "aggregate_sentiment": bias,
        "aggregate_score": avg_score,
        "total": len(items),
    }


@app.post("/api/news/estimate-trade")
async def estimate_trade_outcome(req: ManualTradeEvalRequest) -> dict[str, Any]:
    try:
        est = await impact_estimator.evaluate_trade(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return est.model_dump(mode="json")


# --- Watchlist & Live Market Data ---
@app.get("/api/watchlist")
async def get_watchlist() -> dict[str, Any]:
    items = store.list_watchlist()
    symbols = [it.symbol for it in items]
    tickers = await lakehouse.client.fetch_live_tickers(symbols)

    enriched: list[dict[str, Any]] = []
    for it in items:
        tk = tickers.get(it.symbol, {})
        item_dict = it.model_dump()
        item_dict["exchange"] = tk.get("exchange", it.exchange)
        item_dict["last_price"] = tk.get("last_price")
        item_dict["change_24h_pct"] = tk.get("change_24h_pct")
        item_dict["volume_24h_usd"] = tk.get("volume_24h_usd")
        item_dict["funding_rate_pct"] = tk.get("funding_rate_pct")

        cached = lakehouse.query_ohlcv_duckdb(it.symbol, "30m")
        if cached.height >= 25:
            closes = cached["close"].to_numpy()
            highs = cached["high"].to_numpy()
            lows = cached["low"].to_numpy()
            e12 = float(compute_ema(closes, 12)[-1])
            e21 = float(compute_ema(closes, 21)[-1])
            last_c = float(tk.get("last_price") or closes[-1])
            item_dict["ema_12"] = round(e12, 4)
            item_dict["ema_21"] = round(e21, 4)
            item_dict["regime"] = classify_regime_series(closes[-60:], highs[-60:], lows[-60:])[-1]
            item_dict["trend_bias"] = (
                "BULLISH" if (last_c > e12 > e21) else ("BEARISH" if (last_c < e12 < e21) else "NEUTRAL")
            )
        enriched.append(item_dict)

    return {"items": enriched, "active_exchange": lakehouse.client.active_exchange}


@app.post("/api/watchlist")
async def add_watchlist_item(item: WatchlistItem) -> dict[str, Any]:
    saved = store.upsert_watchlist_item(item)
    return {"item": saved.model_dump()}


@app.delete("/api/watchlist/{symbol}")
async def remove_watchlist_item(symbol: str) -> dict[str, Any]:
    removed = store.delete_watchlist_item(symbol)
    if not removed:
        raise HTTPException(status_code=404, detail=f"{symbol} not found in watchlist")
    return {"deleted": symbol.upper()}


@app.get("/api/market/candles/{symbol}")
async def get_market_candles(
    symbol: str,
    timeframe: Timeframe = Query(default="30m"),
    htf_timeframe: Timeframe = Query(default="4h"),
    days: int = Query(default=30, ge=3, le=365),
    limit: int = Query(default=400, ge=50, le=2000),
) -> dict[str, Any]:
    ltf_df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=days, refresh_tail=True)
    htf_df, _ = await lakehouse.ensure_ohlcv(symbol.upper(), htf_timeframe, days=max(days, 45), refresh_tail=True)

    if ltf_df.height == 0:
        raise HTTPException(status_code=503, detail=f"No candles available for {symbol}")

    closes = ltf_df["close"].to_numpy()
    highs = ltf_df["high"].to_numpy()
    lows = ltf_df["low"].to_numpy()
    ema12 = compute_ema(closes, 12)
    ema21 = compute_ema(closes, 21)
    regimes = classify_regime_series(closes, highs, lows)
    key_levels = extract_recent_confirmed_levels(htf_df, timeframe=htf_timeframe, pivot_window=3, max_levels=6)

    start_i = max(0, ltf_df.height - limit)
    sliced = ltf_df.slice(start_i)
    e12_s = ema12[start_i:]
    e21_s = ema21[start_i:]

    candles = []
    for idx, row in enumerate(sliced.iter_rows(named=True)):
        candles.append(
            {
                "time": int(row["timestamp"] // 1000),
                "open": round(float(row["open"]), 4),
                "high": round(float(row["high"]), 4),
                "low": round(float(row["low"]), 4),
                "close": round(float(row["close"]), 4),
                "volume": round(float(row["volume"]), 4),
                "ema12": round(float(e12_s[idx]), 4),
                "ema21": round(float(e21_s[idx]), 4),
            }
        )

    ml_long = ml_brain.predict_bar_confidence(ltf_df, htf_df, ltf_df.height - 1, "LONG")
    ml_short = ml_brain.predict_bar_confidence(ltf_df, htf_df, ltf_df.height - 1, "SHORT")

    return {
        "symbol": symbol.upper(),
        "timeframe": timeframe,
        "htf_timeframe": htf_timeframe,
        "source": src,
        "regime": regimes[-1] if regimes else "UNKNOWN",
        "ml_long_confidence": ml_long,
        "ml_short_confidence": ml_short,
        "key_levels": key_levels,
        "candles": candles,
    }


# --- Strategies & Natural-Language Compiler ---
@app.get("/api/strategies")
async def list_strategies() -> dict[str, Any]:
    return {"strategies": [s.model_dump() for s in store.list_strategies()]}


@app.post("/api/strategies")
async def save_strategy(spec: StrategySpec) -> dict[str, Any]:
    saved = store.save_strategy(spec)
    return {"strategy": saved.model_dump()}


@app.post("/api/strategies/compile")
async def compile_strategy(req: CompilePromptRequest) -> dict[str, Any]:
    res = await compile_natural_language_strategy(req.prompt, router=mesh_router, default_symbol=req.default_symbol)
    spec: StrategySpec = res["strategy"]
    return {
        "strategy": spec.model_dump(),
        "compiler_used": res["compiler_used"],
        "audit_notes": res["audit_notes"],
    }


# --- Anti-Lookahead Backtesting, Multi-Pair Portfolio & 2D Sensitivity Sweep ---
async def _get_red_folder_timestamps() -> list[int]:
    try:
        events = await news_aggregator.get_macro_calendar()
        return [e.timestamp_ms for e in events if e.impact == "HIGH" or e.crypto_sensitivity == "CRITICAL"]
    except Exception:
        return []


@app.post("/api/backtest/run")
async def execute_backtest(req: BacktestRequest) -> dict[str, Any]:
    sym = req.symbol.upper()
    ltf_df, src = await lakehouse.ensure_ohlcv(sym, req.strategy.execution_timeframe, days=req.days, refresh_tail=True)
    htf_df, _ = await lakehouse.ensure_ohlcv(sym, req.strategy.htf_timeframe, days=req.days + 15, refresh_tail=True)
    red_ts = await _get_red_folder_timestamps()

    try:
        report = run_backtest(
            ltf_df=ltf_df,
            htf_df=htf_df,
            spec=req.strategy,
            symbol=sym,
            exchange_source=src,
            initial_capital=req.initial_capital,
            compute_monte_carlo=req.run_monte_carlo,
            monte_carlo_runs=req.monte_carlo_runs,
            start_date=req.start_date,
            end_date=req.end_date,
            red_folder_timestamps_ms=red_ts,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    store.save_strategy(req.strategy)
    store.save_backtest(report)
    return report.model_dump(mode="json")


@app.post("/api/backtest/portfolio")
async def execute_portfolio_backtest(req: PortfolioBacktestRequest) -> dict[str, Any]:
    datasets = []
    for sym in req.symbols[:8]:
        s_up = sym.upper()
        ltf_df, src = await lakehouse.ensure_ohlcv(s_up, req.strategy.execution_timeframe, days=req.days, refresh_tail=True)
        htf_df, _ = await lakehouse.ensure_ohlcv(s_up, req.strategy.htf_timeframe, days=req.days + 15, refresh_tail=True)
        datasets.append((s_up, ltf_df, htf_df, src))
    red_ts = await _get_red_folder_timestamps()
    return run_portfolio_backtest(datasets, req.strategy, initial_capital=req.initial_capital, red_folder_timestamps_ms=red_ts)


@app.post("/api/backtest/sweep")
async def execute_parameter_sweep(req: ParameterSweepRequest) -> dict[str, Any]:
    sym = req.symbol.upper()
    ltf_df, _ = await lakehouse.ensure_ohlcv(sym, req.strategy.execution_timeframe, days=req.days, refresh_tail=True)
    htf_df, _ = await lakehouse.ensure_ohlcv(sym, req.strategy.htf_timeframe, days=req.days + 15, refresh_tail=True)
    return run_parameter_sweep(
        ltf_df=ltf_df,
        htf_df=htf_df,
        spec=req.strategy,
        symbol=sym,
        x_param=req.x_param,
        x_values=req.x_values,
        y_param=req.y_param,
        y_values=req.y_values,
        initial_capital=req.initial_capital,
    )


@app.get("/api/backtest/history")
async def backtest_history(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
    return {"runs": store.list_backtests(limit=limit)}


# --- Trader Profile, Live Setup Scanner & Daily Digest ---
@app.get("/api/profile")
async def get_profile() -> dict[str, Any]:
    return store.get_profile().model_dump()


@app.put("/api/profile")
async def update_profile(profile: TraderProfile) -> dict[str, Any]:
    return store.save_profile(profile).model_dump()


@app.post("/api/scanner/scan")
async def run_live_scan(
    lookback_bars: int = Query(default=140, ge=10, le=500),
    dispatch_external: bool = Query(default=False),
) -> dict[str, Any]:
    res = await scanner.scan_profile(lookback_trigger_bars=lookback_bars, dispatch_external=dispatch_external)
    next_red = await news_aggregator.get_next_high_impact_event()
    if next_red and next_red.minutes_until <= 360:
        res["macro_warning"] = (
            f"Upcoming {next_red.impact} {next_red.country} catalyst: {next_red.title} in {next_red.minutes_until}m "
            f"(~{next_red.expected_atr_multiplier:.2f}x ATR volatility expansion)."
        )
    else:
        res["macro_warning"] = None
    return res


@app.get("/api/scanner/daily-digest")
async def daily_digest() -> dict[str, Any]:
    return await scanner.build_daily_digest()


# --- Accountability Trade Journal & Manual Entered Trades ---
@app.post("/api/journal/manual-trade")
async def log_manual_entered_trade(req: ManualTradeCreateRequest) -> dict[str, Any]:
    risk_unit = abs(req.entry_price - req.stop_loss)
    if risk_unit <= 1e-9:
        raise HTTPException(status_code=400, detail="Stop loss must differ from entry price")

    tps = req.take_profits or [
        round(req.entry_price + rr * risk_unit, 4) if req.direction == "LONG" else round(req.entry_price - rr * risk_unit, 4)
        for rr in (1.5, 2.5, 3.5)
    ]
    max_risk_usd = req.account_equity_usd * (req.risk_per_trade_pct / 100.0)
    units = max_risk_usd / risk_unit
    notional = units * req.entry_price
    rr1 = round(abs(tps[0] - req.entry_price) / risk_unit, 2)

    next_red = await news_aggregator.get_next_high_impact_event()
    news_warn = (
        f"Red-Folder Warning: {next_red.title} ({next_red.country}) in {next_red.minutes_until}m"
        if next_red and next_red.minutes_until <= 24 * 60
        else None
    )

    alert = TradeSetupAlert(
        alert_id=f"man_{uuid.uuid4().hex[:10]}",
        candle_time_ms=int(datetime.now(timezone.utc).timestamp() * 1000),
        strategy_id="manual_entered",
        strategy_name=req.strategy_name,
        symbol=req.symbol.upper(),
        timeframe=req.timeframe,
        htf_timeframe=req.htf_timeframe,
        direction=req.direction,
        entry_price=round(req.entry_price, 4),
        entry_zone_low=round(req.entry_price * 0.999, 4),
        entry_zone_high=round(req.entry_price * 1.001, 4),
        stop_loss=round(req.stop_loss, 4),
        take_profits=[round(p, 4) for p in tps],
        risk_reward_primary=rr1,
        recommended_position_units=round(units, 5),
        recommended_notional_usd=round(notional, 2),
        max_risk_usd=round(max_risk_usd, 2),
        backtest_ev_r=0.0,
        ml_confidence=0.55,
        regime="UNKNOWN",
        rationale=[f"Manually entered {req.direction} position logged for live outcome & news collision tracking."],
        news_risk_warning=news_warn,
        status="TAKEN",
        user_notes=req.notes,
        actual_entry_price=round(req.entry_price, 4),
    )
    saved = store.save_alert(alert)
    return {
        "alert": saved.model_dump(mode="json"),
        "leakage": journal_service.compute_leakage_report().model_dump(mode="json"),
    }


@app.get("/api/journal/alerts")
async def list_journal_alerts(
    symbol: str | None = Query(default=None),
    refresh_shadows: bool = Query(default=False),
) -> dict[str, Any]:
    if refresh_shadows:
        alerts = await journal_service.refresh_shadow_outcomes()
    else:
        alerts = store.list_alerts(limit=100, symbol=symbol)
    return {
        "alerts": [a.model_dump(mode="json") for a in alerts],
        "leakage": journal_service.compute_leakage_report().model_dump(mode="json"),
    }


@app.patch("/api/journal/alerts/{alert_id}")
async def update_journal_alert(alert_id: str, update: JournalUpdateRequest) -> dict[str, Any]:
    try:
        updated = journal_service.update_alert_journal(alert_id, update)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "alert": updated.model_dump(mode="json"),
        "leakage": journal_service.compute_leakage_report().model_dump(mode="json"),
    }


@app.get("/api/journal/leakage")
async def get_leakage_report() -> dict[str, Any]:
    return journal_service.compute_leakage_report().model_dump(mode="json")


# --- Dual-Brain Quant ML & AI Crypto Consultant ---
@app.get("/api/ml/status")
async def get_ml_status() -> dict[str, Any]:
    return ml_brain.status.model_dump(mode="json")


@app.post("/api/ml/train")
async def train_ml_brain(req: TrainMLRequest) -> dict[str, Any]:
    datasets = []
    for sym in req.symbols:
        ltf_df, _ = await lakehouse.ensure_ohlcv(sym.upper(), req.timeframe, days=req.days, refresh_tail=True)
        htf_df, _ = await lakehouse.ensure_ohlcv(sym.upper(), req.htf_timeframe, days=req.days + 15, refresh_tail=True)
        datasets.append((sym.upper(), ltf_df, htf_df))
    status = ml_brain.train_on_datasets(datasets, horizon_bars=24, n_splits=4)
    return status.model_dump(mode="json")


@app.post("/api/consultant/query")
async def query_consultant(req: ConsultantQueryRequest) -> dict[str, Any]:
    res = await consultant.answer(req)
    return res.model_dump(mode="json")


# --- Live Watchlist WebSocket Stream ---
@app.websocket("/ws/tickers")
async def websocket_tickers(ws: WebSocket) -> None:
    await ws.accept()
    try:
        while True:
            symbols = [it.symbol for it in store.list_watchlist()]
            tickers = await lakehouse.client.fetch_live_tickers(symbols)
            await ws.send_json(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "active_exchange": lakehouse.client.active_exchange,
                    "tickers": tickers,
                }
            )
            await asyncio.sleep(5.0)
    except WebSocketDisconnect:
        return
    except Exception:
        return
