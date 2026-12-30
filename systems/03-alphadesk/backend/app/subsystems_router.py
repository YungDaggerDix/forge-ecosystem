"""Batch B/C subsystem REST surface: MacroPulse (M1), DerivPulse (M2), ChartForge (M3), EdgeStats (M4), SignalRelay (M6)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
import httpx
from pydantic import BaseModel

from app.chartforge.engine import compute_smc_overlays, replay_window, simulate_replay_order
from app.config import settings
from app.derivpulse.engine import DerivPulseClient, candle_cvd, estimate_liquidation_clusters
from app.edgestats.engine import compute_edgestats, tear_sheet_markdown
from app.macropulse.engine import MacroPulseEngine, compute_reaction_matrix, recurring_us_schedule, session_status, to_ics
from app.signalrelay.engine import SignalRelay


class ExchangeSyncRequest(BaseModel):
    venue: str = "HYPERLIQUID"
    wallet_address: str = ""
    api_key: str = ""
    api_secret: str = ""
    symbol: str = "BTCUSDT"
    csv_text: str = ""
    default_risk_usd: float = 100.0


class ReplayOrderRequest(BaseModel):
    symbol: str = "BTCUSDT"
    timeframe: str = "1h"
    days: int = 60
    cursor: int
    side: str = "LONG"
    entry: float
    stop: float
    target: float


class BroadcastRequest(BaseModel):
    alert: dict[str, Any] | None = None
    alert_id: str | None = None


class JoinRequest(BaseModel):
    license_key: str | None = None


def build_subsystems_router(store: Any, lakehouse: Any, news_aggregator: Any) -> APIRouter:
    router = APIRouter()
    settings.ensure_dirs()
    macro = MacroPulseEngine(settings.data_dir)
    deriv = DerivPulseClient(ttl_sec=60.0)
    relay = SignalRelay(settings.data_dir)
    reaction_cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}

    # ---------------- M1 MacroPulse ----------------
    @router.get("/api/macropulse/calendar")
    async def macropulse_calendar(
        impact: str = Query(default="ALL"), currency: str = Query(default="ALL"), refresh: bool = Query(default=False)
    ) -> dict[str, Any]:
        raw, source = await news_aggregator.get_raw_calendar_items(force_refresh=refresh)
        events = macro.enrich(raw)
        if impact.upper() != "ALL":
            allowed = set(impact.upper().split(","))
            events = [e for e in events if e["impact"] in allowed]
        if currency.upper() != "ALL":
            allowed_c = set(currency.upper().split(","))
            events = [e for e in events if e["country"] in allowed_c]
        nxt = next((e for e in events if e["minutes_until"] >= 0 and e["impact"] == "HIGH"), None)
        return {
            "events": events,
            "total": len(events),
            "source": source,
            "next_high_impact": nxt,
            "currencies": sorted({e["country"] for e in events}),
            "sessions": session_status(),
        }

    @router.get("/api/macropulse/calendar.ics", response_class=PlainTextResponse)
    async def macropulse_ics(impact: str = Query(default="HIGH")) -> PlainTextResponse:
        raw, _ = await news_aggregator.get_raw_calendar_items()
        events = macro.enrich(raw)
        if impact.upper() != "ALL":
            events = [e for e in events if e["impact"] in set(impact.upper().split(","))]
        return PlainTextResponse(to_ics(events), media_type="text/calendar")

    @router.get("/api/macropulse/reaction-matrix")
    async def macropulse_reaction(symbol: str = Query(default="BTCUSDT"), days: int = Query(default=365, ge=60, le=730)) -> dict[str, Any]:
        import time as _t

        key = f"{symbol.upper()}:{days}"
        hit = reaction_cache.get(key)
        if hit and _t.monotonic() - hit[0] < 3600:
            rows = hit[1]
            src = "cache"
        else:
            df, src = await lakehouse.ensure_ohlcv(symbol.upper(), "1h", days=days, refresh_tail=True)
            today = datetime.now(timezone.utc).date()
            events = recurring_us_schedule(today - timedelta(days=days), today)
            rows = compute_reaction_matrix(df, events)
            reaction_cache[key] = (_t.monotonic(), rows)
        return {
            "symbol": symbol.upper(),
            "window_days": days,
            "source": src,
            "rows": rows,
            "method": "Forward returns from the last 1h close at/before each release (zero lookahead). CPI/PCE dates approximate.",
        }

    @router.get("/api/macropulse/sessions")
    async def macropulse_sessions() -> dict[str, Any]:
        return {"sessions": session_status(), "utc_now": datetime.now(timezone.utc).isoformat()}

    # ---------------- M2 DerivPulse ----------------
    @router.get("/api/derivpulse/snapshot/{symbol}")
    async def derivpulse_snapshot(symbol: str) -> dict[str, Any]:
        return await deriv.snapshot(symbol)

    @router.get("/api/derivpulse/liquidations/{symbol}")
    async def derivpulse_liquidations(symbol: str, timeframe: str = Query(default="1h"), days: int = Query(default=21, ge=3, le=90)) -> dict[str, Any]:
        df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=days, refresh_tail=True)
        data = estimate_liquidation_clusters(df)
        data.update({"symbol": symbol.upper(), "timeframe": timeframe, "source": src})
        return data

    @router.get("/api/derivpulse/cvd/{symbol}")
    async def derivpulse_cvd(symbol: str, timeframe: str = Query(default="1h"), days: int = Query(default=14, ge=2, le=90)) -> dict[str, Any]:
        df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=days, refresh_tail=True)
        return {"symbol": symbol.upper(), "timeframe": timeframe, "source": src, "series": candle_cvd(df), "method": "estimated CLV×volume"}

    @router.get("/api/derivpulse/overview")
    async def derivpulse_overview(symbols: str = Query(default="BTCUSDT,ETHUSDT,SOLUSDT")) -> dict[str, Any]:
        import asyncio

        syms = [s.strip().upper() for s in symbols.split(",") if s.strip()][:8]
        snaps = await asyncio.gather(*(deriv.snapshot(s) for s in syms))
        return {"rows": [{"symbol": s["symbol"], **s["aggregate"], "errors": s["errors"]} for s in snaps]}

    # ---------------- M3 ChartForge ----------------
    @router.get("/api/chartforge/replay")
    async def chartforge_replay(
        symbol: str = Query(default="BTCUSDT"),
        timeframe: str = Query(default="1h"),
        days: int = Query(default=60, ge=5, le=365),
        cursor: int | None = Query(default=None),
        window: int = Query(default=300, ge=50, le=1500),
        run_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=days, refresh_tail=False)
        if df.height == 0:
            raise HTTPException(status_code=503, detail="No candles")
        cur = df.height - 1 if cursor is None else cursor
        vis, cur = replay_window(df, cur, window)
        overlays = compute_smc_overlays(vis)
        cursor_time_ms = int(vis["timestamp"][-1])
        markers: list[dict[str, Any]] = []
        if run_id:
            rep = store.get_backtest(run_id)
            if rep:
                for tr in rep.trades:
                    if tr.entry_time_ms <= cursor_time_ms:
                        markers.append({"time": tr.entry_time_ms // 1000, "kind": "ENTRY", "direction": tr.direction, "price": tr.entry_price})
                    if tr.exit_time_ms <= cursor_time_ms:
                        markers.append({"time": tr.exit_time_ms // 1000, "kind": "EXIT", "direction": tr.direction, "price": tr.exit_price, "r": tr.net_r})
        candles = [
            {"time": int(r["timestamp"] // 1000), "open": r["open"], "high": r["high"], "low": r["low"], "close": r["close"], "volume": r["volume"]}
            for r in vis.iter_rows(named=True)
        ]
        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            "source": src,
            "cursor": cur,
            "total_bars": df.height,
            "cursor_time": cursor_time_ms // 1000,
            "candles": candles,
            "overlays": overlays,
            "trade_markers": markers,
        }

    @router.post("/api/chartforge/replay/order")
    async def chartforge_order(req: ReplayOrderRequest) -> dict[str, Any]:
        df, _ = await lakehouse.ensure_ohlcv(req.symbol.upper(), req.timeframe, days=req.days, refresh_tail=False)
        if req.cursor >= df.height - 1:
            return {"status": "OPEN", "r": None, "note": "No bars revealed after cursor yet"}
        return simulate_replay_order(df.slice(req.cursor + 1), req.side.upper(), req.entry, req.stop, req.target)

    # ---------------- M4 EdgeStats ----------------
    @router.get("/api/edgestats/backtest")
    async def edgestats_backtest(run_id: str | None = Query(default=None), symbol: str | None = Query(default=None)) -> dict[str, Any]:
        rep = store.get_backtest(run_id) if run_id else store.get_latest_backtest(symbol)
        if not rep:
            raise HTTPException(status_code=404, detail="No backtest found — run one in Backtest Lab first")
        candles = lakehouse.query_ohlcv_duckdb(rep.symbol, rep.execution_timeframe)
        trades = [t.model_dump() for t in rep.trades]
        stats = compute_edgestats(trades, candles)
        title = f"{rep.strategy.name} · {rep.symbol} {rep.execution_timeframe}"
        return {"run_id": rep.run_id, "title": title, "stats": stats, "tear_sheet_markdown": tear_sheet_markdown(title, stats)}

    @router.get("/api/edgestats/journal")
    async def edgestats_journal() -> dict[str, Any]:
        alerts = store.list_alerts(limit=500)
        trades = []
        for a in alerts:
            r = a.actual_r if a.actual_r is not None else (a.shadow_outcome_r if a.shadow_status != "OPEN" else None)
            if r is None:
                continue
            ts = a.candle_time_ms
            trades.append({"direction": a.direction, "entry_time_ms": ts, "exit_time_ms": ts, "entry_price": a.entry_price, "stop_loss": a.stop_loss, "r": r, "status": a.status})
        stats = compute_edgestats(trades)
        return {"title": "Live Journal", "stats": stats, "tear_sheet_markdown": tear_sheet_markdown("Live Journal", stats)}

    # ---------------- M6 SignalRelay ----------------
    @router.get("/api/signalrelay/status")
    async def signalrelay_status() -> dict[str, Any]:
        return relay.status()

    @router.post("/api/signalrelay/broadcast")
    async def signalrelay_broadcast(req: BroadcastRequest) -> dict[str, Any]:
        alert = req.alert
        if alert is None and req.alert_id:
            a = store.get_alert(req.alert_id)
            if not a:
                raise HTTPException(status_code=404, detail="alert not found")
            alert = a.model_dump(mode="json")
        if alert is None:
            recent = store.list_alerts(limit=1)
            if not recent:
                raise HTTPException(status_code=400, detail="No alert provided and none in journal")
            alert = recent[0].model_dump(mode="json")
        return await relay.broadcast(alert)

    @router.post("/api/signalrelay/flush")
    async def signalrelay_flush() -> dict[str, Any]:
        return await relay.flush_due()

    @router.post("/api/signalrelay/join")
    async def signalrelay_join(req: JoinRequest) -> dict[str, Any]:
        return relay.join(req.license_key)

    @router.post("/api/signalrelay/telegram-webhook")
    async def signalrelay_tg_webhook(request: Request) -> dict[str, Any]:
        """Inbound Telegram callback buttons (Took / Missed / Didn't take) → journal status."""
        import os

        secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
        if not secret or request.headers.get("X-Telegram-Bot-Api-Secret-Token") != secret:
            raise HTTPException(status_code=401, detail="bad secret")
        body = await request.json()
        data = ((body.get("callback_query") or {}).get("data")) or ""
        parts = data.split(":")
        if len(parts) == 3 and parts[0] == "journal":
            a = store.get_alert(parts[1])
            if a and parts[2] in ("TAKEN", "MISSED_TRADE", "DIDNT_TAKE"):
                store.save_alert(a.model_copy(update={"status": parts[2]}))
                return {"ok": True, "updated": parts[1], "status": parts[2]}
        return {"ok": True, "ignored": True}

    # ---------------- M8 VeloFlow (velo.xyz Cross-Exchange Orderflow & Divergences) ----------------
    from app.veloflow.engine import VeloFlowEngine

    veloflow = VeloFlowEngine(ttl_sec=45.0)

    @router.get("/api/veloflow/{symbol}")
    async def veloflow_analyze(
        symbol: str,
        timeframe: str = Query(default="1h"),
        limit: int = Query(default=120, ge=30, le=200),
    ) -> dict[str, Any]:
        return await veloflow.analyze(lakehouse, symbol=symbol.upper(), timeframe=timeframe, limit=limit)

    # ---------------- M9 LiqMap (Coinglass-style 2D Thermal Liquidity Heatmap) ----------------
    from app.liqmap.engine import compute_2d_liquidity_heatmap

    @router.get("/api/liqmap/{symbol}")
    async def liqmap_2d_heatmap(
        symbol: str,
        timeframe: str = Query(default="1h"),
        days: int = Query(default=14, ge=3, le=90),
        price_bins: int = Query(default=52, ge=24, le=96),
        max_bars: int = Query(default=130, ge=40, le=220),
    ) -> dict[str, Any]:
        df, src = await lakehouse.ensure_ohlcv(symbol.upper(), timeframe, days=days, refresh_tail=True)
        out = compute_2d_liquidity_heatmap(df, price_bins=price_bins, max_bars=max_bars)
        out.update({"symbol": symbol.upper(), "timeframe": timeframe, "source": src})
        return out

    # ---------------- M10 ExchangeSync (Read-Only Account Trade Sync & Auto-Journal) ----------------
    from app.exchangesync.engine import (
        parse_exchange_csv_fills,
        sync_binance_futures_readonly,
        sync_bybit_readonly,
        sync_hyperliquid_wallet,
    )

    @router.post("/api/exchangesync/import")
    async def exchangesync_import(req: ExchangeSyncRequest) -> dict[str, Any]:
        v = req.venue.strip().upper()
        try:
            if v == "HYPERLIQUID":
                alerts = await sync_hyperliquid_wallet(req.wallet_address, default_risk_usd=req.default_risk_usd)
            elif v == "BYBIT":
                alerts = await sync_bybit_readonly(req.api_key, req.api_secret, default_risk_usd=req.default_risk_usd)
            elif v == "BINANCE":
                alerts = await sync_binance_futures_readonly(
                    req.api_key, req.api_secret, symbol=req.symbol, default_risk_usd=req.default_risk_usd
                )
            elif v in ("CSV", "CSV_IMPORT"):
                alerts = parse_exchange_csv_fills(req.csv_text, venue="CSV_IMPORT", default_risk_usd=req.default_risk_usd)
            elif v == "DEMO_SAMPLE":
                sample_csv = (
                    "id,symbol,direction,entry_price,realized_pnl,fee,time\n"
                    "demo_1,BTCUSDT,LONG,91240.0,245.50,4.20,2026-12-26T10:00:00Z\n"
                    "demo_2,ETHUSDT,SHORT,3285.0,-98.00,2.00,2026-12-27T14:00:00Z\n"
                    "demo_3,SOLUSDT,LONG,188.40,184.00,3.10,2026-12-28T09:00:00Z\n"
                    "demo_4,BTCUSDT,SHORT,94810.0,312.00,4.80,2026-12-28T20:00:00Z\n"
                )
                alerts = parse_exchange_csv_fills(sample_csv, venue="EXCHANGE_DEMO", default_risk_usd=req.default_risk_usd)
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported venue '{v}'")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Exchange API connection error: {exc}") from exc

        existing_ids = {a.alert_id for a in store.list_alerts(limit=500)}
        imported = 0
        for a in alerts:
            store.save_alert(a)
            if a.alert_id not in existing_ids:
                imported += 1

        wins = sum(1 for a in alerts if (a.actual_r or 0) > 0)
        losses = sum(1 for a in alerts if (a.actual_r or 0) < 0)
        net_r = round(sum(float(a.actual_r or 0) for a in alerts), 2)
        return {
            "venue": v,
            "fetched_fills": len(alerts),
            "newly_logged_to_journal": imported,
            "wins": wins,
            "losses": losses,
            "net_r": net_r,
            "trades": [a.model_dump(mode="json") for a in alerts[:20]],
        }

    return router
