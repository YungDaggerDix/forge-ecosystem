#!/usr/bin/env python3
"""Home Workstation Large-Scale Training Script (AMD Ryzen 7 9700X + NVIDIA RTX 5060 Ti 16 GB).

Downloads multi-year historical OHLCV (and optional aggTrades orderflow samples) from free
data.binance.vision archives within a strict NVMe disk budget cap, then trains and persists
AlphaDesk's Purged-CV Triple-Barrier LightGBM model.

Usage:
    PYTHONPATH=.:systems/03-alphadesk/backend python systems/03-alphadesk/backend/scripts/train_5060ti_full.py \
        --symbols BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT \
        --timeframe 30m --htf 4h --months 18 --max-lakehouse-gb 40
"""

from __future__ import annotations

import argparse
import asyncio

from app.data.lakehouse import ParquetLakehouse
from app.ml.quant_brain import QuantMLBrain


async def main() -> None:
    parser = argparse.ArgumentParser(description="Train AlphaDesk Quant ML Brain on multi-year free crypto data")
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    parser.add_argument("--timeframe", default="30m")
    parser.add_argument("--htf", default="4h")
    parser.add_argument("--months", type=int, default=12)
    parser.add_argument("--max-lakehouse-gb", type=float, default=40.0)
    args = parser.parse_args()

    days = args.months * 30
    lh = ParquetLakehouse(max_gb=args.max_lakehouse_gb)
    brain = QuantMLBrain()

    datasets = []
    for sym in args.symbols:
        print(f"[Lakehouse] Syncing {days}d of {sym} ({args.timeframe} + {args.htf})...")
        ltf_df, src = await lh.ensure_ohlcv(sym, args.timeframe, days=days, refresh_tail=True)
        htf_df, _ = await lh.ensure_ohlcv(sym, args.htf, days=days, refresh_tail=True)
        print(f"  -> {sym}: {ltf_df.height:,} {args.timeframe} bars | {htf_df.height:,} {args.htf} bars ({src})")
        datasets.append((sym, ltf_df, htf_df))

    print("[QuantMLBrain] Training Triple-Barrier LightGBM with Purged K-Fold CV...")
    status = brain.train_on_datasets(datasets, horizon_bars=24, n_splits=5)
    print(f"[Done] Model {status.model_version} trained on {status.samples_trained:,} labeled samples.")
    print(f"       Purged CV ROC-AUC: {status.purged_cv_roc_auc:.4f} | Brier Score: {status.purged_cv_brier_score:.4f}")
    print(f"       Top features: {status.feature_importances}")
    print(f"       NVMe Lakehouse Usage: {lh.get_storage_stats()['used_mb']} MB / {args.max_lakehouse_gb} GB cap")


if __name__ == "__main__":
    asyncio.run(main())
