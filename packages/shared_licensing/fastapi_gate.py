"""ForgeGate (FL.4) — Drop-in FastAPI Tier Paywall, Wildcard Bundle Support, Revocation & Quota SDK.

Usage in any Forge system (e.g., System 1 ApexAudit, System 3 AlphaDesk):
    gate = ForgeGate(product_slug="apexaudit", public_key_provider=get_pub_key)
    @app.post("/api/audit/deep")
    async def deep_audit(ent = Depends(gate.require("pro"))): ...
"""

from __future__ import annotations

from collections import defaultdict, deque
import time
from typing import Any, Callable

from fastapi import Header, HTTPException

from packages.shared_licensing.license import TIER_RANK, LicenseCheck, verify_license


class ForgeGate:
    """Reusable offline-first Ed25519 tier & rate-quota enforcer for any Forge SaaS system."""

    def __init__(
        self,
        *,
        product_slug: str,
        public_key_provider: Callable[[], str],
        revoked_ids_provider: Callable[[], set[str]] | None = None,
        tier_hourly_limits: dict[str, int] | None = None,
        accepted_slugs: tuple[str, ...] | None = None,
    ) -> None:
        self.product_slug = product_slug.lower()
        self.accepted_slugs = {s.lower() for s in (accepted_slugs or (product_slug,))} | {"*"}
        self.public_key_provider = public_key_provider
        self.revoked_ids_provider = revoked_ids_provider or (lambda: set())
        self.tier_hourly_limits = tier_hourly_limits or {"free": 30, "pro": 600, "elite": 5000}
        self._usage: dict[str, deque[float]] = defaultdict(deque)

    def inspect_key(self, license_key: str | None) -> dict[str, Any]:
        """Inspect an optional FORGE1 key and return resolved tier + validity."""
        if not license_key or not license_key.strip():
            return {"valid": False, "tier": "free", "reason": "no_key", "payload": None}
        pub = self.public_key_provider()
        chk: LicenseCheck = verify_license(pub, license_key.strip())
        if not chk.valid or not chk.payload:
            return {"valid": False, "tier": "free", "reason": chk.reason, "payload": chk.payload}
        lid = str(chk.payload.get("lid") or "")
        if lid and lid in self.revoked_ids_provider():
            return {"valid": False, "tier": "free", "reason": "revoked", "payload": chk.payload}
        prod = str(chk.payload.get("product") or "").lower()
        if prod not in self.accepted_slugs:
            return {"valid": False, "tier": "free", "reason": "wrong_product", "payload": chk.payload}
        tier = str(chk.payload.get("tier") or "free").lower()
        return {"valid": True, "tier": tier, "reason": "ok", "payload": chk.payload, "is_all_access": prod == "*"}

    def check_quota(self, subject_id: str, tier: str) -> tuple[bool, int, int]:
        """Enforce sliding 1-hour usage quota per license/subject."""
        now = time.monotonic()
        dq = self._usage[subject_id]
        while dq and now - dq[0] > 3600.0:
            dq.popleft()
        limit = self.tier_hourly_limits.get(tier, 30)
        if len(dq) >= limit:
            return False, len(dq), limit
        dq.append(now)
        return True, len(dq), limit

    def require(self, min_tier: str = "free") -> Callable[..., dict[str, Any]]:
        """Return a FastAPI Depends(...) callable enforcing minimum tier & hourly quota."""
        req_rank = TIER_RANK.get(min_tier.lower(), 0)

        def _dependency(x_forge_license: str | None = Header(default=None, alias="X-Forge-License")) -> dict[str, Any]:
            info = self.inspect_key(x_forge_license)
            actual_tier = info["tier"] if info["valid"] else "free"
            actual_rank = TIER_RANK.get(actual_tier, 0)
            if actual_rank < req_rank:
                raise HTTPException(
                    status_code=402,
                    detail={
                        "error": "upgrade_required",
                        "product": self.product_slug,
                        "required_tier": min_tier.lower(),
                        "current_tier": actual_tier,
                        "reason": info["reason"],
                        "upgrade_url": f"/p/{self.product_slug}",
                    },
                )
            subj = str((info.get("payload") or {}).get("lid") or f"anon:{self.product_slug}")
            ok, used, limit = self.check_quota(subj, actual_tier)
            if not ok:
                raise HTTPException(
                    status_code=429,
                    detail=f"Hourly quota exceeded ({used}/{limit}) for tier '{actual_tier}'. Upgrade at /p/{self.product_slug}.",
                )
            return {**info, "quota_used": used, "quota_limit": limit}

        return _dependency
