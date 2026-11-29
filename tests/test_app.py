"""Aviso visible y arranque de Streamlit sin servicios externos."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import config


@pytest.mark.parametrize("mode,key", [("mock", "example"), ("real", ""), ("other", "example")])
def test_mock_warning_visible(monkeypatch, mode, key):
    monkeypatch.setattr(config, "EXECUTION_MODE", mode)
    monkeypatch.setattr(config, "LLM_API_KEY", key)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=20)
    assert not app.exception
    warnings = [warning.value for warning in app.warning if "Modo MOCK" in warning.value]
    assert len(warnings) == 1
    assert "heurísticas" in warnings[0]
    assert "https://aistudio.google.com/apikey" in warnings[0]
    assert "EXECUTION_MODE=real" in warnings[0]
    assert len(app.tabs) == 2
