"""VaultBilling Firestore Persistence Adapter (FL.3) with seamless local JSON fallback.

On Google Cloud Run, automatically obtains an identity/access token from the GCP metadata server
and persists ForgeLaunch state documents to Firestore (`alphadesk-quant-db` by default) so customer
entitlements, revocations, waitlists, affiliates, and PulseMetrics survive every cold restart.
Offline / local / pytest environments transparently fall back to local JSON storage with zero errors.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx


class VaultStore:
    """Dual-mode JSON + Firestore REST document store."""

    def __init__(
        self,
        local_file: Path,
        collection: str = "forgelaunch_state",
        doc_id: str = "primary",
        project_id: str | None = None,
        database_id: str | None = None,
    ) -> None:
        self.local_file = local_file
        self.collection = collection
        self.doc_id = doc_id
        self.project_id = project_id or os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("GCP_PROJECT_ID") or ""
        self.database_id = database_id or os.getenv("FIRESTORE_DATABASE_ID") or "alphadesk-quant-db"
        self.firestore_enabled = bool(self.project_id and os.getenv("K_SERVICE"))
        self.last_backend = "local_json"

    def _metadata_token(self) -> str | None:
        if not self.firestore_enabled:
            return None
        try:
            r = httpx.get(
                "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
                headers={"Metadata-Flavor": "Google"},
                timeout=1.5,
            )
            if r.status_code == 200:
                return str(r.json().get("access_token") or "")
        except Exception:
            return None
        return None

    def _doc_url(self) -> str:
        return (
            f"https://firestore.googleapis.com/v1/projects/{self.project_id}"
            f"/databases/{self.database_id}/documents/{self.collection}/{self.doc_id}"
        )

    def load(self, default: dict[str, Any]) -> dict[str, Any]:
        # 1. Try Firestore on Cloud Run first
        tok = self._metadata_token()
        if tok:
            try:
                r = httpx.get(self._doc_url(), headers={"Authorization": f"Bearer {tok}"}, timeout=3.0)
                if r.status_code == 200:
                    raw = ((r.json().get("fields") or {}).get("json_blob") or {}).get("stringValue")
                    if raw:
                        self.last_backend = "firestore"
                        return json.loads(raw)
            except Exception:
                pass
        # 2. Fall back to local JSON
        try:
            if self.local_file.exists():
                self.last_backend = "local_json"
                return json.loads(self.local_file.read_text(encoding="utf-8"))
        except Exception:
            pass
        return json.loads(json.dumps(default))

    def save(self, data: dict[str, Any]) -> None:
        blob = json.dumps(data)
        try:
            self.local_file.parent.mkdir(parents=True, exist_ok=True)
            self.local_file.write_text(blob, encoding="utf-8")
        except Exception:
            pass

        tok = self._metadata_token()
        if tok:
            try:
                r = httpx.patch(
                    self._doc_url(),
                    headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                    json={"fields": {"json_blob": {"stringValue": blob}}},
                    timeout=3.0,
                )
                if r.status_code in (200, 201):
                    self.last_backend = "firestore"
            except Exception:
                pass
