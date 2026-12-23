"""Lightweight impact particle system with proportional resizing support."""

from dataclasses import dataclass
import math
import random

import pygame

from config import (
    BASE_HEIGHT,
    BASE_WIDTH,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    PARTICLE_BASE_RADIUS_MAX,
    PARTICLE_BASE_RADIUS_MIN,
    PARTICLE_BASE_SPEED_MAX,
    PARTICLE_BASE_SPEED_MIN,
    PARTICLE_DRAG,
    PARTICLE_LIFETIME_MAX,
    PARTICLE_LIFETIME_MIN,
    PARTICLE_MAX_ACTIVE,
)


@dataclass(slots=True)
class Particle:
    """Single fading spark particle."""

    pos: pygame.Vector2
    vel: pygame.Vector2
    life: float
    max_life: float
    radius: float
    color: tuple[int, int, int]


class ParticleSystem:
    """Manages bursts of arcade spark particles with zero per-frame surface allocations."""

    def __init__(self, win_w: int = DEFAULT_WIDTH, win_h: int = DEFAULT_HEIGHT) -> None:
        self.win_w: int = win_w
        self.win_h: int = win_h
        self.scale_x: float = win_w / BASE_WIDTH
        self.scale_y: float = win_h / BASE_HEIGHT
        self.speed_scale: float = math.sqrt(self.scale_x * self.scale_y)
        self.size_scale: float = min(self.scale_x, self.scale_y)

        self._particles: list[Particle] = []
        # Reusable scratch SRCALPHA surfaces keyed by integer pixel radius
        self._sprite_cache: dict[int, pygame.Surface] = {}

    def resize(self, win_w: int, win_h: int, scale_x: float, scale_y: float) -> None:
        """Rescale active particles and future burst metrics when the window resizes."""
        old_size_scale = max(0.01, self.size_scale)

        self.win_w = win_w
        self.win_h = win_h
        self.scale_x = win_w / BASE_WIDTH
        self.scale_y = win_h / BASE_HEIGHT
        self.speed_scale = math.sqrt(self.scale_x * self.scale_y)
        self.size_scale = min(self.scale_x, self.scale_y)

        radius_ratio = self.size_scale / old_size_scale
        for p in self._particles:
            p.pos.x *= scale_x
            p.pos.y *= scale_y
            p.vel.x *= scale_x
            p.vel.y *= scale_y
            p.radius = max(1.0, p.radius * radius_ratio)

        self._sprite_cache.clear()

    def clear(self) -> None:
        """Remove all active particles."""
        self._particles.clear()

    @property
    def active_count(self) -> int:
        """Number of currently alive particles."""
        return len(self._particles)

    def emit_burst(
        self,
        x: float,
        y: float,
        count: int,
        color: tuple[int, int, int],
        *,
        speed_range: tuple[float, float] | None = None,
        lifetime_range: tuple[float, float] | None = None,
        size_range: tuple[float, float] | None = None,
        angle_range: tuple[float, float] | None = None,
    ) -> None:
        """Spawn a directional or radial burst of sparks scaled to the current window."""
        if count <= 0:
            return

        spd_min, spd_max = speed_range or (PARTICLE_BASE_SPEED_MIN, PARTICLE_BASE_SPEED_MAX)
        life_min, life_max = lifetime_range or (PARTICLE_LIFETIME_MIN, PARTICLE_LIFETIME_MAX)
        rad_min, rad_max = size_range or (PARTICLE_BASE_RADIUS_MIN, PARTICLE_BASE_RADIUS_MAX)
        ang_min, ang_max = angle_range or (0.0, math.tau)

        for _ in range(count):
            angle = random.uniform(ang_min, ang_max)
            speed = random.uniform(spd_min, spd_max) * self.speed_scale
            lifetime = random.uniform(life_min, life_max)
            radius = max(1.0, random.uniform(rad_min, rad_max) * self.size_scale)

            self._particles.append(
                Particle(
                    pos=pygame.Vector2(x, y),
                    vel=pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed),
                    life=lifetime,
                    max_life=lifetime,
                    radius=radius,
                    color=color,
                )
            )

        overflow = len(self._particles) - PARTICLE_MAX_ACTIVE
        if overflow > 0:
            del self._particles[:overflow]

    def update(self, dt: float) -> None:
        """Advance particle motion, damping, and lifetimes."""
        if dt <= 0.0 or not self._particles:
            return

        damping = math.exp(-PARTICLE_DRAG * dt)
        alive: list[Particle] = []

        for p in self._particles:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.pos += p.vel * dt
            p.vel *= damping
            alive.append(p)

        self._particles = alive

    def _get_scratch_surface(self, radius: int) -> pygame.Surface:
        """Return a reusable SRCALPHA scratch surface sized for the given radius."""
        surf = self._sprite_cache.get(radius)
        if surf is None:
            size = radius * 2
            surf = pygame.Surface((size, size), pygame.SRCALPHA)
            self._sprite_cache[radius] = surf
        return surf

    def draw(self, surface: pygame.Surface) -> None:
        """Render all active particles with shrinking radius and smooth alpha fade."""
        if not self._particles:
            return

        for p in self._particles:
            life_ratio = max(0.0, min(1.0, p.life / p.max_life))
            alpha = int(255 * life_ratio)
            if alpha <= 0:
                continue

            cur_radius = max(1, round(p.radius * (0.35 + 0.65 * life_ratio)))
            if cur_radius <= 1:
                px = round(p.pos.x) - 1
                py = round(p.pos.y) - 1
                scratch = self._get_scratch_surface(1)
                scratch.fill((0, 0, 0, 0))
                pygame.draw.circle(scratch, (*p.color, alpha), (1, 1), 1)
                surface.blit(scratch, (px, py))
                continue

            scratch = self._get_scratch_surface(cur_radius)
            scratch.fill((0, 0, 0, 0))
            pygame.draw.circle(scratch, (*p.color, alpha), (cur_radius, cur_radius), cur_radius)
            surface.blit(scratch, (round(p.pos.x) - cur_radius, round(p.pos.y) - cur_radius))
