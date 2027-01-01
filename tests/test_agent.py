"""Offline tests for tools, root agent, and Agent Engine deploy config."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.tools import check_service_status, get_utc_time


def test_get_utc_time_returns_iso_utc() -> None:
    value = get_utc_time()
    parsed = datetime.fromisoformat(value)
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timezone.utc.utcoffset(None)


def test_check_service_status_known_service() -> None:
    result = check_service_status("Vertex-AI")
    assert result["service"] == "vertex-ai"
    assert result["status"] == "operational"
    assert "operational" in result["message"]


def test_check_service_status_unknown_service() -> None:
    result = check_service_status("does-not-exist")
    assert result["service"] == "does-not-exist"
    assert result["status"] == "unknown"


def test_check_service_status_is_deterministic() -> None:
    assert check_service_status("agent-engine") == check_service_status("  agent-engine  ")


def test_agent_module_defines_root_agent_with_tools() -> None:
    import pytest

    pytest.importorskip("google.adk")
    from app import agent

    assert agent.root_agent.name == "gcp_test_agent_runtime"
    assert len(agent.root_agent.tools) >= 2


def test_deploy_build_config(monkeypatch) -> None:
    import pytest

    pytest.importorskip("google.adk")
    pytest.importorskip("vertexai")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "global")
    monkeypatch.setenv("STAGING_BUCKET", "gs://test-bucket")
    monkeypatch.setenv("MODEL_NAME", "gemini-3-flash-preview")

    import deploy

    config = deploy.build_config()
    assert config["staging_bucket"] == "gs://test-bucket"
    assert config["display_name"] == "gcp-test-agent-runtime"
    assert config["requirements"] == "requirements.txt"
    assert "./app" in config["extra_packages"]
    assert config["env_vars"] == {
        "GOOGLE_GENAI_USE_VERTEXAI": "TRUE",
        "GOOGLE_CLOUD_PROJECT": "test-project",
        "GOOGLE_CLOUD_LOCATION": "global",
        "MODEL_NAME": "gemini-3-flash-preview",
    }


def test_deploy_build_config_requires_env(monkeypatch) -> None:
    import pytest

    pytest.importorskip("google.adk")
    pytest.importorskip("vertexai")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.delenv("STAGING_BUCKET", raising=False)

    import deploy

    with pytest.raises(SystemExit):
        deploy.build_config()


def test_models_package_validation() -> None:
    import pytest
    from pydantic import ValidationError

    from app.models import AgentEngineConfig, AppSettings, ServiceStatus

    settings = AppSettings()
    assert settings.model_name
    assert settings.google_cloud_location

    cfg = AgentEngineConfig(
        staging_bucket="gs://test-bucket",
        display_name="gcp-test-agent-runtime",
        description="Test agent",
        env_vars={"GOOGLE_CLOUD_PROJECT": "test-project"},
    )
    assert cfg.extra_packages == ["./app"]
    assert ServiceStatus(service="agent-engine", status="operational", message="ok").status == "operational"

    with pytest.raises(ValidationError):
        AgentEngineConfig(
            staging_bucket="not-a-gcs-uri",
            display_name="gcp-test-agent-runtime",
            description="Test agent",
            env_vars={},
        )


def test_settings_env_override(monkeypatch) -> None:
    import pytest
    from pydantic import ValidationError

    from app.models import AppSettings

    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "demo-proj")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-4o-mini")
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "false")

    s = AppSettings(_env_file=None)
    assert s.google_cloud_project == "demo-proj"
    assert s.model_name == "openai/gpt-4o-mini"
    assert s.google_genai_use_vertexai is False

    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, model_name="")


def test_agent_engine_artifacts() -> None:
    """Verify this repo only contains Agent Engine deployment artifacts."""
    root = Path(__file__).resolve().parents[1]
    assert (root / "deploy.py").is_file()
    assert not (root / "Dockerfile").exists()
    assert not (root / "main.py").exists()
    assert "adk deploy agent_engine" in (root / "README.md").read_text()
