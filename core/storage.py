"""Persistence helpers for Rebound settings stored in ~/.rebound.json."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from config import DEFAULT_MUSIC_VOLUME, DEFAULT_SFX_VOLUME

DEFAULT_SETTINGS_PATH: Path = Path.home() / ".rebound.json"


@dataclass(frozen=True)
class SoundSettings:
    """Persisted audio preferences."""

    music_volume: float = DEFAULT_MUSIC_VOLUME
    sfx_volume: float = DEFAULT_SFX_VOLUME
    muted: bool = False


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
