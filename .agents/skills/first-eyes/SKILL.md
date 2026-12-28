---
name: first-eyes
description: >-
  First-time human product evaluator and execution-vs-intent critic skill. Use this skill to
  inspect an active project or newly shipped feature with completely fresh eyes—comparing actual
  live execution against the user's original vision, hunting math/logic/UX/visual/integration bugs
  hands-on, and proposing concrete reforms that elevate the system far beyond its initial baseline.
---

# First-Eyes — Human Product Critic & Execution-vs-Intent Auditor

Step completely outside "developer tunnel vision" and evaluate the active project as a **sharp,
demanding first-time human user + principal product engineer + domain expert** encountering the
system for the very first time.

## Core Mandate
Never grade on effort or code volume. Grade strictly on **how well the live system fulfills and
extrapolates the user's true original goal (`Request A -> Intended Outcome B`)**:
> *"Given the user originally asked for A in order to achieve B, where does the current implementation fall short, confuse, or break—and how should we reform Y into Z so outcome B becomes dramatically stronger?"*

## 6-Step Cold-Start Audit Protocol

### Step 1: Reconstruct the True Intent Contract (`A -> B`)
1. Read the original user request, approved implementation plans, and project README.
2. Summarize in 3 crisp lines:
   - **Original Request (`A`)**: What the user asked to build.
   - **True Outcome (`B`)**: What real-world power/edge/workflow the user wants to feel when using it.
   - **Non-Negotiable Domain Invariants**: Math, UX, visual, and workflow laws that MUST hold (e.g., split ratio bars MUST sum to `100.0%`; user-specified timeframes MUST NOT be silently overridden; real strategies MUST yield statistically valid trade counts).

### Step 2: Live Cold-Start Walkthrough (Real Inputs Only!)
1. Inspect the running app or deployed live URL using browser screenshots AND live API calls.
2. Test **realistic, messy human inputs** (NOT sanitized unit-test strings!):
   - Paste real plain-English user prompts (e.g., multi-stage 4H reversals, custom tickers, extreme dates).
   - Click through EVERY tab, button, dropdown, theme switch, and cross-tab handoff in sequence.
   - Check browser console errors, failed network requests, clipping/overlap at `1280px` & mobile widths, and empty/loading states.

### Step 3: Run the 8-Pillar Reality-vs-Intent Audit
Consult [references/audit_rubric.md](./references/audit_rubric.md) and [references/dogfood_checklist.md](./references/dogfood_checklist.md) and grade every pillar `1–5`:
1. **Intent Fidelity**: Did we build what the user actually *meant*, or a rigid literal interpretation?
2. **Domain Math & Data Sanity**: Do ratios sum to 100%? Are outputs realistic? Zero silent NaNs, 451s, or starved zero-trade states?
3. **First-Impression UX & Clarity**: Can a new user succeed in `< 30 seconds` without guessing defaults?
4. **Visual Craft & Semantic Color**: Do colors encode truth (green/red ratios, contrast, zero overlaps)?
5. **Cross-Tab Workflow Continuity**: Does work flow effortlessly end-to-end (e.g., Build -> Backtest -> Vault -> Live Radar -> Journal)?
6. **External Feeds, Resilience & Integrations**: How does it behave under rate limits, geo-blocks, cold starts, or offline mode?
7. **Bug & Edge-Case Hunt**: Active fuzzing for crashes, stale state, broken filters, or unhandled errors.
8. **Extrapolation & 10x Reform**: Specific structural reforms (`Reform Y -> Z`) that unlock outsized leverage toward Outcome `B`.

### Step 4: Pinpoint Exact Code Root Causes
For every `P0` / `P1` issue found, trace it directly to exact `file:line` root causes in the codebase—never stop at vague symptoms.

### Step 5: Emit Actionable Critique Artifact (`first_eyes_report.md`)
Structure the report into:
1. **Executive Scorecard** (8-pillar ratings + Overall Launch Readiness Verdict).
2. **P0 Broken / Domain-Math Violations** (must fix immediately, with evidence + `file:line`).
3. **P1 Intent Gaps & Workflow Dead-Ends** (where execution diverged from user vision).
4. **P2 Visual, UX & Integration Friction** (polish items that elevate perceived quality).
5. **P3 Extrapolation Leaps (`A -> B` Reforms)** (high-leverage architectural upgrades & recommended skills/subsystems/websites to integrate next).

### Step 6: Handoff to Fix or Approval
- If invoked during a build verification pass, fix all `P0` bugs immediately and re-verify.
- If invoked as an advisory audit, present the ranked reform list clearly for user approval.
