"""OpenRouter integration uses mocked SDK responses only."""
import json
from types import SimpleNamespace

import pytest

from backend.app import config
from backend.app.services import analysis_service as analysis
from evaluation.__main__ import evaluate


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(config, "AI_PROVIDER", "openrouter")
    monkeypatch.setattr(config, "OPENROUTER_API_KEY", "test-router-key")
    monkeypatch.setattr(config, "OPENROUTER_MODEL", "vendor/test-model")


def test_openrouter_request_and_provenance(configured, monkeypatch):
    requests = []
    def create(**kwargs):
        requests.append(kwargs)
        return SimpleNamespace(output_text=json.dumps(analysis._mock_output()), model="vendor/resolved", id="gen-test")
    monkeypatch.setattr(analysis, "_create_openrouter_client", lambda: SimpleNamespace(responses=SimpleNamespace(create=create)))
    execution = analysis.prepare_execution()
    provider, result = analysis.analyze_content("SMS", "fictional content", execution=execution)
    assert provider == "openrouter"
    assert result.risk_level.value == "INCONCLUSIVE"
    assert execution.reported_model == "vendor/resolved"
    assert execution.provider_response_id == "gen-test"
    assert requests[0]["store"] is False
    assert requests[0]["extra_body"]["provider"]["require_parameters"] is True
    assert requests[0]["text"]["format"]["type"] == "json_schema"
    assert requests[0]["model"] == "vendor/test-model"


def test_openrouter_client_endpoint(configured, monkeypatch):
    captured = {}
    monkeypatch.setattr(analysis, "OpenAI", lambda **kwargs: captured.update(kwargs))
    analysis._create_openrouter_client()
    assert captured["base_url"] == "https://openrouter.ai/api/v1"
    assert captured["api_key"] == "test-router-key"
    assert captured["max_retries"] == 0


def test_openrouter_configuration_and_metadata_redaction(configured, monkeypatch):
    assert config.provider_configuration_issue("openrouter", config.OPENROUTER_MODEL) is None
    assert analysis._metadata_identifier(config.OPENROUTER_API_KEY) is None
    monkeypatch.setattr(config, "OPENROUTER_API_KEY", "")
    assert "OPENROUTER_API_KEY" in config.provider_configuration_issue("openrouter", config.OPENROUTER_MODEL)
    with pytest.raises(analysis.AnalysisConfigurationError):
        analysis.analyze_content("SMS", "fictional")


def test_openrouter_live_evaluation_requires_opt_in(configured):
    with pytest.raises(ValueError, match="authorization"):
        evaluate([], "openrouter")


@pytest.mark.parametrize("output", ["", "{}", "not-json"])
def test_openrouter_invalid_output(configured, monkeypatch, output):
    monkeypatch.setattr(analysis, "_create_openrouter_client", lambda: SimpleNamespace(responses=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(output_text=output))))
    with pytest.raises(analysis.InvalidAnalysisResponse):
        analysis.analyze_content("SMS", "fictional")
