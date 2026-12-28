# Execution Leakage, Missed Trades & Behavioral Edge Auditing

## Separating Strategy Edge From Execution Edge
Many traders abandon positive-EV systems because their personal account loses money while the system actually works—the hidden gap is **Execution Leakage**:
- **Missed Trades (`MISSED_TRADE`)**: Valid setups missed while asleep, away from desk, or distracted. Tracking their **Shadow Outcome R** reveals the exact dollar cost of missing sessions (and tells you whether automated alerts or different session windows are worth setting up).
- **Discretionary Skips (`DIDNT_TAKE`)**: Setups you saw live and intentionally skipped (hesitation after a losing streak, fear ahead of CPI/FOMC news, or gut override).
  - If your `discretionary_skip_delta_r` is **positive**, your discretionary filter is genuinely dodging losers (codify it into the strategy rules!).
  - If your `discretionary_skip_delta_r` is **negative**, hesitation is cherry-picking away your biggest winning tail trades—enforce strict mechanical execution.
- **Execution Capture Ratio**: `Executed Total R / Theoretical System Total R`. Aim for `>= 80%` capture on active sessions before modifying strategy parameters.
