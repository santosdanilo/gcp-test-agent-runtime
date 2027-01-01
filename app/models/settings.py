"""Application settings loaded from environment variables and ``.env``."""

from __future__ import annotations

from pydantic import Field

from gcp_test_agent_core.models import CoreSettings


class AppSettings(CoreSettings):
    """Runtime and deployment settings for the Agent Engine project."""

    google_cloud_project: str = ""
    agent_engine_location: str = "us-central1"
    agent_engine_id: str = ""
    staging_bucket: str = ""
    display_name: str = Field(default="gcp-test-agent-runtime", min_length=1)
