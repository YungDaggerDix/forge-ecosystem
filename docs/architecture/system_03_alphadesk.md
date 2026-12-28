# System 03: AlphaDesk Quant — Architecture & Audit Reference

## Overview
`AlphaDesk Quant` is an open-source, zero-cost, local-first quantitative crypto research, backtesting, live trigger scanning, and execution-journaling terminal.

## Core Engineering Invariants (Audited)
1. **Strict Zero-Lookahead Causality**:
   - All indicators (`EMA`, `ATR`, `RSI`, `Efficiency Ratio`) are strictly recursive/backward-looking.
   - Swing High/Low key levels at index `j` require `pivot_window` bars on both sides and become knowable ONLY at bar `t = j + pivot_window`.
   - Higher-timeframe (`4h` / `1d`) values join onto execution-timeframe (`30m`) bars ONLY when `htf.close_timestamp <= ltf.open_timestamp`.
2. **Conservative Bar-by-Bar Execution**:
   - Entries fill at the next bar's open plus configured slippage (`bps`) and taker fee.
   - If both Stop Loss and Take Profit fall inside the same bar, Stop Loss is assumed hit first.
   - Funding drag per 8 hours is deducted proportionally to trade hold duration.
3. **Purged K-Fold ML Validation**:
   - Triple-Barrier `LightGBM` calibration enforces an embargo window equal to `horizon_bars` on both sides of every validation fold.
4. **NVMe Storage Guardrails (Home PC: 1 TB NVMe + 500 GB HDD)**:
   - Historical OHLCV and `aggTrades` are compressed via ZSTD Level 6 Parquet (typically `< 0.2 MB` per 60 days of 30m/4h bars per pair).
   - Automatic retention cap (`ALPHADESK_MAX_LAKEHOUSE_GB`, default `45 GB`) protects primary NVMe capacity.
5. **Regional Geo-Failover**:
   - Bulk multi-year history downloads from `data.binance.vision` globally; live REST/ticker feeds fail over automatically across `binance -> okx -> hyperliquid -> coinbase -> kraken`.
