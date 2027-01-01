"""Deployment configuration schema for Vertex AI Agent Engine."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AgentEngineConfig(BaseModel):
    """Validated deployment configuration passed to ``agent_engines.create``."""

    staging_bucket: str = Field(..., pattern=r"^gs://.+")
    display_name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    requirements: str = Field(default="requirements.txt", min_length=1)
    extra_packages: list[str] = Field(default_factory=lambda: ["./app"])
    env_vars: dict[str, str]
