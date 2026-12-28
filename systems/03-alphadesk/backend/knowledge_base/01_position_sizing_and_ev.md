# Position Sizing, Expected Value (EV), and Risk of Ruin

## Core Expectancy Equation
Expected Value per trade in R-multiples is:
`EV_R = (WinRate * AvgWin_R) - ((1 - WinRate) * |AvgLoss_R|) - Friction_R`

A strategy with a 42% win rate and 2.2R average winner produces `EV_R = (0.42 * 2.2) - (0.58 * 1.0) = +0.344R` before fees—highly profitable over 100+ trades despite losing more than half of individual setups.

## Fractional Position Sizing & Kelly Discipline
- **Fixed Fractional Risk**: `Position Units = (Account Equity * Risk_Pct) / |Entry - StopLoss|`.
- Never size by arbitrary leverage multipliers; size strictly by invalidation distance so every stop-out costs a predictable `-1.0R`.
- **Full Kelly** maximizes theoretical log growth but induces brutal 50%+ drawdowns under parameter estimation error. Institutional crypto desks cap risk at **Quarter-Kelly or 0.5%–1.5% equity per intraday trade**.
- **Consecutive Loss Planning**: Even a 50% win-rate system has a > 50% chance of experiencing a 7-trade losing streak within 200 trades. Risking 1% keeps a 7-loss streak to ~`-6.8%` drawdown; risking 5% turns the exact same edge into a devastating `-30%` drawdown.
