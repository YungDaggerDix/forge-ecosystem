"""Comprehensive Unit & Integration Tests for AlphaDesk Quant v6 (400-Item Roadmap Waves 1–4)."""

from __future__ import annotations

from fastapi.testclient import TestClient
import numpy as np
import polars as pl
import pytest

from app.backtest.engine import run_backtest
from app.clonecat_hub.engine import (
    build_finviz_crypto_heatmap,
    compute_ict_killzones,
    parse_external_trade_signal,
    parse_tradingview_webhook,
    run_safe_lakehouse_sql,
    score_headline_sentiment,
    simulate_dca_grid_bot,
)
from app.main import app
from app.quant_v6.analytics import (
    audit_ohlcv_data_integrity,
    build_trade_plan_card,
    compute_cross_asset_correlation,
    diff_strategies,
    enrich_backtest_v6_diagnostics,
)
from app.quant_v6.batch import VENUE_FEE_TIERS, apply_venue_fee_tier, export_backtest_trades_csv
from app.quant_v6.journal_pro import (
    build_weekly_review_and_track_record,
    evaluate_prop_firm_challenge,
    export_sars_fifo_tax_csv,
    parse_tradezella_or_tradervue_csv,
    reconstruct_round_trips,
)
from app.quant_v6.orderflow_pro import classify_orderflow_regime, compute_liqmap_pro_analytics, compute_normalized_cvd_zscore
from app.quant_v6.pinescript import export_to_pinescript_v6, generate_strategy_rulebook, import_from_pinescript
from app.quant_v6.prompt_library import VETTED_NL_PROMPTS, score_nl_compilation, search_vault_nl
from app.quant_v6.roadmap_ledger import get_roadmap_400_summary
from app.strategy.indicators import (
    compute_heikin_ashi,
    compute_ichimoku,
    compute_keltner_channels,
    compute_mfi,
    compute_obv,
    compute_stoch_rsi,
    compute_volume_profile_vpvr,
    compute_williams_fractals,
    detect_order_blocks_and_premium_discount,
)
from app.strategy.positive_ev_finder import get_curated_ev_blueprints


def _synthetic_df(n: int = 240, step_ms: int = 3_600_000, seed: int = 123) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    t0 = 1_735_000_000_000
    ts = [t0 + i * step_ms for i in range(n)]
    x = np.arange(n, dtype=float)
    close = 95_000.0 + 1600.0 * np.sin(x / 8.0) + 12.0 * x + rng.normal(0, 75, n)
    op = np.roll(close, 1)
    op[0] = close[0]
    hi = np.maximum(op, close) + rng.uniform(50, 240, n)
    lo = np.minimum(op, close) - rng.uniform(50, 240, n)
    vol = rng.uniform(100, 900, n)
    return pl.DataFrame(
        {
            "timestamp": ts,
            "close_timestamp": [t + step_ms - 1 for t in ts],
            "open": op,
            "high": hi,
            "low": lo,
            "close": close,
            "volume": vol,
        }
    )


def test_wave1_quant_diagnostics_pinescript_and_prompts() -> None:
    df = _synthetic_df(320, 3_600_000)
    htf = _synthetic_df(100, 14_400_000)
    bps = get_curated_ev_blueprints("BTCUSDT")
    spec = bps[0].model_copy(update={"execution_timeframe": "1h", "htf_timeframe": "4h", "entry_order_type": "MARKET_NEXT_OPEN"})
    spec_tier = apply_venue_fee_tier(spec, "HYPERLIQUID_MAKER")
    assert spec_tier.friction.maker_fee_bps == VENUE_FEE_TIERS["HYPERLIQUID_MAKER"]["maker_fee_bps"]

    rep = run_backtest(ltf_df=df, htf_df=htf, spec=spec_tier, symbol="BTCUSDT", exchange_source="unit")
    diag = enrich_backtest_v6_diagnostics(rep, df)
    assert "deflated_sharpe" in diag
    assert "significance" in diag
    assert "quarter_kelly" in diag
    assert "health_cusum" in diag
    assert "devils_advocate" in diag
    assert "double_fee_stress" in diag["benchmarks_and_stress"]

    csv_out = export_backtest_trades_csv(rep)
    assert "trade_index,symbol,direction" in csv_out

    pine = export_to_pinescript_v6(spec)
    assert "//@version=6" in pine
    assert "strategy.entry" in pine
    imp = import_from_pinescript(pine, default_symbol="ETHUSDT")
    assert imp["strategy"].symbols == ["ETHUSDT"]

    rb = generate_strategy_rulebook(spec, rep)
    assert "# Strategy Rulebook:" in rb

    d = diff_strategies(bps[0], bps[1])
    assert d["diff_count"] >= 1

    assert len(VETTED_NL_PROMPTS) == 50
    conf = score_nl_compilation("4h reversal limit fvg exact 1R tp 1.5, 2.5", spec)
    assert conf["confidence_pct"] == 100
    assert len(search_vault_nl(bps, "4h")) >= 1

    card = build_trade_plan_card("BTCUSDT", "LONG", 95000, 94000, [96500, 98000])
    assert card["rr_multiples"] == [1.5, 3.0]

    corr = compute_cross_asset_correlation({"BTCUSDT": df, "ETHUSDT": _synthetic_df(320, 3_600_000, seed=123)})
    assert corr["matrix"][0][1] > 0.99
    integ = audit_ohlcv_data_integrity(df, 3_600_000)
    assert integ["healthy"] is True


def test_wave2_indicators_correctness_and_orderflow_liqmap_pro() -> None:
    df = _synthetic_df(160)
    op = df["open"].to_numpy()
    hi = df["high"].to_numpy()
    lo = df["low"].to_numpy()
    cl = df["close"].to_numpy()
    vol = df["volume"].to_numpy()

    tenkan, kijun, span_a, span_b = compute_ichimoku(hi, lo)
    assert np.isfinite(tenkan[-1]) and np.isfinite(kijun[-1]) and np.isfinite(span_a[-1]) and np.isfinite(span_b[-1])

    kc_u, kc_m, kc_l = compute_keltner_channels(hi, lo, cl)
    assert kc_u[-1] > kc_m[-1] > kc_l[-1]

    srsi = compute_stoch_rsi(cl)
    assert 0.0 <= float(srsi[-1]) <= 100.0

    obv = compute_obv(cl, vol)
    mfi = compute_mfi(hi, lo, cl, vol)
    assert len(obv) == len(cl)
    assert 0.0 <= float(mfi[-1]) <= 100.0

    f_up, f_dn = compute_williams_fractals(hi, lo)
    assert f_up.dtype == bool and f_dn.dtype == bool

    ha_o, ha_h, ha_l, ha_c = compute_heikin_ashi(op, hi, lo, cl)
    assert np.all(ha_h >= np.maximum(ha_o, ha_c) - 1e-9)
    assert np.all(ha_l <= np.minimum(ha_o, ha_c) + 1e-9)

    vpvr = compute_volume_profile_vpvr(hi, lo, cl, vol)
    assert vpvr["val"] <= vpvr["poc"] <= vpvr["vah"]

    smc = detect_order_blocks_and_premium_discount(op, hi, lo, cl)
    assert smc["zone"] in ("PREMIUM", "DISCOUNT")

    z = compute_normalized_cvd_zscore([{"agg_cvd_usd": i * 1e5} for i in range(30)])
    assert z[-1] > 1.0
    reg = classify_orderflow_regime({"summary": {"net_24b_volume_delta_usd": 5e6, "avg_spot_share_pct": 40.0, "weighted_8h_funding_pct": 0.01}, "series": [{"close": 100 + i, "agg_cvd_usd": i * 1e5} for i in range(15)], "divergences": []})
    assert reg["orderflow_regime"] == "INITIATIVE_BUY_SPOT_LED"

    lpro = compute_liqmap_pro_analytics(df, range_preset="3d")
    assert "magnet_hit_rate" in lpro and "bar_profile" in lpro


def test_wave3_journal_pro_sars_prop_firm_and_round_trips() -> None:
    rt = reconstruct_round_trips(
        [
            {"symbol": "BTCUSDT", "side": "BUY", "qty": 0.5, "price": 90000, "fee": 5.0, "ts_ms": 1_735_000_000_000},
            {"symbol": "BTCUSDT", "side": "SELL", "qty": 0.5, "price": 91000, "fee": 5.0, "ts_ms": 1_735_003_600_000},
        ],
        default_risk_usd=100.0,
    )
    assert len(rt) == 1
    assert rt[0].status == "CLOSED_WIN"

    tz_csv = "Symbol,Side,Entry Price,Net P&L,Commissions,Close Date\nSOLUSDT,LONG,180.0,220.0,4.0,2026-12-20T12:00:00Z\n"
    tz = parse_tradezella_or_tradervue_csv(tz_csv)
    assert len(tz) == 1 and tz[0].status == "CLOSED_WIN"

    sars = export_sars_fifo_tax_csv(rt + tz, usd_to_zar=18.5)
    assert sars["closed_trades"] == 2
    assert sars["net_pnl_zar"] > 0
    assert "Date_SAST_UTC+2" in sars["csv"]

    prop = evaluate_prop_firm_challenge(rt + tz, account_size_usd=100_000.0)
    assert prop["status"] in ("IN_PROGRESS", "PASSED_FUNDED")
    assert not prop["daily_loss_breached"]

    wk = build_weekly_review_and_track_record(rt + tz)
    assert len(wk["verified_track_record_hash"]) == 16


def test_wave4_clonecat_hub_sql_guard_and_v6_api_routes() -> None:
    hm = build_finviz_crypto_heatmap({"BTCUSDT": {"last_price": 95000, "change_24h_pct": 5.2, "volume_24h_usd": 2e9}})
    assert hm["tiles"][0]["heat_tier"] == "STRONG_BULL"

    kz = compute_ict_killzones()
    assert "SAST" in kz["sast_time"] and len(kz["windows"]) >= 6

    assert score_headline_sentiment("BTC ETF inflow hits record ATH")["sentiment"] == "BULLISH"
    assert score_headline_sentiment("Major exchange hack and exploit")["sentiment"] == "BEARISH"

    sig = parse_external_trade_signal("LONG SOLUSDT Entry 185 SL 179 TP1 195 TP2 210")
    assert sig["symbol"] == "SOLUSDT" and sig["direction"] == "LONG" and len(sig["take_profits"]) == 2

    tv = parse_tradingview_webhook({"ticker": "ETHUSDT.P", "action": "SELL", "price": 3400})
    assert tv.symbol == "ETHUSDT" and tv.direction == "SHORT"

    df = _synthetic_df(120)
    g = simulate_dca_grid_bot(df, mode="GRID", grids=8)
    assert g["mode"] == "GRID" and "bot_return_pct" in g
    d = simulate_dca_grid_bot(df, mode="DCA")
    assert d["mode"] == "DCA" and d["filled_orders"] >= 1

    sql_ok = run_safe_lakehouse_sql(df, "SELECT timestamp, close FROM candles LIMIT 5")
    assert sql_ok["row_count"] == 5
    with pytest.raises(ValueError):
        run_safe_lakehouse_sql(df, "DROP TABLE candles")

    ledger = get_roadmap_400_summary()
    assert ledger["total_items"] == 400
    assert ledger["shipped_in_v6"] + ledger["local_5060ti_scripted"] + ledger["external_creds_pending"] == 400

    # FastAPI live v6 + ForgeLaunch Pro endpoints
    client = TestClient(app)
    r_status = client.get("/api/status")
    assert r_status.status_code == 200
    assert "X-Trace-Id" in r_status.headers
    assert r_status.json()["version"] == "0.6.0"

    assert client.get("/api/roadmap/400").json()["total_items"] == 400
    assert client.get("/api/v6/prompts/library").json()["total"] == 50
    assert client.get("/api/clonecat/killzones").status_code == 200
    assert client.post("/api/webhooks/tradingview", json={"ticker": "BTCUSDT", "action": "BUY", "price": 95000}).status_code == 200
    assert client.get("/api/privacy/export").status_code == 200

    # ForgeLaunch USD Pricing + 7d Trial + Referral + MRR
    q = client.get("/api/forgelaunch/pricing/quote?billing=annual")
    assert q.status_code == 200 and q.json()["currency"] == "USD" and q.json()["tiers"][1]["usd_monthly"] > 0
    tr = client.post("/api/forgelaunch/trial/mint", json={"email": "sa.trader@example.com"})
    assert tr.status_code == 200 and tr.json()["entitlement"]["license_key"].startswith("FORGE1.")
    ref = client.post("/api/forgelaunch/referral/create", json={"email": "sa.trader@example.com"})
    assert ref.status_code == 200 and ref.json()["referral_code"].startswith("FORGE-")
    assert client.get("/api/forgelaunch/revenue/mrr").status_code == 200
