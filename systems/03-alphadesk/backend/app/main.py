"""AlphaDesk Quant v2 — FastAPI REST & Live WebSocket Backend."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

import numpy as np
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
    compute_atr,
    compute_ema,
    compute_rsi,
    detect_causal_liquidity_sweeps,
    detect_causal_market_structure_break,
    extract_recent_confirmed_levels,
)
from app.strategy.nl_compiler import autofill_execution_criteria, compile_natural_language_strategy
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
    StrategyVaultMeta,
    Timeframe,
    TradeSetupAlert,
    TraderProfile,
    WatchlistItem,
)


app = FastAPI(
    title="AlphaDesk Quant v6 API",
    description=(
        "Free & Open-Source Institutional Crypto Quant Terminal: Empirical +EV Strategy Architect, Exact-1R "
        "Fee-Inclusive Causal Backtester, DSR/PBO Diagnostics, Pine Script v6 Export/Import, VeloFlow Multi-Exchange Orderflow, "
        "2D LiqMap Thermal Heatmap, ExchangeSync & SARS Tax Journal Pro, CloneCat Subsystems Hub & EyeHawk Screen-Aware AI."
    ),
    version="0.6.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Structured Trace-ID & Sliding-Window Per-IP Protection Middleware (#285, #287)
import uuid as _uuid  # noqa: E402
from collections import defaultdict as _dd, deque as _dq  # noqa: E402
import time as _time  # noqa: E402
from fastapi import Request as _Request  # noqa: E402
from fastapi.responses import JSONResponse as _JSONResponse  # noqa: E402

_RATE_BUCKETS: dict[str, _dq[float]] = _dd(_dq)


@app.middleware("http")
async def trace_and_rate_limit_middleware(request: _Request, call_next: Any):
    trace_id = request.headers.get("X-Trace-Id") or _uuid.uuid4().hex[:12]
    client_ip = request.client.host if request.client else "local"
    now = _time.monotonic()
    dq = _RATE_BUCKETS[client_ip]
    while dq and now - dq[0] > 60.0:
        dq.popleft()
    if len(dq) > 600:
        return _JSONResponse(status_code=429, content={"detail": "Rate limit exceeded (600 req/min)", "trace_id": trace_id})
    dq.append(now)
    response = await call_next(request)
    response.headers["X-Trace-Id"] = trace_id
    return response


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

from app.subsystems_router import build_subsystems_router  # noqa: E402
from app.v6_router import build_v6_router  # noqa: E402
from packages.apexaudit.router import build_apexaudit_router  # noqa: E402
from packages.forgelaunch.router import build_forgelaunch_router  # noqa: E402
from packages.frame.router import build_frame_router  # noqa: E402

fl_router = build_forgelaunch_router(settings.data_dir, mesh_router=mesh_router)
app.include_router(build_subsystems_router(store, lakehouse, news_aggregator))
app.include_router(build_v6_router(store=store, lakehouse=lakehouse, news_aggregator=news_aggregator))
app.include_router(fl_router)
app.include_router(
    build_apexaudit_router(
        settings.data_dir,
        public_key_provider=lambda: fl_router.gatekeeper.public_key,  # type: ignore[attr-defined]
        revoked_ids_provider=fl_router.growth.revoked_set,  # type: ignore[attr-defined]
    )
)
app.include_router(
    build_frame_router(
        settings.data_dir,
        catalog=fl_router.catalog,  # type: ignore[attr-defined]
        pulse=fl_router.pulse,  # type: ignore[attr-defined]
        gatekeeper=fl_router.gatekeeper,  # type: ignore[attr-defined]
        mesh_router=mesh_router,
        public_key_provider=lambda: fl_router.gatekeeper.public_key,  # type: ignore[attr-defined]
        revoked_ids_provider=fl_router.growth.revoked_set,  # type: ignore[attr-defined]
    )
)


class CompilePromptRequest(BaseModel):
    prompt: str
    default_symbol: str = "BTCUSDT"


class PromoteStrategyRequest(BaseModel):
    strategy: StrategySpec
    run_id: str | None = None
    symbol: str | None = None
    window_days: int | None = None
    ev_r: float | None = None
    profit_factor: float | None = None
    win_rate_pct: float | None = None
    max_drawdown_pct: float | None = None
    total_trades: int | None = None
    ev_grade: str | None = None
    arm_in_radar: bool = True
    tags: list[str] = []


class ArmRadarRequest(BaseModel):
    active_in_radar: bool
    symbols: list[str] | None = None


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
        "version": "0.4.0",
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


# --- Watchlist, Live Market Data & Multi-TF Screener ---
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
    from app.liqmap.engine import compute_2d_liquidity_heatmap
    from app.strategy.indicators import (
        compute_adx,
        compute_bollinger_bands,
        compute_ichimoku,
        compute_keltner_channels,
        compute_macd,
        compute_mfi,
        compute_obv,
        compute_stoch_rsi,
        compute_supertrend,
        compute_volume_profile_vpvr,
        compute_vwap_daily,
        detect_order_blocks_and_premium_discount,
    )

    ltf_df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=days, refresh_tail=True)
    htf_df, _ = await lakehouse.ensure_ohlcv(symbol.upper(), htf_timeframe, days=max(days, 45), refresh_tail=True)

    if ltf_df.height == 0:
        raise HTTPException(status_code=503, detail=f"No candles available for {symbol}")

    ts_arr = ltf_df["timestamp"].to_numpy()
    opens = ltf_df["open"].to_numpy()
    closes = ltf_df["close"].to_numpy()
    highs = ltf_df["high"].to_numpy()
    lows = ltf_df["low"].to_numpy()
    vols = ltf_df["volume"].to_numpy()

    ema12 = compute_ema(closes, 12)
    ema21 = compute_ema(closes, 21)
    ema50 = compute_ema(closes, 50)
    ema200 = compute_ema(closes, 200)
    bb_u, bb_m, bb_l, _ = compute_bollinger_bands(closes, 20, 2.0)
    kc_u, _, kc_l = compute_keltner_channels(highs, lows, closes, 20, 2.0)
    ichi_t, ichi_k, ichi_a, ichi_b = compute_ichimoku(highs, lows)
    st_line, st_dir = compute_supertrend(highs, lows, closes, 10, 3.0)
    vwap = compute_vwap_daily(ts_arr, highs, lows, closes, vols)
    rsi14 = compute_rsi(closes, 14)
    stoch_rsi = compute_stoch_rsi(closes, 14, 14)
    macd_line, macd_sig, macd_hist = compute_macd(closes, 12, 26, 9)
    adx14 = compute_adx(highs, lows, closes, 14)
    obv = compute_obv(closes, vols)
    mfi14 = compute_mfi(highs, lows, closes, vols, 14)

    rng_arr = np.where((highs - lows) > 1e-12, highs - lows, 1.0)
    clv = np.where((highs - lows) > 1e-12, ((closes - lows) - (highs - closes)) / rng_arr, np.sign(closes - opens))
    cvd = np.cumsum(clv * vols * closes)

    regimes = classify_regime_series(closes, highs, lows)
    key_levels = extract_recent_confirmed_levels(htf_df, timeframe=htf_timeframe, pivot_window=3, max_levels=6)
    liq_hm = compute_2d_liquidity_heatmap(ltf_df, price_bins=44, max_bars=120)

    start_i = max(0, ltf_df.height - limit)
    sliced = ltf_df.slice(start_i)
    vpvr = compute_volume_profile_vpvr(highs[start_i:], lows[start_i:], closes[start_i:], vols[start_i:], bins=24)
    smc_zones = detect_order_blocks_and_premium_discount(opens[start_i:], highs[start_i:], lows[start_i:], closes[start_i:])

    def _safe_round(val: float, digits: int = 4) -> float | None:
        return round(float(val), digits) if np.isfinite(val) else None

    candles = []
    for idx, row in enumerate(sliced.iter_rows(named=True)):
        gi = start_i + idx
        candles.append(
            {
                "time": int(row["timestamp"] // 1000),
                "open": round(float(row["open"]), 4),
                "high": round(float(row["high"]), 4),
                "low": round(float(row["low"]), 4),
                "close": round(float(row["close"]), 4),
                "volume": round(float(row["volume"]), 4),
                "ema12": round(float(ema12[gi]), 4),
                "ema21": round(float(ema21[gi]), 4),
                "ema50": round(float(ema50[gi]), 4),
                "ema200": round(float(ema200[gi]), 4),
                "bb_upper": _safe_round(bb_u[gi]),
                "bb_mid": _safe_round(bb_m[gi]),
                "bb_lower": _safe_round(bb_l[gi]),
                "kc_upper": _safe_round(kc_u[gi]),
                "kc_lower": _safe_round(kc_l[gi]),
                "ichi_tenkan": _safe_round(ichi_t[gi]),
                "ichi_kijun": _safe_round(ichi_k[gi]),
                "ichi_span_a": _safe_round(ichi_a[gi]),
                "ichi_span_b": _safe_round(ichi_b[gi]),
                "supertrend": _safe_round(st_line[gi]),
                "supertrend_dir": int(st_dir[gi]),
                "vwap": _safe_round(vwap[gi]),
                "rsi14": _safe_round(rsi14[gi], 2),
                "stoch_rsi": _safe_round(stoch_rsi[gi], 2),
                "macd": _safe_round(macd_line[gi], 4),
                "macd_signal": _safe_round(macd_sig[gi], 4),
                "macd_hist": _safe_round(macd_hist[gi], 4),
                "adx14": _safe_round(adx14[gi], 2),
                "obv": _safe_round(obv[gi], 2),
                "mfi14": _safe_round(mfi14[gi], 2),
                "cvd": _safe_round(cvd[gi], 2),
            }
        )

    split = ml_brain.predict_directional_split(ltf_df, htf_df, ltf_df.height - 1)

    return {
        "symbol": symbol.upper(),
        "timeframe": timeframe,
        "htf_timeframe": htf_timeframe,
        "source": src,
        "regime": regimes[-1] if regimes else "UNKNOWN",
        "ml_long_confidence": split["ml_long_confidence"],
        "ml_short_confidence": split["ml_short_confidence"],
        "long_ratio_pct": split["long_ratio_pct"],
        "short_ratio_pct": split["short_ratio_pct"],
        "conviction_pct": split["conviction_pct"],
        "bias_label": split["bias_label"],
        "key_levels": key_levels,
        "liq_overlay_bands": liq_hm.get("overlay_bands", []),
        "vpvr": vpvr,
        "smc_zones": smc_zones,
        "candles": candles,
    }


@app.get("/api/market/screener")
async def get_market_screener(
    timeframe: Timeframe = Query(default="4h"),
) -> dict[str, Any]:
    """Multi-pair Confluence Screener scanning watchlist coins for EMA bias, 100% ML ratio, Liquidity Sweeps & CHoCH."""
    items = store.list_watchlist()
    symbols = [it.symbol for it in items]
    tickers = await lakehouse.client.fetch_live_tickers(symbols)
    htf_tf: Timeframe = "1d" if timeframe in ("4h", "1d") else "4h"
    days_win = 90 if timeframe in ("4h", "1d") else 30

    async def _scan_one(it: WatchlistItem) -> dict[str, Any] | None:
        sym = it.symbol
        try:
            df, _ = await lakehouse.ensure_ohlcv(sym, timeframe, days=days_win, refresh_tail=True)
            htf_df, _ = await lakehouse.ensure_ohlcv(sym, htf_tf, days=max(days_win, 90), refresh_tail=True)
            if df.height < 30:
                return None
            closes = df["close"].to_numpy()
            highs = df["high"].to_numpy()
            lows = df["low"].to_numpy()
            e12 = compute_ema(closes, 12)
            e21 = compute_ema(closes, 21)
            atr14 = compute_atr(highs, lows, closes, 14)
            rsi14 = compute_rsi(closes, 14)
            bull_sw, bear_sw = detect_causal_liquidity_sweeps(highs, lows, closes, lookback=18)
            bull_msb, bear_msb = detect_causal_market_structure_break(highs, lows, closes, pivot_window=2, lookback=16)
            regimes = classify_regime_series(closes, highs, lows)
            split = ml_brain.predict_directional_split(df, htf_df, df.height - 1)

            htf_bias = "NEUTRAL"
            if htf_df.height >= 25:
                hc = htf_df["close"].to_numpy()
                he12 = float(compute_ema(hc, 12)[-1])
                he21 = float(compute_ema(hc, 21)[-1])
                htf_bias = "BULLISH" if hc[-1] > he12 > he21 else ("BEARISH" if hc[-1] < he12 < he21 else "NEUTRAL")

            tk = tickers.get(sym, {})
            last_p = float(tk.get("last_price") or closes[-1])
            ltf_bias = "BULLISH" if closes[-1] > e12[-1] > e21[-1] else ("BEARISH" if closes[-1] < e12[-1] < e21[-1] else "NEUTRAL")

            recent_bull_sw = bool(np.any(bull_sw[-6:]))
            recent_bear_sw = bool(np.any(bear_sw[-6:]))
            recent_bull_msb = bool(np.any(bull_msb[-6:]))
            recent_bear_msb = bool(np.any(bear_msb[-6:]))

            if recent_bull_sw and recent_bull_msb:
                reversal_signal = "BULL_REVERSAL_ARMED"
            elif recent_bear_sw and recent_bear_msb:
                reversal_signal = "BEAR_REVERSAL_ARMED"
            elif recent_bull_sw or recent_bear_sw:
                reversal_signal = "LIQUIDITY_SWEPT"
            elif recent_bull_msb or recent_bear_msb:
                reversal_signal = "STRUCTURE_BROKEN"
            else:
                reversal_signal = "NEUTRAL"

            return {
                "symbol": sym,
                "group_name": it.group_name,
                "last_price": round(last_p, 4),
                "change_24h_pct": tk.get("change_24h_pct"),
                "funding_rate_pct": tk.get("funding_rate_pct"),
                "volume_24h_usd": tk.get("volume_24h_usd"),
                "timeframe": timeframe,
                "htf_timeframe": htf_tf,
                "ltf_bias": ltf_bias,
                "htf_bias": htf_bias,
                "regime": regimes[-1],
                "rsi14": round(float(rsi14[-1]), 1),
                "atr_pct": round(float(atr14[-1] / max(closes[-1], 1e-9) * 100.0), 2),
                "long_ratio_pct": split["long_ratio_pct"],
                "short_ratio_pct": split["short_ratio_pct"],
                "conviction_pct": split["conviction_pct"],
                "recent_sweep": "BULL" if recent_bull_sw else ("BEAR" if recent_bear_sw else "NONE"),
                "recent_choch": "BULL" if recent_bull_msb else ("BEAR" if recent_bear_msb else "NONE"),
                "reversal_signal": reversal_signal,
            }
        except Exception:
            return None

    results = await asyncio.gather(*[_scan_one(it) for it in items[:12]])
    rows = [r for r in results if r is not None]
    return {
        "timeframe": timeframe,
        "htf_timeframe": htf_tf,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "rows": rows,
    }


# --- Strategies, Natural-Language Compiler, Smart Auto-Fill & System Vault ---
@app.get("/api/strategies")
async def list_strategies() -> dict[str, Any]:
    return {"strategies": [s.model_dump() for s in store.list_strategies()]}


@app.post("/api/strategies")
async def save_strategy(spec: StrategySpec) -> dict[str, Any]:
    saved = store.save_strategy(spec)
    return {"strategy": saved.model_dump()}


@app.delete("/api/strategies/{strategy_id}")
async def delete_strategy(strategy_id: str) -> dict[str, Any]:
    deleted = store.delete_strategy(strategy_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Strategy {strategy_id} not found")
    prof = store.get_profile()
    if strategy_id in prof.active_strategy_ids:
        prof.active_strategy_ids = [s for s in prof.active_strategy_ids if s != strategy_id]
        store.save_profile(prof)
    return {"deleted": strategy_id}


@app.get("/api/strategies/positive-ev-templates")
async def get_positive_ev_templates(
    symbol: str = Query(default="BTCUSDT"),
    timeframe: str | None = Query(default=None),
) -> dict[str, Any]:
    from app.strategy.positive_ev_finder import evaluate_and_rank_ev_templates

    ranked = await evaluate_and_rank_ev_templates(lakehouse, symbol=symbol.upper(), preferred_timeframe=timeframe)
    return {
        "symbol": symbol.upper(),
        "templates": [
            {
                **{k: v for k, v in item.items() if k != "strategy"},
                "strategy": item["strategy"].model_dump(),
            }
            for item in ranked
        ],
    }


@app.post("/api/strategies/compile")
async def compile_strategy(req: CompilePromptRequest) -> dict[str, Any]:
    from app.quant_v6.prompt_library import score_nl_compilation

    res = await compile_natural_language_strategy(
        req.prompt, router=mesh_router, default_symbol=req.default_symbol, lakehouse=lakehouse
    )
    spec: StrategySpec = res["strategy"]
    return {
        "strategy": spec.model_dump(),
        "recommended_days": res["recommended_days"],
        "compiler_used": res["compiler_used"],
        "audit_notes": res["audit_notes"],
        "verified_preview": res.get("verified_preview"),
        "compilation_confidence": score_nl_compilation(req.prompt, spec),
    }


@app.post("/api/strategies/autofill")
async def autofill_strategy_criteria(spec: StrategySpec) -> dict[str, Any]:
    filled, rec_days, rationale = autofill_execution_criteria(spec)
    return {
        "strategy": filled.model_dump(),
        "recommended_days": rec_days,
        "rationale": rationale,
    }


@app.post("/api/strategies/promote")
async def promote_strategy_to_vault(req: PromoteStrategyRequest) -> dict[str, Any]:
    """Promote a validated Backtest strategy into the persistent Strategy Vault & optionally arm on Trigger Radar."""
    spec = req.strategy.model_copy(deep=True)
    if not spec.strategy_id or spec.strategy_id.startswith("custom_"):
        spec.strategy_id = f"vault_{uuid.uuid4().hex[:8]}"
    spec.vault_meta = StrategyVaultMeta(
        in_vault=True,
        active_in_radar=req.arm_in_radar,
        promoted_from_run_id=req.run_id,
        promoted_at=datetime.now(timezone.utc).isoformat(),
        verified_symbol=(req.symbol or (spec.symbols[0] if spec.symbols else "BTCUSDT")).upper(),
        verified_window_days=req.window_days,
        verified_ev_r=req.ev_r,
        verified_pf=req.profit_factor,
        verified_win_rate_pct=req.win_rate_pct,
        verified_max_dd_pct=req.max_drawdown_pct,
        verified_trades=req.total_trades,
        verified_grade=req.ev_grade,
        tags=req.tags or [spec.execution_timeframe.upper(), spec.direction, spec.trigger_logic],
    )
    saved = store.save_strategy(spec)

    prof = store.get_profile()
    if req.arm_in_radar and saved.strategy_id not in prof.active_strategy_ids:
        prof.active_strategy_ids.append(saved.strategy_id)
        store.save_profile(prof)

    return {"strategy": saved.model_dump(), "profile": prof.model_dump()}


@app.patch("/api/strategies/{strategy_id}/radar")
async def toggle_strategy_radar(strategy_id: str, req: ArmRadarRequest) -> dict[str, Any]:
    """Arm or disarm any Vaulted Strategy on the Live Trigger Radar."""
    spec = store.get_strategy(strategy_id)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Strategy {strategy_id} not found")
    spec.vault_meta.in_vault = True
    spec.vault_meta.active_in_radar = req.active_in_radar
    if req.symbols:
        spec.symbols = [s.upper() for s in req.symbols]
    saved = store.save_strategy(spec)

    prof = store.get_profile()
    if req.active_in_radar:
        if strategy_id not in prof.active_strategy_ids:
            prof.active_strategy_ids.append(strategy_id)
    else:
        prof.active_strategy_ids = [sid for sid in prof.active_strategy_ids if sid != strategy_id]
    store.save_profile(prof)
    return {"strategy": saved.model_dump(), "profile": prof.model_dump()}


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
