"""Persistence helpers for Rebound settings and records stored in ~/.rebound.json."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Final

from config import AI_DIFFICULTY_ORDER, DEFAULT_MUSIC_VOLUME, DEFAULT_SFX_VOLUME

DEFAULT_SETTINGS_PATH: Path = Path.home() / ".rebound.json"
RECORD_MODE_SINGLE: str = "single"
RECORD_MODE_MULTIPLAYER: str = "multiplayer"
VALID_RECORD_MODES: tuple[str, ...] = (RECORD_MODE_SINGLE, RECORD_MODE_MULTIPLAYER)
VALID_HISTORY_WINNERS: Final[tuple[str, ...]] = ("p1", "p2")
VALID_SERIES_LENGTHS: Final[tuple[int, ...]] = (1, 3, 5)
MAX_HISTORY_ENTRIES: Final[int] = 10


@dataclass(frozen=True)
class SoundSettings:
    """Persisted audio preferences."""

    music_volume: float = DEFAULT_MUSIC_VOLUME
    sfx_volume: float = DEFAULT_SFX_VOLUME
    muted: bool = False


@dataclass(frozen=True)
class ModeRecords:
    """Persisted best rally and win counts for a single game mode."""

    best_rally: int = 0
    p1_wins: int = 0
    p2_wins: int = 0


@dataclass(frozen=True)
class MatchResult:
    """Persisted summary of a completed match, ordered newest first."""

    mode: str
    winner: str
    p1_score: int
    p2_score: int
    win_score: int
    series_length: int = 1
    p1_games: int = 0
    p2_games: int = 0
    longest_rally: int = 0
    difficulty: str | None = None
    played_at: str = ""


def _resolve_path(path: Path | str | None) -> Path:
    """Return the explicit path or the default ~/.rebound.json location."""
    return Path(path) if path is not None else DEFAULT_SETTINGS_PATH


def _read_data(target: Path) -> dict[str, Any]:
    """Read a JSON object from disk, returning an empty dict if missing or broken."""
    try:
        raw = target.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_data(target: Path, data: dict[str, Any]) -> bool:
    """Atomically write a JSON object to disk. Returns True on success."""
    tmp_path = target.with_name(f"{target.name}.tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp_path.replace(target)
        return True
    except OSError:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def _valid_volume(value: object, default: float) -> float:
    """Validate and clamp a persisted volume level, falling back to default if invalid."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    numeric = float(value)
    if not math.isfinite(numeric):
        return default
    return max(0.0, min(1.0, numeric))


def load_sound_settings(path: Path | str | None = None) -> SoundSettings:
    """Load sound settings from JSON, falling back to defaults when missing or invalid."""
    data = _read_data(_resolve_path(path))
    music_volume = _valid_volume(data.get("music_volume"), DEFAULT_MUSIC_VOLUME)
    sfx_volume = _valid_volume(data.get("sfx_volume"), DEFAULT_SFX_VOLUME)
    raw_muted = data.get("muted")
    muted = raw_muted if isinstance(raw_muted, bool) else False
    return SoundSettings(
        music_volume=music_volume,
        sfx_volume=sfx_volume,
        muted=muted,
    )


def save_sound_settings(
    settings: SoundSettings,
    path: Path | str | None = None,
) -> bool:
    """Persist sound settings while preserving any unrelated keys in the JSON file."""
    target = _resolve_path(path)
    data = _read_data(target)
    data["music_volume"] = _valid_volume(settings.music_volume, DEFAULT_MUSIC_VOLUME)
    data["sfx_volume"] = _valid_volume(settings.sfx_volume, DEFAULT_SFX_VOLUME)
    data["muted"] = bool(settings.muted)
    return _write_data(target, data)


def _valid_count(value: object) -> int:
    """Validate a non-negative integer counter, falling back to 0 if invalid."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if value >= 0 else 0


def _parse_mode_records(raw: object) -> ModeRecords:
    """Parse one mode's persisted record entry, defaulting invalid fields to 0."""
    if not isinstance(raw, dict):
        return ModeRecords()
    return ModeRecords(
        best_rally=_valid_count(raw.get("best_rally")),
        p1_wins=_valid_count(raw.get("p1_wins")),
        p2_wins=_valid_count(raw.get("p2_wins")),
    )


def _normalize_mode(mode: str) -> str:
    """Ensure a record mode key is one of the supported mode identifiers."""
    if mode not in VALID_RECORD_MODES:
        raise ValueError(f"Unsupported record mode: {mode!r}")
    return mode


def load_records(path: Path | str | None = None) -> dict[str, ModeRecords]:
    """Load separate Single Mode and Multiplayer Mode records from JSON."""
    data = _read_data(_resolve_path(path))
    raw_records = data.get("records")
    if not isinstance(raw_records, dict):
        raw_records = {}
    return {
        mode: _parse_mode_records(raw_records.get(mode))
        for mode in VALID_RECORD_MODES
    }


def save_mode_records(
    mode: str,
    records: ModeRecords,
    path: Path | str | None = None,
) -> bool:
    """Persist one mode's records while preserving the other mode and unrelated keys."""
    mode_key = _normalize_mode(mode)
    target = _resolve_path(path)
    data = _read_data(target)
    raw_records = data.get("records")
    records_dict: dict[str, Any] = dict(raw_records) if isinstance(raw_records, dict) else {}
    records_dict[mode_key] = {
        "best_rally": _valid_count(records.best_rally),
        "p1_wins": _valid_count(records.p1_wins),
        "p2_wins": _valid_count(records.p2_wins),
    }
    data["records"] = records_dict
    return _write_data(target, data)


def _strict_int(value: object, *, minimum: int = 0) -> int | None:
    """Return value as an int when it is a non-bool integer >= minimum, else None."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        return None
    return value


def _parse_match_result(raw: object) -> MatchResult | None:
    """Parse one persisted history entry, returning None if any field is malformed."""
    if not isinstance(raw, dict):
        return None

    mode = raw.get("mode")
    if not isinstance(mode, str) or mode not in VALID_RECORD_MODES:
        return None

    winner = raw.get("winner")
    if not isinstance(winner, str) or winner not in VALID_HISTORY_WINNERS:
        return None

    p1_score = _strict_int(raw.get("p1_score"))
    p2_score = _strict_int(raw.get("p2_score"))
    win_score = _strict_int(raw.get("win_score"), minimum=1)
    series_length = _strict_int(raw.get("series_length", 1), minimum=1)
    p1_games = _strict_int(raw.get("p1_games", 0))
    p2_games = _strict_int(raw.get("p2_games", 0))
    longest_rally = _strict_int(raw.get("longest_rally", 0))
    if (
        p1_score is None
        or p2_score is None
        or win_score is None
        or series_length is None
        or series_length not in VALID_SERIES_LENGTHS
        or p1_games is None
        or p2_games is None
        or longest_rally is None
    ):
        return None

    raw_difficulty = raw.get("difficulty")
    if mode == RECORD_MODE_SINGLE:
        if raw_difficulty is not None and (
            not isinstance(raw_difficulty, str) or raw_difficulty not in AI_DIFFICULTY_ORDER
        ):
            return None
        difficulty: str | None = raw_difficulty
    else:
        if raw_difficulty is not None:
            return None
        difficulty = None

    played_at = raw.get("played_at", "")
    if not isinstance(played_at, str):
        return None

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


def _parse_history_list(raw_history: object) -> list[MatchResult]:
    """Parse up to MAX_HISTORY_ENTRIES valid match results, skipping malformed items."""
    if not isinstance(raw_history, list):
        return []
    entries: list[MatchResult] = []
    for item in raw_history:
        parsed = _parse_match_result(item)
        if parsed is None:
            continue
        entries.append(parsed)
        if len(entries) >= MAX_HISTORY_ENTRIES:
            break
    return entries


def _validate_match_result(entry: MatchResult) -> MatchResult:
    """Validate a MatchResult before saving, raising ValueError on invalid fields."""
    mode = _normalize_mode(entry.mode)
    if not isinstance(entry.winner, str) or entry.winner not in VALID_HISTORY_WINNERS:
        raise ValueError(f"Unsupported match winner: {entry.winner!r}")

    p1_score = _strict_int(entry.p1_score)
    p2_score = _strict_int(entry.p2_score)
    win_score = _strict_int(entry.win_score, minimum=1)
    series_length = _strict_int(entry.series_length, minimum=1)
    p1_games = _strict_int(entry.p1_games)
    p2_games = _strict_int(entry.p2_games)
    longest_rally = _strict_int(entry.longest_rally)
    if (
        p1_score is None
        or p2_score is None
        or win_score is None
        or series_length is None
        or series_length not in VALID_SERIES_LENGTHS
        or p1_games is None
        or p2_games is None
        or longest_rally is None
    ):
        raise ValueError(f"Invalid numeric field in match result: {entry!r}")

    if mode == RECORD_MODE_SINGLE:
        if entry.difficulty is not None and (
            not isinstance(entry.difficulty, str)
            or entry.difficulty not in AI_DIFFICULTY_ORDER
        ):
            raise ValueError(f"Unsupported difficulty: {entry.difficulty!r}")
        difficulty: str | None = entry.difficulty
    else:
        difficulty = None

    if not isinstance(entry.played_at, str):
        raise ValueError(f"played_at must be a string, got {type(entry.played_at).__name__}")

    return MatchResult(
        mode=mode,
        winner=entry.winner,
        p1_score=p1_score,
        p2_score=p2_score,
        win_score=win_score,
        series_length=series_length,
        p1_games=p1_games,
        p2_games=p2_games,
        longest_rally=longest_rally,
        difficulty=difficulty,
        played_at=entry.played_at,
    )


def _match_result_to_dict(entry: MatchResult) -> dict[str, Any]:
    """Serialize a validated MatchResult into a JSON-compatible dictionary."""
    return {
        "mode": entry.mode,
        "winner": entry.winner,
        "p1_score": entry.p1_score,
        "p2_score": entry.p2_score,
        "win_score": entry.win_score,
        "series_length": entry.series_length,
        "p1_games": entry.p1_games,
        "p2_games": entry.p2_games,
        "longest_rally": entry.longest_rally,
        "difficulty": entry.difficulty,
        "played_at": entry.played_at,
    }


def load_history(path: Path | str | None = None) -> list[MatchResult]:
    """Load up to MAX_HISTORY_ENTRIES recent match results (newest first) from JSON."""
    data = _read_data(_resolve_path(path))
    return _parse_history_list(data.get("history"))


def append_history(
    entry: MatchResult,
    path: Path | str | None = None,
) -> list[MatchResult]:
    """Prepend a validated MatchResult, cap at MAX_HISTORY_ENTRIES, and save atomically.

    Preserves sound settings, records, and all unrelated keys. Returns the persisted
    history list (falling back to the previously stored list if writing fails).
    """
    validated = _validate_match_result(entry)
    target = _resolve_path(path)
    data = _read_data(target)
    existing = _parse_history_list(data.get("history"))
    updated = [validated, *existing][:MAX_HISTORY_ENTRIES]
    data["history"] = [_match_result_to_dict(item) for item in updated]
    if not _write_data(target, data):
        return existing
    return updated
