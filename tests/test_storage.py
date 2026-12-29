"""Unit tests for ~/.rebound.json sound settings persistence."""

import json
from pathlib import Path

import pytest

from config import DEFAULT_MUSIC_VOLUME, DEFAULT_SFX_VOLUME
from core.storage import (
    MAX_HISTORY_ENTRIES,
    RECORD_MODE_MULTIPLAYER,
    RECORD_MODE_SINGLE,
    MatchResult,
    ModeRecords,
    SoundSettings,
    append_history,
    load_history,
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


def _make_match(
    *,
    mode: str = RECORD_MODE_SINGLE,
    winner: str = "p1",
    p1_score: int = 5,
    p2_score: int = 3,
    win_score: int = 5,
    series_length: int = 1,
    p1_games: int = 0,
    p2_games: int = 0,
    longest_rally: int = 8,
    difficulty: str | None = "medium",
    played_at: str = "2026-12-29T06:00:00Z",
) -> MatchResult:
    """Build a MatchResult with sensible valid defaults."""
    return MatchResult(
        mode=mode,
        winner=winner,
        p1_score=p1_score,
        p2_score=p2_score,
        win_score=win_score,
        series_length=series_length,
        p1_games=p1_games,
        p2_games=p2_games,
        longest_rally=longest_rally,
        difficulty=difficulty,
        played_at=played_at,
    )


def test_load_history_missing_file_returns_empty(tmp_path: Path) -> None:
    """A missing settings file returns an empty match history list."""
    assert load_history(tmp_path / "missing.json") == []


@pytest.mark.parametrize(
    "raw_bytes",
    [
        b"{not valid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"\xff\xfe\x00\x00",
    ],
)
def test_load_history_broken_file_returns_empty(tmp_path: Path, raw_bytes: bytes) -> None:
    """Corrupt JSON, non-object JSON, or invalid UTF-8 falls back to an empty history."""
    path = tmp_path / ".rebound.json"
    path.write_bytes(raw_bytes)
    assert load_history(path) == []


@pytest.mark.parametrize("bad_history", [None, {}, "oops", 123, True])
def test_load_history_non_list_returns_empty(tmp_path: Path, bad_history: object) -> None:
    """A non-list top-level history field safely returns an empty list."""
    path = tmp_path / ".rebound.json"
    path.write_text(json.dumps({"history": bad_history}), encoding="utf-8")
    assert load_history(path) == []


def test_load_history_skips_malformed_entries_and_defaults_optional_fields(
    tmp_path: Path,
) -> None:
    """Malformed entries are skipped while valid and minimal entries load cleanly."""
    valid_full = {
        "mode": "single",
        "winner": "p2",
        "p1_score": 2,
        "p2_score": 5,
        "win_score": 5,
        "series_length": 3,
        "p1_games": 1,
        "p2_games": 2,
        "longest_rally": 14,
        "difficulty": "hard",
        "played_at": "2026-12-29T08:15:30+00:00",
    }
    valid_minimal = {
        "mode": "multiplayer",
        "winner": "p1",
        "p1_score": 7,
        "p2_score": 4,
        "win_score": 7,
    }
    malformed_entries: list[object] = [
        "not-a-dict",
        123,
        None,
        {**valid_full, "mode": "arcade"},
        {**valid_full, "winner": "ai"},
        {**valid_full, "p1_score": True},
        {**valid_full, "p2_score": -1},
        {**valid_full, "win_score": 0},
        {**valid_full, "win_score": False},
        {**valid_full, "series_length": 2},
        {**valid_full, "series_length": True},
        {**valid_full, "series_length": None},
        {**valid_full, "p1_games": -1},
        {**valid_full, "p2_games": True},
        {**valid_full, "longest_rally": -5},
        {**valid_full, "longest_rally": False},
        {**valid_full, "longest_rally": 3.5},
        {**valid_full, "difficulty": "nightmare"},
        {**valid_minimal, "difficulty": "easy"},
        {**valid_full, "played_at": 12345},
    ]

    path = tmp_path / ".rebound.json"
    path.write_text(
        json.dumps({"history": [valid_full, *malformed_entries, valid_minimal]}),
        encoding="utf-8",
    )

    assert load_history(path) == [
        MatchResult(
            mode="single",
            winner="p2",
            p1_score=2,
            p2_score=5,
            win_score=5,
            series_length=3,
            p1_games=1,
            p2_games=2,
            longest_rally=14,
            difficulty="hard",
            played_at="2026-12-29T08:15:30+00:00",
        ),
        MatchResult(
            mode="multiplayer",
            winner="p1",
            p1_score=7,
            p2_score=4,
            win_score=7,
            series_length=1,
            p1_games=0,
            p2_games=0,
            longest_rally=0,
            difficulty=None,
            played_at="",
        ),
    ]


def test_load_history_caps_at_max_entries_after_skipping_bad_items(tmp_path: Path) -> None:
    """Loaded history preserves newest-first order and caps at MAX_HISTORY_ENTRIES."""
    raw_items: list[object] = [{"mode": "broken"}]
    for idx in range(MAX_HISTORY_ENTRIES + 4):
        raw_items.append(
            {
                "mode": "single",
                "winner": "p1",
                "p1_score": 5,
                "p2_score": idx,
                "win_score": 5,
                "difficulty": "easy",
            }
        )
    path = tmp_path / ".rebound.json"
    path.write_text(json.dumps({"history": raw_items}), encoding="utf-8")

    loaded = load_history(path)
    assert len(loaded) == MAX_HISTORY_ENTRIES
    assert [entry.p2_score for entry in loaded] == list(range(MAX_HISTORY_ENTRIES))


def test_append_history_prepends_caps_and_preserves_other_keys(tmp_path: Path) -> None:
    """Appending prepends newest first, caps at 10, and keeps sound/records/unknown keys."""
    path = tmp_path / ".rebound.json"
    path.write_text(
        json.dumps(
            {
                "music_volume": 0.3,
                "sfx_volume": 0.75,
                "muted": True,
                "records": {
                    "single": {"best_rally": 19, "p1_wins": 6, "p2_wins": 2},
                    "multiplayer": {"best_rally": 12, "p1_wins": 3, "p2_wins": 4},
                },
                "custom_key": {"keep": True},
            }
        ),
        encoding="utf-8",
    )

    for idx in range(MAX_HISTORY_ENTRIES + 3):
        is_multi = idx % 2 == 1
        saved = append_history(
            _make_match(
                mode=RECORD_MODE_MULTIPLAYER if is_multi else RECORD_MODE_SINGLE,
                winner="p2" if is_multi else "p1",
                p1_score=idx,
                p2_score=5,
                win_score=5,
                series_length=5 if idx == 12 else 1,
                p1_games=2 if idx == 12 else 0,
                p2_games=3 if idx == 12 else 0,
                longest_rally=idx + 2,
                difficulty="hard" if is_multi else "easy",
                played_at=f"2026-12-29T08:{idx:02d}:00Z",
            ),
            path=path,
        )
        assert len(saved) == min(idx + 1, MAX_HISTORY_ENTRIES)

    loaded = load_history(path)
    assert len(loaded) == MAX_HISTORY_ENTRIES
    assert [entry.p1_score for entry in loaded] == list(
        range(MAX_HISTORY_ENTRIES + 2, 2, -1)
    )
    # Multiplayer difficulty is normalized to None on save.
    assert all(
        entry.difficulty is None
        for entry in loaded
        if entry.mode == RECORD_MODE_MULTIPLAYER
    )
    assert loaded[0].series_length == 5
    assert (loaded[0].p1_games, loaded[0].p2_games) == (2, 3)

    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["music_volume"] == 0.3
    assert raw["sfx_volume"] == 0.75
    assert raw["muted"] is True
    assert raw["records"] == {
        "single": {"best_rally": 19, "p1_wins": 6, "p2_wins": 2},
        "multiplayer": {"best_rally": 12, "p1_wins": 3, "p2_wins": 4},
    }
    assert raw["custom_key"] == {"keep": True}


@pytest.mark.parametrize(
    "bad_entry",
    [
        _make_match(mode="arcade"),
        _make_match(winner="draw"),
        _make_match(p1_score=-1),
        _make_match(p2_score=True),  # type: ignore[arg-type]
        _make_match(win_score=0),
        _make_match(series_length=2),
        _make_match(p1_games=-1),
        _make_match(p2_games=False),  # type: ignore[arg-type]
        _make_match(longest_rally=-3),
        _make_match(difficulty="impossible"),
        _make_match(played_at=999),  # type: ignore[arg-type]
    ],
)
def test_append_history_rejects_invalid_entries(
    tmp_path: Path,
    bad_entry: MatchResult,
) -> None:
    """Invalid MatchResult values raise ValueError without modifying disk state."""
    path = tmp_path / ".rebound.json"
    with pytest.raises(ValueError):
        append_history(bad_entry, path=path)
    assert not path.exists()


def test_append_history_handles_os_error_gracefully(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Write failures do not raise and return the previously persisted history."""
    directory_path = tmp_path / "is_a_directory"
    directory_path.mkdir()
    assert append_history(_make_match(), path=directory_path) == []

    path = tmp_path / ".rebound.json"
    first = _make_match(p1_score=5, p2_score=1, played_at="2026-12-29T07:00:00Z")
    assert append_history(first, path=path) == [first]

    import core.storage as storage_module

    monkeypatch.setattr(storage_module, "_write_data", lambda _target, _data: False)
    second = _make_match(p1_score=5, p2_score=4, played_at="2026-12-29T08:00:00Z")
    assert append_history(second, path=path) == [first]
    assert load_history(path) == [first]
