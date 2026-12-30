"""GateKeeper — Pluggable Payment Processor Adapters (Paystack Primary + LemonSqueezy Fallback + Stripe Stub)
and Offline-Verifiable Ed25519 License Key Minting.

Why Paystack is Primary for South Africa:
- Free to sign up ($0/mo fixed fee; standard per-transaction fee only).
- Native South African Rand (ZAR) settlement + Instant EFT + Visa/Mastercard/Apple Pay (local & international).
- Supports South African 'Starter Business / Sole Proprietorship' accounts using a personal SA ID, proof of
  address, and personal bank confirmation letter — no CIPC registered company required.
- Note: Merchants should always verify current Paystack Starter Business transaction caps and KYC rules at
  https://support.paystack.com/en/articles/2124418 before switching from Test Mode to Live Mode.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Literal, Protocol

import httpx

from packages.forgelaunch.catalog import ForgeCatalog
from packages.shared_licensing.license import (
    generate_keypair,
    issue_license,
    public_from_private,
    verify_license,
)

ProviderName = Literal["paystack", "lemonsqueezy", "stripe_stub"]


def verify_paystack_signature(raw_body: bytes, signature_header: str, secret_key: str) -> bool:
    """Paystack signs the raw request body with HMAC-SHA512 using PAYSTACK_SECRET_KEY (x-paystack-signature)."""
    if not secret_key or not signature_header:
        return False
    expected = hmac.new(secret_key.encode("utf-8"), raw_body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected.lower(), signature_header.strip().lower())


def verify_lemonsqueezy_signature(raw_body: bytes, signature_header: str, webhook_secret: str) -> bool:
    """LemonSqueezy signs raw webhook payloads with HMAC-SHA256 using LEMONSQUEEZY_WEBHOOK_SECRET (X-Signature)."""
    if not webhook_secret or not signature_header:
        return False
    expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.lower(), signature_header.strip().lower())


class PaymentAdapter(Protocol):
    name: ProviderName

    def is_live_configured(self) -> bool: ...

    async def create_checkout(
        self,
        *,
        email: str,
        product_slug: str,
        tier_id: str,
        currency: Literal["ZAR", "USD"],
        amount_major: float,
        billing: Literal["monthly", "annual"],
        callback_url: str,
    ) -> dict[str, Any]: ...


class PaystackAdapter:
    """Primary South Africa-friendly adapter (ZAR cents / kobo subunit)."""

    name: ProviderName = "paystack"

    def __init__(self, secret_key: str | None = None) -> None:
        self.secret_key = (secret_key if secret_key is not None else os.getenv("PAYSTACK_SECRET_KEY", "")).strip()

    def is_live_configured(self) -> bool:
        return bool(self.secret_key)

    async def create_checkout(
        self,
        *,
        email: str,
        product_slug: str,
        tier_id: str,
        currency: Literal["USD", "ZAR"] = "USD",
        amount_major: float,
        billing: Literal["monthly", "annual"],
        callback_url: str,
    ) -> dict[str, Any]:
        reference = f"ps_{product_slug}_{tier_id}_{uuid.uuid4().hex[:10]}"
        charge_currency = "USD"
        amount_usd = round(float(amount_major), 2)
        subunit = int(round(amount_usd * 100))
        metadata = {
            "product_slug": product_slug,
            "tier_id": tier_id,
            "billing": billing,
            "currency": charge_currency,
        }

        if not self.secret_key:
            return {
                "provider": "paystack",
                "mode": "sandbox_simulation",
                "reference": reference,
                "currency": charge_currency,
                "amount_major": amount_usd,
                "amount_subunit": subunit,
                "authorization_url": f"{callback_url}?sandbox_ref={reference}&provider=paystack",
                "metadata": metadata,
                "setup_hint": "Sandbox mode active — click Simulate Checkout to mint a live-format Ed25519 license key.",
            }

        headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "email": email,
            "amount": subunit,
            "currency": charge_currency,
            "reference": reference,
            "callback_url": callback_url,
            "metadata": metadata,
        }
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post("https://api.paystack.co/transaction/initialize", headers=headers, json=payload)
            resp.raise_for_status()
            body = resp.json()
        data = body.get("data") or {}
        return {
            "provider": "paystack",
            "mode": "test" if self.secret_key.startswith("sk_test_") else "live",
            "reference": data.get("reference", reference),
            "currency": charge_currency,
            "amount_major": amount_usd,
            "amount_subunit": subunit,
            "authorization_url": data.get("authorization_url"),
            "access_code": data.get("access_code"),
            "metadata": metadata,
        }


class LemonSqueezyAdapter:
    """Global Merchant-of-Record checkout adapter."""

    name: ProviderName = "lemonsqueezy"

    def __init__(self, api_key: str | None = None, checkout_base_url: str | None = None) -> None:
        self.api_key = (api_key if api_key is not None else os.getenv("LEMONSQUEEZY_API_KEY", "")).strip()
        self.checkout_base_url = (
            checkout_base_url if checkout_base_url is not None else os.getenv("LEMONSQUEEZY_CHECKOUT_URL", "")
        ).strip()

    def is_live_configured(self) -> bool:
        return bool(self.api_key and self.checkout_base_url)

    async def create_checkout(
        self,
        *,
        email: str,
        product_slug: str,
        tier_id: str,
        currency: Literal["ZAR", "USD"],
        amount_major: float,
        billing: Literal["monthly", "annual"],
        callback_url: str,
    ) -> dict[str, Any]:
        reference = f"ls_{product_slug}_{tier_id}_{uuid.uuid4().hex[:10]}"
        metadata = {"product_slug": product_slug, "tier_id": tier_id, "billing": billing}
        if not self.is_live_configured():
            return {
                "provider": "lemonsqueezy",
                "mode": "sandbox_simulation",
                "reference": reference,
                "currency": currency,
                "amount_major": amount_major,
                "authorization_url": f"{callback_url}?sandbox_ref={reference}&provider=lemonsqueezy",
                "metadata": metadata,
                "setup_hint": "Set LEMONSQUEEZY_API_KEY and LEMONSQUEEZY_CHECKOUT_URL to enable hosted MoR checkout.",
            }
        url = (
            f"{self.checkout_base_url}?checkout[email]={email}"
            f"&checkout[custom][product_slug]={product_slug}&checkout[custom][tier_id]={tier_id}"
        )
        return {
            "provider": "lemonsqueezy",
            "mode": "live",
            "reference": reference,
            "currency": currency,
            "amount_major": amount_major,
            "authorization_url": url,
            "metadata": metadata,
        }


class StripeStubAdapter:
    """Interface-only stub for regions where Paystack or LemonSqueezy is used as primary processor."""

    name: ProviderName = "stripe_stub"

    def is_live_configured(self) -> bool:
        return False

    async def create_checkout(self, **kwargs: Any) -> dict[str, Any]:
        return {
            "provider": "stripe_stub",
            "mode": "stub_adapter",
            "setup_hint": "Use Paystack or LemonSqueezy (Merchant of Record) for instant global USD checkout.",
            "request": kwargs,
        }


class GateKeeper:
    """Manages checkout sessions, webhook verification, Ed25519 FORGE1 license minting & entitlement lookups."""

    def __init__(self, data_dir: Path, catalog: ForgeCatalog, revoked_provider: Any | None = None) -> None:
        from packages.forgelaunch.firestore_store import VaultStore

        self.data_dir = data_dir
        self.catalog = catalog
        self.revoked_provider = revoked_provider or (lambda: set())
        self.store_file = data_dir / "db" / "forgelaunch_entitlements.json"
        self.keypair_file = data_dir / "db" / "forgelaunch_ed25519.json"
        self.vault = VaultStore(self.store_file, collection="forgelaunch_entitlements", doc_id="primary")

        self.private_key, self.public_key = self._load_or_init_keys()
        if not os.getenv("FORGELAUNCH_LICENSE_PUBLIC_KEY"):
            os.environ["FORGELAUNCH_LICENSE_PUBLIC_KEY"] = self.public_key

        self.adapters: dict[ProviderName, Any] = {
            "paystack": PaystackAdapter(),
            "lemonsqueezy": LemonSqueezyAdapter(),
            "stripe_stub": StripeStubAdapter(),
        }
        self.state: dict[str, Any] = {"sessions": {}, "entitlements": []}
        self._load_state()

    def _load_or_init_keys(self) -> tuple[str, str]:
        env_priv = os.getenv("FORGELAUNCH_LICENSE_PRIVATE_KEY", "").strip()
        if env_priv:
            return env_priv, public_from_private(env_priv)
        try:
            if self.keypair_file.exists():
                raw = json.loads(self.keypair_file.read_text(encoding="utf-8"))
                return raw["private_key"], raw["public_key"]
        except Exception:
            pass
        priv, pub = generate_keypair()
        try:
            self.keypair_file.parent.mkdir(parents=True, exist_ok=True)
            self.keypair_file.write_text(json.dumps({"private_key": priv, "public_key": pub}), encoding="utf-8")
        except Exception:
            pass
        return priv, pub

    def _load_state(self) -> None:
        self.state = self.vault.load({"sessions": {}, "entitlements": []})

    def _persist(self) -> None:
        self.vault.save(self.state)

    def status(self) -> dict[str, Any]:
        return {
            "currency": "USD",
            "primary_provider": "paystack",
            "fallback_provider": "lemonsqueezy",
            "persistence_backend": self.vault.last_backend,
            "license_public_key": self.public_key,
            "providers": {
                name: {"live_configured": ad.is_live_configured()} for name, ad in self.adapters.items()
            },
            "entitlements_issued": len(self.state.get("entitlements", [])),
        }

    async def start_checkout(
        self,
        *,
        product_slug: str,
        tier_id: str,
        email: str,
        currency: Literal["USD", "ZAR"] = "USD",
        billing: Literal["monthly", "annual"] = "monthly",
        provider: ProviderName = "paystack",
        callback_url: str = "https://example.com/checkout/complete",
        discount_pct: float = 0.0,
        referral_code: str = "",
    ) -> dict[str, Any]:
        slug_low = product_slug.strip().lower()
        if slug_low in ("all-access", "*"):
            base_monthly = 69.0
            amount = round(base_monthly * 12 * 0.8, 2) if billing == "annual" else base_monthly
            target_product = "*"
            resolved_tier = "pro"
        else:
            product = self.catalog.get_product(slug_low)
            if not product:
                raise ValueError(f"Unknown product '{product_slug}'")
            tier = product.get_tier(tier_id)
            if not tier:
                raise ValueError(f"Unknown tier '{tier_id}' for '{product_slug}'")
            if tier.id == "free" or tier.price_usd == 0:
                ent = self.mint_entitlement(
                    email=email,
                    product_slug=product.slug,
                    tier_id="free",
                    provider="free_tier",
                    reference=f"free_{uuid.uuid4().hex[:10]}",
                    days=0,
                    amount_usd=0.0,
                )
                return {"mode": "instant_free", "entitlement": ent}
            amount = tier.annual_price() if billing == "annual" else tier.price_usd
            target_product = product.slug
            resolved_tier = tier.id

        if discount_pct > 0:
            amount = round(max(1.0, amount * (1.0 - min(discount_pct, 80.0) / 100.0)), 2)

        adapter = self.adapters[provider]
        session = await adapter.create_checkout(
            email=email,
            product_slug="all-access" if target_product == "*" else target_product,
            tier_id=resolved_tier,
            currency="USD",
            amount_major=amount,
            billing=billing,
            callback_url=callback_url,
        )
        ref = session.get("reference", f"ref_{uuid.uuid4().hex[:8]}")
        self.state.setdefault("sessions", {})[ref] = {
            "reference": ref,
            "email": email.strip().lower(),
            "product_slug": target_product,
            "tier_id": resolved_tier,
            "billing": billing,
            "currency": "USD",
            "amount_major": amount,
            "discount_pct": discount_pct,
            "referral_code": referral_code.strip().upper(),
            "provider": provider,
            "mode": session.get("mode"),
            "created_at": int(time.time()),
            "completed": False,
        }
        self._persist()
        return session

    def mint_entitlement(
        self,
        *,
        email: str,
        product_slug: str,
        tier_id: str,
        provider: str,
        reference: str,
        days: int = 32,
        amount_usd: float = 0.0,
    ) -> dict[str, Any]:
        for existing in self.state.get("entitlements", []):
            if existing.get("reference") == reference:
                return existing
        license_key = issue_license(self.private_key, product_slug, tier_id, email, days=days)
        chk = verify_license(self.public_key, license_key)
        lid = str((chk.payload or {}).get("lid") or "")
        record = {
            "entitlement_id": uuid.uuid4().hex[:12],
            "lid": lid,
            "reference": reference,
            "email": email.strip().lower(),
            "product_slug": product_slug,
            "tier_id": tier_id,
            "provider": provider,
            "amount_usd": round(float(amount_usd), 2),
            "license_key": license_key,
            "issued_at": int(time.time()),
            "days": days,
        }
        self.state.setdefault("entitlements", []).append(record)
        if reference in self.state.get("sessions", {}):
            self.state["sessions"][reference]["completed"] = True
        self._persist()
        return record

    def lookup_by_email(self, email: str) -> list[dict[str, Any]]:
        target = email.strip().lower()
        revoked = self.revoked_provider()
        out = []
        for e in self.state.get("entitlements", []):
            if str(e.get("email", "")).lower() == target:
                out.append({**e, "revoked": bool(e.get("lid") and e["lid"] in revoked)})
        return out

    def complete_sandbox_session(self, reference: str) -> dict[str, Any]:
        """Allow test-mode sandbox verification ONLY for sessions created in sandbox_simulation mode."""
        sess = self.state.get("sessions", {}).get(reference)
        if not sess:
            raise KeyError("Unknown checkout reference")
        if sess.get("mode") != "sandbox_simulation":
            raise PermissionError("Live checkout sessions must complete via signed webhook")
        days = 370 if sess.get("billing") == "annual" else 32
        return self.mint_entitlement(
            email=sess["email"],
            product_slug=sess["product_slug"],
            tier_id=sess["tier_id"],
            provider=f"{sess['provider']}_sandbox",
            reference=reference,
            days=days,
            amount_usd=float(sess.get("amount_major") or 0.0),
        )

    def handle_paystack_webhook(self, raw_body: bytes, signature: str, secret_override: str | None = None) -> dict[str, Any]:
        secret = secret_override if secret_override is not None else os.getenv("PAYSTACK_SECRET_KEY", "").strip()
        if not verify_paystack_signature(raw_body, signature, secret):
            raise PermissionError("Invalid Paystack HMAC-SHA512 signature")
        event = json.loads(raw_body.decode("utf-8"))
        if event.get("event") != "charge.success":
            return {"handled": False, "event": event.get("event")}
        data = event.get("data") or {}
        meta = data.get("metadata") or {}
        email = ((data.get("customer") or {}).get("email")) or meta.get("email") or "customer@forgelaunch.app"
        slug = str(meta.get("product_slug", "alphadesk"))
        if slug == "all-access":
            slug = "*"
        tier = str(meta.get("tier_id", "pro"))
        days = 370 if meta.get("billing") == "annual" else 32
        ref = str(data.get("reference") or uuid.uuid4().hex[:12])
        amt_usd = float(data.get("amount") or 0) / 100.0
        ent = self.mint_entitlement(
            email=email, product_slug=slug, tier_id=tier, provider="paystack", reference=ref, days=days, amount_usd=amt_usd
        )
        return {"handled": True, "entitlement": ent}

    def handle_lemonsqueezy_webhook(self, raw_body: bytes, signature: str, secret_override: str | None = None) -> dict[str, Any]:
        secret = (
            secret_override if secret_override is not None else os.getenv("LEMONSQUEEZY_WEBHOOK_SECRET", "").strip()
        )
        if not verify_lemonsqueezy_signature(raw_body, signature, secret):
            raise PermissionError("Invalid LemonSqueezy HMAC-SHA256 signature")
        payload = json.loads(raw_body.decode("utf-8"))
        ev_name = ((payload.get("meta") or {}).get("event_name")) or ""
        if ev_name not in ("order_created", "subscription_created", "subscription_payment_success"):
            return {"handled": False, "event": ev_name}
        custom = ((payload.get("meta") or {}).get("custom_data")) or {}
        attrs = ((payload.get("data") or {}).get("attributes")) or {}
        email = attrs.get("user_email") or "customer@forgelaunch.app"
        slug = str(custom.get("product_slug", "alphadesk"))
        tier = str(custom.get("tier_id", "pro"))
        ref = f"ls_{payload.get('data', {}).get('id', uuid.uuid4().hex[:10])}"
        amt_usd = float(attrs.get("total_usd") or 0) / 100.0
        ent = self.mint_entitlement(
            email=email, product_slug=slug, tier_id=tier, provider="lemonsqueezy", reference=ref, days=32, amount_usd=amt_usd
        )
        return {"handled": True, "entitlement": ent}

    def verify_key(self, license_key: str) -> dict[str, Any]:
        chk = verify_license(self.public_key, license_key)
        if chk.valid and chk.payload:
            lid = str(chk.payload.get("lid") or "")
            if lid and lid in self.revoked_provider():
                return {"valid": False, "reason": "revoked", "payload": chk.payload}
        return {"valid": chk.valid, "reason": chk.reason, "payload": chk.payload}
