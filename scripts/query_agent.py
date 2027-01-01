"""Send a prompt to the configured Vertex AI Agent Engine and print its events."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import agentplatform

# `uv run python scripts/test_agent.py` sets scripts/ as sys.path[0]. Add the
# runtime project root so its local `app` settings package can be imported.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models import AppSettings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "message",
        nargs="*",
        default=["Fact-check this claim: The Moon is made of cheese."],
        help="Prompt to send (default: fact-check the Moon is made of cheese claim).",
    )
    parser.add_argument("--user-id", default="content-qa-cli", help="Agent session user ID.")
    args = parser.parse_args()

    settings = AppSettings()
    if not settings.google_cloud_project:
        parser.error("Set GOOGLE_CLOUD_PROJECT in .env or the environment.")
    if not settings.agent_engine_id:
        parser.error("Set AGENT_ENGINE_ID in .env or the environment.")

    resource_name = (
        f"projects/{settings.google_cloud_project}/locations/"
        f"{settings.agent_engine_location}/reasoningEngines/{settings.agent_engine_id}"
    )
    client = agentplatform.Client(
        project=settings.google_cloud_project,
        location=settings.agent_engine_location,
    )
    agent = client.agent_engines.get(name=resource_name)
    message = " ".join(args.message)
    print(f"Agent: {agent.api_resource.display_name}")
    print(f"Prompt: {message}\n")

    try:
        for event in agent.stream_query(message=message, user_id=args.user_id):
            author = event.get("author", "agent")
            content = event.get("content") or {}
            parts = content.get("parts", []) if isinstance(content, dict) else []
            text = "\n".join(part["text"] for part in parts if part.get("text"))
            if text:
                print(f"[{author}]\n{text}\n")
    except Exception as exc:  # Surface SDK and remote runtime errors clearly.
        print(f"Agent request failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
