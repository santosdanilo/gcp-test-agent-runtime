"""Offline tests for the thin Agent Engine layer and deploy config."""

from __future__ import annotations

from pathlib import Path


def test_content_qa_agent_is_wired_to_deploy() -> None:
    import pytest

    pytest.importorskip("google.adk")
    pytest.importorskip("vertexai")
    from gcp_test_agent_core import content_qa_agent

    import deploy

    assert content_qa_agent.name == "content_qa_system"
    assert deploy.content_qa_agent is content_qa_agent


def test_deploy_build_config(monkeypatch) -> None:
    import pytest

    pytest.importorskip("google.adk")
    pytest.importorskip("vertexai")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "global")
    monkeypatch.setenv("STAGING_BUCKET", "gs://test-bucket")
    monkeypatch.setenv("MODEL_NAME", "gemini-3-flash-preview")

    import deploy

    config = deploy.build_config(deploy.AppSettings(_env_file=None))
    assert config["staging_bucket"] == "gs://test-bucket"
    assert config["display_name"] == "gcp-test-agent-runtime"
    assert config["requirements"] == "requirements.txt"
    assert "./app" in config["extra_packages"]
    assert config["env_vars"] == {
        "GOOGLE_GENAI_USE_VERTEXAI": "TRUE",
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
        deploy.build_config(deploy.AppSettings(_env_file=None))


def test_models_package_validation() -> None:
    import pytest
    from gcp_test_agent_core.models import CoreSettings
    from pydantic import ValidationError

    from app.models import AgentEngineConfig, AppSettings

    assert issubclass(AppSettings, CoreSettings)

    settings = AppSettings(_env_file=None)
    assert settings.model_name
    assert settings.google_cloud_location
    assert settings.agent_engine_location == "us-central1"
    assert settings.agent_engine_id == ""
    assert settings.display_name == "gcp-test-agent-runtime"

    cfg = AgentEngineConfig(
        staging_bucket="gs://test-bucket",
        display_name="gcp-test-agent-runtime",
        description="Test agent",
        env_vars={"GOOGLE_CLOUD_PROJECT": "test-project"},
    )
    assert cfg.extra_packages == ["./app"]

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
    monkeypatch.setenv("AGENT_ENGINE_LOCATION", "europe-west1")

    s = AppSettings(_env_file=None)
    assert s.google_cloud_project == "demo-proj"
    assert s.model_name == "openai/gpt-4o-mini"
    assert s.google_genai_use_vertexai is False
    assert s.agent_engine_location == "europe-west1"

    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, model_name="")


def test_agent_engine_artifacts() -> None:
    """Verify this repo is a thin Agent Engine layer using gcp-test-agent-core."""
    root = Path(__file__).resolve().parents[1]
    assert (root / "deploy.py").is_file()
    assert not (root / "Dockerfile").exists()
    assert not (root / "main.py").exists()

    assert not (root / "app" / "agent.py").exists()
    assert not (root / "app" / "tools.py").exists()
    assert not (root / "app" / "models" / "tools.py").exists()

    requirements = (root / "requirements.txt").read_text()
    assert "gcp-test-agent-core @ git+https://github.com/santosdanilo/gcp-test-agent-core.git@main" in requirements
    assert "-e " not in requirements
    assert "file://" not in requirements

    assert "adk deploy agent_engine" in (root / "README.md").read_text()
