"""Paddle entity with smooth acceleration, clamping, and 1:1 hitbox rendering."""

import random
from typing import Literal

import pygame

from config import (
    AI_DIFFICULTIES,
    AI_RETURN_SPEED,
    DEFAULT_AI_DIFFICULTY,
    PADDLE_ACCEL,
    PADDLE_DECEL,
    PADDLE_MAX_SPEED,
    WINDOW_HEIGHT,
)


class Paddle:
    """Represents a player or AI paddle with exact floating-point hitbox."""

    def __init__(
        self,
        x: float,
        y: float,
        width: int,
        height: int,
        color: tuple[int, int, int],
        core_color: tuple[int, int, int],
        side: Literal["left", "right"],
    ) -> None:
        self.rect: pygame.FRect = pygame.FRect(x, y, width, height)
        self.initial_x: float = x
        self.initial_y: float = y
        self.color: tuple[int, int, int] = color
        self.core_color: tuple[int, int, int] = core_color
        self.side: Literal["left", "right"] = side
        self.vy: float = 0.0
        self._ai_target_y: float = y + height / 2.0
        self._ai_reaction_timer: float = 0.0

    def move(self, direction: float, dt: float, max_speed: float = PADDLE_MAX_SPEED) -> None:
        """Update vertical velocity and position with smooth acceleration and clamping.

        Args:
            direction: Input axis in [-1.0, 1.0] (-1 up, +1 down, 0 decelerate).
            dt: Frame delta time in seconds.
            max_speed: Maximum vertical speed in px/s.
        """
        if dt <= 0.0:
            return

        direction = max(-1.0, min(1.0, direction))

        if direction != 0.0:
            # Apply extra responsiveness when reversing travel direction
            accel = PADDLE_ACCEL if direction * self.vy >= 0.0 else PADDLE_ACCEL + PADDLE_DECEL
            self.vy += direction * accel * dt
            target_limit = abs(direction) * max_speed
            if abs(self.vy) > target_limit:
                self.vy = (1.0 if self.vy > 0.0 else -1.0) * target_limit
        else:
            # Smoothly decelerate to rest
            if abs(self.vy) <= PADDLE_DECEL * dt:
                self.vy = 0.0
            else:
                self.vy -= (1.0 if self.vy > 0.0 else -1.0) * PADDLE_DECEL * dt

        self.rect.y += self.vy * dt
        self._clamp_to_screen()

    def _clamp_to_screen(self) -> None:
        """Keep paddle strictly inside the vertical arena bounds."""
        if self.rect.top < 0.0:
            self.rect.top = 0.0
            self.vy = 0.0
        elif self.rect.bottom > WINDOW_HEIGHT:
            self.rect.bottom = float(WINDOW_HEIGHT)
            self.vy = 0.0

    def update_ai(
        self,
        ball_y: float,
        ball_vx: float,
        dt: float,
        *,
        speed: float = AI_DIFFICULTIES[DEFAULT_AI_DIFFICULTY]["speed"],
        reaction_deadzone: float = AI_DIFFICULTIES[DEFAULT_AI_DIFFICULTY]["reaction_deadzone"],
        reaction_lag: float = AI_DIFFICULTIES[DEFAULT_AI_DIFFICULTY]["reaction_lag"],
        error_margin: float = AI_DIFFICULTIES[DEFAULT_AI_DIFFICULTY]["error_margin"],
    ) -> None:
        """Track the ball using preset speed, dead zone, reaction lag, and aim jitter."""
        if dt <= 0.0:
            return

        ball_approaching = ball_vx > 0.0 if self.side == "right" else ball_vx < 0.0

        if ball_approaching:
            self._ai_reaction_timer -= dt
            if self._ai_reaction_timer <= 0.0:
                self._ai_reaction_timer = reaction_lag
                offset = random.uniform(-error_margin, error_margin) if error_margin > 0.0 else 0.0
                self._ai_target_y = max(0.0, min(float(WINDOW_HEIGHT), ball_y + offset))

            diff = self._ai_target_y - self.rect.centery
            if abs(diff) <= reaction_deadzone:
                direction = 0.0
            else:
                # Ease smoothly into the target to prevent overshooting
                direction = max(-1.0, min(1.0, diff / (self.rect.height * 0.45)))
            speed_cap = speed
        else:
            # Immediately drift back toward court center when the ball moves away
            self._ai_reaction_timer = 0.0
            self._ai_target_y = WINDOW_HEIGHT / 2.0
            diff = self._ai_target_y - self.rect.centery
            if abs(diff) <= reaction_deadzone:
                direction = 0.0
            else:
                # Relaxed easing so the return feels calm and natural
                direction = max(-1.0, min(1.0, diff / (self.rect.height * 0.75)))
            speed_cap = min(speed, AI_RETURN_SPEED)

        self.move(direction, dt, max_speed=speed_cap)

    def reset(self) -> None:
        """Reset paddle to its starting position with zero velocity."""
        self.rect.x = self.initial_x
        self.rect.y = self.initial_y
        self.vy = 0.0
        self._ai_target_y = self.initial_y + self.rect.height / 2.0
        self._ai_reaction_timer = 0.0

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the paddle matching its exact collision rect 1:1."""
        pygame.draw.rect(surface, self.color, self.rect, border_radius=4)
        inner_rect = self.rect.inflate(-6, -8)
        if inner_rect.width > 0 and inner_rect.height > 0:
            pygame.draw.rect(surface, self.core_color, inner_rect, border_radius=2)
