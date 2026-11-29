"""Configuración de proveedores sin llamadas a servicios externos."""
import json
import os
import subprocess
import sys
from unittest.mock import patch

import pytest

import config


def test_gemini_defaults():
    env = {key: value for key, value in os.environ.items() if not key.startswith("LLM_")}
    env["PYTHON_DOTENV_DISABLED"] = "1"
    result = subprocess.run(
        [sys.executable, "-c", "import json, config; print(json.dumps([config.LLM_PROVIDER, config.LLM_MODEL, config.LLM_API_BASE]))"],
        env=env, check=True, text=True, capture_output=True,
    )
    assert json.loads(result.stdout) == [
        "gemini", "gemini-3.8-flash",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    ]


@pytest.mark.parametrize("mode,key", [("mock", "example"), ("real", ""), ("other", "example")])
def test_llm_disabled_without_real_mode_and_key(monkeypatch, mode, key):
    monkeypatch.setattr(config, "EXECUTION_MODE", mode)
    monkeypatch.setattr(config, "LLM_API_KEY", key)
    with patch("langchain_openai.ChatOpenAI") as client:
        assert config.get_langchain_llm() is None
        client.assert_not_called()


@pytest.mark.parametrize("provider,model,base", [
    ("gemini", "gemini-3.8-flash", "https://generativelanguage.googleapis.com/v1beta/openai/"),
    ("openai", "gpt-4o-mini", "https://api.openai.com/v1"),
    ("deepseek", "deepseek-chat", "https://api.deepseek.com"),
])
def test_compatible_client_configuration(monkeypatch, provider, model, base):
    for name, value in {"EXECUTION_MODE": "real", "LLM_API_KEY": "test-key", "LLM_PROVIDER": provider, "LLM_MODEL": model, "LLM_API_BASE": base}.items():
        monkeypatch.setattr(config, name, value)
    with patch("langchain_openai.ChatOpenAI") as client:
        assert config.get_langchain_llm() is client.return_value
        client.assert_called_once_with(model=model, api_key="test-key", base_url=base, temperature=0.3, max_tokens=1024)


def test_cli_missing_key_warning_preserved(monkeypatch):
    monkeypatch.setattr(config, "EXECUTION_MODE", "real")
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    valid, message = config.validate_config()
    assert not valid
    assert "LLM_API_KEY no configurado" in message
    assert "EXECUTION_MODE=mock" in message
