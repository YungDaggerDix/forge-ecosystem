# SpiderWeb 8-Axis Anti-AI Visual & Conversion Rubric (0–100)

Score every page `0–100` (weighted sum across the 8 axes). A page is **Production Ready** at `>= 88/100` with zero P0 blockers.

| Axis | Weight | Failing (<55) | Passing (>=85) |
| :--- | :---: | :--- | :--- |
| **1. Visual Depth & Dual Surfaces** | 15 | Flat `#fff` or flat `#000` with identical gray boxes | 4-step layered obsidian dark + warm stone light toggle + specular hairlines |
| **2. Brand & Anti-AI Authenticity** | 15 | Two-letter monogram square, purple glow, pulsing biscuit pills, filler copy | Custom geometric SVG mark (`atelier`), domain-authentic copy, zero banned tropes |
| **3. Header & Navigation Craft** | 10 | Static heavy header, wrapping buttons, dead mobile nav | Scroll-morphing sticky header, progress hairline, clean drawer on `390px` |
| **4. Interactive Conversion Hook** | 20 | Static hero paragraph + generic "Contact Us" box | Working calculator, split-curtain slider, interactive graph, or multi-step estimator |
| **5. Motion & Idle Choreography** | 10 | Completely static or jerky/overdone neon bouncing | Smooth `IntersectionObserver` reveals, rising `tabular-nums`, hover spotlight, reduced-motion safe |
| **6. Niche Graphs & Visual Proof** | 10 | Text-only feature bullets or stock placeholder boxes | Interactive SVG/Canvas graphs, radar polygons, bespoke imagery, or architectural diagrams |
| **7. Mobile `390px` Ergonomics** | 10 | Horizontal scroll, clipped tables, tiny tap targets | Zero overflow, `>=44px` tap targets, sticky thumb-zone CTA bar on service sites |
| **8. Trust, Schema & Contrast** | 10 | Missing reviews, FAQ, privacy link, JSON-LD, or low contrast | `WCAG AA` contrast, JSON-LD `LocalBusiness`/product schema, objection-handling FAQ |

## Anti-AI CSS Guardrails
- **Forbidden**: `background: linear-gradient(...)` on `<h1>` text, `border: 1px solid #a855f7`, pulsing dot pills above headlines, 3+ nested rounded cards, faint square graph-paper body backgrounds.
- **Preferred**: Subtle `inset 0 1px 0 rgba(255,255,255,0.06)` top hairline on dark cards, `font-variant-numeric: tabular-nums` on every counter/price/metric, `cubic-bezier(0.22, 1, 0.36, 1)` motion curve, `clamp()` fluid typography.
