"""Root agent definition for Vertex AI Agent Engine (Agent Runtime).

Model selection
---------------
``MODEL_NAME`` selects the model at runtime (default: ``gemini-2.5-flash``).
ADK's model registry resolves the string:

* Gemini / Vertex AI IDs (e.g. ``gemini-2.5-flash``) work out of the box.
* LiteLLM portability: any ``provider/model`` (or ``litellm:<model>``) name
  is routed through ADK's ``LiteLlm`` adapter when the optional ``litellm``
  package is installed (``pip install litellm``), e.g.::

      MODEL_NAME=litellm:gpt-4o-mini
      MODEL_NAME=openai/gpt-4o-mini
"""

from __future__ import annotations

import os

from google.adk.agents import Agent

from app.tools import check_service_status, get_utc_time

DEFAULT_MODEL = "gemini-2.5-flash"

root_agent = Agent(
    name="gcp_test_agent_runtime",
    model=os.environ.get("MODEL_NAME", DEFAULT_MODEL),
    description=(
        "A minimal test agent for verifying local development and "
        "Vertex AI Agent Engine (Agent Runtime) deployments."
    ),
    instruction=(
        "You are a friendly test agent. Use the available tools to answer "
        "questions about the current UTC time and service status. Keep "
        "answers short and factual."
    ),
    tools=[get_utc_time, check_service_status],
)
