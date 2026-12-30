"""ConciergeBot v2 — Global USD-Only RAG Product & Pricing Assistant grounded on ForgeCatalog YAML manifests."""

from __future__ import annotations

import re
from typing import Any

from packages.forgelaunch.catalog import ForgeCatalog, ProductManifest
from packages.shared_llm.router import MeshGPURouter


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 2}


def retrieve_manifest_context(catalog: ForgeCatalog, query: str, product_slug: str | None = None, top_k: int = 4) -> list[dict[str, str]]:
    """Zero-dependency lexical + field-boosted RAG chunk retrieval across all product manifests."""
    q_tokens = _tokenize(query)
    chunks: list[tuple[float, dict[str, str]]] = []
    products: list[ProductManifest] = (
        [p for p in [catalog.get_product(product_slug)] if p]
        if product_slug
        else catalog.list_products()
    )

    for p in products:
        tier_lines = ", ".join(
            f"{t.name} ({t.id.upper()}): ${t.price_usd:.0f} USD ({t.billing_period}) — {'; '.join(t.features[:3])}"
            for t in p.tiers
        )
        overview = (
            f"{p.name} ({p.slug}): {p.tagline}. Deployment: {p.deployment_mode}. "
            f"Highlights: {'; '.join(p.highlights)}. Pricing tiers: {tier_lines}."
        )
        score = len(q_tokens & _tokenize(overview)) + (2.0 if p.slug in query.lower() else 0.5)
        chunks.append((score, {"product": p.slug, "section": "overview_and_pricing", "text": overview}))

        for faq in p.faqs:
            ftext = f"[{p.name} FAQ] Q: {faq.q} A: {faq.a}"
            fscore = len(q_tokens & _tokenize(ftext)) * 1.4
            chunks.append((fscore, {"product": p.slug, "section": "faq", "text": ftext}))

    chunks.sort(key=lambda x: x[0], reverse=True)
    return [c[1] for c in chunks[:top_k]]


class ConciergeBot:
    """Answers buyer questions on USD pricing, checkout, self-hosting, and product features."""

    def __init__(self, catalog: ForgeCatalog, router: MeshGPURouter | None = None) -> None:
        self.catalog = catalog
        self.router = router or MeshGPURouter()

    async def ask(self, question: str, product_slug: str | None = None, currency: str = "USD") -> dict[str, Any]:
        ctx = retrieve_manifest_context(self.catalog, question, product_slug=product_slug)
        context_block = "\n".join(f"- {c['text']}" for c in ctx)
        sys_prompt = (
            "You are the ForgeLaunch Product Concierge. Answer concisely and professionally using ONLY "
            "the grounded product manifest context below. Quote all prices strictly in USD ($), never mention personal "
            "hardware specs, explain instant Ed25519 license activation and Docker self-hosting when asked, and never give financial advice.\n\n"
            f"GROUNDED CATALOG CONTEXT:\n{context_block}"
        )
        llm = await self.router.complete(sys_prompt, [{"role": "user", "content": question}], temperature=0.2)
        if llm.content:
            reply = llm.content
        else:
            reply = self._deterministic_reply(question, product_slug, ctx)
        return {
            "reply": reply,
            "provider": llm.provider,
            "model": llm.model,
            "citations": [f"{c['product']}:{c['section']}" for c in ctx],
        }

    def _deterministic_reply(self, question: str, product_slug: str | None, ctx: list[dict[str, str]]) -> str:
        q = question.lower()
        target = (self.catalog.get_product(product_slug) if product_slug else None) or self.catalog.get_product("alphadesk")
        if not target:
            return "No products are loaded in the catalog yet."

        if any(k in q for k in ("pay", "usd", "billing", "card", "checkout", "refund", "invoice", "trial")):
            return (
                "All plans are billed transparently in **USD ($)** with instant global card checkout (Paystack & LemonSqueezy supported) "
                "and a **20% annual discount**. Promo code `LAUNCH25` applies 25% off, or you can start an instant **7-day Pro trial** "
                "with zero credit card required. Immediately on confirmation, you receive an offline-verifiable `FORGE1` license key."
            )

        if any(k in q for k in ("bundle", "all access", "all-access", "discount", "coupon")):
            return (
                "The **Forge All-Access Pass ($69/mo USD or $55/mo billed annually)** issues a single wildcard `FORGE1` license key "
                "that unlocks Pro tiers across **AlphaDesk Quant, ApexAudit / FixForge, MacroPulse, and ChartForge** simultaneously."
            )

        if any(k in q for k in ("price", "cost", "tier", "plan", "free", "pro", "elite", "how much")):
            lines = [f"**{target.name}** pricing (USD):"]
            for t in target.tiers:
                price_str = "Free forever ($0)" if t.price_usd == 0 else f"${t.price_usd:.0f}/mo (${t.monthly_if_annual():.0f}/mo billed annually)"
                lines.append(f"- **{t.name} (`{t.id.upper()}`)**: {price_str} — {t.features[0]}")
            return "\n".join(lines)

        if any(k in q for k in ("self-host", "docker", "local", "offline", "deploy", "privacy")):
            return (
                f"**{target.name}** supports both hosted cloud access and private **Docker self-hosting** ({target.deployment_mode}). "
                "License keys verify locally via Ed25519 cryptography with zero phone-home tracking."
            )

        top_faq = next((c["text"] for c in ctx if c["section"] == "faq"), None)
        if top_faq:
            return top_faq
        return f"**{target.name}** — {target.tagline}\n\nKey highlights:\n" + "\n".join(
            f"- {h}" for h in target.highlights[:3]
        )
