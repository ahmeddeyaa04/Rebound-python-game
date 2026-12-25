"""Unit tests for ball physics: walls, paddles, goals, and speed cap."""

import math

import pytest

from config import (
    BALL_MAX_BOUNCE_ANGLE_DEG,
    COLOR_P1,
    COLOR_P1_CORE,
    COLOR_P2,
    COLOR_P2_CORE,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
)
from entities import Ball, Paddle


def _make_arena() -> tuple[Ball, Paddle, Paddle]:
    """Create a default-sized ball and opposing centered paddles."""
    left_paddle = Paddle(COLOR_P1, COLOR_P1_CORE, "left", DEFAULT_WIDTH, DEFAULT_HEIGHT)
    right_paddle = Paddle(COLOR_P2, COLOR_P2_CORE, "right", DEFAULT_WIDTH, DEFAULT_HEIGHT)
    ball = Ball(DEFAULT_WIDTH, DEFAULT_HEIGHT)
    return ball, left_paddle, right_paddle


@pytest.mark.parametrize(
    ("start_y_offset", "vx", "vy", "expected_side", "expected_vy_sign"),
    [
        ("top", 300.0, -400.0, "top", 1.0),
        ("bottom", -300.0, 400.0, "bottom", -1.0),
    ],
)
def test_wall_bounce(
    start_y_offset: str,
    vx: float,
    vy: float,
    expected_side: str,
    expected_vy_sign: float,
) -> None:
    """Ball rebounds off top and bottom walls and stays clamped inside the arena."""
    ball, left_paddle, right_paddle = _make_arena()
    if start_y_offset == "top":
        ball.pos.update(DEFAULT_WIDTH / 2.0, ball.radius + 2.0)
    else:
        ball.pos.update(DEFAULT_WIDTH / 2.0, DEFAULT_HEIGHT - ball.radius - 2.0)
    ball.vel.update(vx, vy)
    ball.speed = ball.vel.length()

    result = ball.update(0.02, left_paddle, right_paddle)

    assert result.wall_hit is True
    assert result.paddle_hit is False
    assert result.scorer is None
    assert result.hit_side == expected_side
    assert ball.vel.x == pytest.approx(vx)
    assert ball.vel.y == pytest.approx(expected_vy_sign * abs(vy))
    assert ball.radius <= ball.pos.y <= DEFAULT_HEIGHT - ball.radius


@pytest.mark.parametrize("side", ["left", "right"])
def test_paddle_bounce_center(side: str) -> None:
    """Center paddle hit reverses horizontal direction, increments rally, and speeds up."""
    ball, left_paddle, right_paddle = _make_arena()
    ball.speed = ball.base_speed

    if side == "left":
        ball.pos.update(left_paddle.rect.right + ball.radius + 1.0, left_paddle.rect.centery)
        ball.vel.update(-ball.speed, 0.0)
    else:
        ball.pos.update(right_paddle.rect.left - ball.radius - 1.0, right_paddle.rect.centery)
        ball.vel.update(ball.speed, 0.0)

    result = ball.update(0.02, left_paddle, right_paddle)

    expected_speed = ball.base_speed * ball.speed_increment
    assert result.paddle_hit is True
    assert result.wall_hit is False
    assert result.scorer is None
    assert result.hit_side == side
    assert ball.rally_count == 1
    assert ball.speed == pytest.approx(expected_speed)
    assert ball.vel.length() == pytest.approx(expected_speed)
    assert ball.vel.y == pytest.approx(0.0)
    if side == "left":
        assert ball.vel.x > 0.0
        assert ball.pos.x >= left_paddle.rect.right + ball.radius
    else:
        assert ball.vel.x < 0.0
        assert ball.pos.x <= right_paddle.rect.left - ball.radius


def test_paddle_bounce_off_center_applies_spin_angle() -> None:
    """Off-center paddle contact deflects the ball by the proportional spin angle."""
    ball, left_paddle, right_paddle = _make_arena()
    half_height = left_paddle.rect.height / 2.0
    offset_ratio = 0.5
    ball.speed = ball.base_speed
    ball.pos.update(
        left_paddle.rect.right + ball.radius + 1.0,
        left_paddle.rect.centery + half_height * offset_ratio,
    )
    ball.vel.update(-ball.speed, 0.0)

    result = ball.update(0.02, left_paddle, right_paddle)

    expected_angle = math.radians(BALL_MAX_BOUNCE_ANGLE_DEG * offset_ratio)
    expected_speed = ball.base_speed * ball.speed_increment
    assert result.paddle_hit is True
    assert ball.vel.x == pytest.approx(math.cos(expected_angle) * expected_speed)
    assert ball.vel.y == pytest.approx(math.sin(expected_angle) * expected_speed)


@pytest.mark.parametrize(
    ("start_x", "vx", "expected_scorer"),
    [
        (2.0, -400.0, "p2"),
        (DEFAULT_WIDTH - 2.0, 400.0, "p1"),
    ],
)
def test_goal_on_each_side(start_x: float, vx: float, expected_scorer: str) -> None:
    """Ball exiting left awards P2 a point; exiting right awards P1 a point."""
    ball, left_paddle, right_paddle = _make_arena()
    ball.pos.update(start_x, DEFAULT_HEIGHT / 2.0)
    ball.vel.update(vx, 0.0)
    ball.speed = abs(vx)

    result = ball.update(0.05, left_paddle, right_paddle)

    assert result.scorer == expected_scorer
    assert result.paddle_hit is False


def test_speed_cap_after_repeated_paddle_hits() -> None:
    """Rally speed accelerates on each hit but never exceeds ball.max_speed."""
    ball, left_paddle, right_paddle = _make_arena()
    ball.speed = ball.base_speed

    for hit in range(30):
        if hit % 2 == 0:
            ball.pos.update(left_paddle.rect.right + ball.radius + 1.0, left_paddle.rect.centery)
            ball.vel.update(-ball.speed, 0.0)
        else:
            ball.pos.update(right_paddle.rect.left - ball.radius - 1.0, right_paddle.rect.centery)
            ball.vel.update(ball.speed, 0.0)

        result = ball.update(0.02, left_paddle, right_paddle)
        assert result.paddle_hit is True
        assert ball.speed <= ball.max_speed + 1e-9
        assert ball.vel.length() <= ball.max_speed + 1e-9

    assert ball.rally_count == 30
    assert ball.speed == pytest.approx(ball.max_speed)
    assert ball.vel.length() == pytest.approx(ball.max_speed)
