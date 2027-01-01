# gcp-test-agent-runtime

A minimal, production-ready test AI agent built with Google's
[Agent Development Kit (ADK)](https://google.github.io/adk-docs/) and the
Python Vertex AI SDK, dedicated to **Vertex AI Agent Engine (Agent Runtime)**
deployments.

> Looking for the Cloud Run HTTP service version? See the sibling
> `../gcp-test-agent-cloud-run` repository.

## Structure

```
gcp-test-agent-runtime/
├── app/
│   ├── models/           # Pydantic schemas & settings: AgentEngineConfig, AppSettings, ServiceStatus
│   ├── agent.py          # Root agent (MODEL_NAME env var, default gemini-2.5-flash)
│   └── tools.py          # Deterministic tools: get_utc_time, check_service_status
├── deploy.py             # Vertex AI Agent Engine deployment (AdkApp entrypoint)
├── tests/test_agent.py   # Offline tests (no GCP credentials needed)
├── pyproject.toml        # uv workspace member dependencies
├── requirements.txt      # Exported from parent uv.lock for GCP deployment
├── .env.example
└── README.md
```

## 1. Running locally (shared `uv` workspace)

From the parent `AI Learning/` directory, install shared dependencies into the
single workspace `.venv/` once:

```bash
uv sync --all-packages
```

Then configure `.env` and run inside `gcp-test-agent-runtime/`:

```bash
cp .env.example .env      # then edit: GOOGLE_CLOUD_PROJECT, STAGING_BUCKET, etc.
uv run adk web
```

*(Standalone fallback without the workspace: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`.)*

If you change `pyproject.toml`, re-export `requirements.txt` from the parent
workspace before deploying to GCP:

```bash
uv export --package gcp-test-agent-runtime --no-dev --no-hashes --no-emit-project --no-annotate -o gcp-test-agent-runtime/requirements.txt
```

Locally, `gcloud auth application-default login` provides Vertex AI
credentials; the offline tests below need none.

## 2. Running tests

```bash
uv run pytest
```

Tests are offline: deterministic tool functions, the root agent
definition, the Agent Engine deploy config builder, and repository
artifact checks (SDK-dependent tests skip automatically if `google-adk`
or `vertexai` are not installed).

## 3. Model configuration (Gemini / LiteLLM)

Set `MODEL_NAME` in `.env` (default: `gemini-2.5-flash`):

| Value | Provider |
|---|---|
| `gemini-2.5-flash` | Vertex AI / Gemini (default) |
| `litellm:gpt-4o-mini` | LiteLLM (any of 100+ providers) |
| `openai/gpt-4o-mini` | LiteLLM via `provider/model` auto-resolution |

LiteLLM names additionally require `pip install litellm` (see
`requirements.txt`); everything else works out of the box.

## 4. Deploying to Vertex AI Agent Engine

Prerequisites:

- A GCP project with Vertex AI enabled, and a staging bucket:

  ```bash
  gcloud storage buckets create gs://YOUR_BUCKET --location=us-central1 --project=YOUR_PROJECT
  ```

- Application Default Credentials: `gcloud auth application-default login`
- Env vars in `.env`: `GOOGLE_GENAI_USE_VERTEXAI=TRUE`,
  `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `STAGING_BUCKET`

Option A — ADK CLI:

```bash
adk deploy agent_engine \
  --project my-project \
  --region us-central1 \
  --display_name gcp-test-agent-runtime \
  .
```

The `adk` CLI reads `.env` for project/location (flags override it). Add
`--update_if_exists` (optionally with `--agent_engine_id`) to update an
existing deployment instead of creating a new one. Note:
`--staging_bucket` is deprecated in ADK 2.x.

Option B — Python Vertex AI SDK:

```bash
python deploy.py
```

This wraps the root agent in `AdkApp` (the deployable ADK entrypoint) and
calls `client.agent_engines.create(...)` with `STAGING_BUCKET`,
`requirements.txt`, the `app/` package, and runtime `env_vars`
(`GOOGLE_GENAI_USE_VERTEXAI=TRUE`, project, location, `MODEL_NAME`).
Prints the deployed resource name, e.g.
`projects/.../locations/us-central1/reasoningEngines/1234567890`.

Querying the deployed agent:

```python
import vertexai

client = vertexai.Client(project="my-project", location="us-central1")
agent = client.agent_engines.get(name="reasoningEngines/1234567890")
for event in agent.stream_query(message="What time is it in UTC?", user_id="u-1"):
    print(event)
```
