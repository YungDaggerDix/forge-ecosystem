---
name: atelier
description: Brand identity director, anti-AI naming strategist, and geometric SVG logo foundry. Run this skill whenever creating, scaffolding, or rebranding a system, subsystem, product manifest, or WebUI so every project gets a grounded non-AI name, a custom multi-path 64x64 geometric SVG emblem/wordmark (never a two-letter text square), and a cohesive dark/light brand.kit.json identity token spec.
---

# Atelier — Brand Identity Director & Anti-AI Logo Foundry

Give every software system, subsystem, and client website a **distinct, memorable, category-grade human brand identity** grounded strictly in what the software physically does.

## 5-Step Brand Identity Protocol

### Step 1: Extract Functional Truth
Before picking a name or drawing a mark, write 3 lines:
1. **Core Action**: What concrete mechanism does this software perform? (e.g., *"Scans business sites for leaks and generates rebuilt sites for outreach"*, *"Ships and licenses open-core software products"*).
2. **Primary Buyer**: Who pays for it and what signals trust to them? (Quant trader, agency owner, CFO, homeowner, patient).
3. **Emotional Register**: Institutional precision / Architectural calm / Diagnostic sharpness / High-velocity conversion.

### Step 2: Anti-AI Naming Screen
Audit proposed names against recognizable LLM naming clichés:
- **Hard Ban List** (unless explicitly chosen by the user): Two-word CamelCase mashups combining overused AI stems (`Forge*`, `*Forge`, `*Pulse`, `Apex*`, `Nexus*`, `Omni*`, `Flow*`, `*Sync`, `*Hub`, `*Mind`, `*Sphere`, `Nova*`, `Zen*`).
- **Approved Human Naming Archetypes**:
  1. *Tactile Single Nouns*: `Foundry`, `Vellum`, `Harbor`, `Anvil`, `Ledger`, `Cairn`.
  2. *Precision Technical Roots*: `Meridian`, `Cadence`, `Strata`, `Caliber`, `Vector`.
  3. *Direct Functional Pairs*: `AlphaDesk`, `OutreachAudit`, `WebRebuild`.
  4. *Single Creative Verbs / Nouns*: `Frame`, `Lens`, `Bench`, `Draft`.
- **Keep Existing User-Approved Brands Sacred**: Never override a name the user explicitly locked (e.g., `Foundry`, `AlphaDesk`, `OutreachAudit`, `WebRebuild`, `MacroPulse`, `ChartForge`, `Frame`).

### Step 3: Grid-Constructed Geometric SVG Logo Engineering
- **Prohibited**: Placing two uppercase letters inside a rounded colored square (`FL`, `AP`, `OA`) or reusing a raw stock Lucide icon as a brand logo.
- **Required**: Author a multi-path geometric SVG mark on a `64×64` optical viewBox (`stroke-width` harmonized to `2.5–3.5` or balanced solid geometric facets) whose silhouette **encodes the product's physical mechanic**:
  - `Foundry`: Interlocking architectural keystone / faceted anvil prism.
  - `OutreachAudit`: Split optical diagnostic aperture (dashed/fragmented arc left -> aligned vector arc + crosshair right).
  - `AlphaDesk`: Ascending dual candlestick + geometric delta chevron prism.
  - `MacroPulse`: Equatorial meridian ring + calibrated volatility wave needle.
  - `ChartForge`: Stepped bar-replay aperture + forward playback notch.
  - `Frame`: Precision cinema viewfinder corners + balanced prism play triangle.
- Export cleanly as `icon.svg`, inline React/HTML component markup, and monochrome light/dark variants.

### Step 4: Dual-Surface Brand Kit Token Spec (`brand.kit.json`)
Emit a cohesive identity kit referencing [references/brand_identity_spec.md](./references/brand_identity_spec.md):
- Dark canvas ramp (4 surface steps + specular hairline border) & Light canvas ramp (warm stone/alabaster).
- Primary signal accent, warning, danger (strictly avoiding cliché purple-on-dark neon).
- Harmonized Google Font pairing (`Display / UI Sans / Tabular Mono`).
- Copywriting voice guidelines (concise, concrete numbers, USD-only global SaaS tone when commercial, zero personal hardware jargon).

### Step 5: Programmatic Registration & Dynamic Client Emblems
Register official brand kits in `packages/brandkit/registry.py`. For multi-tenant/agency tools like `OutreachAudit`, use `generate_client_emblem_svg(business_name, domain, archetype, accent)` so every prospect business receives a unique deterministic geometric SVG emblem instead of plain text.
