"""Unit tests for ~/.rebound.json sound settings persistence."""

import json
from pathlib import Path

import pytest

from config import DEFAULT_MUSIC_VOLUME, DEFAULT_SFX_VOLUME
from core.storage import SoundSettings, load_sound_settings, save_sound_settings


def test_load_missing_file_returns_defaults(tmp_path: Path) -> None:
    """A missing settings file falls back cleanly to configured defaults."""
    settings = load_sound_settings(tmp_path / "missing.json")
    assert settings == SoundSettings(
        music_volume=DEFAULT_MUSIC_VOLUME,
        sfx_volume=DEFAULT_SFX_VOLUME,
        muted=False,
    )


@pytest.mark.parametrize(
    "raw_bytes",
    [
        b"{not valid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"\xff\xfe\x00\x00",
    ],
)
def test_load_broken_file_returns_defaults(tmp_path: Path, raw_bytes: bytes) -> None:
    """Corrupt JSON, non-object JSON, or invalid UTF-8 falls back to defaults."""
    path = tmp_path / ".rebound.json"
    path.write_bytes(raw_bytes)

    settings = load_sound_settings(path)
    assert settings == SoundSettings(
        music_volume=DEFAULT_MUSIC_VOLUME,
        sfx_volume=DEFAULT_SFX_VOLUME,
        muted=False,
    )


def test_load_validates_fields_individually_and_clamps(tmp_path: Path) -> None:
    """Invalid individual fields fall back while valid siblings load and clamp."""
    path = tmp_path / ".rebound.json"
    path.write_text(
        '{"music_volume": true, "sfx_volume": 1.8, "muted": "yes"}',
        encoding="utf-8",
    )
    assert load_sound_settings(path) == SoundSettings(
        music_volume=DEFAULT_MUSIC_VOLUME,
        sfx_volume=1.0,
        muted=False,
    )

    path.write_text(
        '{"music_volume": -0.5, "sfx_volume": NaN, "muted": true}',
        encoding="utf-8",
    )
    assert load_sound_settings(path) == SoundSettings(
        music_volume=0.0,
        sfx_volume=DEFAULT_SFX_VOLUME,
        muted=True,
    )


def test_save_and_load_round_trip_preserves_unrelated_keys(tmp_path: Path) -> None:
    """Saving sound settings round-trips values and leaves other top-level keys intact."""
    path = tmp_path / ".rebound.json"
    path.write_text(json.dumps({"records": {"best_rally": 12}}), encoding="utf-8")

    saved = save_sound_settings(
        SoundSettings(music_volume=0.2, sfx_volume=0.85, muted=True),
        path=path,
    )
    assert saved is True
    assert load_sound_settings(path) == SoundSettings(
        music_volume=0.2,
        sfx_volume=0.85,
        muted=True,
    )

    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["records"] == {"best_rally": 12}


def test_save_handles_os_error_gracefully(tmp_path: Path) -> None:
    """Writing to an unwritable target path returns False without raising."""
    directory_path = tmp_path / "is_a_directory"
    directory_path.mkdir()

    assert save_sound_settings(SoundSettings(0.5, 0.5, False), path=directory_path) is False
