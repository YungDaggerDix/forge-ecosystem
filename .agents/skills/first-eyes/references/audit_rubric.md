# First-Eyes 8-Pillar Audit Rubric

Grade every pillar strictly from **1 (Broken)** to **5 (Production Benchmark)**:

| Pillar | Score 1–2 (Failing) | Score 3 (Acceptable MVP) | Score 4–5 (Benchmark) |
| :--- | :--- | :--- | :--- |
| **1. Intent Fidelity** | Silently overrides user parameters or misses core mental model | Works on happy path but breaks on natural variations | Understands user's true workflow and anticipates defaults cleanly |
| **2. Domain Math & Sanity** | Percentages >100%, contradictory rules, starved outputs, silent NaNs | Correct basic math, sparse edge-case diagnostics | Invariants proven mathematically + transparent diagnostics/funnels |
| **3. First-30s UX Clarity** | Cluttered forms requiring manual expert config on every run | Clear labels, some manual tuning needed | Smart Auto-Fill, instant feedback, zero dead-end screens |
| **4. Visual Craft & Semantics** | Broken bars, clipped headers, low contrast, misleading colors | Clean layout with minor alignment quirks | Intentional aesthetic, unmistakable semantic color, zero overlap |
| **5. Workflow Continuity** | Siloed tabs with manual copy-paste between views | Basic links between views | True closed-loop handoff (e.g., Backtest -> Vault -> Live Radar) |
| **6. Integration Resilience** | Crashes on 429/451/missing keys or loses state on restart | Basic error banners | Graceful failover, caching, cloud persistence, clear status chips |
| **7. Bug & Edge-Case Hygiene** | Console errors, 500s, unhandled empty inputs | Clean happy path, minor edge bugs | Zero console/500 errors across fuzzed and boundary inputs |
| **8. Extrapolation (`A -> B`)** | Bare minimum literal checklist | Solves immediate request only | Anticipates next-order bottlenecks and unlocks compounding value |

## Severity Tags
- **`P0 — Broken / Wrong Math`**: Visually broken widget, impossible numbers (e.g. `102.6%`), crash, or silent failure.
- **`P1 — Intent Mismatch`**: Feature technically runs but contradicts what the user meant (e.g. forcing `4h` to `30m`, locking a reversal to `LONG` only).
- **`P2 — UX / Integration Friction`**: Tedious manual inputs, missing cross-tab handoff, confusing labels, slow feedback.
- **`P3 — Extrapolation Leap`**: *"Because the user wants B from A, reforming Y into Z elevates B from good to category-leading."*
