"""Ball entity with sub-stepped tunneling prevention and angle-based paddle bounces."""

from dataclasses import dataclass
import math
import random
from typing import Literal

import pygame

from config import (
    BALL_BASE_SPEED,
    BALL_MAX_BOUNCE_ANGLE_DEG,
    BALL_MAX_SPEED,
    BALL_MIN_SERVE_ANGLE_DEG,
    BALL_RADIUS,
    BALL_SERVE_ANGLE_DEG,
    BALL_SPEED_INCREMENT,
    COLOR_BALL,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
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

    def __init__(self, radius: int = BALL_RADIUS) -> None:
        self.radius: int = radius
        self.pos: pygame.Vector2 = pygame.Vector2(WINDOW_WIDTH / 2.0, WINDOW_HEIGHT / 2.0)
        self.vel: pygame.Vector2 = pygame.Vector2(0.0, 0.0)
        self.speed: float = BALL_BASE_SPEED
        self.rally_count: int = 0
        self.reset()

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

    def reset(self, serve_direction: Literal[-1, 1] | None = None) -> None:
        """Center the ball, reset speed/rally, and launch toward serve_direction."""
        self.pos.update(WINDOW_WIDTH / 2.0, WINDOW_HEIGHT / 2.0)
        self.speed = BALL_BASE_SPEED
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
            elif self.pos.y + self.radius >= WINDOW_HEIGHT:
                self.pos.y = float(WINDOW_HEIGHT - self.radius)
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
            if self.pos.x - self.radius > WINDOW_WIDTH:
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

        self.speed = min(self.speed * BALL_SPEED_INCREMENT, BALL_MAX_SPEED)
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
