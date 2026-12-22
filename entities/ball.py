"""Ball entity with sub-stepped tunneling prevention, spin bounces, and dynamic resizing."""

from dataclasses import dataclass
import math
import random
from typing import Literal

import pygame

from config import (
    BALL_BASE_RADIUS,
    BALL_BASE_SPEED,
    BALL_MAX_BOUNCE_ANGLE_DEG,
    BALL_MAX_SPEED,
    BALL_MIN_SERVE_ANGLE_DEG,
    BALL_SERVE_ANGLE_DEG,
    BALL_SPEED_INCREMENT,
    BASE_HEIGHT,
    BASE_WIDTH,
    COLOR_BALL,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    MIN_BALL_RADIUS,
)
from entities.paddle import Paddle


@dataclass(slots=True)
class BallUpdateResult:
    """Events generated during a single ball physics update."""

    paddle_hit: bool = False
    wall_hit: bool = False
    scorer: Literal["p1", "p2"] | None = None
    hit_pos: tuple[float, float] | None = None


class Ball:
    """Arcade Ping Pong ball with progressive rally speed and spin bounce angles."""

    def __init__(self, win_w: int = DEFAULT_WIDTH, win_h: int = DEFAULT_HEIGHT) -> None:
        self.win_w: int = win_w
        self.win_h: int = win_h
        self.scale_x: float = win_w / BASE_WIDTH
        self.scale_y: float = win_h / BASE_HEIGHT
        self.speed_scale: float = math.sqrt(self.scale_x * self.scale_y)

        self.radius: int = self._compute_radius(win_w, win_h)
        self.base_speed: float = BALL_BASE_SPEED * self.speed_scale
        self.max_speed: float = BALL_MAX_SPEED * self.speed_scale

        self.pos: pygame.Vector2 = pygame.Vector2(win_w / 2.0, win_h / 2.0)
        self.vel: pygame.Vector2 = pygame.Vector2(0.0, 0.0)
        self.speed: float = self.base_speed
        self.rally_count: int = 0
        self.reset()

    @staticmethod
    def _compute_radius(win_w: int, win_h: int) -> int:
        """Compute proportional ball radius clamped to stay clearly visible."""
        min_scale = min(win_w / BASE_WIDTH, win_h / BASE_HEIGHT)
        return max(MIN_BALL_RADIUS, round(BALL_BASE_RADIUS * min_scale))

    @property
    def rect(self) -> pygame.FRect:
        """Exact bounding hitbox synchronized with the ball center and radius."""
        diameter = self.radius * 2
        return pygame.FRect(
            self.pos.x - self.radius,
            self.pos.y - self.radius,
            diameter,
            diameter,
        )

    def resize(self, win_w: int, win_h: int, scale_x: float, scale_y: float) -> None:
        """Resize ball radius, reposition proportionally, and scale velocity/speed caps."""
        old_w = max(1.0, float(self.win_w))
        old_h = max(1.0, float(self.win_h))
        rel_x = self.pos.x / old_w
        rel_y = self.pos.y / old_h

        self.win_w = win_w
        self.win_h = win_h
        self.radius = self._compute_radius(win_w, win_h)

        # Keep position proportional and strictly inside visible bounds
        new_x = max(float(self.radius), min(float(win_w - self.radius), rel_x * win_w))
        new_y = max(float(self.radius), min(float(win_h - self.radius), rel_y * win_h))
        self.pos.update(new_x, new_y)

        # Recompute absolute scale factors from reference resolution to avoid rounding drift
        self.scale_x = win_w / BASE_WIDTH
        self.scale_y = win_h / BASE_HEIGHT
        self.speed_scale = math.sqrt(self.scale_x * self.scale_y)
        self.base_speed = BALL_BASE_SPEED * self.speed_scale
        self.max_speed = BALL_MAX_SPEED * self.speed_scale

        # Scale velocity along the exact same proportional court trajectory
        self.vel.x *= scale_x
        self.vel.y *= scale_y
        vel_len = self.vel.length()
        if vel_len > 0.0:
            clamped_speed = min(max(vel_len, self.base_speed * 0.5), self.max_speed)
            self.vel.scale_to_length(clamped_speed)
            self.speed = clamped_speed
        else:
            self.speed = self.base_speed

    def reset(self, serve_direction: Literal[-1, 1] | None = None) -> None:
        """Center the ball, reset speed/rally, and launch toward serve_direction."""
        self.pos.update(self.win_w / 2.0, self.win_h / 2.0)
        self.speed = self.base_speed
        self.rally_count = 0

        dir_x = serve_direction if serve_direction in (-1, 1) else random.choice((-1, 1))
        vertical_sign = random.choice((-1, 1))
        angle_deg = vertical_sign * random.uniform(BALL_MIN_SERVE_ANGLE_DEG, BALL_SERVE_ANGLE_DEG)
        angle_rad = math.radians(angle_deg)
        self.vel.x = dir_x * math.cos(angle_rad) * self.speed
        self.vel.y = math.sin(angle_rad) * self.speed

    def update(
        self,
        dt: float,
        left_paddle: Paddle,
        right_paddle: Paddle,
    ) -> BallUpdateResult:
        """Advance ball physics with sub-stepping to prevent tunneling."""
        result = BallUpdateResult()
        if dt <= 0.0:
            return result

        # Sub-step so each step travels at most half the ball's radius
        max_step_distance = max(1.0, self.radius * 0.5)
        travel_distance = self.vel.length() * dt
        steps = max(1, math.ceil(travel_distance / max_step_distance))
        step_dt = dt / steps

        for _ in range(steps):
            self.pos += self.vel * step_dt

            # Top / bottom wall bounce
            if self.pos.y - self.radius <= 0.0:
                self.pos.y = float(self.radius)
                self.vel.y = abs(self.vel.y)
                result.wall_hit = True
                result.hit_pos = (self.pos.x, self.pos.y - self.radius)
            elif self.pos.y + self.radius >= self.win_h:
                self.pos.y = float(self.win_h - self.radius)
                self.vel.y = -abs(self.vel.y)
                result.wall_hit = True
                result.hit_pos = (self.pos.x, self.pos.y + self.radius)

            # Paddle collisions (guarded by horizontal travel direction)
            if self.vel.x < 0.0 and self.rect.colliderect(left_paddle.rect):
                self._bounce_off_paddle(left_paddle, outgoing_dir=1)
                result.paddle_hit = True
                result.hit_pos = (left_paddle.rect.right, self.pos.y)
            elif self.vel.x > 0.0 and self.rect.colliderect(right_paddle.rect):
                self._bounce_off_paddle(right_paddle, outgoing_dir=-1)
                result.paddle_hit = True
                result.hit_pos = (right_paddle.rect.left, self.pos.y)

            # Goal detection
            if self.pos.x + self.radius < 0.0:
                result.scorer = "p2"
                return result
            if self.pos.x - self.radius > self.win_w:
                result.scorer = "p1"
                return result

        return result

    def _bounce_off_paddle(self, paddle: Paddle, outgoing_dir: Literal[-1, 1]) -> None:
        """Push ball outside paddle surface and compute normalized spin bounce angle."""
        # Push cleanly outside the paddle's front face to prevent sticking
        if outgoing_dir == 1:
            self.pos.x = paddle.rect.right + self.radius
        else:
            self.pos.x = paddle.rect.left - self.radius

        # Normalized offset in [-1.0, 1.0] from paddle center
        half_height = paddle.rect.height / 2.0
        relative_offset = (self.pos.y - paddle.rect.centery) / half_height
        clamped_offset = max(-1.0, min(1.0, relative_offset))

        bounce_angle = clamped_offset * math.radians(BALL_MAX_BOUNCE_ANGLE_DEG)

        self.speed = min(self.speed * BALL_SPEED_INCREMENT, self.max_speed)
        self.rally_count += 1

        self.vel.x = outgoing_dir * math.cos(bounce_angle) * self.speed
        self.vel.y = math.sin(bounce_angle) * self.speed

    def draw(self, surface: pygame.Surface) -> None:
        """Render the ball."""
        pygame.draw.circle(
            surface,
            COLOR_BALL,
            (round(self.pos.x), round(self.pos.y)),
            self.radius,
        )
