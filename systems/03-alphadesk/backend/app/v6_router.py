"""AlphaDesk Quant v6 Mega-Router — exposes Wave 1–4 roadmap endpoints across Domains A–J."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.clonecat_hub.engine import (
    build_finviz_crypto_heatmap,
    compute_ict_killzones,
    fetch_defi_tvl_and_catalysts,
    fetch_hyperliquid_whale_positions,
    parse_external_trade_signal,
    parse_tradingview_webhook,
    run_safe_lakehouse_sql,
    score_headline_sentiment,
    simulate_dca_grid_bot,
)
from app.quant_v6.analytics import (
    audit_ohlcv_data_integrity,
    build_trade_plan_card,
    compute_cross_asset_correlation,
    diff_strategies,
    enrich_backtest_v6_diagnostics,
)
from app.quant_v6.batch import (
    VENUE_FEE_TIERS,
    export_backtest_trades_csv,
    optimize_tp_and_swing_anti_overfit,
    run_batch_multi_pair_robustness,
)
from app.quant_v6.journal_pro import (
    EMOTION_TAGS,
    MISTAKE_TAXONOMY,
    build_weekly_review_and_track_record,
    evaluate_prop_firm_challenge,
    export_sars_fifo_tax_csv,
    parse_tradezella_or_tradervue_csv,
    reconstruct_round_trips,
    sync_bitget_readonly,
    sync_okx_readonly,
)
from app.quant_v6.orderflow_pro import (
    LIQMAP_RANGE_CONFIG,
    classify_orderflow_regime,
    compute_liqmap_pro_analytics,
    scan_funding_heatmap_and_arb,
    scan_veloflow_divergences_all_pairs,
)
from app.quant_v6.pinescript import export_to_pinescript_v6, generate_strategy_rulebook, import_from_pinescript
from app.quant_v6.prompt_library import VETTED_NL_PROMPTS, score_nl_compilation, search_vault_nl
from app.quant_v6.roadmap_ledger import get_roadmap_400_summary
from packages.shared_schemas.alphadesk import BacktestReport, StrategySpec, Timeframe


class StrategyDiffRequest(BaseModel):
    spec_a: StrategySpec
    spec_b: StrategySpec


class PineImportRequest(BaseModel):
    pine_code: str
    default_symbol: str = "BTCUSDT"


class BatchRobustnessRequest(BaseModel):
    strategy: StrategySpec
    symbols: list[str] = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "LINKUSDT"]
    window_days: int = 120
    initial_capital: float = 10_000.0


class OptimizeAntiOverfitRequest(BaseModel):
    strategy: StrategySpec
    symbol: str = "BTCUSDT"
    window_days: int = 180


class TradePlanRequest(BaseModel):
    symbol: str = "BTCUSDT"
    direction: str = "LONG"
    entry_price: float
    stop_loss: float
    take_profits: list[float]
    account_equity_usd: float = 10_000.0
    risk_pct: float = 1.0


class SignalParseRequest(BaseModel):
    text: str
    account_equity_usd: float = 10_000.0
    risk_pct: float = 1.0


class GridDcaRequest(BaseModel):
    symbol: str = "BTCUSDT"
    timeframe: Timeframe = "1h"
    days: int = 60
    mode: str = "GRID"
    initial_capital: float = 10_000.0
    grids: int = 10
    range_pct: float = 12.0


class SqlExplorerRequest(BaseModel):
    symbol: str = "BTCUSDT"
    timeframe: Timeframe = "4h"
    days: int = 90
    sql: str = "SELECT timestamp, open, high, low, close, volume FROM candles ORDER BY timestamp DESC LIMIT 25"


class ExchangeProSyncRequest(BaseModel):
    venue: str = "OKX"
    api_key: str = ""
    api_secret: str = ""
    passphrase: str = ""
    csv_text: str = ""
    default_risk_usd: float = 100.0


class PropFirmRequest(BaseModel):
    account_size_usd: float = 100_000.0
    profit_target_pct: float = 8.0
    daily_loss_limit_pct: float = 5.0
    max_total_loss_pct: float = 10.0
    min_trading_days: int = 4
    risk_per_r_pct: float = 1.0


class HeadlineRequest(BaseModel):
    titles: list[str]


def build_v6_router(*, store: Any, lakehouse: Any, news_aggregator: Any) -> APIRouter:
    router = APIRouter(tags=["alphadesk-v6-roadmap"])

    # ---- Roadmap Ledger & System Status (#284, #320) ----
    @router.get("/api/roadmap/400")
    def roadmap_400() -> dict[str, Any]:
        return get_roadmap_400_summary()

    @router.get("/api/status")
    def system_status() -> dict[str, Any]:
        return {
            "status": "operational",
            "version": "0.6.0",
            "subsystems": {
                "backtester_exact_1r": "online",
                "eyehawk_ai": "online",
                "veloflow_orderflow": "online",
                "liqmap_2d_heatmap": "online",
                "macropulse_calendar": "online",
                "chartforge_replay": "online",
                "edgestats_journal": "online",
                "exchangesync_readonly": "online",
                "signalrelay": "online",
                "clonecat_hub": "online",
                "forgelaunch_paystack": "online",
            },
            "storage": lakehouse.get_storage_stats(),
            "alerts_logged": len(store.list_alerts(limit=500)),
            "vault_strategies": len(store.list_strategies()),
        }

    # ---- Wave 1: Quant Diagnostics, Prompts, Pine Script v6, Batch Robustness & Optimizer ----
    @router.get("/api/v6/prompts/library")
    def get_prompt_library(category: str | None = None) -> dict[str, Any]:
        rows = [p for p in VETTED_NL_PROMPTS if not category or p["category"].lower() == category.lower()]
        return {"total": len(rows), "prompts": rows}

    @router.get("/api/v6/fee-tiers")
    def get_fee_tiers() -> dict[str, Any]:
        return {"tiers": VENUE_FEE_TIERS}

    @router.post("/api/v6/backtest/diagnostics")
    async def backtest_v6_diagnostics(report: BacktestReport) -> dict[str, Any]:
        df = None
        try:
            df, _ = await lakehouse.ensure_ohlcv(report.symbol, report.execution_timeframe, days=60, refresh_tail=False)
        except Exception:
            df = None
        return enrich_backtest_v6_diagnostics(report, df)

    @router.post("/api/v6/backtest/export-csv")
    def export_bt_csv(report: BacktestReport) -> PlainTextResponse:
        return PlainTextResponse(
            content=export_backtest_trades_csv(report),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="alphadesk_{report.symbol}_trades.csv"'},
        )

    @router.post("/api/v6/backtest/batch-robustness")
    async def batch_robustness(req: BatchRobustnessRequest) -> dict[str, Any]:
        return await run_batch_multi_pair_robustness(
            lakehouse, req.strategy, symbols=req.symbols, window_days=req.window_days, initial_capital=req.initial_capital
        )

    @router.post("/api/v6/backtest/optimize")
    async def optimize_strategy(req: OptimizeAntiOverfitRequest) -> dict[str, Any]:
        return await optimize_tp_and_swing_anti_overfit(
            lakehouse, req.strategy, symbol=req.symbol, window_days=req.window_days
        )

    @router.post("/api/v6/strategy/diff")
    def strategy_diff(req: StrategyDiffRequest) -> dict[str, Any]:
        return diff_strategies(req.spec_a, req.spec_b)

    @router.post("/api/v6/strategy/rulebook")
    def strategy_rulebook(spec: StrategySpec) -> dict[str, str]:
        return {"markdown": generate_strategy_rulebook(spec)}

    @router.post("/api/v6/pinescript/export")
    def pine_export(spec: StrategySpec) -> dict[str, str]:
        return {"pine_version": "6", "code": export_to_pinescript_v6(spec)}

    @router.post("/api/v6/pinescript/import")
    def pine_import(req: PineImportRequest) -> dict[str, Any]:
        res = import_from_pinescript(req.pine_code, default_symbol=req.default_symbol)
        return {"strategy": res["strategy"].model_dump(), "notes": res["notes"]}

    @router.get("/api/v6/vault/search")
    def vault_nl_search(q: str = Query(default="")) -> dict[str, Any]:
        all_s = store.list_strategies()
        matched = search_vault_nl(all_s, q)
        return {"query": q, "total": len(matched), "strategies": [s.model_dump() for s in matched]}

    @router.post("/api/v6/trade-plan")
    def trade_plan(req: TradePlanRequest) -> dict[str, Any]:
        return build_trade_plan_card(
            symbol=req.symbol,
            direction=req.direction,
            entry_price=req.entry_price,
            stop_loss=req.stop_loss,
            take_profits=req.take_profits,
            account_equity_usd=req.account_equity_usd,
            risk_pct=req.risk_pct,
        )

    @router.get("/api/v6/correlation")
    async def correlation_matrix(timeframe: Timeframe = Query(default="4h"), days: int = Query(default=45, ge=14, le=180)) -> dict[str, Any]:
        syms = [w.symbol for w in store.list_watchlist()][:8] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]
        smap: dict[str, Any] = {}
        for s in syms:
            try:
                df, _ = await lakehouse.ensure_ohlcv(s, timeframe, days=days, refresh_tail=False)
                smap[s] = df
            except Exception:
                continue
        return compute_cross_asset_correlation(smap)

    @router.get("/api/v6/data-integrity/{symbol}")
    async def data_integrity(symbol: str, timeframe: Timeframe = Query(default="1h")) -> dict[str, Any]:
        step_map = {"1m": 60_000, "5m": 300_000, "15m": 900_000, "30m": 1_800_000, "1h": 3_600_000, "2h": 7_200_000, "4h": 14_400_000, "1d": 86_400_000}
        df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=30, refresh_tail=False)
        return {"symbol": symbol.upper(), "timeframe": timeframe, "source": src, **audit_ohlcv_data_integrity(df, step_map.get(timeframe, 3_600_000))}

    # ---- Wave 2: Orderflow Pro & LiqMap Pro ----
    @router.get("/api/v6/orderflow/funding-heatmap")
    async def funding_heatmap() -> dict[str, Any]:
        syms = [w.symbol for w in store.list_watchlist()][:8] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "LINKUSDT"]
        return await scan_funding_heatmap_and_arb(syms)

    @router.get("/api/v6/orderflow/divergence-screener")
    async def divergence_screener(timeframe: Timeframe = Query(default="1h")) -> dict[str, Any]:
        syms = [w.symbol for w in store.list_watchlist()][:6] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "LINKUSDT"]
        return await scan_veloflow_divergences_all_pairs(lakehouse, syms, timeframe=timeframe)

    @router.get("/api/v6/liqmap-pro/{symbol}")
    async def liqmap_pro(symbol: str, range_preset: str = Query(default="3d")) -> dict[str, Any]:
        tf, days, _ = LIQMAP_RANGE_CONFIG.get(range_preset, ("1h", 7, 140))
        df, src = await lakehouse.ensure_ohlcv(symbol.upper(), tf, days=days, refresh_tail=True)
        return {"symbol": symbol.upper(), "timeframe": tf, "source": src, **compute_liqmap_pro_analytics(df, range_preset=range_preset)}

    # ---- Wave 3: Journal Pro (OKX/Bitget/TradeZella, SARS Tax ZAR, Prop Firm, Psychology, POPIA) ----
    @router.post("/api/v6/exchangesync/pro")
    async def exchangesync_pro(req: ExchangeProSyncRequest) -> dict[str, Any]:
        v = req.venue.upper().strip()
        try:
            if v == "OKX":
                alerts = await sync_okx_readonly(req.api_key, req.api_secret, req.passphrase, default_risk_usd=req.default_risk_usd)
            elif v == "BITGET":
                alerts = await sync_bitget_readonly(req.api_key, req.api_secret, req.passphrase, default_risk_usd=req.default_risk_usd)
            elif v in ("TRADEZELLA", "TRADERVUE"):
                alerts = parse_tradezella_or_tradervue_csv(req.csv_text, default_risk_usd=req.default_risk_usd)
            else:
                raise ValueError(f"Unsupported Pro sync venue: {v}")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Exchange sync error: {exc}") from exc
        for a in alerts:
            store.save_alert(a)
        return {"venue": v, "imported": len(alerts), "trades": [a.model_dump(mode="json") for a in alerts[:20]]}

    @router.get("/api/v6/journal/sars-tax-export")
    def sars_tax_export(usd_to_zar: float = Query(default=18.65, gt=1.0, le=100.0)) -> dict[str, Any]:
        return export_sars_fifo_tax_csv(store.list_alerts(limit=500), usd_to_zar=usd_to_zar)

    @router.post("/api/v6/journal/prop-firm")
    def prop_firm_tracker(req: PropFirmRequest) -> dict[str, Any]:
        return evaluate_prop_firm_challenge(
            store.list_alerts(limit=500),
            account_size_usd=req.account_size_usd,
            profit_target_pct=req.profit_target_pct,
            daily_loss_limit_pct=req.daily_loss_limit_pct,
            max_total_loss_pct=req.max_total_loss_pct,
            min_trading_days=req.min_trading_days,
            risk_per_r_pct=req.risk_per_r_pct,
        )

    @router.get("/api/v6/journal/weekly-review")
    def weekly_review(monthly_goal_r: float = Query(default=12.0, gt=0.5)) -> dict[str, Any]:
        return {
            **build_weekly_review_and_track_record(store.list_alerts(limit=500), monthly_goal_r=monthly_goal_r),
            "mistake_taxonomy": MISTAKE_TAXONOMY,
            "emotion_tags": EMOTION_TAGS,
        }

    @router.get("/api/privacy/export")
    def popia_gdpr_export() -> dict[str, Any]:
        return {
            "standard": "POPIA / GDPR Portable Data Export",
            "profile": store.get_profile().model_dump(mode="json"),
            "watchlist": [w.model_dump(mode="json") for w in store.list_watchlist()],
            "vault_strategies": [s.model_dump(mode="json") for s in store.list_strategies()],
            "journal_alerts": [a.model_dump(mode="json") for a in store.list_alerts(limit=500)],
        }

    # ---- Wave 4: CloneCat Hub Subsystems ----
    @router.get("/api/clonecat/heatmap")
    async def clonecat_heatmap() -> dict[str, Any]:
        syms = list(
            dict.fromkeys(
                [w.symbol for w in store.list_watchlist()]
                + ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "AVAXUSDT", "LINKUSDT", "SUIUSDT", "ARBUSDT", "AAVEUSDT", "PEPEUSDT"]
            )
        )
        tickers = await lakehouse.client.fetch_live_tickers(syms)
        return build_finviz_crypto_heatmap(tickers)

    @router.get("/api/clonecat/killzones")
    def clonecat_killzones() -> dict[str, Any]:
        return compute_ict_killzones()

    @router.get("/api/clonecat/defi-catalysts")
    async def clonecat_defi_catalysts() -> dict[str, Any]:
        return await fetch_defi_tvl_and_catalysts()

    @router.post("/api/clonecat/sentiment")
    def clonecat_sentiment(req: HeadlineRequest) -> dict[str, Any]:
        return {"items": [score_headline_sentiment(t) for t in req.titles[:30]]}

    @router.post("/api/webhooks/tradingview")
    def tradingview_webhook(payload: dict[str, Any]) -> dict[str, Any]:
        alert = parse_tradingview_webhook(payload)
        store.save_alert(alert)
        return {"accepted": True, "alert_id": alert.alert_id, "alert": alert.model_dump(mode="json")}

    @router.post("/api/clonecat/parse-signal")
    def parse_signal_endpoint(req: SignalParseRequest) -> dict[str, Any]:
        return parse_external_trade_signal(req.text, account_equity_usd=req.account_equity_usd, risk_pct=req.risk_pct)

    @router.post("/api/clonecat/grid-dca-sim")
    async def grid_dca_sim(req: GridDcaRequest) -> dict[str, Any]:
        df, src = await lakehouse.ensure_ohlcv(req.symbol.upper(), req.timeframe, days=req.days, refresh_tail=False)
        return {"symbol": req.symbol.upper(), "source": src, **simulate_dca_grid_bot(df, mode=req.mode, initial_capital=req.initial_capital, grids=req.grids, range_pct=req.range_pct)}

    @router.get("/api/clonecat/hyperliquid-whale")
    async def hyperliquid_whale(wallet: str = Query(..., min_length=42, max_length=42)) -> dict[str, Any]:
        try:
            return await fetch_hyperliquid_whale_positions(wallet)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Hyperliquid API error: {exc}") from exc

    @router.post("/api/clonecat/sql-explorer")
    async def sql_explorer(req: SqlExplorerRequest) -> dict[str, Any]:
        df, src = await lakehouse.ensure_ohlcv(req.symbol.upper(), req.timeframe, days=req.days, refresh_tail=False)
        try:
            return {"symbol": req.symbol.upper(), "source": src, **run_safe_lakehouse_sql(df, req.sql)}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"SQL execution error: {exc}") from exc

    return router
