"""Deploy the root agent to Vertex AI Agent Engine (Agent Runtime).

Uses the Python Vertex AI SDK (``vertexai.Client().agent_engines``) and
wraps the ADK root agent in ``AdkApp`` — the deployable ADK entrypoint
that Agent Engine serves remotely.

Requires the environment variables from ``.env.example``::

    GOOGLE_GENAI_USE_VERTEXAI=TRUE
    GOOGLE_CLOUD_PROJECT=your-project-id
    GOOGLE_CLOUD_LOCATION=us-central1
    STAGING_BUCKET=gs://your-staging-bucket

plus Application Default Credentials (``gcloud auth application-default
login``). Run from the project root::

    python deploy.py
"""

from __future__ import annotations

import sys

import vertexai
from vertexai.agent_engines import AdkApp

from app.agent import root_agent
from app.models import AgentEngineConfig, AppSettings


def _require_setting(value: str, env_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        sys.exit(f"{env_name} is required (copy .env.example to .env and set it).")
    return cleaned


def build_config(settings: AppSettings | None = None) -> dict:
    """Build the AgentEngineConfig for deployment (no network calls)."""
    active = settings or AppSettings()
    project = _require_setting(active.google_cloud_project, "GOOGLE_CLOUD_PROJECT")
    staging_bucket = _require_setting(active.staging_bucket, "STAGING_BUCKET")
    return AgentEngineConfig(
        staging_bucket=staging_bucket,
        display_name=active.display_name,
        description="Minimal test agent for Vertex AI Agent Engine.",
        requirements="requirements.txt",
        extra_packages=["./app"],
        env_vars={
            "GOOGLE_GENAI_USE_VERTEXAI": "TRUE" if active.google_genai_use_vertexai else "FALSE",
            "GOOGLE_CLOUD_PROJECT": project,
            "GOOGLE_CLOUD_LOCATION": active.google_cloud_location,
            "MODEL_NAME": active.model_name,
        },
    ).model_dump()


def deploy():
    """Create the Agent Engine and return the remote handle."""
    settings = AppSettings()
    project = _require_setting(settings.google_cloud_project, "GOOGLE_CLOUD_PROJECT")
    client = vertexai.Client(project=project, location=settings.google_cloud_location)
    remote_agent = client.agent_engines.create(
        agent=AdkApp(agent=root_agent),
        config=build_config(settings),
    )
    print(f"Deployed Agent Engine: {remote_agent.api_resource.name}")
    return remote_agent


if __name__ == "__main__":
    deploy()
