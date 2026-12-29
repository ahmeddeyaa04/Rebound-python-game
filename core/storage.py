"""Persistence helpers for Rebound settings and records stored in ~/.rebound.json."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from config import DEFAULT_MUSIC_VOLUME, DEFAULT_SFX_VOLUME

DEFAULT_SETTINGS_PATH: Path = Path.home() / ".rebound.json"
RECORD_MODE_SINGLE: str = "single"
RECORD_MODE_MULTIPLAYER: str = "multiplayer"
VALID_RECORD_MODES: tuple[str, ...] = (RECORD_MODE_SINGLE, RECORD_MODE_MULTIPLAYER)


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
