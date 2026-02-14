"""Tests for OpenClaw configuration."""

from openclaw.config import AppConfig, load_config


def test_default_config():
    config = AppConfig()
    assert config.ollama.host == "http://localhost:11434"
    assert config.ollama.model == "llama3"
    assert config.video.width == 1080
    assert config.video.height == 1920
    assert config.video.fps == 30
    assert config.video.max_duration == 60


def test_load_config():
    config = load_config()
    assert isinstance(config, AppConfig)
    assert config.output_dir.exists()
