"""Deploy the root agent to Vertex AI Agent Engine (Agent Runtime).

Uses the Agent Platform Python SDK (``agentplatform.Client().agent_engines``) and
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

import agentplatform
from vertexai.agent_engines import AdkApp

from gcp_test_agent_core import content_qa_agent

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
        description="Content QA workflow with parallel fact checks and iterative refinement.",
        requirements="requirements.txt",
        extra_packages=["./app"],
        env_vars={
            "GOOGLE_GENAI_USE_VERTEXAI": "TRUE" if active.google_genai_use_vertexai else "FALSE",
            "GOOGLE_CLOUD_LOCATION": active.google_cloud_location,
            "MODEL_NAME": active.model_name,
        },
    ).model_dump()


def deploy():
    """Create the Agent Engine and return the remote handle."""
    settings = AppSettings()
    project = _require_setting(settings.google_cloud_project, "GOOGLE_CLOUD_PROJECT")
    client = agentplatform.Client(project=project, location=settings.agent_engine_location)
    agent_app = AdkApp(agent=content_qa_agent)
    config = build_config(settings)
    if settings.agent_engine_id.strip():
        resource_name = (
            f"projects/{project}/locations/{settings.agent_engine_location}/"
            f"reasoningEngines/{settings.agent_engine_id.strip()}"
        )
        remote_agent = client.agent_engines.update(
            name=resource_name,
            agent=agent_app,
            config=config,
        )
    else:
        remote_agent = client.agent_engines.create(agent=agent_app, config=config)
    print(f"Deployed Agent Engine: {remote_agent.api_resource.name}")
    return remote_agent


if __name__ == "__main__":
    deploy()
