"""Schemas for deterministic agent tool outputs."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ServiceStatus(BaseModel):
    """Status record returned by ``check_service_status``."""

    service: str
    status: Literal["operational", "unknown"]
    message: str
