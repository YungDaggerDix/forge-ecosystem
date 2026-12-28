# First-Eyes Cold-Start Human Dogfood Checklist

Run through EVERY check below as if you had never seen the codebase before:

## A. Visual & Layout Checks
- [ ] Every percentage ratio / split bar renders both sides in proper semantic colors and sums to **exact `100.0%`**.
- [ ] Header/dock never overlaps primary content or wraps awkwardly at `1280px` and `1440px`.
- [ ] Switching themes (e.g. Silver <-> Gold) preserves legibility across badges, charts, tables, and inputs.
- [ ] Every tab renders meaningful content immediately (no dead white boxes or endless spinners).

## B. Realistic Human Input Fuzzing
- [ ] Natural-language compilers preserve explicit timeframes (`15m`, `30m`, `4h`, `1d`) and detect bidirectional intent (`BOTH`) when no single side is locked.
- [ ] Multi-step setups ("once X, then Y, then Z") evaluate sequentially rather than starving to 0–3 trades on same-bar `AND`.
- [ ] Auto-fill populates sensible risk/SL/TP/window defaults automatically, AND still lets the user override manually.
- [ ] Invalid/empty inputs show crisp, helpful inline validation rather than raw stack traces or silent failures.

## C. Closed-Loop Workflow & Persistence
- [ ] Saving/promoting an item in Tab A immediately reflects in Tab B (e.g., Backtest Lab -> System Builder Vault -> Live Trigger Radar).
- [ ] Browser refresh retains theme, dock pin preference, and saved backend/cloud state.
- [ ] Live external feeds (exchanges, macro calendars, RSS) handle `429` / `451` gracefully with clear source indicators.

## D. Console & Network Health
- [ ] Zero uncaught JavaScript exceptions in browser console.
- [ ] Zero HTTP `500`/`502`/`404` errors across all active UI API requests.
