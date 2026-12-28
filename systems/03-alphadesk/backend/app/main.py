"""AlphaDesk Quant — FastAPI REST & Live WebSocket Backend."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.backtest.engine import run_backtest
from app.config import settings
from app.consultant.agent import CryptoQuantConsultant
from app.data.lakehouse import ParquetLakehouse
from app.journal.service import JournalService
from app.journal.store import AlphaDeskStore
from app.ml.quant_brain import QuantMLBrain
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
    StrategySpec,
    Timeframe,
    TraderProfile,
    WatchlistItem,
)


app = FastAPI(
    title="AlphaDesk Quant API",
    description="Free & Open-Source Quantitative Crypto Backtester, MTF Trigger Scanner, Missed-Trade Journal & Dual-Brain AI Consultant.",
    version="0.1.0",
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
journal_service = JournalService(store, lakehouse)
scanner = LiveSetupScanner(store, lakehouse, ml_brain)
consultant = CryptoQuantConsultant(store, lakehouse, journal_service, ml_brain, mesh_router)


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
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "env": settings.env,
        "live_execution_enabled": settings.live_execution_enabled,
        "active_exchange": lakehouse.client.active_exchange,
        "storage": lakehouse.get_storage_stats(),
        "meshgpu": mesh_router.status_snapshot(),
        "ml_brain": ml_brain.status.model_dump(mode="json"),
    }


@app.post("/api/meshgpu/gaming-pause")
async def toggle_gaming_pause(req: GamingPauseRequest) -> dict[str, Any]:
    return mesh_router.set_gaming_pause(req.paused)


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

        # Enrich EMA 12/21 & Regime quickly from local parquet cache if present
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
                "time": int(row["timestamp"] // 1000),  # UNIX seconds for TradingView Lightweight Charts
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


# --- Anti-Lookahead Backtesting ---
@app.post("/api/backtest/run")
async def execute_backtest(req: BacktestRequest) -> dict[str, Any]:
    sym = req.symbol.upper()
    ltf_df, src = await lakehouse.ensure_ohlcv(sym, req.strategy.execution_timeframe, days=req.days, refresh_tail=True)
    htf_df, _ = await lakehouse.ensure_ohlcv(sym, req.strategy.htf_timeframe, days=req.days + 15, refresh_tail=True)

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
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    store.save_strategy(req.strategy)
    store.save_backtest(report)
    return report.model_dump(mode="json")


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
    return await scanner.scan_profile(lookback_trigger_bars=lookback_bars, dispatch_external=dispatch_external)


@app.get("/api/scanner/daily-digest")
async def daily_digest() -> dict[str, Any]:
    return await scanner.build_daily_digest()


# --- Accountability Trade Journal (Taken / Missed Trade / Didn't Take + Shadow PnL) ---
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
