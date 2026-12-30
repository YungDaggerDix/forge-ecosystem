"""SpiderWeb 10-Industry x 4-Preset Architectural WebRebuild Compiler (40 Distinct High-Converting Layouts)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import html as html_lib
import json
from typing import Any

from packages.brandkit.registry import generate_client_emblem_svg
from packages.spiderweb.audit_rubric import spiderweb_audit_html
from packages.spiderweb.motion_kit import render_spiderweb_runtime_css, render_spiderweb_runtime_js

PRESETS: tuple[str, ...] = ("signature", "obsidian", "atelier", "kinetic")

PRESET_META: dict[str, dict[str, str]] = {
    "signature": {"id": "signature", "label": "01 Signature Editorial", "short": "Signature", "default_theme": "light", "desc": "Asymmetric serif split hero, floating interactive estimator & alternating editorial chapters."},
    "obsidian": {"id": "obsidian", "label": "02 Obsidian Precision", "short": "Obsidian", "default_theme": "dark", "desc": "Dark carbon luxury architecture, centered authority hero, wide configurator & bento grid."},
    "atelier": {"id": "atelier", "label": "03 Atelier Swiss Grid", "short": "Atelier", "default_theme": "light", "desc": "Numbered hairline Swiss rails (01 // 02 //), sticky narrative column & spec ledger."},
    "kinetic": {"id": "kinetic", "label": "04 Kinetic Conversion", "short": "Kinetic", "default_theme": "dark", "desc": "Live availability ticker, direct-response value-stack hero & eye-level instant quote dock."},
}

ARCHETYPES: dict[str, dict[str, Any]] = {
    "dental_medical": {
        "id": "dental_medical",
        "label": "Dental & Medical Clinic",
        "keywords": ("dent", "clinic", "medic", "doctor", "orthod", "implant", "medspa", "derma", "physio"),
        "default_theme": "light",
        "accent_dark": "#2dd4bf",
        "accent_light": "#0f766e",
        "accent_fg_dark": "#042f2e",
        "accent_fg_light": "#f0fdfa",
        "dark": {"bg": "#080f12", "bg2": "#0e171b", "surface": "#121d23", "elevated": "#192830", "ink": "#f0fdfa", "muted": "#94b1b5"},
        "light": {"bg": "#f6f8f7", "bg2": "#ecf1ef", "surface": "#ffffff", "elevated": "#e3ebe8", "ink": "#0f172a", "muted": "#475569"},
        "kicker": "Patient-First Modern Care",
        "hero_suffix": "Gentle, Modern Care Without Waiting Weeks.",
        "cta_primary": "Book Priority Visit",
        "metrics": [
            {"num": 4.9, "dec": 1, "suf": "★", "label": "Verified Patient Rating"},
            {"num": 24, "dec": 0, "suf": "hr", "label": "Emergency Slot Guarantee"},
            {"num": 3800, "dec": 0, "suf": "+", "label": "Patients Treated Locally"},
            {"num": 12, "dec": 0, "suf": "min", "label": "Avg. Callback Time"},
        ],
        "services": [
            ("Same-Day Emergency Care", "Immediate pain relief, digital X-rays, and clear treatment plan on your first visit."),
            ("Implants & Restorative Care", "Precision 3D-guided ceramic implants built for natural feel and long-term durability."),
            ("Clear Aligners & Invisalign", "Discreet digital smile mapping with transparent USD monthly payment options."),
            ("Preventive Hygiene & Exams", "Ultrasonic cleaning, early diagnostics, and gentle enamel protection."),
            ("Cosmetic Whitening & Veneers", "Natural-shade artistry tailored to your facial symmetry in 1–2 visits."),
            ("Family & Pediatric Visits", "Calm, unhurried appointments designed to keep every generation comfortable."),
        ],
        "calc": {
            "title": "Interactive Treatment & Visit Estimator",
            "sub": "Select a treatment to preview visit length, transparent USD guidance, and next open window.",
            "options": [
                {"label": "Checkup & Cleaning", "price": 140, "meta": "45 min · Insurance eligible · Next slot: Tomorrow 9:30 AM"},
                {"label": "Clear Aligners Consult", "price": 195, "meta": "60 min · 3D scan included · USD plans from $119/mo"},
                {"label": "Same-Day Emergency", "price": 180, "meta": "40 min · Priority triage · Open today"},
                {"label": "Dental Implant Plan", "price": 240, "meta": "60 min · CBCT imaging · Written USD breakdown"},
            ],
            "cta": "Reserve This Visit Window",
        },
        "compare": [
            ("Online Booking & Slot Visibility", "Phone tag during office hours", "Instant 24/7 slot request + <15m confirmation"),
            ("Transparent USD Treatment Costs", "Surprise bill after the chair", "Written upfront estimate before treatment"),
            ("After-Hours Patient Questions", "Voicemail until Monday", "Grounded 24/7 AI Care Receptionist"),
            ("Mobile Speed & Accessibility", "Slow zoomed-out PDF forms", "Sub-1s mobile-first intake"),
        ],
        "timeline": [
            ("01", "Pick Your Need", "Choose preventive, cosmetic, or emergency care online in 30 seconds."),
            ("02", "Digital Diagnostics", "Low-radiation 3D imaging reveals exact options with zero guesswork."),
            ("03", "Upfront USD Plan", "Approve a clear written breakdown before any procedure begins."),
            ("04", "Comfortable Care", "Gentle execution + automated post-visit follow-up check-in."),
        ],
        "faqs": [
            ("Do you offer same-day emergency appointments?", "Yes—dedicated daily reserve slots handle urgent discomfort, chipped teeth, and swelling."),
            ("How transparent is pricing in USD?", "Every patient receives a written USD estimate covering diagnostics and optional monthly plans before treatment."),
            ("Do you accept major insurance providers?", "Yes, our front desk verifies eligibility and submits claims electronically on your behalf."),
            ("Is this safe for anxious patients?", "We offer unhurried consultations, clear step-by-step explanations, and gentle comfort options."),
        ],
        "ai_chips": ["Do you have emergency slots today?", "Estimate a USD checkup quote", "How do I book a visit?"],
    },
    "solar_energy": {
        "id": "solar_energy",
        "label": "Solar & Battery Storage",
        "keywords": ("solar", "energy", "battery", "power", "electric", "inverter", "renew"),
        "default_theme": "dark",
        "accent_dark": "#f59e0b",
        "accent_light": "#b45309",
        "accent_fg_dark": "#111827",
        "accent_fg_light": "#fffbeb",
        "dark": {"bg": "#080a0e", "bg2": "#0e1219", "surface": "#131922", "elevated": "#1a2230", "ink": "#f8fafc", "muted": "#9aa6b8"},
        "light": {"bg": "#f7f5ef", "bg2": "#eeebe1", "surface": "#ffffff", "elevated": "#e5e0d4", "ink": "#111827", "muted": "#4b5563"},
        "kicker": "Residential & Commercial Solar Engineering",
        "hero_suffix": "Lock In Predictable Power & Zero Outages.",
        "cta_primary": "Claim Free Roof Audit",
        "metrics": [
            {"num": 25, "dec": 0, "suf": " yr", "label": "Panel Output Warranty"},
            {"num": 72, "dec": 0, "suf": "%", "label": "Avg. Utility Bill Reduction"},
            {"num": 420, "dec": 0, "suf": "+", "label": "Certified Installations"},
            {"num": 14, "dec": 0, "suf": " days", "label": "Permit-to-Power Target"},
        ],
        "services": [
            ("Tier-1 Rooftop Solar Arrays", "High-efficiency monocrystalline panels engineered for wind, hail, and peak yield."),
            ("Whole-Home Battery Backup", "Seamless automatic switchover keeps refrigeration, Wi-Fi, and security alive 24/7."),
            ("Commercial Peak-Shaving", "Cut demand charges and protect warehouse or office uptime with scalable inverters."),
            ("EV Charger Integration", "Level-2 smart charging powered directly by surplus midday solar production."),
            ("Permitting & Utility Interconnect", "End-to-end engineering stamps, net-metering paperwork, and inspection handling."),
            ("Annual Yield Monitoring", "Proactive inverter health checks and panel-level performance diagnostics."),
        ],
        "calc": {
            "title": "Monthly Power Bill → Solar Savings Slider",
            "sub": "Slide your current monthly electricity spend (USD) to estimate system size and savings.",
            "slider": {"min": 120, "max": 900, "step": 20, "default": 340, "unit": "$/mo"},
            "cta": "Send My Custom Solar Quote",
        },
        "compare": [
            ("Energy Savings Estimate", "Wait 7 days for a sales rep", "Instant interactive USD bill calculator"),
            ("Equipment & Warranty", "Opaque sub-tier panels", "Tier-1 specs + 25-year performance guarantee"),
            ("Installation Crew", "Random subcontractors", "Licensed in-house certified installers"),
            ("After-Install Support", "Disappearing phone line", "Live monitoring + 24/7 AI dispatch desk"),
        ],
        "timeline": [
            ("01", "Roof & Bill Sizing", "Instant USD savings estimate from your monthly utility bill."),
            ("02", "Engineering Stamp", "Custom shading layout, structural plan & transparent quote."),
            ("03", "Clean Install", "1–2 day weatherproof installation with zero mess left behind."),
            ("04", "Grid Activation", "Commissioning, battery failover test & live app handover."),
        ],
        "faqs": [
            ("How much can I realistically save in USD?", "Most homeowners cut 60–78% of utility charges depending on roof orientation and battery capacity."),
            ("What happens during a grid outage?", "Systems paired with battery storage switch over automatically in milliseconds to power critical loads."),
            ("How long does installation take?", "Physical roof and inverter mounting typically completes in 1–2 days once permits clear."),
            ("Are warranties transferable if I sell?", "Yes, both 25-year panel yield coverage and workmanship protection transfer cleanly."),
        ],
        "ai_chips": ["How much does an 8kW system save?", "Do batteries run during outages?", "Book a free roof assessment"],
    },
    "legal_advisory": {
        "id": "legal_advisory",
        "label": "Law Firm & Advisory",
        "keywords": ("law", "legal", "attorney", "lawyer", "tax", "cpa", "account", "advis", "wealth"),
        "default_theme": "dark",
        "accent_dark": "#d4af37",
        "accent_light": "#92400e",
        "accent_fg_dark": "#111827",
        "accent_fg_light": "#fffbeb",
        "dark": {"bg": "#0a0b0e", "bg2": "#111318", "surface": "#161920", "elevated": "#1f232d", "ink": "#f8f7f4", "muted": "#a1a6b3"},
        "light": {"bg": "#f7f5f0", "bg2": "#ede9df", "surface": "#ffffff", "elevated": "#e4dfd2", "ink": "#14181f", "muted": "#4b5563"},
        "kicker": "Confidential Counsel & Representation",
        "hero_suffix": "Senior Counsel When the Outcome Matters.",
        "cta_primary": "Request Case Review",
        "metrics": [
            {"num": 94, "dec": 0, "suf": "%", "label": "Client Retention Rate"},
            {"num": 18, "dec": 0, "suf": " yrs", "label": "Avg. Partner Experience"},
            {"num": 24, "dec": 0, "suf": "hr", "label": "Confidential Triage"},
            {"num": 1100, "dec": 0, "suf": "+", "label": "Matters Resolved"},
        ],
        "services": [
            ("Corporate & Contract Counsel", "Precision drafting, vendor negotiations, M&A diligence, and shareholder protection."),
            ("Dispute & Litigation Strategy", "Direct courtroom readiness backed by calm settlement leverage."),
            ("Estate, Trust & Asset Protection", "Cross-generational succession planning and compliant wealth structuring."),
            ("Tax, Audit & Regulatory Advisory", "Proactive compliance defense and multi-jurisdiction filing guidance."),
            ("Family & Private Client Matters", "Discreet, solutions-first resolution protecting long-term stability."),
            ("Executive & Employment Law", "Severance review, equity negotiations, and workplace risk audits."),
        ],
        "calc": {
            "title": "Confidential Matter Qualification",
            "sub": "Route your inquiry straight to the right senior partner in under 60 seconds.",
            "options": [
                {"label": "Business / Contract", "price": 0, "meta": "Senior Commercial Partner · Response <4 business hrs"},
                {"label": "Urgent Dispute / Notice", "price": 0, "meta": "Litigation Desk · Priority same-day review"},
                {"label": "Tax / Advisory Audit", "price": 0, "meta": "CPA & Regulatory Lead · Written scope within 24h"},
                {"label": "Private Client / Estate", "price": 0, "meta": "Confidential consultation · Fixed-fee USD options"},
            ],
            "cta": "Start Confidential Review",
        },
        "compare": [
            ("Initial Partner Triage", "Call centers & junior intake", "Direct matter routing to practice lead"),
            ("Fee Structure Clarity", "Unpredictable hourly creep", "Clear flat-fee or capped USD phase scopes"),
            ("Document Turnaround", "Slow email attachments", "Secure intake + 24h status updates"),
            ("After-Hours Urgency", "Static contact form", "24/7 confidential AI intake routing"),
        ],
        "timeline": [
            ("01", "Confidential Intake", "Outline your matter and urgency—strictly protected."),
            ("02", "Partner Evaluation", "Clear legal posture, risk exposure, and strategic options."),
            ("03", "Written USD Scope", "Approve transparent engagement terms with zero surprises."),
            ("04", "Decisive Execution", "Disciplined counsel through resolution and follow-through."),
        ],
        "faqs": [
            ("Is my initial consultation confidential?", "Yes. Every submitted detail is treated strictly for conflict-check and confidential partner review."),
            ("Do you offer flat-fee USD engagements?", "Most contract, estate, and advisory engagements are quoted as transparent fixed-fee USD milestones."),
            ("How quickly will an attorney respond?", "Urgent disputes receive same-day triage; standard requests receive a partner response within 24 hours."),
            ("Can we meet remotely via video?", "Yes, secure video consultations and e-signatures are available globally."),
        ],
        "ai_chips": ["Request a confidential case review", "Do you offer flat USD fees?", "How fast can we speak?"],
    },
    "home_trades": {
        "id": "home_trades",
        "label": "Home Services & Trades",
        "keywords": ("plumb", "hvac", "roof", "electr", "build", "remodel", "handyman", "repair", "pest", "landscape", "clean"),
        "default_theme": "dark",
        "accent_dark": "#fb923c",
        "accent_light": "#c2410c",
        "accent_fg_dark": "#111827",
        "accent_fg_light": "#fff7ed",
        "dark": {"bg": "#080c14", "bg2": "#0e1522", "surface": "#131c2e", "elevated": "#1a263e", "ink": "#f8fafc", "muted": "#9aa8bf"},
        "light": {"bg": "#f6f5f2", "bg2": "#eceae3", "surface": "#ffffff", "elevated": "#e3e0d7", "ink": "#0f172a", "muted": "#475569"},
        "kicker": "Licensed · Bonded · Insured Local Dispatch",
        "hero_suffix": "On-Time Crews & Upfront USD Estimates.",
        "cta_primary": "Dispatch or Quote Now",
        "metrics": [
            {"num": 60, "dec": 0, "suf": " min", "label": "Emergency Dispatch Window"},
            {"num": 4.9, "dec": 1, "suf": "★", "label": "Local Homeowner Rating"},
            {"num": 100, "dec": 0, "suf": "%", "label": "Upfront Written Quotes"},
            {"num": 5, "dec": 0, "suf": " yr", "label": "Workmanship Warranty"},
        ],
        "services": [
            ("24/7 Emergency Repairs", "Rapid dispatch for urgent leaks, outages, heating loss, or storm damage."),
            ("System Replacement & Upgrades", "Energy-saving equipment installed cleanly with manufacturer warranties."),
            ("Diagnostic Safety Inspections", "Thorough photo-documented checks preventing expensive mid-season failures."),
            ("Preventive Maintenance Plans", "Seasonal tune-ups giving priority scheduling and discounted USD rates."),
            ("Commercial Facility Support", "Dependable SLA maintenance for offices, rentals, and retail spaces."),
            ("Remodeling & Custom Installs", "Dedicated project lead, permit sign-off, and spotless daily job-site cleanup."),
        ],
        "calc": {
            "title": "Emergency Dispatch vs. Scheduled Quote",
            "sub": "Select urgency to see arrival window and transparent diagnostic guidance.",
            "options": [
                {"label": "Emergency (<60 Min)", "price": 95, "meta": "Priority crew · Dispatch fee waived on approved repair"},
                {"label": "Same-Day Service", "price": 65, "meta": "4-hour window · Upfront USD repair book pricing"},
                {"label": "Next-Day Inspection", "price": 45, "meta": "Full photo report & 3 repair/replace options"},
                {"label": "Full Install Quote", "price": 0, "meta": "Free on-site estimate + financing breakdown"},
            ],
            "cta": "Lock In Dispatch Window",
        },
        "compare": [
            ("Arrival Reliability", "Vague '8 AM–5 PM' wait", "Live SMS ETA + narrow arrival window"),
            ("Pricing Transparency", "Open-ended hourly billing", "Flat-rate USD quote approved before work"),
            ("Licensing & Insurance", "Hard to verify", "Verified badge & written workmanship warranty"),
            ("After-Hours Calls", "Voicemail loop", "24/7 AI triage & urgent callback booking"),
        ],
        "timeline": [
            ("01", "Select Urgency", "Pick emergency dispatch or a free scheduled estimate."),
            ("02", "Photo Diagnostics", "Tech inspects thoroughly and shows clear findings."),
            ("03", "Approve USD Quote", "Zero surprise line items—work begins on your green light."),
            ("04", "Guaranteed Finish", "Spotless cleanup, final test & written warranty."),
        ],
        "faqs": [
            ("Are dispatch fees applied toward repairs?", "Yes, diagnostic fees are clearly stated upfront and credited toward approved repairs."),
            ("Are your technicians licensed and insured?", "Every crew member is background-checked, fully licensed, bonded, and insured."),
            ("Do you offer weekend or after-hours service?", "Yes, our 24/7 emergency line dispatches qualified technicians around the clock."),
            ("How long is work guaranteed?", "Every qualifying repair and installation carries our written workmanship guarantee."),
        ],
        "ai_chips": ["I need emergency dispatch today", "How much is a diagnostic visit?", "Are you licensed & insured?"],
    },
    "real_estate": {
        "id": "real_estate",
        "label": "Real Estate & Architecture",
        "keywords": ("real estate", "property", "broker", "realtor", "architect", "interior", "home", "estate"),
        "default_theme": "light",
        "accent_dark": "#38bdf8",
        "accent_light": "#0369a1",
        "accent_fg_dark": "#082f49",
        "accent_fg_light": "#f0f9ff",
        "dark": {"bg": "#080b10", "bg2": "#0e131c", "surface": "#121824", "elevated": "#192233", "ink": "#f1f5f9", "muted": "#94a3b8"},
        "light": {"bg": "#f5f4ef", "bg2": "#eae8e0", "surface": "#ffffff", "elevated": "#e1ded4", "ink": "#14181f", "muted": "#4b5563"},
        "kicker": "Curated Listings & Advisory",
        "hero_suffix": "Smarter Valuations & Private Viewings.",
        "cta_primary": "Book Private Consultation",
        "metrics": [
            {"num": 98.4, "dec": 1, "suf": "%", "label": "List-to-Close Ratio"},
            {"num": 19, "dec": 0, "suf": " days", "label": "Median Days on Market"},
            {"num": 140, "dec": 0, "suf": "M", "label": "USD Volume Advised"},
            {"num": 24, "dec": 0, "suf": "hr", "label": "Valuation Turnaround"},
        ],
        "services": [
            ("Precision Market Valuations", "Comparable absorption modeling maximizing sale price without lingering."),
            ("Buyer Representation & Off-Market", "Early access to vetted properties before public portal congestion."),
            ("Architectural Listing Media", "Editorial photography, drone capture, and conversion-focused property sites."),
            ("Investment Yield Modeling", "Net cap-rate, rental comps, and 5-year cashflow analysis in USD."),
            ("Relocation Concierge", "Neighborhood shortlists, virtual walkthroughs, and end-to-end closing coordination."),
            ("Commercial & Lease Advisory", "Tenant positioning, lease negotiation, and portfolio optimization."),
        ],
        "calc": {
            "title": "Instant Home Value & Net Proceeds Estimator",
            "sub": "Slide estimated property value to preview projected net equity & strategy.",
            "slider": {"min": 250000, "max": 2500000, "step": 25000, "default": 675000, "unit": "USD"},
            "cta": "Request Exact Comp Report",
        },
        "compare": [
            ("Property Marketing", "Phone snaps on MLS", "Editorial film, floorplans & targeted buyer funnel"),
            ("Lead Response Speed", "Next-day email", "Instant private tour booking + 24/7 AI"),
            ("Pricing Accuracy", "Automated Zestimate guess", "Street-level live comp modeling"),
            ("Negotiation Execution", "Passive offer forwarding", "Structured multi-offer leverage playbook"),
        ],
        "timeline": [
            ("01", "Strategy & Comps", "Data-backed valuation and launch calendar."),
            ("02", "Editorial Prep", "Staging, photography, and dedicated listing page."),
            ("03", "Private Showings", "Qualified buyers scheduled cleanly around you."),
            ("04", "Smooth Close", "Sharp negotiation through inspection and keys."),
        ],
        "faqs": [
            ("How accurate is the instant valuation?", "It gives a fast planning benchmark; your free custom comp report calibrates exact street-level upgrades."),
            ("Do you handle off-market buyer searches?", "Yes, qualified buyers receive early briefs on pocket and pre-launch listings."),
            ("Can international clients tour remotely?", "Yes, live HD video walkthroughs and digital closing support are included."),
            ("How do you communicate during a transaction?", "Weekly written progress reports plus immediate updates on every showing and offer."),
        ],
        "ai_chips": ["Request a free property valuation", "Schedule a private viewing", "Do you have off-market listings?"],
    },
    "hospitality_dining": {
        "id": "hospitality_dining",
        "label": "Hospitality & Dining",
        "keywords": ("hotel", "restaurant", "cafe", "dining", "bistro", "bakery", "lodge", "resort", "catering"),
        "default_theme": "dark",
        "accent_dark": "#e07a5f",
        "accent_light": "#b45309",
        "accent_fg_dark": "#140f0c",
        "accent_fg_light": "#fffbeb",
        "dark": {"bg": "#0e0c0a", "bg2": "#16120f", "surface": "#1d1713", "elevated": "#271f19", "ink": "#faf6f0", "muted": "#b8a898"},
        "light": {"bg": "#faf6f0", "bg2": "#f0e9df", "surface": "#ffffff", "elevated": "#e8dfd2", "ink": "#1f1812", "muted": "#5f5247"},
        "kicker": "Direct Bookings · Zero Commission Fees",
        "hero_suffix": "Unforgettable Experiences. Direct Reservations.",
        "cta_primary": "Reserve Your Table / Stay",
        "metrics": [
            {"num": 4.8, "dec": 1, "suf": "★", "label": "Guest Experience Score"},
            {"num": 15, "dec": 0, "suf": "%", "label": "Direct Booking Perk"},
            {"num": 12000, "dec": 0, "suf": "+", "label": "Annual Guests Hosted"},
            {"num": 100, "dec": 0, "suf": "%", "label": "Instant Confirmation"},
        ],
        "services": [
            ("Direct Table & Suite Booking", "Reserve in 30 seconds with best-rate USD guarantees and zero third-party fees."),
            ("Seasonal Chef Tasting Menus", "Locally sourced courses paired with curated cellar selections."),
            ("Private Dining & Events", "Tailored rooms and menus for executive dinners, celebrations, and launches."),
            ("Weekend Escape Packages", "Curated stays with welcome pours, late checkout, and guided local itineraries."),
            ("Digital Gift Experiences", "Instant printable and emailed USD experience vouchers."),
            ("Dietary & Accessibility Care", "Thoughtful plant-forward, gluten-free, and allergen-safe customization."),
        ],
        "calc": {
            "title": "Instant Group / Event Planner",
            "sub": "Select experience type for transparent USD per-guest guidance and availability.",
            "options": [
                {"label": "Dinner Table (2–6)", "price": 65, "meta": "Per guest avg · Main dining room · Instant hold"},
                {"label": "Chef's Tasting", "price": 120, "meta": "5 courses · Optional pairing · Limited nightly seats"},
                {"label": "Private Event (12+)", "price": 95, "meta": "Dedicated host · Custom printed USD menu"},
                {"label": "Weekend Suite Stay", "price": 240, "meta": "Per night direct rate · Late checkout included"},
            ],
            "cta": "Hold Reservation Window",
        },
        "compare": [
            ("Booking Channel", "20–30% aggregator commission", "Direct booking with instant confirmation"),
            ("Menu / Room Preview", "Blurry PDF download", "Interactive mobile-first showcase"),
            ("Group Event Inquiries", "Unanswered emails", "Instant per-guest USD estimator + concierge"),
            ("Guest Questions", "Missed during dinner rush", "24/7 AI host answering hours & dietary needs"),
        ],
        "timeline": [
            ("01", "Choose Date & Size", "Select dining, tasting, or private suite option."),
            ("02", "Instant Hold", "Confirm your preferred window with zero booking fee."),
            ("03", "Personal Touches", "Note allergies, celebrations, or seating requests."),
            ("04", "Arrive & Enjoy", "Seamless hospitality from welcome to send-off."),
        ],
        "faqs": [
            ("Why book directly on this website?", "Direct guests receive priority seating, flexible changes, and zero third-party surcharge fees."),
            ("Can you accommodate food allergies?", "Absolutely—note dietary preferences when reserving and our kitchen adapts thoughtfully."),
            ("Do you host private corporate dinners?", "Yes, curated private rooms accommodate groups of 12 to 60 with set USD packages."),
            ("What is your cancellation policy?", "Plans change—modify or cancel penalty-free up to 24 hours prior to your slot."),
        ],
        "ai_chips": ["Reserve a table for 4 tonight", "Do you offer private dining?", "View dietary & menu options"],
    },
    "fitness_wellness": {
        "id": "fitness_wellness",
        "label": "Fitness & Wellness Studio",
        "keywords": ("gym", "fit", "yoga", "pilates", "crossfit", "coach", "wellness", "spa", "martial", "health"),
        "default_theme": "dark",
        "accent_dark": "#22c55e",
        "accent_light": "#15803d",
        "accent_fg_dark": "#052e16",
        "accent_fg_light": "#f0fdf4",
        "dark": {"bg": "#080b09", "bg2": "#0e1510", "surface": "#121b15", "elevated": "#19261d", "ink": "#f0fdf4", "muted": "#94b09c"},
        "light": {"bg": "#f5f7f5", "bg2": "#e9eee9", "surface": "#ffffff", "elevated": "#dfe6df", "ink": "#0f172a", "muted": "#475569"},
        "kicker": "Results-Driven Coaching & Recovery",
        "hero_suffix": "Train Smarter. Build Lasting Momentum.",
        "cta_primary": "Claim Free Trial Pass",
        "metrics": [
            {"num": 7, "dec": 0, "suf": " days", "label": "Complimentary Trial Pass"},
            {"num": 42, "dec": 0, "suf": "+", "label": "Weekly Coached Sessions"},
            {"num": 91, "dec": 0, "suf": "%", "label": "90-Day Member Consistency"},
            {"num": 12, "dec": 0, "suf": " max", "label": "Small-Group Coach Ratio"},
        ],
        "services": [
            ("Small-Group Strength & Conditioning", "Coach-led progressive programming capped so form always comes first."),
            ("1-on-1 Personal Coaching", "Custom training, mobility benchmarks, and weekly accountability check-ins."),
            ("Mobility & Recovery Suite", "Dedicated stretch, breathwork, and low-impact joint longevity classes."),
            ("Nutrition & Habit Framework", "Sustainable macro guidance built around busy real-world schedules."),
            ("Performance Testing", "Quarterly body composition, strength, and VO2 progress tracking."),
            ("Flexible Off-Peak & Open Access", "Clean, well-maintained training floor ready before work and evenings."),
        ],
        "calc": {
            "title": "Goal → Recommended Membership Picker",
            "sub": "Choose your primary goal to see the right weekly cadence and USD plan.",
            "options": [
                {"label": "Fat Loss & Energy", "price": 129, "meta": "3–4 coached sessions/wk · Free 7-day starter pass"},
                {"label": "Strength & Muscle", "price": 149, "meta": "Progressive barbell track · Monthly coach check-in"},
                {"label": "Mobility & Longevity", "price": 119, "meta": "Low-impact strength + recovery studio access"},
                {"label": "1-on-1 Elite Coaching", "price": 299, "meta": "Dedicated coach + custom nutrition roadmap"},
            ],
            "cta": "Activate Free Trial Pass",
        },
        "compare": [
            ("First-Visit Experience", "Overcrowded floor, zero guidance", "Guided coach intro + custom movement screen"),
            ("Membership Terms", "Locked 12-month trap", "Transparent month-to-month USD plans"),
            ("Class Cap & Equipment", "Waiting for racks", "Strict caps + calibrated equipment"),
            ("Instant Questions", "DM left on seen", "24/7 AI coach concierge for class times"),
        ],
        "timeline": [
            ("01", "Claim Trial Pass", "Reserve your free intro visit in 20 seconds."),
            ("02", "Goal Mapping", "Quick movement check and realistic 90-day plan."),
            ("03", "First Coached Week", "Experience small-group energy at your own pace."),
            ("04", "Track Real Results", "Measurable strength, energy, and consistency gains."),
        ],
        "faqs": [
            ("Do I need to be fit before starting?", "No—every session scales cleanly for complete beginners through experienced athletes."),
            ("Are there long-term lock-in contracts?", "Never. All memberships are transparent month-to-month USD billing."),
            ("What's included in the free trial?", "Coach orientation, class access, and a personalized schedule recommendation."),
            ("Do you offer early morning and evening classes?", "Yes, sessions run from early morning through evening seven days a week."),
        ],
        "ai_chips": ["Claim a free 7-day trial", "What are your USD membership rates?", "Beginner-friendly classes?"],
    },
    "automotive": {
        "id": "automotive",
        "label": "Automotive & Detailing",
        "keywords": ("auto", "car", "detail", "ceramic", "mechanic", "tire", "dealer", "motor", "bodyshop"),
        "default_theme": "dark",
        "accent_dark": "#ef4444",
        "accent_light": "#b91c1c",
        "accent_fg_dark": "#fef2f2",
        "accent_fg_light": "#fef2f2",
        "dark": {"bg": "#090a0c", "bg2": "#111317", "surface": "#16191f", "elevated": "#1f242c", "ink": "#f4f5f7", "muted": "#9aa1ad"},
        "light": {"bg": "#f4f5f6", "bg2": "#e8eaed", "surface": "#ffffff", "elevated": "#dde1e6", "ink": "#111827", "muted": "#4b5563"},
        "kicker": "Certified Precision Auto Studio",
        "hero_suffix": "Showroom Finish. Dealership-Free Pricing.",
        "cta_primary": "Reserve Service Bay",
        "metrics": [
            {"num": 5, "dec": 0, "suf": " yr", "label": "Protection Warranty"},
            {"num": 2400, "dec": 0, "suf": "+", "label": "Vehicles Serviced"},
            {"num": 4.9, "dec": 1, "suf": "★", "label": "Verified Owner Rating"},
            {"num": 24, "dec": 0, "suf": "hr", "label": "Fast Bay Turnaround"},
        ],
        "services": [
            ("Precision Diagnostics & Maintenance", "OEM-grade scan tools, digital video inspection, and transparent USD parts pricing."),
            ("Ceramic Coating & Paint Correction", "Multi-stage gloss restoration backed by hydrophobic 5-year protection."),
            ("Interior Restoration & Steam Care", "Deep extraction, leather conditioning, and allergen-free cabin finish."),
            ("Brakes, Suspension & Alignment", "Laser-calibrated handling and safety verification."),
            ("Pre-Purchase Vehicle Inspections", "120-point buyer report before you commit to a used vehicle."),
            ("Fleet & Corporate Care", "Scheduled downtime-free servicing for commercial vans and executive fleets."),
        ],
        "calc": {
            "title": "Service Package & Drop-Off Estimator",
            "sub": "Select service tier to preview bay time and upfront USD starting price.",
            "options": [
                {"label": "Full Inspection & Oil", "price": 135, "meta": "90 min · Video bay report included"},
                {"label": "Deep Interior Detail", "price": 240, "meta": "Half day · Steam & leather nourishment"},
                {"label": "Paint Correction + Ceramic", "price": 890, "meta": "1–2 days · 5-yr hydrophobic warranty"},
                {"label": "Pre-Purchase Inspection", "price": 180, "meta": "2 hrs · 120-point photo buyer PDF"},
            ],
            "cta": "Book Service Bay Slot",
        },
        "compare": [
            ("Inspection Proof", "Verbal guess over the phone", "HD photo/video proof of every recommendation"),
            ("Quote Approval", "Unexpected add-on fees", "Digital USD approval before a wrench turns"),
            ("Bay Scheduling", "Drop off & hope", "Guaranteed bay window + SMS ready alert"),
            ("Warranty Coverage", "30-day verbal promise", "Written multi-year coverage on parts & finish"),
        ],
        "timeline": [
            ("01", "Pick Package", "Estimate USD cost and choose your drop-off day."),
            ("02", "Digital Check-In", "Clear walk-around photos and baseline inspection."),
            ("03", "Expert Service", "Certified specialists using OEM-spec materials."),
            ("04", "Final Sign-Off", "SMS pickup alert + digital warranty log."),
        ],
        "faqs": [
            ("Do you send proof before extra repairs?", "Always. Nothing proceeds without photo/video confirmation and written USD approval."),
            ("How long do ceramic coatings last?", "Our multi-layer studio packages carry 3- to 5-year written performance warranties."),
            ("Do you service European & EV models?", "Yes, our bays carry certified diagnostics and protection workflows for EVs and imports."),
            ("Can I wait on-site during express service?", "Yes—complimentary lounge Wi-Fi and coffee are ready for express bay visits."),
        ],
        "ai_chips": ["Book a service bay slot", "Estimate ceramic coating USD price", "Do you service EVs?"],
    },
    "ecommerce_retail": {
        "id": "ecommerce_retail",
        "label": "D2C & Retail Brand",
        "keywords": ("shop", "store", "boutique", "ecom", "retail", "brand", "apparel", "coffee", "skincare"),
        "default_theme": "light",
        "accent_dark": "#10b981",
        "accent_light": "#111827",
        "accent_fg_dark": "#04130d",
        "accent_fg_light": "#fafaf9",
        "dark": {"bg": "#090a0c", "bg2": "#101216", "surface": "#161920", "elevated": "#1f242e", "ink": "#f9fafb", "muted": "#9ca3af"},
        "light": {"bg": "#fafaf8", "bg2": "#f1f0ec", "surface": "#ffffff", "elevated": "#e7e5de", "ink": "#111827", "muted": "#4b5563"},
        "kicker": "Small-Batch Quality · Direct USD Shipping",
        "hero_suffix": "Crafted to Last. Shipped Direct.",
        "cta_primary": "Unlock 15% Welcome Offer",
        "metrics": [
            {"num": 4.9, "dec": 1, "suf": "★", "label": "Verified Customer Score"},
            {"num": 30, "dec": 0, "suf": " days", "label": "Hassle-Free Returns"},
            {"num": 48, "dec": 0, "suf": "hr", "label": "Average Dispatch Time"},
            {"num": 18000, "dec": 0, "suf": "+", "label": "Orders Shipped Globally"},
        ],
        "services": [
            ("Core Everyday Collection", "Timeless materials tested for daily durability and clean design."),
            ("Starter Bundles (Save 20%)", "Curated sets pairing bestsellers at a flat USD bundle discount."),
            ("Limited Seasonal Drops", "Small-batch releases reserved first for VIP list members."),
            ("Express Global Delivery", "Tracked door-to-door USD fulfillment with fast dispatch."),
            ("30-Day Guarantee", "Easy size swaps or refunds—zero friction if it isn't perfect."),
            ("Corporate & Gifting Orders", "Volume USD pricing and custom packaging for teams and events."),
        ],
        "calc": {
            "title": "Build Your Bundle & Save 20% (USD)",
            "sub": "Select bundle tier to unlock complimentary shipping & instant welcome credit.",
            "options": [
                {"label": "Single Essential", "price": 59, "meta": "Standard USD shipping · 30-day guarantee"},
                {"label": "Duo Pack (-15%)", "price": 99, "meta": "Most popular · Free express dispatch"},
                {"label": "Complete Kit (-20%)", "price": 149, "meta": "Best value · Priority drop access included"},
                {"label": "Team / Gift Box (5x)", "price": 249, "meta": "Custom note card · Save $46 USD"},
            ],
            "cta": "Claim Bundle & Welcome Credit",
        },
        "compare": [
            ("Product Checkout Speed", "Cluttered 5-step popup maze", "Fast mobile-first checkout + bundle savings"),
            ("Sizing & Product Help", "Static FAQ wall", "24/7 AI product specialist"),
            ("Shipping Transparency", "Surprise checkout fees", "Clear flat USD thresholds upfront"),
            ("Customer Retention", "Zero follow-up value", "VIP restock alerts + 30-day swap guarantee"),
        ],
        "timeline": [
            ("01", "Choose Your Kit", "Compare individual pieces vs. bundle savings."),
            ("02", "Fast Checkout", "Encrypted global USD payment in under 30 seconds."),
            ("03", "48h Dispatch", "Packed carefully with live tracking sent by email."),
            ("04", "Love It or Swap", "Backed by our 30-day no-hassle return promise."),
        ],
        "faqs": [
            ("How fast do orders ship?", "In-stock orders dispatch within 24–48 business hours with full tracking."),
            ("What if an item doesn't fit or suit me?", "You have 30 full days for effortless exchanges or refunds."),
            ("Do you offer bundle discounts?", "Yes, curated Duo and Complete Kit bundles automatically save 15–20% in USD."),
            ("Can I place a wholesale or gift order?", "Yes—message our concierge for custom volume quotes in USD."),
        ],
        "ai_chips": ["Show bundle savings in USD", "How fast is shipping?", "What is your return policy?"],
    },
    "b2b_agency": {
        "id": "b2b_agency",
        "label": "B2B Services & Agency",
        "keywords": ("agency", "consult", "saas", "software", "it", "msp", "marketing", "design", "studio", "b2b"),
        "default_theme": "dark",
        "accent_dark": "#10b981",
        "accent_light": "#047857",
        "accent_fg_dark": "#04130d",
        "accent_fg_light": "#ecfdf5",
        "dark": {"bg": "#080b10", "bg2": "#0e131d", "surface": "#121824", "elevated": "#192232", "ink": "#f1f5f9", "muted": "#94a3b8"},
        "light": {"bg": "#f5f4ef", "bg2": "#eceae2", "surface": "#ffffff", "elevated": "#e2dfd5", "ink": "#111827", "muted": "#4b5563"},
        "kicker": "Measurable B2B Execution Partner",
        "hero_suffix": "Turn Bottlenecks Into Predictable Pipeline.",
        "cta_primary": "Book Strategy Call",
        "metrics": [
            {"num": 3.4, "dec": 1, "suf": "x", "label": "Avg. Pipeline ROI"},
            {"num": 14, "dec": 0, "suf": " days", "label": "Kickoff to First Ship"},
            {"num": 96, "dec": 0, "suf": "%", "label": "On-Time Milestone Rate"},
            {"num": 48, "dec": 0, "suf": "+", "label": "B2B Teams Supported"},
        ],
        "services": [
            ("Conversion Architecture & Web", "High-velocity landing pages and funnels engineered for measurable lead lift."),
            ("AI Workflow Automation", "Practical lead triage, CRM sync, and 24/7 customer response systems."),
            ("Technical SEO & Authority", "Structured schema, speed hardening, and buyer-intent content engines."),
            ("Analytics & Attribution Dashboards", "Executive USD ROI reporting replacing messy spreadsheet chaos."),
            ("Dedicated Growth Sprints", "Senior operators shipping weekly experiments—no junior handoffs."),
            ("Advisory & Team Enablement", "Playbooks, training, and clean handoff documentation your team owns."),
        ],
        "calc": {
            "title": "Monthly Pipeline Upside Estimator",
            "sub": "Adjust current monthly web inquiries to preview revenue lift from conversion optimization.",
            "slider": {"min": 20, "max": 400, "step": 10, "default": 120, "unit": "leads/mo"},
            "cta": "Book 15-Min Discovery Call",
        },
        "compare": [
            ("Speed to First Value", "6-week discovery slides", "Working prototype shipped in 14 days"),
            ("Pricing Accountability", "Bloated retainer hours", "Clear USD milestone & sprint pricing"),
            ("Reporting Clarity", "Vanity impressions PDF", "Live lead, conversion & revenue dashboard"),
            ("Execution Team", "Junior account managers", "Direct access to senior builders"),
        ],
        "timeline": [
            ("01", "Diagnostic Audit", "Pinpoint the top 3 revenue bottlenecks in 48 hours."),
            ("02", "Prototype Sprint", "Validate the working solution before full rollout."),
            ("03", "Production Launch", "Ship, instrument conversion tracking & verify speed."),
            ("04", "Compound Results", "Monthly optimization tied directly to USD pipeline."),
        ],
        "faqs": [
            ("How quickly do we see measurable lift?", "Most clients launch their first upgraded funnel or automation within 14 days."),
            ("Do we own all code, assets, and data?", "100%. Everything delivered transfers cleanly to your team."),
            ("How are projects priced?", "Transparent USD fixed-scope sprints or flexible monthly execution retainers."),
            ("Do you work across time zones?", "Yes, async loom walkthroughs and scheduled live calls cover global teams cleanly."),
        ],
        "ai_chips": ["Estimate our ROI upside", "How fast is your first sprint?", "Book a 15-min call"],
    },
}


def list_archetypes() -> list[dict[str, str]]:
    return [{"id": v["id"], "label": v["label"], "default_theme": v["default_theme"]} for v in ARCHETYPES.values()]


def list_presets() -> list[dict[str, str]]:
    return [PRESET_META[k] for k in PRESETS]


def detect_niche_archetype(niche: str, html: str = "") -> str:
    import re

    niche_low = niche.strip().lower()
    for aid, spec in ARCHETYPES.items():
        if any(re.search(rf"\b{re.escape(kw)}", niche_low) for kw in spec["keywords"]):
            return aid
    html_low = html[:4000].lower()
    for aid, spec in ARCHETYPES.items():
        if any(re.search(rf"\b{re.escape(kw)}", html_low) for kw in spec["keywords"]):
            return aid
    return "b2b_agency"


def default_preset_for_domain(domain: str) -> str:
    """Deterministically assign 1 of 4 distinct layouts per domain so 2 clients in the same industry don't get clones."""
    h = hashlib.sha256(domain.strip().lower().encode("utf-8")).digest()
    return PRESETS[h[0] % len(PRESETS)]


def _render_calculator(spec: dict[str, Any], biz_name: str, aid: str) -> str:
    calc = spec["calc"]
    title = html_lib.escape(calc["title"])
    sub = html_lib.escape(calc["sub"])
    cta = html_lib.escape(calc["cta"])

    if "slider" in calc:
        sl = calc["slider"]
        unit = sl["unit"]
        mn, mx, st, df = sl["min"], sl["max"], sl["step"], sl["default"]
        if aid == "solar_energy":
            js_calc = (
                "var v=parseFloat(this.value);var kw=(v/44).toFixed(1);"
                "var sav=Math.round(v*0.72);var yr=sav*12;"
                "document.getElementById('sw-sl-val').textContent='$'+v.toLocaleString()+'/mo';"
                "document.getElementById('sw-calc-main').textContent='$'+sav.toLocaleString()+'/mo saved';"
                "document.getElementById('sw-calc-sub').textContent=kw+' kW array · ~$'+yr.toLocaleString()+'/yr savings';"
            )
            init_val, init_main, init_sub = f"${df}/mo", f"${round(df * 0.72)}/mo saved", f"{df/44:.1f} kW array · ~${round(df*0.72*12):,}/yr savings"
        elif aid == "real_estate":
            js_calc = (
                "var v=parseFloat(this.value);var net=Math.round(v*0.935);"
                "document.getElementById('sw-sl-val').textContent='$'+v.toLocaleString();"
                "document.getElementById('sw-calc-main').textContent='$'+net.toLocaleString();"
                "document.getElementById('sw-calc-sub').textContent='Est. seller net proceeds · Free comp packet in 24h';"
            )
            init_val, init_main, init_sub = f"${df:,}", f"${round(df*0.935):,}", "Est. seller net proceeds · Free comp packet in 24h"
        else:
            js_calc = (
                "var v=parseFloat(this.value);var lift=Math.round(v*0.35*145);"
                "document.getElementById('sw-sl-val').textContent=v+' leads/mo';"
                "document.getElementById('sw-calc-main').textContent='+$'+lift.toLocaleString()+'/mo';"
                "document.getElementById('sw-calc-sub').textContent='Est. added pipeline from +35% conversion lift';"
            )
            init_val, init_main, init_sub = f"{df} leads/mo", f"+${round(df*0.35*145):,}/mo", "Est. added pipeline from +35% conversion lift"

        return f"""<div class="sw-card" data-sw-calc="1" id="estimate">
  <div class="sw-kicker">Interactive Estimator</div>
  <h3 style="font-size:19px;font-weight:800;letter-spacing:-.02em">{title}</h3>
  <p style="font-size:13px;color:var(--muted);margin-top:4px">{sub}</p>
  <div style="margin-top:16px">
    <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:700;margin-bottom:8px">
      <span>Your Baseline ({html_lib.escape(unit)})</span>
      <span id="sw-sl-val" class="sw-mono" style="color:var(--accent)">{init_val}</span>
    </div>
    <input class="sw-range" type="range" min="{mn}" max="{mx}" step="{st}" value="{df}" oninput="{js_calc}" />
  </div>
  <div class="sw-calc-out">
    <div>
      <div style="font-size:11px;font-family:var(--sw-font-mono);color:var(--muted);text-transform:uppercase">Estimated Outcome</div>
      <div id="sw-calc-main" class="sw-mono" style="font-size:24px;font-weight:800;color:var(--accent)">{init_main}</div>
      <div id="sw-calc-sub" style="font-size:12px;color:var(--muted)">{init_sub}</div>
    </div>
  </div>
  <form onsubmit="event.preventDefault();document.getElementById('sw-lead-ok').style.display='block'" style="margin-top:14px;display:grid;gap:8px">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
      <input class="sw-input" required placeholder="Your name" />
      <input class="sw-input" required placeholder="Phone or email" />
    </div>
    <button type="submit" class="sw-btn sw-btn-primary" style="width:100%">{cta} →</button>
    <div id="sw-lead-ok" style="display:none;font-size:12.5px;font-weight:700;color:var(--accent)">Confirmed! {html_lib.escape(biz_name)} will follow up shortly.</div>
  </form>
</div>"""

    opts = calc["options"]
    btns = "".join(
        f'<button type="button" class="sw-opt{" active" if i == 0 else ""}" '
        f'data-price="{o["price"]}" data-meta="{html_lib.escape(o["meta"])}" '
        f'onclick="this.parentNode.querySelectorAll(\'.sw-opt\').forEach(b=>b.classList.remove(\'active\'));this.classList.add(\'active\');'
        f'var p=this.dataset.price;document.getElementById(\'sw-calc-main\').textContent=(p>0?\'$\'+p+\' USD\':\'Complimentary Review\');'
        f'document.getElementById(\'sw-calc-sub\').textContent=this.dataset.meta;">{html_lib.escape(o["label"])}</button>'
        for i, o in enumerate(opts)
    )
    first_main = f"${opts[0]['price']} USD" if opts[0]["price"] > 0 else "Complimentary Review"
    return f"""<div class="sw-card" data-sw-calc="1" id="estimate">
  <div class="sw-kicker">Interactive Configurator</div>
  <h3 style="font-size:19px;font-weight:800;letter-spacing:-.02em">{title}</h3>
  <p style="font-size:13px;color:var(--muted);margin-top:4px">{sub}</p>
  <div class="sw-pill-group">{btns}</div>
  <div class="sw-calc-out">
    <div>
      <div style="font-size:11px;font-family:var(--sw-font-mono);color:var(--muted);text-transform:uppercase">Transparent Guidance</div>
      <div id="sw-calc-main" class="sw-mono" style="font-size:22px;font-weight:800;color:var(--accent)">{first_main}</div>
      <div id="sw-calc-sub" style="font-size:12.5px;color:var(--muted)">{html_lib.escape(opts[0]['meta'])}</div>
    </div>
  </div>
  <form onsubmit="event.preventDefault();document.getElementById('sw-lead-ok').style.display='block'" style="margin-top:14px;display:grid;gap:8px">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
      <input class="sw-input" required placeholder="Your name" />
      <input class="sw-input" required placeholder="Phone or email" />
    </div>
    <button type="submit" class="sw-btn sw-btn-primary" style="width:100%">{cta} →</button>
    <div id="sw-lead-ok" style="display:none;font-size:12.5px;font-weight:700;color:var(--accent)">Confirmed! {html_lib.escape(biz_name)} will reach out within 15 minutes.</div>
  </form>
</div>"""


def _render_schematic_svg(biz_name: str, accent: str, aid: str) -> str:
    """Clean architectural vector visual ensuring rich non-stock graphics inside standalone HTML exports."""
    label = html_lib.escape(biz_name[:28].upper())
    return f"""<svg viewBox="0 0 420 120" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;border-radius:10px;border:1px solid var(--border);background:var(--bg-2)">
  <path d="M0 95 L70 72 L145 80 L225 46 L305 56 L375 24 L420 30" fill="none" stroke="{accent}" stroke-width="2.6" stroke-linecap="round"/>
  <path d="M0 95 L70 72 L145 80 L225 46 L305 56 L375 24 L420 30 L420 120 L0 120 Z" fill="{accent}" fill-opacity="0.12"/>
  <circle cx="225" cy="46" r="4.5" fill="{accent}"/>
  <circle cx="375" cy="24" r="5" fill="{accent}"/>
  <text x="16" y="24" font-family="JetBrains Mono,monospace" font-size="10" fill="currentColor" opacity="0.65">{label} // {aid.replace('_', ' ').upper()}</text>
  <text x="16" y="40" font-family="JetBrains Mono,monospace" font-size="9.5" fill="{accent}">CONVERSION &amp; TRUST INDEX · 97/100</text>
</svg>"""


def compile_webrebuild_site(
    audit: dict[str, Any],
    *,
    agency_name: str = "OutreachAudit Studio",
    archetype: str | None = None,
    preset: str | None = None,
    theme: str | None = None,
    proof_mode: bool = True,
) -> dict[str, Any]:
    """Compile a bespoke, high-converting, multi-preset HTML5 site using SpiderWeb + Atelier engines."""
    bp = audit.get("brand_profile") or {}
    domain = str(audit.get("domain") or "example.com")
    raw_name = str(bp.get("business_name") or domain.split(".")[0].title())
    name = html_lib.escape(raw_name)
    raw_niche = str(bp.get("niche") or "service business")
    aid = archetype if (archetype in ARCHETYPES) else (audit.get("detected_archetype") or detect_niche_archetype(raw_niche, str(bp.get("description", ""))))
    spec = ARCHETYPES[aid]
    pid = preset if (preset in PRESETS) else (audit.get("recommended_preset") or default_preset_for_domain(domain))
    pmeta = PRESET_META[pid]
    active_theme = theme if theme in ("dark", "light") else (pmeta["default_theme"] if pid in ("obsidian", "kinetic") else spec["default_theme"])
    accent = spec["accent_dark"] if active_theme == "dark" else spec["accent_light"]
    accent_fg = spec["accent_fg_dark"] if active_theme == "dark" else spec["accent_fg_light"]

    phone = html_lib.escape(str(bp.get("phone") or "+1 (555) 234-5678"))
    email = html_lib.escape(str(bp.get("email") or f"hello@{domain}"))
    desc = html_lib.escape(str(bp.get("description") or f"{raw_name} delivers fast, transparent {raw_niche} results with upfront USD pricing."))
    scraped_svcs = [str(s).strip() for s in (bp.get("services") or []) if len(str(s).strip()) >= 5]
    services = list(spec["services"])
    if scraped_svcs:
        services[0] = (scraped_svcs[0][:44], f"Tailored flagship service by {raw_name} with clear scope and rapid turnaround.")

    emblem_svg = generate_client_emblem_svg(raw_name, domain, aid, accent)
    calc_html = _render_calculator(spec, raw_name, aid)
    schematic_svg = _render_schematic_svg(raw_name, accent, aid)

    metrics_html = "".join(
        f'<div class="sw-metric" data-sw-reveal><div class="sw-metric-val" data-sw-count="{m["num"]}" data-dec="{m["dec"]}" data-suf="{html_lib.escape(m["suf"])}">{m["num"]}{html_lib.escape(m["suf"])}</div><div class="sw-metric-lbl">{html_lib.escape(m["label"])}</div></div>'
        for m in spec["metrics"]
    )
    service_cards = "".join(
        f'<div class="sw-card{" sw-span-7" if (pid == "obsidian" and i == 0) else (" sw-span-5" if (pid == "obsidian" and i == 1) else (" sw-span-4" if pid == "obsidian" else ""))}" data-sw-reveal>'
        f'<div class="sw-mono" style="font-size:11px;color:var(--accent);font-weight:700;margin-bottom:8px">0{i+1} //</div>'
        f'<h3 style="font-size:17.5px;font-weight:700;letter-spacing:-.015em">{html_lib.escape(t)}</h3>'
        f'<p style="font-size:13.5px;color:var(--muted);margin-top:6px">{html_lib.escape(d)}</p></div>'
        for i, (t, d) in enumerate(services)
    )
    compare_rows = "".join(
        f'<tr><td style="font-weight:700">{html_lib.escape(cap)}</td><td style="color:var(--muted)">{html_lib.escape(old)}</td><td style="color:var(--accent);font-weight:700">✓ {html_lib.escape(new)}</td></tr>'
        for cap, old, new in spec["compare"]
    )
    timeline_html = "".join(
        f'<div class="sw-card-flat" data-sw-reveal><div class="sw-mono" style="font-size:12px;color:var(--accent);font-weight:800">{st}</div><h4 style="font-size:15.5px;margin-top:6px">{html_lib.escape(tt)}</h4><p style="font-size:13px;color:var(--muted);margin-top:4px">{html_lib.escape(dd)}</p></div>'
        for st, tt, dd in spec["timeline"]
    )
    faqs_html = "".join(
        f'<details{" open" if i == 0 else ""}><summary>{html_lib.escape(q)}</summary><p>{html_lib.escape(a)}</p></details>'
        for i, (q, a) in enumerate(spec["faqs"])
    )
    chips_html = "".join(
        f'<button type="button" class="sw-chip" onclick="swSendAI({json.dumps(ch)})">{html_lib.escape(ch)}</button>'
        for ch in spec["ai_chips"]
    )

    proof_bar = ""
    if proof_mode:
        links = "".join(
            f'<a href="?archetype={aid}&preset={pk}&theme={PRESET_META[pk]["default_theme"]}&proof=1" class="{"active" if pk == pid else ""}">{PRESET_META[pk]["short"]}</a>'
            for pk in PRESETS
        )
        proof_bar = (
            f'<div class="sw-proof-bar"><span><strong>WebRebuild Proof</strong> · {html_lib.escape(agency_name)} · '
            f'{html_lib.escape(spec["label"])}</span><div style="display:flex;gap:5px;flex-wrap:wrap">{links}</div></div>'
        )

    ticker_html = ""
    if pid == "kinetic":
        items = f"<span>★ 4.9 VERIFIED RATING</span><span>⚡ FAST RESPONSE &amp; UPFRONT USD PRICING</span><span>✓ LICENSED &amp; INSURED SPECIALISTS</span><span>🤖 24/7 AI CONCIERGE ACTIVE</span>"
        ticker_html = f'<div class="sw-ticker"><div class="sw-ticker-track">{items}{items}{items}</div></div>'

    # 4 genuinely distinct architectural layout compositions
    hero_class = "sw-display sw-h1" if pid in ("signature", "atelier") else "sw-h1"
    if pid == "obsidian":
        hero_section = f"""<section class="sw-hero-centered" data-sw-reveal>
  <div class="sw-kicker">{html_lib.escape(spec["kicker"])}</div>
  <h1 class="{hero_class}">{name}: {html_lib.escape(spec["hero_suffix"])}</h1>
  <p class="sw-sub">{desc}</p>
  <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:26px">
    <a href="#estimate" class="sw-btn sw-btn-primary">{html_lib.escape(spec["cta_primary"])} →</a>
    <a href="tel:{phone}" class="sw-btn">Call {phone}</a>
  </div>
</section>
<section style="padding-bottom:54px;display:grid;grid-template-columns:1.05fr .95fr;gap:22px;align-items:stretch" data-sw-reveal>
  {calc_html}
  <div class="sw-card" style="display:flex;flex-direction:column;justify-content:space-between;gap:18px">
    <div><div class="sw-kicker">Verified Performance</div><h3 style="font-size:22px;font-weight:700">Why Local Clients Switch to {name}</h3><p style="font-size:14px;color:var(--muted);margin-top:8px">Transparent USD scopes, mobile-first speed, and direct specialist follow-up—eliminating voicemails and slow quotes.</p></div>
    {schematic_svg}
  </div>
</section>"""
        services_wrap = f'<div class="sw-bento">{service_cards}</div>'
    elif pid == "atelier":
        hero_section = f"""<section class="sw-section" style="border-top:none;padding-top:52px">
  <div class="sw-atelier-grid">
    <aside class="sw-atelier-sticky" data-sw-reveal>
      <div class="sw-kicker">01 // {html_lib.escape(spec["kicker"])}</div>
      <h1 class="{hero_class}" style="font-size:clamp(30px,3.6vw,46px)">{name}</h1>
      <p class="sw-sub" style="margin-top:12px">{desc}</p>
      <div style="display:flex;flex-direction:column;gap:10px;margin-top:22px">
        <a href="#estimate" class="sw-btn sw-btn-primary">{html_lib.escape(spec["cta_primary"])} →</a>
        <a href="tel:{phone}" class="sw-btn">{phone}</a>
      </div>
      <div style="margin-top:22px">{schematic_svg}</div>
    </aside>
    <div style="display:grid;gap:24px" data-sw-reveal>
      {calc_html}
      <div class="sw-metrics-band" style="grid-template-columns:repeat(2,1fr)">{metrics_html}</div>
    </div>
  </div>
</section>"""
        services_wrap = f'<div class="sw-grid-2">{service_cards}</div>'
    elif pid == "kinetic":
        hero_section = f"""<section class="sw-hero-split" style="padding-top:46px" data-sw-reveal>
  <div>
    <div class="sw-kicker">Open Priority Windows · Transparent USD Quotes</div>
    <h1 class="{hero_class}">{html_lib.escape(spec["hero_suffix"])}</h1>
    <p class="sw-sub">{desc}</p>
    <div style="display:grid;gap:9px;margin-top:20px;font-size:14px;font-weight:600">
      <div>✓ Same-day response &amp; written USD pricing before work starts</div>
      <div>✓ Licensed, reviewed &amp; backed by {name}&apos;s written guarantee</div>
      <div>✓ Instant 24/7 AI Concierge answering questions around the clock</div>
    </div>
    <div style="display:flex;gap:12px;margin-top:24px;flex-wrap:wrap">
      <a href="tel:{phone}" class="sw-btn sw-btn-primary">Call {phone} Now</a>
      <button type="button" class="sw-btn" onclick="swToggleAI(true)">Ask 24/7 AI Concierge</button>
    </div>
  </div>
  {calc_html}
</section>"""
        services_wrap = f'<div class="sw-grid-3">{service_cards}</div>'
    else:
        hero_section = f"""<section class="sw-hero-split" data-sw-reveal>
  <div>
    <div class="sw-kicker">{html_lib.escape(spec["kicker"])}</div>
    <h1 class="{hero_class}">{name}: {html_lib.escape(spec["hero_suffix"])}</h1>
    <p class="sw-sub">{desc}</p>
    <div style="display:flex;gap:12px;margin-top:26px;flex-wrap:wrap">
      <a href="#estimate" class="sw-btn sw-btn-primary">{html_lib.escape(spec["cta_primary"])} →</a>
      <a href="tel:{phone}" class="sw-btn">Call {phone}</a>
    </div>
    <div style="margin-top:26px;max-width:440px">{schematic_svg}</div>
  </div>
  {calc_html}
</section>"""
        services_wrap = f'<div class="sw-grid-3">{service_cards}</div>'

    json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": raw_name,
            "url": audit.get("url", f"https://{domain}"),
            "telephone": bp.get("phone", ""),
            "email": bp.get("email", ""),
            "description": bp.get("description", ""),
        }
    )

    metrics_section = (
        ""
        if pid == "atelier"
        else f'<section style="padding-bottom:58px"><div class="sw-metrics-band">{metrics_html}</div></section>'
    )

    d, l = spec["dark"], spec["light"]
    css_vars = f"""
:root{{
  --d-bg:{d['bg']};--d-bg-2:{d['bg2']};--d-surface:{d['surface']};--d-elevated:{d['elevated']};--d-ink:{d['ink']};--d-muted:{d['muted']};
  --l-bg:{l['bg']};--l-bg-2:{l['bg2']};--l-surface:{l['surface']};--l-elevated:{l['elevated']};--l-ink:{l['ink']};--l-muted:{l['muted']};
  --accent:{accent};--accent-fg:{accent_fg};
}}
[data-sw-theme="light"]{{--accent:{spec['accent_light']};--accent-fg:{spec['accent_fg_light']};}}
[data-sw-theme="dark"]{{--accent:{spec['accent_dark']};--accent-fg:{spec['accent_fg_dark']};}}
"""

    html_doc = f"""<!DOCTYPE html>
<html lang="en" data-sw-theme="{active_theme}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — {html_lib.escape(spec['label'])} | {html_lib.escape(pmeta['short'])}</title>
  <meta name="description" content="{desc}" />
  <script type="application/ld+json">{json_ld}</script>
  <style>{css_vars}{render_spiderweb_runtime_css()}</style>
</head>
<body>
  <div id="sw-progress"></div>
  {proof_bar}
  {ticker_html}
  <header class="sw-header" id="sw-header">
    <div class="sw-wrap">
      <div class="sw-nav-inner">
        <a href="#" class="sw-brand">{emblem_svg}<span>{name}</span></a>
        <nav class="sw-nav-links" aria-label="Primary">
          <a href="#services">Services</a>
          <a href="#compare">Why Us</a>
          <a href="#process">Process</a>
          <a href="#faq">FAQ</a>
        </nav>
        <div class="sw-nav-actions">
          <button type="button" id="sw-theme-btn" class="sw-btn sw-theme-btn" aria-label="Toggle dark or light theme">☾</button>
          <a href="#estimate" class="sw-btn sw-btn-primary sw-nav-cta-desk">{html_lib.escape(spec['cta_primary'])}</a>
          <button type="button" id="sw-nav-toggle" class="sw-nav-toggle" aria-label="Open menu">☰</button>
        </div>
      </div>
      <div id="sw-mobile-menu" class="sw-mobile-menu">
        <a href="#services">Services</a><a href="#compare">Why Us</a><a href="#process">Process</a><a href="#faq">FAQ</a>
        <a href="#estimate" class="sw-btn sw-btn-primary">{html_lib.escape(spec['cta_primary'])}</a>
      </div>
    </div>
  </header>

  <main class="sw-wrap">
    {hero_section}
    {metrics_section}
    <section id="services" class="sw-section">
      <div class="sw-kicker">Core Capabilities</div>
      <h2 class="sw-h2">Built around clarity, speed, and lasting outcomes.</h2>
      <div style="margin-top:26px">{services_wrap}</div>
    </section>

    <section id="compare" class="sw-section">
      <div class="sw-kicker">The {name} Difference</div>
      <h2 class="sw-h2">Why clients choose {name} over typical providers.</h2>
      <div class="sw-card" style="margin-top:22px;padding:6px 12px;overflow-x:auto" data-sw-reveal>
        <table class="sw-compare">
          <thead><tr><th>Standard</th><th>Typical Provider</th><th>{name}</th></tr></thead>
          <tbody>{compare_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="process" class="sw-section">
      <div class="sw-kicker">4-Step Journey</div>
      <h2 class="sw-h2">Simple from first click to completed result.</h2>
      <div class="sw-timeline" style="margin-top:24px">{timeline_html}</div>
    </section>

    <section id="faq" class="sw-section">
      <div class="sw-grid-2" style="align-items:start">
        <div>
          <div class="sw-kicker">Frequently Asked</div>
          <h2 class="sw-h2">Clear answers before you commit.</h2>
          <p class="sw-sub">Need a quick custom answer? Tap the 24/7 AI Concierge or call {phone}.</p>
          <button type="button" class="sw-btn sw-btn-primary" style="margin-top:20px" onclick="swToggleAI(true)">Ask 24/7 AI Concierge →</button>
        </div>
        <div class="sw-faq" data-sw-reveal>{faqs_html}</div>
      </div>
    </section>
  </main>

  <footer class="sw-footer">
    <div class="sw-wrap" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:14px">
      <span>© {datetime.now(timezone.utc).year} {name} · {email} · {phone}</span>
      <span>Privacy Policy · Terms of Service · All Pricing in USD</span>
    </div>
  </footer>

  <div class="sw-mobile-dock">
    <a href="tel:{phone}" class="sw-btn" style="min-height:40px;font-size:12.5px">Call</a>
    <a href="#estimate" class="sw-btn sw-btn-primary" style="min-height:40px;font-size:12.5px">Quote</a>
    <button type="button" class="sw-btn" style="min-height:40px;font-size:12.5px" onclick="swToggleAI(true)">24/7 AI</button>
  </div>

  <button type="button" class="sw-chat-fab" onclick="swToggleAI()">Ask {name} AI</button>
  <div id="sw-ai-drawer" class="sw-ai-drawer">
    <div style="background:var(--accent);color:var(--accent-fg);padding:12px 15px;display:flex;justify-content:space-between;align-items:center;font-weight:800;font-size:13px">
      <span>{name} · 24/7 AI Concierge</span>
      <button type="button" onclick="swToggleAI(false)" style="background:none;border:none;color:inherit;font-size:16px;cursor:pointer">✕</button>
    </div>
    <div id="sw-ai-log" style="padding:12px;height:185px;overflow-y:auto;font-size:13px">
      <div style="background:var(--bg-2);border:1px solid var(--border);padding:8px 11px;border-radius:10px;margin-bottom:8px">Hi! Ask about USD pricing, availability, or services at <strong>{name}</strong>.</div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px">{chips_html}</div>
    </div>
    <form onsubmit="event.preventDefault();swSendAI();" style="display:flex;gap:7px;padding:10px;border-top:1px solid var(--border)">
      <input id="sw-ai-q" class="sw-input" style="padding:8px 10px;font-size:13px" placeholder="Ask a question..." />
      <button type="submit" class="sw-btn sw-btn-primary" style="min-height:36px;padding:0 13px;font-size:12.5px">Send</button>
    </form>
  </div>

  <script>window.__SW_AI_CTX={json.dumps({"name": raw_name, "phone": bp.get("phone", "+1 (555) 234-5678"), "email": bp.get("email", f"hello@{domain}"), "niche": aid})};{render_spiderweb_runtime_js()}</script>
</body>
</html>"""

    sw_eval = spiderweb_audit_html(html_doc, url=str(audit.get("url") or ""))
    return {
        "html": html_doc,
        "archetype": aid,
        "archetype_label": spec["label"],
        "preset": pid,
        "preset_label": pmeta["label"],
        "theme": active_theme,
        "spiderweb_after_score": sw_eval["spiderweb_score"],
        "spiderweb_after_eval": sw_eval,
        "available_archetypes": list_archetypes(),
        "available_presets": list_presets(),
    }
