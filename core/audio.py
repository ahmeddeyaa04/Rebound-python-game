"""Safe audio manager for looping background music and shuffled multi-variant SFX."""

from pathlib import Path
import random

import pygame

from config import (
    DEFAULT_MUSIC_VOLUME,
    DEFAULT_SFX_VOLUME,
    MUSIC_DUCK_FACTOR,
    MUSIC_FILES,
    SFX_FILES,
)

DEFAULT_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


class SoundManager:
    """Manages looping music, shuffled SFX pools, independent volumes, and master mute."""

    def __init__(
        self,
        assets_dir: Path | str | None = None,
        music_volume: float = DEFAULT_MUSIC_VOLUME,
        sfx_volume: float = DEFAULT_SFX_VOLUME,
        muted: bool = False,
    ) -> None:
        self.assets_dir: Path = Path(assets_dir) if assets_dir is not None else DEFAULT_ASSETS_DIR
        self.music_volume: float = self._clamp(music_volume)
        self.sfx_volume: float = self._clamp(sfx_volume)
        self.muted: bool = bool(muted)
        self.available: bool = False
        self.music_loaded: bool = False

        self._music_playing: bool = False
        self._music_ducked: bool = False
        self._sounds: dict[str, list[pygame.mixer.Sound]] = {}
        self._last_played: dict[str, int] = {}
        self._preview_sound: pygame.mixer.Sound | None = None

        self._init_mixer_and_load()

    @staticmethod
    def _clamp(value: float) -> float:
        """Clamp a normalized volume level strictly into [0.0, 1.0]."""
        return max(0.0, min(1.0, float(value)))

    def _init_mixer_and_load(self) -> None:
        """Initialize pygame.mixer safely and load any present SFX and music assets."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.available = True
        except pygame.error:
            self.available = False
            return

        if not self.assets_dir.is_dir():
            return

        # Load SFX pools
        for event_name, filenames in SFX_FILES.items():
            loaded: list[pygame.mixer.Sound] = []
            for filename in filenames:
                path = self.assets_dir / filename
                if not path.is_file():
                    continue
                try:
                    sound = pygame.mixer.Sound(str(path))
                    sound.set_volume(0.0 if self.muted else self.sfx_volume)
                    loaded.append(sound)
                except (pygame.error, OSError):
                    # Skip corrupt or unreadable audio assets silently
                    continue
            if loaded:
                self._sounds[event_name] = loaded

        # Pick a crisp preview blip for live SFX slider feedback
        if "paddle_hit" in self._sounds:
            self._preview_sound = self._sounds["paddle_hit"][0]
        else:
            for pool in self._sounds.values():
                if pool:
                    self._preview_sound = pool[0]
                    break

        # Load optional background music track (first valid match)
        for filename in MUSIC_FILES:
            music_path = self.assets_dir / filename
            if not music_path.is_file():
                continue
            try:
                pygame.mixer.music.load(str(music_path))
                self.music_loaded = True
                self._apply_music_volume()
                break
            except (pygame.error, OSError):
                continue

    @property
    def loaded_count(self) -> int:
        """Total number of SFX variations successfully loaded."""
        return sum(len(pool) for pool in self._sounds.values())

    def _apply_music_volume(self) -> None:
        """Apply mute and optional pause-duck scaling to active music playback."""
        if not self.available:
            return
        if self.muted:
            effective = 0.0
        else:
            factor = MUSIC_DUCK_FACTOR if self._music_ducked else 1.0
            effective = self.music_volume * factor
        try:
            pygame.mixer.music.set_volume(effective)
        except pygame.error:
            pass

    def _apply_sfx_volume(self) -> None:
        """Apply mute state and SFX volume level to every loaded sound."""
        effective = 0.0 if self.muted else self.sfx_volume
        for pool in self._sounds.values():
            for sound in pool:
                sound.set_volume(effective)

    def set_music_volume(self, value: float) -> float:
        """Clamp and immediately apply background music volume (0.0 to 1.0)."""
        self.music_volume = self._clamp(value)
        self._apply_music_volume()
        return self.music_volume

    def set_sfx_volume(self, value: float) -> float:
        """Clamp and immediately apply SFX volume (0.0 to 1.0)."""
        self.sfx_volume = self._clamp(value)
        self._apply_sfx_volume()
        return self.sfx_volume

    def set_music_ducked(self, ducked: bool) -> None:
        """Subtly dip music volume (e.g., while paused) without restarting the track."""
        if self._music_ducked == ducked:
            return
        self._music_ducked = ducked
        self._apply_music_volume()

    def toggle_mute(self) -> bool:
        """Mute/unmute both music and SFX while preserving saved volume levels."""
        self.muted = not self.muted
        self._apply_music_volume()
        self._apply_sfx_volume()
        return self.muted

    def play_music(self, loop: int = -1) -> bool:
        """Start looping background music if not already playing. Never throws."""
        if not self.available or not self.music_loaded:
            return False
        if self._music_playing:
            self._apply_music_volume()
            return True
        try:
            pygame.mixer.music.play(loop)
            self._music_playing = True
            self._apply_music_volume()
            return True
        except pygame.error:
            return False

    def stop_music(self) -> None:
        """Stop background music safely."""
        if not self.available:
            return
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        self._music_playing = False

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

    def play_sfx_preview(self) -> bool:
        """Play a subtle test blip when adjusting the SFX volume slider."""
        if self.muted or not self.available or self._preview_sound is None:
            return False
        try:
            self._preview_sound.play()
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
