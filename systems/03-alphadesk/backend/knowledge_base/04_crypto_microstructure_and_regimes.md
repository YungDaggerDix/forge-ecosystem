# Crypto Market Microstructure: Funding Rates, Open Interest & Liquidity Regimes

## Perpetual Futures Positioning Telemetry
- **Positive Crowded Funding (`> +0.03%` per 8h)**: Longs are paying steep carry to stay leveraged. Breakout longs become vulnerable to long-squeeze liquidations unless spot CVD (spot buying) leads perps.
- **Negative Funding During Uptrend**: Shorts are trapped paying longs while price breaks key HTF resistance—classic high-EV short-squeeze continuation fuel.
- **Volatility Clustering & Regime Shifts**: Crypto volatility exhibits strong autocorrelation (GARCH behavior). High-ATR chop without directional efficiency erodes trend-following expectancy; shrinking risk size or pausing triggers during `HIGH_VOL_CHOP` dramatically improves Sharpe and Sortino ratios.
- **Session Liquidity Windows**: Major BTC/ETH structural breaks frequently expand during the London-to-NY overlap (13:00–17:00 UTC) and daily UTC candle transitions (00:00 UTC).
