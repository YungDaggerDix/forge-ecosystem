# Anti-Lookahead Engineering, Purged Validation & Overfitting Defense

## Why Most Retail Crypto Backtests Fail Live
1. **Higher-Timeframe Lookahead Bias**: Joining a 4H candle's close onto 30m candles inside that same 4H window leaks up to 3.5 hours of future price movement. Always enforce `htf.close_timestamp <= ltf.open_timestamp`.
2. **Repainting Swing Pivots**: A 3-bar swing high at bar `t` is not confirmed until bar `t + 3` closes. Testing breakouts against unconfirmed pivots fabricates phantom edge.
3. **Intra-Bar Optimism**: When both Stop Loss and Take Profit fall inside the same volatile candle, conservative simulation MUST assume Stop Loss fills first.
4. **Friction Neglect**: On 30m intraday crypto systems, round-trip taker fees (`10 bps`) plus slippage (`6 bps`) and funding can turn a slim `+0.10R` paper edge negative live.

## Purged K-Fold Cross-Validation & Walk-Forward Testing
- Standard random K-Fold leaks overlapping triple-barrier return horizons across train/test splits.
- **Purged K-Fold with Embargo** removes `horizon_bars` on both sides of every validation fold.
- **Walk-Forward Out-of-Sample Testing** compares in-sample EV (first 65%) to untouched future out-of-sample EV (final 35%). Severe degradation signals regime dependence or curve-fitting.
- **Minimum Sample Discipline**: Require at least `30+` out-of-sample trades across at least two distinct volatility regimes before scaling real capital.
