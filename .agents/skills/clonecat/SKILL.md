---
name: clonecat
description: >-
  Clean-room competitive software reverse-blueprinting skill. Use this skill when the user wants
  to analyze, deconstruct, and reconstruct a 1:1 functional alternative (or 10x superior replacement)
  for any existing software product, SaaS tool, or data platform (e.g., ForexFactory, Coinglass,
  TradingView Replay, TradeZella, VidIQ, Plausible Analytics) using public site data, official docs,
  online forums, user reviews, and free primary upstream data sources.
---

# CloneCat — Clean-Room Software Reverse-Blueprinting Skill

Systematically deconstruct any target software product from public information, user forums, and
authoritative primary data sources to produce a complete, modular **1:1 functional parity + 10x wedge**
engineering blueprint ready for clean-room implementation.

## Guardrails (Non-Negotiable)
- **Clean-room engineering only**: Study public functionality, workflows, UX patterns, and open data sources. Never copy proprietary source code, trademarks, copyrighted artwork, or private assets.
- **No access-control or anti-bot bypass**: Never bypass paywalls, login walls, rate limits, or CAPTCHAs. Use public web search, public documentation, public forums, and authoritative primary data feeds.
- **Sovereign data first**: Prefer official free primary sources (central banks, statistical agencies, public exchange APIs, RSS/Atom/ICS, open datasets) over brittle scraping of the incumbent.

## 6-Step Reverse-Blueprinting Protocol

### Step 1: Surface Anatomy & Feature Inventory
1. Search and inspect the target software's public pages, documentation, changelogs, and pricing tiers (`google_search`, `browse`, or browser inspection of public unauthenticated views).
2. Map every core view, URL route, interactive control, data column, filter, timezone/unit setting, alert mechanism, and refresh cadence.
3. Classify every feature into:
   - **Core Loop (Must-Have 1:1 Parity)**: The 20% of features users rely on daily.
   - **Power-User Depth**: Secondary workflows (exports, filters, historical views, hotkeys).
   - **Bloat / Legacy Cruft**: Outdated UI clutter we should intentionally omit.

### Step 2: Forum & Community Pain-Point Mining
1. Search community forums (`Reddit`, `HackerNews`, target-specific forums like ForexFactory/TradingView threads, `G2`/`Trustpilot`, and GitHub OSS alternatives) for:
   - `"<Target> alternative"`, `"<Target> annoying"`, `"<Target> missing feature"`, `"why I left <Target>"`, `"<Target> API rate limit"`.
2. Distill findings into two concrete tables:
   - **Sacred Cow Mechanics** (things power users immediately revolt over if missing — e.g., ForexFactory's Red/Orange/Yellow impact colors and beat/miss Actual vs Forecast highlighting).
   - **10x Wedge Opportunities** (chronic gaps, paywalled basics, slow updates, missing crypto/AI hooks where our version beats the incumbent decisively).

### Step 3: Sovereign Upstream Data-Source Discovery
1. Consult [references/public_data_sources.md](./references/public_data_sources.md) and search for the official primary upstream data publishers behind the target software.
2. Document exact endpoints, refresh cadence, caching strategy (`asyncio.Lock` + TTL + disk/Parquet fallback), rate-limit guardrails, and zero-cost (`$0/mo`) operation.

### Step 4: Domain Math, Edge-Case & State-Machine Spec
1. Reverse-engineer every calculation invariant and domain edge case:
   - Color/sign inversions (e.g., higher Unemployment = bearish USD, higher GDP = bullish USD).
   - Timezone & DST conversions (UTC, local user TZ, market session boundaries).
   - Revisions, missing values, empty states, historical backfills, and deduplication.

### Step 5: Modular Subsystem & Monetization Contract
1. Design the reconstruction as an **independent, plug-and-play subsystem** with clean REST/WebSocket/SDK contracts so it can:
   - Plug directly into the active flagship app (e.g., `AlphaDesk Quant`).
   - Be reused across sibling projects in the monorepo.
   - Be packaged and monetized standalone (or as a tiered add-on) via `ForgeLaunch` (`product.manifest.yaml`).

### Step 6: Emit the CloneCat Blueprint Artifact
1. Write a structured blueprint artifact named `clonecat_<target_slug>_blueprint.md` using the exact layout in [references/blueprint_template.md](./references/blueprint_template.md).
2. Include a clear **Verification & Parity Checklist** specifying how to prove 1:1 feature parity plus 10x wedge delivery before coding finishes.
