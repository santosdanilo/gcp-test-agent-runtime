"""Application settings loaded from environment variables and ``.env``."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Runtime and deployment settings for the Agent Engine project."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_genai_use_vertexai: bool = True
    google_cloud_project: str = ""
    google_cloud_location: str = "global"
    agent_engine_location: str = "us-central1"
    model_name: str = Field(default="gemini-3-flash-preview", min_length=1)
    staging_bucket: str = ""
    display_name: str = Field(default="gcp-test-agent-runtime", min_length=1)
