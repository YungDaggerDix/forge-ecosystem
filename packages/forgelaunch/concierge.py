"""ConciergeBot — RAG Product & Pricing Assistant grounded on ForgeCatalog YAML manifests via MeshGPU."""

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
            f"{t.name} ({t.id.upper()}): R{t.price_zar:.0f} / ${t.price_usd:.0f} ({t.billing_period}) — {'; '.join(t.features[:3])}"
            for t in p.tiers
        )
        overview = f"{p.name} ({p.slug}): {p.tagline}. Hardware: {p.local_hardware_target}. Highlights: {'; '.join(p.highlights)}. Pricing tiers: {tier_lines}."
        score = len(q_tokens & _tokenize(overview)) + (2.0 if p.slug in query.lower() else 0.5)
        chunks.append((score, {"product": p.slug, "section": "overview_and_pricing", "text": overview}))

        for faq in p.faqs:
            ftext = f"[{p.name} FAQ] Q: {faq.q} A: {faq.a}"
            fscore = len(q_tokens & _tokenize(ftext)) * 1.4
            chunks.append((fscore, {"product": p.slug, "section": "faq", "text": ftext}))

    chunks.sort(key=lambda x: x[0], reverse=True)
    return [c[1] for c in chunks[:top_k]]


class ConciergeBot:
    """Answers buyer questions on pricing (ZAR/USD), Paystack checkout, local 5060 Ti setup, and features."""

    def __init__(self, catalog: ForgeCatalog, router: MeshGPURouter | None = None) -> None:
        self.catalog = catalog
        self.router = router or MeshGPURouter()

    async def ask(self, question: str, product_slug: str | None = None, currency: str = "ZAR") -> dict[str, Any]:
        ctx = retrieve_manifest_context(self.catalog, question, product_slug=product_slug)
        context_block = "\n".join(f"- {c['text']}" for c in ctx)
        sys_prompt = (
            "You are ForgeLaunch ConciergeBot for the Forge Ecosystem. Answer concisely and accurately using ONLY "
            "the grounded product manifest context below. Quote prices in both ZAR (R) and USD ($), mention Paystack "
            "(South Africa Starter Business, no company needed) + LemonSqueezy fallback when payment is asked, and "
            "never promise trading profits or give financial advice.\n\n"
            f"GROUNDED CATALOG CONTEXT:\n{context_block}"
        )
        llm = await self.router.complete(sys_prompt, [{"role": "user", "content": question}], temperature=0.2)
        if llm.content:
            reply = llm.content
        else:
            reply = self._deterministic_reply(question, product_slug, currency, ctx)
        return {
            "reply": reply,
            "provider": llm.provider,
            "model": llm.model,
            "citations": [f"{c['product']}:{c['section']}" for c in ctx],
        }

    def _deterministic_reply(self, question: str, product_slug: str | None, currency: str, ctx: list[dict[str, str]]) -> str:
        q = question.lower()
        target = (self.catalog.get_product(product_slug) if product_slug else None) or self.catalog.get_product("alphadesk")
        if not target:
            return "No products are loaded in ForgeCatalog yet."

        if any(k in q for k in ("pay", "zar", "rand", "south africa", "paystack", "company", "card", "eft")):
            return (
                "ForgeLaunch uses **Paystack** as the primary payment gateway for South Africa — $0 monthly fee, "
                "native ZAR (Rand) Cards & Instant EFT plus international cards, and compatible with Paystack Starter "
                "Business / Sole Proprietor accounts (no registered CIPC company required). **LemonSqueezy** is also "
                "built in as a pluggable Merchant-of-Record fallback. Immediately on payment confirmation, GateKeeper "
                "mints an offline-verifiable `FORGE1` Ed25519 license key."
            )

        if any(k in q for k in ("price", "cost", "tier", "plan", "free", "pro", "elite", "how much")):
            lines = [f"**{target.name}** pricing ({currency} primary):"]
            for t in target.tiers:
                price_str = "Free forever (R0 / $0)" if t.price_zar == 0 else f"R{t.price_zar:.0f}/mo (${t.price_usd:.0f}/mo)"
                lines.append(f"- **{t.name} (`{t.id.upper()}`)**: {price_str} — {t.features[0]}")
            return "\n".join(lines)

        if any(k in q for k in ("gpu", "5060", "local", "pc", "hardware", "self-host", "offline")):
            return (
                f"**{target.name}** is engineered local-first (`$0/mo` runtime) for your **RTX 5060 Ti 16GB** via "
                f"MeshGPU + Ollama, while also running live on Google Cloud Run Starter Tier. ({target.local_hardware_target})"
            )

        top_faq = next((c["text"] for c in ctx if c["section"] == "faq"), None)
        if top_faq:
            return top_faq
        return f"**{target.name}** — {target.tagline}\n\nKey highlights:\n" + "\n".join(
            f"- {h}" for h in target.highlights[:3]
        )
