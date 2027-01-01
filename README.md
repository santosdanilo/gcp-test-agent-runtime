# gcp-test-agent-runtime

A thin **Vertex AI Agent Engine (Agent Runtime)** deployment wrapper for the
Content QA workflow in the shared
[`gcp-test-agent-core`](https://github.com/santosdanilo/gcp-test-agent-core)
ADK package.

> Looking for the Cloud Run HTTP service version? See the sibling
> `../gcp-test-agent-cloud-run` repository.

## Structure

```
gcp-test-agent-runtime/
├── app/
│   └── models/           # Pydantic schemas & settings: AgentEngineConfig, AppSettings(CoreSettings)
├── deploy.py             # Vertex AI Agent Engine deployment (AdkApp wrapping core content_qa_agent)
├── tests/test_agent.py   # Offline tests (no GCP credentials needed)
├── pyproject.toml        # uv workspace member dependencies (depends on gcp-test-agent-core)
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
workspace before deploying to GCP, replacing the local workspace path for
`gcp-test-agent-core` with the GitHub URL:

```bash
uv export --package gcp-test-agent-runtime --no-dev --no-hashes --no-emit-project --no-annotate -o gcp-test-agent-runtime/requirements.txt
```

Make sure `requirements.txt` references:

```
gcp-test-agent-core @ git+https://github.com/santosdanilo/gcp-test-agent-core.git@main
```

Locally, `gcloud auth application-default login` provides Vertex AI
credentials; the offline tests below need none.

## 2. Running tests

```bash
uv run pytest -v
```

Tests are offline: core agent wiring, Agent Engine deploy config builder,
`AppSettings` inheritance/validation, and repository artifact checks
(SDK-dependent tests skip automatically if `google-adk` or `vertexai` are not
installed).

## 3. Model configuration (Gemini / LiteLLM)

Set `MODEL_NAME` in `.env` (default: `gemini-3-flash-preview`):

| Value | Provider |
|---|---|
| `gemini-3-flash-preview` | Vertex AI / Gemini (default) |
| `litellm:gpt-4o-mini` | LiteLLM (any of 100+ providers) |
| `openai/gpt-4o-mini` | LiteLLM via `provider/model` auto-resolution |

LiteLLM names additionally require `pip install litellm`; everything else works
out of the box.

## 4. Deploying to Vertex AI Agent Engine

Prerequisites:

- A GCP project with Vertex AI enabled, and a staging bucket:

  ```bash
  gcloud storage buckets create gs://YOUR_BUCKET --location=us-central1 --project=YOUR_PROJECT
  ```

- Application Default Credentials: `gcloud auth application-default login`
- Env vars in `.env`: `GOOGLE_GENAI_USE_VERTEXAI=TRUE`,
  `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `AGENT_ENGINE_LOCATION`,
`AGENT_ENGINE_ID` (optional, to update an existing resource), `STAGING_BUCKET`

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

This wraps `gcp_test_agent_core.content_qa_agent` in `AdkApp` (the deployable ADK
entrypoint) and creates an Agent Engine with `STAGING_BUCKET`,
`requirements.txt`, the `app/` package, and runtime `env_vars`
(`GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `GOOGLE_CLOUD_LOCATION`, `MODEL_NAME`).
Set `AGENT_ENGINE_ID` to update an existing resource; leave it blank to create a
new Agent Engine. Prints the deployed resource name, e.g.
`projects/.../locations/us-central1/reasoningEngines/1234567890`.

Querying the deployed agent:

```python
import agentplatform

client = agentplatform.Client(project="my-project", location="us-central1")
agent = client.agent_engines.get(name="reasoningEngines/1234567890")
for event in agent.stream_query(message="What time is it in UTC?", user_id="u-1"):
    print(event)
```

### Run the Content QA smoke test with `uv`

Copy `.env.example` to `.env` and set `GOOGLE_CLOUD_PROJECT` and
`AGENT_ENGINE_ID`. The `.env` file is ignored by Git. From this repository,
run the default sample or pass your own content:

```bash
uv run python scripts/query_agent.py
uv run python scripts/query_agent.py "Please review this paragraph for factual accuracy."
```
