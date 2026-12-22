import pytest

from common import config


def test_defaults_load(monkeypatch):
    monkeypatch.setenv("ROUND_MODE", "2")
    s = config.load_settings()
    assert s.round_mode == 2
    assert s.mqtt_port > 0


@pytest.mark.parametrize("var,value", [
    ("ROUND_MODE", "4"),
    ("CROP", "banana"),
    ("LLM_PROVIDER", "openai"),
    ("SIM_SPEED", "0"),
])
def test_bad_values_rejected(monkeypatch, var, value):
    monkeypatch.setenv(var, value)
    with pytest.raises(ValueError):
        config.load_settings()


def test_cloud_provider_needs_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "")
    with pytest.raises(ValueError):
        config.load_settings()
