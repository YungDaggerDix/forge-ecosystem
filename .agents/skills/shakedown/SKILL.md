---
name: shakedown
description: >-
  Pre-ship product finalizer and commercial release gate skill. Use before finalizing or
  launching any product or site—auditing competitive USD pricing math, configuring short
  brand-matched URLs (replacing long dashed/numeric Cloud Run hashes), sweeping 100% of
  user-facing surfaces for stale/old product names, and partnering with first-eyes to click
  every button, icon, and link for zero dead ends—producing a finalized Shakedown Report
  before deploying the fixed release.
---

# Shakedown — Pre-Ship Product Finalizer & Release Gate

Run **Shakedown** as the final commissioning gate right before declaring any product, storefront, or web app "shipped." Whereas `first-eyes` evaluates product intent and domain math and `spiderweb` audits visual craft and conversion UX, **Shakedown** guarantees commercial, URL, brand-consistency, and interactive completeness—then drives the **Report → Fix → Redeploy → Re-Verify** loop until every check passes cleanly.

## 6-Phase Shakedown Protocol

Consult [references/shakedown_checklist.md](./references/shakedown_checklist.md) for exact scoring thresholds and verification commands.

### Phase 1: Competitive & Mathematically Optimal Pricing Audit (USD)
1. **Live Competitor Benchmark**: Search 3–5 real-world category incumbents (`google_search`) and compare their current public monthly/annual pricing against our product tiers (`free`, `pro`, `elite`).
2. **Standout Undercut & Margin Check**:
   - Confirm our **Pro** tier delivers clear category parity (or superiority) at **35%–80% lower cost** than the fragmented incumbent stack it replaces, making the value proposition unmistakable.
   - Verify **unit economics**: on `$0/mo` serverless/hybrid or local-worker architectures, confirm gross margin per paid seat stays healthy (`>= 80%`) and free-tier quotas prevent abuse without crippling evaluation.
3. **Exact Pricing Math Consistency**:
   - Check that monthly prices, annual discounts (e.g., exact `20%` off: `round(monthly * 0.80, 2)` and `round(monthly * 12 * 0.80, 2)`), coupon math, savings callouts (`incumbent - pro`), and checkout session amounts match identically across:
     - `*.manifest.yaml`
     - Storefront UI cards & comparison tables
     - Checkout modals & `/api/forgelaunch/pricing/quote`
   - Confirm **100% USD (`$`)** everywhere on public surfaces (zero unintended `ZAR` or legacy currency leaks).

### Phase 2: Short, Brand-Matched URL Audit & Configuration
1. **Flag Long / Dashed / Numeric URLs**:
   - Audit every public URL (`live_url` in YAML manifests, storefront CTAs, footer links, `.url.json` bookmarks, SEO descriptions, and UTM base URLs).
   - Flag ugly auto-generated URLs containing project numbers, random hashes, or multi-dash regional suffixes (e.g., `https://frame-web-547694679981.europe-west2.run.app`).
2. **Configure Short Canonical URL**:
   - Map or configure a crisp, memorable, brand-matched short URL that directly reflects the product name (e.g., `https://quantalpha.cloud.run`, `https://frame.cloud.run`, `https://foundry.cloud.run`, `https://outreachaudit.cloud.run`, or the user's custom domain).
   - Update all `live_url` fields, cross-app links, UTM defaults, and `.url.json` artifacts to use the canonical short URL.
   - Verify DNS/TLS resolution and HTTP `200` on the short URL (never declare a URL live until verified!).

### Phase 3: 100% Brand Name & Zero-Stale-Reference Sweep
1. **Canonical Name vs. Retired Names Matrix**:
   - List the official current product name(s) and every retired/previous name (e.g., `OutreachAudit` vs `ApexAudit`, `Foundry` vs `ForgeLaunch`, `Frame` vs `FlowForge`, `WebRebuild` vs `FixForge`).
2. **Full-Surface Grep & Live DOM Sweep**:
   - Scan frontend TSX/HTML, `<title>`, meta descriptions, SVG `aria-label`s, headers, footers, placeholders, email drafts, PDF/HTML exports, and backend API JSON payloads.
   - **Rule**: Retired names MUST have **0 occurrences** in any user-facing text, title, domain, or visual output. (Backward-compatible internal API route aliases or `ForgeGate` legacy key slugs may remain strictly under the hood.)
   - Simultaneously verify **0 personal details or private hardware specs** (`5060`, `9700X`, `Ryzen`, `South Africa`, `Pretoria`, `Joburg`, `CIPC`, etc.) leak onto public pages or manifests.

### Phase 4: Exhaustive Button, Icon & Link Click Audit (with `first-eyes`)
Partner directly with **`first-eyes`** and the `browser` subagent at **Desktop (`1440×900`)** and **Mobile (`390×844`)**:
1. **Interactive Element Inventory**: Enumerate and click **every single interactive control** on every page and tab:
   - Navigation tabs, logo home link, mobile drawer toggle & links
   - Dark/Light theme toggle
   - Every icon-only button (copy, refresh, close `×`, download, info tooltip, play/pause, delete)
   - Every form, dropdown, slider, modal open/close, and export/download trigger
   - Every footer and external CTA link
2. **Zero Dead-End Enforcement**:
   - Confirm every click produces its intended state change, download, modal, or navigation—with **zero** `404`s, **zero** `500`s, **zero** `#` dead links, **zero** stuck `"Loading..."` states, **zero** console errors, and **0px** horizontal overflow.

### Phase 5: Emit Finalized Shakedown Report (`shakedown_report.md`)
Create a structured `shakedown_report.md` artifact containing:
1. **Release Readiness Verdict** (`SHIP-READY` vs `HOLD — FIXES REQUIRED`)
2. **Pricing Competitiveness & Math Table** (Our Tiers vs. Top Incumbents, Annual Math Check)
3. **URL & Domain Shortening Status** (Before → Canonical Short URL, HTTP/TLS check)
4. **Stale Name & Hygiene Sweep Results** (Exact `file:line` hits if any)
5. **Interactive Button / Icon / Link Click Matrix** (Every control tested, Pass/Fail, console/network counts)
6. **Ranked Fix List (`P0` Blockers, `P1` Polish)**

### Phase 6: Finalize, Fix & Redeploy Verified Release
1. Fix every `P0` and `P1` defect identified in `shakedown_report.md`.
2. Re-run all automated `pytest` suites and production frontend builds.
3. Redeploy the finalized fixed version to hosting/Cloud Run (and update canonical short URL mappings if changed).
4. Re-verify the live deployment in the browser, update `shakedown_report.md` with **Verified Fixed** status, and push clean commits to `main`.
