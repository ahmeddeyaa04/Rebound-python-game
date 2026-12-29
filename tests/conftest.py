"""Shared pytest configuration for headless Pygame tests."""

from collections.abc import Iterator
import os
from pathlib import Path

# Must be set before pygame initializes video or audio subsystems.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import core.storage as storage_module


@pytest.fixture(scope="session", autouse=True)
def pygame_session() -> Iterator[None]:
    """Initialize Pygame once per test session using dummy SDL drivers."""
    pygame.init()
    try:
        yield
    finally:
        pygame.quit()


@pytest.fixture(autouse=True)
def isolate_settings_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect ~/.rebound.json reads/writes to a per-test temporary file."""
    fake_path = tmp_path / ".rebound.json"
    monkeypatch.setattr(storage_module, "DEFAULT_SETTINGS_PATH", fake_path)
    return fake_path
