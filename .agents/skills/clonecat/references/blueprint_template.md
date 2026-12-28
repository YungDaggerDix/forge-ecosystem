# CloneCat Blueprint Template (`clonecat_<target>_blueprint.md`)

Use this exact section structure whenever `clonecat` finishes analyzing a target product:

## 1. Target Executive Profile
- **Target Product**: `<Name>` (`<URL>`)
- **Primary Value Proposition**: 1–2 sentences describing why users open it daily.
- **Proposed Clean-Room Subsystem Name**: `<e.g., MacroPulse>`
- **Target Ecosystem Placement**: `<e.g., packages/subsystems/macropulse + AlphaDesk tab + standalone API>`

## 2. Public Surface & Feature Parity Matrix
| Feature / View | Priority | 1:1 Parity Requirement | Our Clean-Room Implementation |
| :--- | :---: | :--- | :--- |
| ... | P0/P1/P2 | Exact user-visible behavior | Module / API / Component |

## 3. Community & Forum Intelligence (Love vs. Hate)
### Non-Negotiable Sacred Cows (Must Match 1:1)
- Bullet list backed by public forum/review findings.

### Chronic User Frustrations -> Our 10x Wedge
| User Complaint (Forum/Review) | Incumbent Limitation | Our 10x Wedge Solution |
| :--- | :--- | :--- |
| ... | ... | ... |

## 4. Sovereign Free Data-Source Architecture (`$0/mo`)
| Data Domain | Authoritative Primary Source | Format / Endpoint | Cache TTL & Rate-Limit Guard | Fallback Strategy |
| :--- | :--- | :--- | :--- | :--- |
| ... | ... | ... | ... | ... |

## 5. Domain Math, Edge Cases & Calculation Invariants
- Exact formulas, unit/timezone/DST rules, sign inversions, missing-data handling, and zero-lookahead rules (if financial).

## 6. Clean-Room Schemas, API & UI Anatomy
- Pydantic / TypeScript schemas
- REST / WebSocket endpoints
- UI layout & micro-interaction breakdown (fitting the host project's design system)

## 7. Cross-Project Reuse & Monetization (`ForgeLaunch` Hook)
- How this subsystem plugs into sibling projects
- Free tier vs Pro tier boundaries (`product.manifest.yaml` draft)

## 8. Parity & Quality Verification Plan
- Automated tests + `first-eyes` live human walkthrough criteria.
