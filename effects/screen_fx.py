"""Hitstop freeze timer and decaying micro screen shake offset generator."""

import random

from config import BASE_HEIGHT, BASE_WIDTH, DEFAULT_HEIGHT, DEFAULT_WIDTH


class ScreenFX:
    """Coordinates brief impact hitstop frames and scaled decaying screen shake."""

    def __init__(self, win_w: int = DEFAULT_WIDTH, win_h: int = DEFAULT_HEIGHT) -> None:
        self.ui_scale: float = min(win_w / BASE_WIDTH, win_h / BASE_HEIGHT)
        self._hitstop_timer: float = 0.0
        self._shake_timer: float = 0.0
        self._shake_duration: float = 0.0
        self._shake_intensity: float = 0.0
        self._offset: tuple[int, int] = (0, 0)

    def resize(self, win_w: int, win_h: int) -> None:
        """Keep active shake amplitude proportional when the window resizes."""
        old_scale = max(0.01, self.ui_scale)
        self.ui_scale = min(win_w / BASE_WIDTH, win_h / BASE_HEIGHT)
        if self._shake_intensity > 0.0:
            self._shake_intensity *= self.ui_scale / old_scale

    def reset(self) -> None:
        """Immediately clear any active hitstop and screen shake."""
        self._hitstop_timer = 0.0
        self._shake_timer = 0.0
        self._shake_duration = 0.0
        self._shake_intensity = 0.0
        self._offset = (0, 0)

    def trigger_hitstop(self, duration: float) -> None:
        """Freeze physics simulation briefly on crisp impacts."""
        if duration <= 0.0:
            return
        self._hitstop_timer = max(self._hitstop_timer, duration)

    def trigger_shake(self, intensity: float, duration: float) -> None:
        """Start or strengthen a decaying screen shake (intensity in reference pixels)."""
        if intensity <= 0.0 or duration <= 0.0:
            return

        scaled_intensity = intensity * self.ui_scale
        remaining = 0.0
        if self._shake_duration > 0.0 and self._shake_timer > 0.0:
            remaining = self._shake_intensity * (self._shake_timer / self._shake_duration)

        if scaled_intensity >= remaining:
            self._shake_intensity = scaled_intensity
            self._shake_duration = duration
            self._shake_timer = duration

    def is_hitstop_active(self) -> bool:
        """Return True while simulation physics should remain frozen."""
        return self._hitstop_timer > 0.0

    def update(self, dt: float) -> bool:
        """Advance hitstop and shake timers. Returns True if hitstop freezes this frame."""
        if dt <= 0.0:
            return self._hitstop_timer > 0.0

        # Update decaying shake offset
        if self._shake_timer > 0.0:
            self._shake_timer = max(0.0, self._shake_timer - dt)
            if self._shake_timer <= 0.0 or self._shake_duration <= 0.0:
                self._shake_intensity = 0.0
                self._shake_duration = 0.0
                self._offset = (0, 0)
            else:
                decay = self._shake_timer / self._shake_duration
                amp = self._shake_intensity * decay
                self._offset = (
                    round(random.uniform(-amp, amp)),
                    round(random.uniform(-amp, amp)),
                )
        else:
            self._offset = (0, 0)

        # Update hitstop freeze timer
        if self._hitstop_timer > 0.0:
            self._hitstop_timer = max(0.0, self._hitstop_timer - dt)
            return True

        return False

    def get_offset(self) -> tuple[int, int]:
        """Return the current integer (x, y) screen shake offset."""
        return self._offset
