"""Paddle entity with smooth acceleration, dynamic resizing, and 1:1 hitbox rendering."""

import random
from typing import Literal

import pygame

from config import (
    AI_DIFFICULTIES,
    AI_RETURN_SPEED,
    BASE_HEIGHT,
    BASE_WIDTH,
    DEFAULT_AI_DIFFICULTY,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    MIN_PADDLE_HEIGHT,
    MIN_PADDLE_MARGIN,
    MIN_PADDLE_WIDTH,
    PADDLE_ACCEL,
    PADDLE_DECEL,
    PADDLE_GLOW_LAYERS,
    PADDLE_GLOW_MAX_ALPHA,
    PADDLE_HEIGHT_RATIO,
    PADDLE_MARGIN_RATIO,
    PADDLE_MAX_SPEED,
    PADDLE_WIDTH_RATIO,
)


class Paddle:
    """Represents a player or AI paddle with exact floating-point hitbox."""

    def __init__(
        self,
        color: tuple[int, int, int],
        core_color: tuple[int, int, int],
        side: Literal["left", "right"],
        win_w: int = DEFAULT_WIDTH,
        win_h: int = DEFAULT_HEIGHT,
    ) -> None:
        self.color: tuple[int, int, int] = color
        self.core_color: tuple[int, int, int] = core_color
        self.side: Literal["left", "right"] = side

        self.win_w: int = win_w
        self.win_h: int = win_h
        self.scale_x: float = win_w / BASE_WIDTH
        self.scale_y: float = win_h / BASE_HEIGHT

        width, height, margin = self._compute_dimensions(win_w, win_h)
        x = float(margin) if side == "left" else float(win_w - margin - width)
        y = (win_h - height) / 2.0

        self.rect: pygame.FRect = pygame.FRect(x, y, width, height)
        self.initial_x: float = x
        self.initial_y: float = y
        self.margin: float = float(margin)

        self.max_speed: float = PADDLE_MAX_SPEED * self.scale_y
        self.accel: float = PADDLE_ACCEL * self.scale_y
        self.decel: float = PADDLE_DECEL * self.scale_y
        self.return_speed: float = AI_RETURN_SPEED * self.scale_y

        self.vy: float = 0.0
        self._ai_target_y: float = y + height / 2.0
        self._ai_reaction_timer: float = 0.0
        self._glow_pad: int = 0
        self._glow_surface: pygame.Surface = pygame.Surface((1, 1), pygame.SRCALPHA)
        self._rebuild_glow_surface()

    @staticmethod
    def _compute_dimensions(win_w: int, win_h: int) -> tuple[int, int, int]:
        """Compute clamped paddle (width, height, margin) for the given window size."""
        width = max(MIN_PADDLE_WIDTH, round(win_w * PADDLE_WIDTH_RATIO))
        height = max(MIN_PADDLE_HEIGHT, round(win_h * PADDLE_HEIGHT_RATIO))
        margin = max(MIN_PADDLE_MARGIN, round(win_w * PADDLE_MARGIN_RATIO))
        return width, height, margin

    def resize(self, win_w: int, win_h: int, scale_x: float, scale_y: float) -> None:
        """Resize dimensions, reposition proportionally, and scale speeds."""
        old_h = max(1.0, float(self.win_h))
        rel_cy = self.rect.centery / old_h
        rel_ai_y = self._ai_target_y / old_h

        width, height, margin = self._compute_dimensions(win_w, win_h)
        x = float(margin) if self.side == "left" else float(win_w - margin - width)

        self.rect = pygame.FRect(x, 0.0, width, height)
        self.rect.centery = rel_cy * win_h

        self.initial_x = x
        self.initial_y = (win_h - height) / 2.0
        self.margin = float(margin)
        self.win_w = win_w
        self.win_h = win_h

        self.scale_x = win_w / BASE_WIDTH
        self.scale_y = win_h / BASE_HEIGHT

        self.max_speed = PADDLE_MAX_SPEED * self.scale_y
        self.accel = PADDLE_ACCEL * self.scale_y
        self.decel = PADDLE_DECEL * self.scale_y
        self.return_speed = AI_RETURN_SPEED * self.scale_y

        self.vy = max(-self.max_speed, min(self.max_speed, self.vy * scale_y))
        self._ai_target_y = max(0.0, min(float(win_h), rel_ai_y * win_h))
        self._clamp_to_screen()
        self._rebuild_glow_surface()

    def move(self, direction: float, dt: float, max_speed: float | None = None) -> None:
        """Update vertical velocity and position with smooth acceleration and clamping."""
        if dt <= 0.0:
            return

        speed_limit = self.max_speed if max_speed is None else max_speed
        direction = max(-1.0, min(1.0, direction))

        if direction != 0.0:
            # Apply extra responsiveness when reversing travel direction
            accel = self.accel if direction * self.vy >= 0.0 else self.accel + self.decel
            self.vy += direction * accel * dt
            target_limit = abs(direction) * speed_limit
            if abs(self.vy) > target_limit:
                self.vy = (1.0 if self.vy > 0.0 else -1.0) * target_limit
        else:
            # Smoothly decelerate to rest
            if abs(self.vy) <= self.decel * dt:
                self.vy = 0.0
            else:
                self.vy -= (1.0 if self.vy > 0.0 else -1.0) * self.decel * dt

        self.rect.y += self.vy * dt
        self._clamp_to_screen()

    def _clamp_to_screen(self) -> None:
        """Keep paddle strictly inside the vertical arena bounds."""
        if self.rect.top < 0.0:
            self.rect.top = 0.0
            self.vy = 0.0
        elif self.rect.bottom > self.win_h:
            self.rect.bottom = float(self.win_h)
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

        scaled_speed = speed * self.scale_y
        scaled_deadzone = reaction_deadzone * self.scale_y
        scaled_error = error_margin * self.scale_y

        ball_approaching = ball_vx > 0.0 if self.side == "right" else ball_vx < 0.0

        if ball_approaching:
            self._ai_reaction_timer -= dt
            if self._ai_reaction_timer <= 0.0:
                self._ai_reaction_timer = reaction_lag
                offset = random.uniform(-scaled_error, scaled_error) if scaled_error > 0.0 else 0.0
                self._ai_target_y = max(0.0, min(float(self.win_h), ball_y + offset))

            diff = self._ai_target_y - self.rect.centery
            if abs(diff) <= scaled_deadzone:
                direction = 0.0
            else:
                # Ease smoothly into the target to prevent overshooting
                direction = max(-1.0, min(1.0, diff / (self.rect.height * 0.45)))
            speed_cap = scaled_speed
        else:
            # Immediately drift back toward court center when the ball moves away
            self._ai_reaction_timer = 0.0
            self._ai_target_y = self.win_h / 2.0
            diff = self._ai_target_y - self.rect.centery
            if abs(diff) <= scaled_deadzone:
                direction = 0.0
            else:
                # Relaxed easing so the return feels calm and natural
                direction = max(-1.0, min(1.0, diff / (self.rect.height * 0.75)))
            speed_cap = min(scaled_speed, self.return_speed)

        self.move(direction, dt, max_speed=speed_cap)

    def reset(self) -> None:
        """Reset paddle to its starting position with zero velocity."""
        self.rect.x = self.initial_x
        self.rect.y = self.initial_y
        self.vy = 0.0
        self._ai_target_y = self.initial_y + self.rect.height / 2.0
        self._ai_reaction_timer = 0.0

    def _rebuild_glow_surface(self) -> None:
        """Build a cached layered neon glow surface scaled to the paddle dimensions."""
        w = max(1, round(self.rect.width))
        h = max(1, round(self.rect.height))
        pad = max(4, round(self.rect.width * 0.85))
        self._glow_pad = pad

        surf = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
        base_radius = max(2, round(w * 0.25))

        for layer in range(PADDLE_GLOW_LAYERS, 0, -1):
            t = layer / PADDLE_GLOW_LAYERS
            layer_pad = max(1, round(pad * t))
            alpha = max(1, round(PADDLE_GLOW_MAX_ALPHA * (1.0 - t * 0.72) / PADDLE_GLOW_LAYERS * 1.8))
            layer_rect = pygame.Rect(
                pad - layer_pad,
                pad - layer_pad,
                w + layer_pad * 2,
                h + layer_pad * 2,
            )
            pygame.draw.rect(
                surf,
                (*self.color, min(255, alpha)),
                layer_rect,
                border_radius=base_radius + layer_pad // 2,
            )

        self._glow_surface = surf

    def draw(self, surface: pygame.Surface) -> None:
        """Draw layered neon glow behind the paddle matching its exact collision rect 1:1."""
        surface.blit(
            self._glow_surface,
            (round(self.rect.x) - self._glow_pad, round(self.rect.y) - self._glow_pad),
        )

        outer_radius = max(2, round(self.rect.width * 0.25))
        pygame.draw.rect(surface, self.color, self.rect, border_radius=outer_radius)

        inset_x = max(2, round(self.rect.width * 0.375))
        inset_y = max(3, round(self.rect.height * 0.067))
        inner_rect = self.rect.inflate(-inset_x, -inset_y)
        if inner_rect.width > 0 and inner_rect.height > 0:
            inner_radius = max(1, outer_radius // 2)
            pygame.draw.rect(surface, self.core_color, inner_rect, border_radius=inner_radius)
