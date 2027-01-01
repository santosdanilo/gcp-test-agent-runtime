"""Deterministic tools exposed to the root agent.

These functions are pure and dependency-free, so they can be unit-tested
offline without Vertex AI credentials or network access.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.models.tools import ServiceStatus

# Mock service registry. In a real service this would query a monitoring
# backend; here it is a fixed map so tool output is deterministic.
_SERVICE_STATUS: dict[str, str] = {
    "vertex-ai": "operational",
    "agent-engine": "operational",
    "cloud-storage": "operational",
    "litellm": "operational",
}


def get_utc_time() -> str:
    """Return the current UTC time as an ISO-8601 string.

    Returns:
        Current UTC timestamp, e.g. ``2026-01-01T12:00:00+00:00``.
    """
    return datetime.now(timezone.utc).isoformat()


def check_service_status(service: str) -> dict[str, str]:
    """Return the status of a known service from the local registry.

    Args:
        service: Service name, e.g. ``vertex-ai`` or ``agent-engine``.

    Returns:
        A dict with ``service``, ``status`` (``operational`` or
        ``unknown``) and a short ``message``.
    """
    key = service.strip().lower()
    status = "operational" if key in _SERVICE_STATUS else "unknown"
    message = (
        f"{key} is {status}." if status == "operational"
        else f"No status registered for '{key}'."
    )
    return ServiceStatus(service=key, status=status, message=message).model_dump()
