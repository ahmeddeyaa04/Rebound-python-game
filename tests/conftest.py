"""Shared pytest configuration for headless Pygame tests."""

from collections.abc import Iterator
import os

# Must be set before pygame initializes video or audio subsystems.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest


@pytest.fixture(scope="session", autouse=True)
def pygame_session() -> Iterator[None]:
    """Initialize Pygame once per test session using dummy SDL drivers."""
    pygame.init()
    try:
        yield
    finally:
        pygame.quit()
