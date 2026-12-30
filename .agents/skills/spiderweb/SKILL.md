---
name: spiderweb
description: Competitive WebUI benchmarker, anti-AI-slop critic, and interactive motion/conversion architect. Use this skill when auditing, designing, or rebuilding websites, SaaS landing pages, storefronts, or generated client sites—benchmarking top real-world category leaders, adding dark/light dual surfaces, scroll-morphing headers, scroll/hover/idle choreography, live interactive graphs and rising numbers, niche imagery, and verifying Desktop (1440px) + Mobile (390px) responsiveness.
---

# SpiderWeb — WebUI Benchmarker, Anti-AI Critic & Interactive Motion Architect

Evaluate and elevate any marketing website, SaaS product sales page, storefront, or local-business client rebuild until it looks and performs like a **category-leading, human-art-directed product**—never a generic LLM template.

> Complements `first-eyes`: `first-eyes` audits product intent, domain math, and cross-tab workflows; `spiderweb` specializes strictly in **visual craft, anti-AI authenticity, competitive landing-page conversion, interactive motion, graphs/imagery, and Desktop/Mobile ergonomics**.

## 7-Step SpiderWeb Protocol

### Step 1: Category Leader Reconnaissance
1. Identify the exact niche (e.g., Crypto Quant SaaS, B2B Agency Tool, Cosmetic Dentistry, Commercial Solar, Trial Law, HVAC Dispatch).
2. Inspect 3–5 top-performing real-world reference sites using `google_search` + `browse` or the `browser` subagent (unauthenticated public pages only).
3. Extract:
   - Hero composition rhythm & headline compression (aim for 5–9 crisp words, concrete value prop).
   - Above-the-fold proof & interactive hook (live chart, interactive calculator, draggable before/after curtain, estimator wizard).
   - Navigation weight, CTA placement, and trust-signal density.

### Step 2: 12-Point Anti-AI Slop Fingerprint Audit
Scan the target page and eliminate every recognizable LLM tell:
1. Flat monotonous white or `#f9fafb` card walls with identical gray borders.
2. Uniform 3-column icon-in-square bento grids with generic filler copy.
3. Two-letter uppercase initials inside a rounded box as a brand logo (hand off to `atelier` for a real geometric SVG mark).
4. Static, lifeless hero cards with zero interactivity or real domain visualization.
5. Purple/violet glow accents on dark backgrounds.
6. Glowing neon colored card outlines (`box-shadow` halo borders).
7. Pulsing biscuit/pill badges floating directly above `<h1>`.
8. CSS gradient text fills on headline keywords.
9. Faint cyber-grid or dot-matrix wallpaper backgrounds.
10. Over-nested rounded cards (3+ borders deep).
11. Unreadable desktop-only tables that clip or overflow horizontally on `390px` mobile.
12. Cookie-cutter identical templates reused across multiple clients in the same industry (enforce multi-preset structural diversity!).

### Step 3: Dual-Viewport Ergonomics (`1440px` Desktop + `390px` Mobile)
- Use fluid `clamp()` display & body scales so headlines never awkwardly wrap or clip.
- Provide a clean mobile drawer or horizontally scrollable tab strip at `<= 860px`.
- Enforce `>= 44px` minimum tap targets, `0px` horizontal document overflow (`scrollWidth <= innerWidth`), and sticky mobile thumb-zone conversion docks (`Call`, `Instant Quote`, `24/7 AI`) for local-business service sites.
- Verify `WCAG AA` contrast across every text/surface pair in both Dark and Light modes.

### Step 4: Dual-Surface Dark & Light Architecture
- Default SaaS/agency command tools to **Architectural Dark Mode** with 4 calibrated surface elevations (`canvas -> subtle -> surface -> elevated`), hairline `rgba(255,255,255,0.08)` borders, and subtle top-edge specular highlights (`inset 0 1px 0 rgba(255,255,255,0.06)`).
- Pair with an instant **1-click Light Mode Toggle** persisted in `localStorage` using warm stone/alabaster (`#f5f4ef` / `#ffffff`) rather than sterile `#ffffff` everywhere.
- Never flash the wrong theme on load.

### Step 5: Interactive Header & Scroll / Hover / Idle Choreography
1. **Scroll-Morphing Header**: Compact blur/obsidian elevation transition on scroll (`> 24px`), top scroll-progress hairline, and active section highlighting.
2. **Scroll Reveals**: `IntersectionObserver` staggered fade + gentle lift (`translateY(14px) -> 0`, `cubic-bezier(0.22, 1, 0.36, 1)`).
3. **Hover & Tactile Response**: Pointer-tracking subtle specular spotlight (`--mx`, `--my`) on feature cards, crisp button lift, and active sliding tab indicators.
4. **Rising Tabular Numbers**: Animate KPIs, scores, ROI values, and dollar metrics with `font-variant-numeric: tabular-nums` and `requestAnimationFrame`.
5. **Idle Life (Subtle, Never Gimmicky)**: Gentle breathing telemetry bars, live ticking countdowns, or live-stepping replay charts—always wrapped in `@media (prefers-reduced-motion: reduce)` fallbacks.

### Step 6: Niche-Native Graphs, Interactive Tools & Bespoke Visuals
- **Crypto / Quant / Analytics**: Multi-curve interactive Equity + Drawdown SVG/Canvas charts with hover crosshairs, orderflow delta histograms, and live rising R-multiple/EV metrics.
- **Audits / Agencies**: 7-axis Radar polygons (`Before` vs `After`), animated score gauges, and draggable Before/After split-curtain comparison sliders.
- **Local B2B Client Sites**: Never reuse one generic layout. Provide **multiple distinct architectural layout presets per industry** (`Signature Editorial`, `Obsidian Precision`, `Atelier Swiss Grid`, `Kinetic Conversion`) + working niche calculators (solar kW bill slider, dental slot/treatment estimator, legal intake stepper, emergency trades dispatch estimator) + bespoke imagery (`generate_image` or multi-layer vector schematics) + grounded AI receptionist chips.

### Step 7: Live Dual-Viewport Browser Verification
1. Inspect the live deployed URL in the `browser` subagent at **both `1440×900` (Desktop) and `390×844` (Mobile)**.
2. Test both **Dark Mode** and **Light Mode**, scroll behaviors, hover states, interactive sliders/calculators/graphs, and every primary CTA.
3. Confirm `0` console errors, `0` horizontal overflow, and crisp typography/contrast before signing off. Emit a concise SpiderWeb Scorecard using [references/anti_ai_rubric.md](./references/anti_ai_rubric.md) and [references/niche_conversion_playbooks.md](./references/niche_conversion_playbooks.md).
