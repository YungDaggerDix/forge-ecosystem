# Shakedown Verification Checklist & Rubrics

## 1. Pricing Math & Competitiveness Checks
- [ ] **Incumbent Gap**: Pro tier price is `35%–80%` below equivalent incumbent bundle (`incumbent_monthly_usd`).
- [ ] **Annual Math**: `annual_monthly_usd == round(monthly_usd * 0.80, 2)` (or configured discount %) across manifest, UI, and checkout API.
- [ ] **Tier Monotonicity**: `Free ($0) < Pro < Elite`, with clear capability gates (e.g. `ForgeGate` enforced on Pro/Elite endpoints).
- [ ] **USD-Only Purity**: `rg -i "\bZAR\b|R[0-9]{2,}"` returns zero matches in public manifests & UI.

## 2. Short URL & Domain Hygiene
- [ ] **No Long Dashed/Numeric Hostnames**: Primary public `live_url` does not expose raw `*-547694679981.europe-west2.run.app` hashes when a short domain is configured.
- [ ] **Name Match**: Hostname clearly matches the product's current canonical name (no old/retired product names in the domain or path).
- [ ] **Cross-Link Sync**: `*.manifest.yaml`, footer links, `Open App` CTAs, UTM base URLs, and `.url.json` artifacts all point to the exact same canonical URL.
- [ ] **Live Reachability**: `curl -sI <url>` returns HTTP `200` with valid TLS.

## 3. Brand Name & Zero-Stale-Reference Sweep
Run across `packages/`, `systems/*/frontend/src/`, `systems/*/backend/`, and `packages/forgelaunch/products/`:
```bash
# Replace OLD_NAME_1|OLD_NAME_2 with retired names for the target system
rg -i "apexaudit|forgelaunch|flowforge|fixforge" systems/<target>/frontend/src packages/forgelaunch/products/
```
- [ ] **0** retired names in `<title>`, `<meta>`, `<h1>`–`<h3>`, navbars, footers, buttons, tooltips, or generated exports.
- [ ] **0** personal hardware specs or private location strings (`5060`, `9700X`, `Ryzen`, `South Africa`, `Pretoria`, `Joburg`, `CIPC`) on public surfaces.

## 4. Exhaustive Button, Icon & Link Click Matrix
| Control Type | Required Verification | Pass Criteria |
|---|---|---|
| **Nav Tabs & Drawer** | Click every tab at `1440px` and via mobile drawer at `390px` | Content switches cleanly; `0px` horizontal overflow |
| **Icon Buttons (`×`, Copy, Sun/Moon, Play)** | Click every icon-only button | Modal closes, clipboard/copied badge triggers, theme persists, canvas animates |
| **Forms & Generators** | Submit real messy input + edge cases | Returns valid output; no 500s or frozen spinners |
| **Downloads & Exports** | Click `.webm`, `.png`, `.srt`, `.ass`, `.json` triggers | Valid non-empty payload/headers returned |
| **External & Cross-App Links** | Verify `href` and HTTP status | No `#` placeholders, no `404`s, `rel="noopener noreferrer"` present |
