"""Safe optional multi-variant SFX loader and shuffled player with silent fallback."""

from pathlib import Path
import random

import pygame

from config import SFX_FILES, SFX_VOLUME

DEFAULT_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


class SoundManager:
    """Loads optional WAV sound pools and plays non-repeating shuffled variations."""

    def __init__(
        self,
        assets_dir: Path | str | None = None,
        volume: float = SFX_VOLUME,
    ) -> None:
        self.assets_dir: Path = Path(assets_dir) if assets_dir is not None else DEFAULT_ASSETS_DIR
        self.volume: float = max(0.0, min(1.0, volume))
        self.muted: bool = False
        self.available: bool = False
        self._sounds: dict[str, list[pygame.mixer.Sound]] = {}
        self._last_played: dict[str, int] = {}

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

        for event_name, filenames in SFX_FILES.items():
            loaded: list[pygame.mixer.Sound] = []
            for filename in filenames:
                path = self.assets_dir / filename
                if not path.is_file():
                    continue
                try:
                    sound = pygame.mixer.Sound(str(path))
                    sound.set_volume(self.volume)
                    loaded.append(sound)
                except (pygame.error, OSError):
                    # Skip corrupt or unreadable audio assets silently
                    continue
            if loaded:
                self._sounds[event_name] = loaded

    @property
    def loaded_count(self) -> int:
        """Total number of sound variations successfully loaded."""
        return sum(len(pool) for pool in self._sounds.values())

    def set_volume(self, volume: float) -> None:
        """Clamp and apply master SFX volume to all loaded sounds."""
        self.volume = max(0.0, min(1.0, volume))
        for pool in self._sounds.values():
            for sound in pool:
                sound.set_volume(self.volume)

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new muted flag."""
        self.muted = not self.muted
        return self.muted

    def _choose_index(self, event_name: str, pool_size: int) -> int:
        """Pick a random sound index while avoiding repeating the previous one."""
        if pool_size <= 1:
            return 0
        last_idx = self._last_played.get(event_name)
        choices = [i for i in range(pool_size) if i != last_idx]
        idx = random.choice(choices)
        self._last_played[event_name] = idx
        return idx

    def play(self, event_name: str) -> bool:
        """Play a shuffled variation for the given SFX key. Returns True if played."""
        if self.muted or not self.available:
            return False
        pool = self._sounds.get(event_name)
        if not pool:
            return False
        idx = self._choose_index(event_name, len(pool))
        try:
            pool[idx].play()
            return True
        except pygame.error:
            return False

    def play_paddle_hit(self) -> bool:
        """Play a shuffled paddle bounce sound effect."""
        return self.play("paddle_hit")

    def play_wall_bounce(self) -> bool:
        """Play a shuffled top/bottom wall bounce sound effect."""
        return self.play("wall_bounce")

    def play_score(self) -> bool:
        """Play a shuffled goal / point scored sound effect."""
        return self.play("score")

    def play_win(self) -> bool:
        """Play a shuffled victory fanfare when a player wins the match."""
        return self.play("win")
