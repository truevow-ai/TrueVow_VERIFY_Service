# app/services/event_emitter.py
"""
VERIFY Service — Behavioral Event Emitter

Fire-and-forget HTTP emitter that sends service-level behavioral events
to SaaS Admin's portal-events ingest endpoint.

Events emitted by VERIFY:
    certificate_issued     — A blockchain certificate was successfully created
    certificate_confirmed  — The Bitcoin block confirmed the certificate timestamp

Architectural boundary:
    VERIFY emits DATA ONLY.  It never computes metrics, health scores,
    or recommendations.  Those belong to SaaS Admin (Layer 2).

Usage::

    emitter = VerifyEventEmitter(tenant_id=request.tenant_id)
    await emitter.emit("certificate_issued", metadata={"interaction_type": "intake_session"})
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

VERIFY_EVENT_TYPES = frozenset({
    "certificate_issued",
    "certificate_confirmed",
})


class VerifyEventEmitter:
    """Fire-and-forget behavioral event emitter for the VERIFY Service.

    Never raises — a tracking failure must never break the main operation.
    """

    def __init__(self, tenant_id: Optional[str], user_id: Optional[str] = None) -> None:
        self.tenant_id = tenant_id or ""
        self.user_id = user_id or ""
        self._url: str = getattr(settings, "SAAS_ADMINISTRATION_SERVICE_URL", "http://localhost:3001")
        self._key: Optional[str] = getattr(settings, "SAAS_ADMINISTRATION_SERVICE_API_KEY", None)

    async def emit(self, event_type: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Emit a behavioral event. Never raises."""
        if event_type not in VERIFY_EVENT_TYPES:
            logger.warning("verify-emitter: unknown event %r — skipped", event_type)
            return
        payload = {
            "event": {
                "event_type": event_type,
                "event_category": "FEATURE",
                "tenant_id": self.tenant_id or None,
                "user_id": self.user_id or None,
                "session_id": None,
                "page_path": None,
                "widget_name": None,
                "lead_id": None,
                "source": "verify-service",
                "metadata": metadata or {},
                "client_ts": datetime.now(timezone.utc).isoformat(),
            }
        }
        headers = {"Content-Type": "application/json"}
        if self._key:
            headers["X-TrueVow-API-Key"] = self._key
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.post(f"{self._url}/api/analytics/track", json=payload, headers=headers)
                if r.status_code not in (200, 201, 202):
                    logger.warning("verify-emitter: SaaS Admin returned %d for %r", r.status_code, event_type)
                else:
                    logger.debug("verify-emitter: emitted %r tenant=%s", event_type, self.tenant_id)
        except Exception as exc:
            logger.debug("verify-emitter: failed to emit %r — %s", event_type, exc)
