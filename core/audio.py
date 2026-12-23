"""Safe optional SFX loader and player with silent fallback."""

from pathlib import Path

import pygame

from config import SFX_FILES, SFX_VOLUME

DEFAULT_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


class SoundManager:
    """Loads and plays optional WAV sound effects without failing when unavailable."""

    def __init__(
        self,
        assets_dir: Path | str | None = None,
        volume: float = SFX_VOLUME,
    ) -> None:
        self.assets_dir: Path = Path(assets_dir) if assets_dir is not None else DEFAULT_ASSETS_DIR
        self.volume: float = max(0.0, min(1.0, volume))
        self.muted: bool = False
        self.available: bool = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}

        self._init_mixer_and_load()

    def _init_mixer_and_load(self) -> None:
        """Initialize pygame.mixer safely and load any present WAV assets."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.available = True
        except pygame.error:
            self.available = False
            return

        if not self.assets_dir.is_dir():
            return

        for event_name, filename in SFX_FILES.items():
            path = self.assets_dir / filename
            if not path.is_file():
                continue
            try:
                sound = pygame.mixer.Sound(str(path))
                sound.set_volume(self.volume)
                self._sounds[event_name] = sound
            except (pygame.error, OSError):
                # Skip corrupt or unreadable audio assets silently
                continue

    @property
    def loaded_count(self) -> int:
        """Number of sound effects successfully loaded."""
        return len(self._sounds)

    def set_volume(self, volume: float) -> None:
        """Clamp and apply master SFX volume to all loaded sounds."""
        self.volume = max(0.0, min(1.0, volume))
        for sound in self._sounds.values():
            sound.set_volume(self.volume)

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new muted flag."""
        self.muted = not self.muted
        return self.muted

    def play(self, event_name: str) -> bool:
        """Play a loaded SFX by key. Returns True if playback started."""
        if self.muted or not self.available:
            return False
        sound = self._sounds.get(event_name)
        if sound is None:
            return False
        try:
            sound.play()
            return True
        except pygame.error:
            return False

    def play_paddle_hit(self) -> bool:
        """Play the paddle bounce sound effect."""
        return self.play("paddle_hit")

    def play_wall_bounce(self) -> bool:
        """Play the top/bottom wall bounce sound effect."""
        return self.play("wall_bounce")

    def play_score(self) -> bool:
        """Play the goal / point scored sound effect."""
        return self.play("score")
