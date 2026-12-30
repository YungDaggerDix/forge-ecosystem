"""Offline-verifiable Ed25519 license keys shared by ForgeLaunch GateKeeper (issuer) and every product (verifier).

Format:  FORGE1.<base64url(payload-json)>.<base64url(signature)>
Payload: {"lid", "product", "tier", "email_hash", "iat", "exp"}  (exp = 0 → perpetual)
"""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

PREFIX = "FORGE1"
TIER_RANK = {"free": 0, "pro": 1, "elite": 2}


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def generate_keypair() -> tuple[str, str]:
    """Return (private_b64, public_b64) raw 32-byte keys, base64url encoded."""
    sk = Ed25519PrivateKey.generate()
    priv = sk.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub = sk.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return _b64e(priv), _b64e(pub)


def public_from_private(private_b64: str) -> str:
    sk = Ed25519PrivateKey.from_private_bytes(_b64d(private_b64))
    return _b64e(sk.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw))


def hash_email(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:16]


def issue_license(private_b64: str, product: str, tier: str, email: str, days: int = 31) -> str:
    sk = Ed25519PrivateKey.from_private_bytes(_b64d(private_b64))
    now = int(time.time())
    payload = {
        "lid": uuid.uuid4().hex[:16],
        "product": product,
        "tier": tier.lower(),
        "email_hash": hash_email(email),
        "iat": now,
        "exp": 0 if days <= 0 else now + days * 86400,
    }
    body = _b64e(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    sig = sk.sign(f"{PREFIX}.{body}".encode())
    return f"{PREFIX}.{body}.{_b64e(sig)}"


@dataclass
class LicenseCheck:
    valid: bool
    reason: str
    payload: dict[str, Any] | None = None

    def grants(self, product: str, min_tier: str) -> bool:
        if not self.valid or not self.payload:
            return False
        if self.payload.get("product") not in (product, "*"):
            return False
        return TIER_RANK.get(self.payload.get("tier", "free"), 0) >= TIER_RANK.get(min_tier, 0)


def verify_license(public_b64: str, key: str, now: int | None = None) -> LicenseCheck:
    try:
        prefix, body, sig = key.strip().split(".")
    except ValueError:
        return LicenseCheck(False, "malformed")
    if prefix != PREFIX:
        return LicenseCheck(False, "unknown_version")
    try:
        Ed25519PublicKey.from_public_bytes(_b64d(public_b64)).verify(_b64d(sig), f"{prefix}.{body}".encode())
    except (InvalidSignature, ValueError):
        return LicenseCheck(False, "bad_signature")
    payload = json.loads(_b64d(body))
    now = now or int(time.time())
    if payload.get("exp") and payload["exp"] < now:
        return LicenseCheck(False, "expired", payload)
    return LicenseCheck(True, "ok", payload)
