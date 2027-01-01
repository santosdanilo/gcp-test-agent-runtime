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

import os
import sys

import vertexai
from vertexai.agent_engines import AdkApp

from app.agent import root_agent
from app.models import AgentEngineConfig

DISPLAY_NAME = "gcp-test-agent-runtime"


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"{name} is required (copy .env.example to .env and set it).")
    return value


def build_config() -> dict:
    """Build the AgentEngineConfig for deployment (no network calls)."""
    project = _require_env("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    return AgentEngineConfig(
        staging_bucket=_require_env("STAGING_BUCKET"),
        display_name=DISPLAY_NAME,
        description="Minimal test agent for Vertex AI Agent Engine.",
        requirements="requirements.txt",
        extra_packages=["./app"],
        env_vars={
            "GOOGLE_GENAI_USE_VERTEXAI": "TRUE",
            "GOOGLE_CLOUD_PROJECT": project,
            "GOOGLE_CLOUD_LOCATION": location,
            "MODEL_NAME": os.environ.get("MODEL_NAME", "gemini-2.5-flash"),
        },
    ).model_dump()


def deploy():
    """Create the Agent Engine and return the remote handle."""
    project = _require_env("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    client = vertexai.Client(project=project, location=location)
    remote_agent = client.agent_engines.create(
        agent=AdkApp(agent=root_agent),
        config=build_config(),
    )
    print(f"Deployed Agent Engine: {remote_agent.api_resource.name}")
    return remote_agent


if __name__ == "__main__":
    deploy()
