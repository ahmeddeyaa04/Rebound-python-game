"""Unit tests for ~/.rebound.json sound settings persistence."""

import json
from pathlib import Path

import pytest

from config import DEFAULT_MUSIC_VOLUME, DEFAULT_SFX_VOLUME
from core.storage import (
    RECORD_MODE_MULTIPLAYER,
    RECORD_MODE_SINGLE,
    ModeRecords,
    SoundSettings,
    load_records,
    load_sound_settings,
    save_mode_records,
    save_sound_settings,
)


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


def test_load_records_missing_file_returns_defaults(tmp_path: Path) -> None:
    """A missing settings file returns zeroed records for both game modes."""
    records = load_records(tmp_path / "missing.json")
    assert records == {
        RECORD_MODE_SINGLE: ModeRecords(),
        RECORD_MODE_MULTIPLAYER: ModeRecords(),
    }


@pytest.mark.parametrize(
    "raw_bytes",
    [
        b"{not valid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"\xff\xfe\x00\x00",
    ],
)
def test_load_records_broken_file_returns_defaults(tmp_path: Path, raw_bytes: bytes) -> None:
    """Corrupt JSON, non-object JSON, or invalid UTF-8 falls back to zeroed records."""
    path = tmp_path / ".rebound.json"
    path.write_bytes(raw_bytes)

    assert load_records(path) == {
        RECORD_MODE_SINGLE: ModeRecords(),
        RECORD_MODE_MULTIPLAYER: ModeRecords(),
    }


@pytest.mark.parametrize("bad_records", [None, [], "oops", 123, True])
def test_load_records_handles_invalid_records_container(
    tmp_path: Path,
    bad_records: object,
) -> None:
    """A non-object top-level records field safely defaults both modes to zero."""
    path = tmp_path / ".rebound.json"
    path.write_text(json.dumps({"records": bad_records}), encoding="utf-8")

    assert load_records(path) == {
        RECORD_MODE_SINGLE: ModeRecords(),
        RECORD_MODE_MULTIPLAYER: ModeRecords(),
    }


def test_load_records_rejects_invalid_counts_individually(tmp_path: Path) -> None:
    """Bool, negative, float, and non-integer fields fall back to 0 per field."""
    path = tmp_path / ".rebound.json"
    path.write_text(
        json.dumps(
            {
                "records": {
                    "single": {
                        "best_rally": 14,
                        "p1_wins": True,
                        "p2_wins": -3,
                    },
                    "multiplayer": {
                        "best_rally": 5.0,
                        "p1_wins": "2",
                        "p2_wins": False,
                    },
                }
            }
        ),
        encoding="utf-8",
    )

    assert load_records(path) == {
        RECORD_MODE_SINGLE: ModeRecords(best_rally=14, p1_wins=0, p2_wins=0),
        RECORD_MODE_MULTIPLAYER: ModeRecords(best_rally=0, p1_wins=0, p2_wins=0),
    }

    path.write_text(
        json.dumps(
            {
                "records": {
                    "single": ["not", "a", "dict"],
                    "multiplayer": {"best_rally": 7, "p1_wins": None, "p2_wins": 3},
                }
            }
        ),
        encoding="utf-8",
    )

    assert load_records(path) == {
        RECORD_MODE_SINGLE: ModeRecords(),
        RECORD_MODE_MULTIPLAYER: ModeRecords(best_rally=7, p1_wins=0, p2_wins=3),
    }


def test_save_mode_records_preserves_other_mode_sound_and_unknown_keys(tmp_path: Path) -> None:
    """Saving one mode keeps the other mode, sound settings, and unrelated keys intact."""
    path = tmp_path / ".rebound.json"
    path.write_text(
        json.dumps(
            {
                "music_volume": 0.25,
                "sfx_volume": 0.9,
                "muted": True,
                "custom_flag": "keep-me",
                "records": {"legacy_key": 42},
            }
        ),
        encoding="utf-8",
    )

    assert (
        save_mode_records(
            RECORD_MODE_SINGLE,
            ModeRecords(best_rally=11, p1_wins=4, p2_wins=2),
            path=path,
        )
        is True
    )
    assert (
        save_mode_records(
            RECORD_MODE_MULTIPLAYER,
            ModeRecords(best_rally=8, p1_wins=1, p2_wins=3),
            path=path,
        )
        is True
    )
    # Updating sound settings afterward must leave records untouched.
    assert (
        save_sound_settings(SoundSettings(music_volume=0.5, sfx_volume=0.6, muted=False), path=path)
        is True
    )

    assert load_records(path) == {
        RECORD_MODE_SINGLE: ModeRecords(best_rally=11, p1_wins=4, p2_wins=2),
        RECORD_MODE_MULTIPLAYER: ModeRecords(best_rally=8, p1_wins=1, p2_wins=3),
    }
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["custom_flag"] == "keep-me"
    assert raw["records"]["legacy_key"] == 42
    assert raw["music_volume"] == 0.5
    assert raw["sfx_volume"] == 0.6
    assert raw["muted"] is False


def test_save_mode_records_sanitizes_invalid_values_and_validates_mode(tmp_path: Path) -> None:
    """Invalid counts are clamped to 0 on write and unknown mode keys raise ValueError."""
    path = tmp_path / ".rebound.json"

    assert (
        save_mode_records(
            RECORD_MODE_SINGLE,
            ModeRecords(best_rally=-5, p1_wins=True, p2_wins=2.5),  # type: ignore[arg-type]
            path=path,
        )
        is True
    )
    assert load_records(path)[RECORD_MODE_SINGLE] == ModeRecords()

    with pytest.raises(ValueError, match="Unsupported record mode"):
        save_mode_records("arcade", ModeRecords(1, 2, 3), path=path)


def test_save_mode_records_handles_os_error_gracefully(tmp_path: Path) -> None:
    """Writing records to an unwritable target path returns False without raising."""
    directory_path = tmp_path / "is_a_directory"
    directory_path.mkdir()

    assert (
        save_mode_records(RECORD_MODE_SINGLE, ModeRecords(3, 1, 0), path=directory_path) is False
    )
