"""Unit tests for GameState match rules, scoring, rematch reset, and pause/resume."""

from collections import defaultdict
from typing import Literal

import pygame
import pytest

from config import WIN_SCORE
from core import GameMode, GamePhase, GameState
import core.game_state as game_state_module

_NO_KEYS: defaultdict[int, bool] = defaultdict(bool)


def _key_event(key: int) -> pygame.event.Event:
    """Build a discrete Pygame KEYDOWN event."""
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def _score_goal(state: GameState, scorer: Literal["p1", "p2"]) -> None:
    """Force the ball across the opposing goal line during PLAYING."""
    state.phase = GamePhase.PLAYING
    state.screen_fx.reset()
    state._skip_next_dt = False
    if scorer == "p1":
        state.ball.pos.update(state.win_w - 2.0, state.win_h / 2.0)
        state.ball.vel.update(400.0, 0.0)
    else:
        state.ball.pos.update(2.0, state.win_h / 2.0)
        state.ball.vel.update(-400.0, 0.0)
    state.ball.speed = 400.0
    result = state.update(0.05, _NO_KEYS)
    assert result is not None
    assert result.scorer == scorer


@pytest.mark.parametrize(
    ("scorer", "expected_serve_dir"),
    [
        ("p1", 1),
        ("p2", -1),
    ],
)
def test_serve_toward_conceding_player(
    scorer: Literal["p1", "p2"],
    expected_serve_dir: int,
) -> None:
    """After a non-winning point, the next countdown serves toward who conceded."""
    state = GameState()
    state.start_match(GameMode.TWO_PLAYER)

    _score_goal(state, scorer)

    assert state.phase == GamePhase.COUNTDOWN
    assert state.pending_serve_dir == expected_serve_dir
    assert (state.ball.vel.x > 0.0) if expected_serve_dir == 1 else (state.ball.vel.x < 0.0)
    assert state.p1_score == (1 if scorer == "p1" else 0)
    assert state.p2_score == (1 if scorer == "p2" else 0)


@pytest.mark.parametrize("scorer", ["p1", "p2"])
def test_reach_win_score_ends_match(scorer: Literal["p1", "p2"]) -> None:
    """Reaching WIN_SCORE transitions to GAME_OVER and records the winner."""
    state = GameState()
    state.start_match(GameMode.TWO_PLAYER)

    for _ in range(WIN_SCORE - 1):
        _score_goal(state, scorer)
        assert state.phase == GamePhase.COUNTDOWN
        assert state.winner is None

    _score_goal(state, scorer)

    assert state.phase == GamePhase.GAME_OVER
    assert state.winner == scorer
    assert (state.p1_score if scorer == "p1" else state.p2_score) == WIN_SCORE


@pytest.mark.parametrize("rematch_key", [pygame.K_r, pygame.K_RETURN, pygame.K_SPACE])
def test_rematch_resets_match_and_preserves_mode_and_difficulty(rematch_key: int) -> None:
    """Triggering a rematch from GAME_OVER resets scores/stats/paddles and keeps settings."""
    state = GameState()
    state.selected_difficulty = "hard"
    state.start_match(GameMode.SINGLE_PLAYER)

    _score_goal(state, "p2")
    for _ in range(WIN_SCORE):
        _score_goal(state, "p1")
    assert state.phase == GamePhase.GAME_OVER

    state.longest_rally = 7
    state.left_paddle.rect.y = 0.0
    state.right_paddle.rect.y = 0.0

    keep_running = state.handle_event(_key_event(rematch_key))

    assert keep_running is True
    assert state.phase == GamePhase.COUNTDOWN
    assert state.mode == GameMode.SINGLE_PLAYER
    assert state.selected_difficulty == "hard"
    assert state.p1_score == 0
    assert state.p2_score == 0
    assert state.longest_rally == 0
    assert state.winner is None
    assert state.left_paddle.rect.y == pytest.approx(state.left_paddle.initial_y)
    assert state.right_paddle.rect.y == pytest.approx(state.right_paddle.initial_y)


def test_pause_and_resume_from_playing() -> None:
    """Pausing during PLAYING freezes ball physics and resuming restores PLAYING."""
    state = GameState()
    state.start_match(GameMode.TWO_PLAYER)
    state.phase = GamePhase.PLAYING
    state.ball.pos.update(state.win_w / 2.0, state.win_h / 2.0)
    state.ball.vel.update(300.0, 0.0)
    saved_pos = state.ball.pos.copy()

    assert state.handle_event(_key_event(pygame.K_p)) is True
    assert state.phase == GamePhase.PAUSED
    assert state.update(0.05, _NO_KEYS) is None
    assert state.ball.pos == saved_pos

    assert state.handle_event(_key_event(pygame.K_p)) is True
    assert state.phase == GamePhase.PLAYING
    # First update after resume intentionally skips dt spike.
    assert state.update(0.05, _NO_KEYS) is None
    assert state.ball.pos == saved_pos

    state.update(0.05, _NO_KEYS)
    assert state.ball.pos.x > saved_pos.x


def test_pause_and_resume_from_countdown() -> None:
    """Pausing during COUNTDOWN freezes the timer and resuming restores COUNTDOWN."""
    state = GameState()
    state.start_match(GameMode.TWO_PLAYER)
    assert state.phase == GamePhase.COUNTDOWN
    saved_timer = state.countdown_timer

    assert state.handle_event(_key_event(pygame.K_ESCAPE)) is True
    assert state.phase == GamePhase.PAUSED
    assert state.update(0.05, _NO_KEYS) is None
    assert state.countdown_timer == saved_timer

    assert state.handle_event(_key_event(pygame.K_RETURN)) is True
    assert state.phase == GamePhase.COUNTDOWN
    # First update after resume intentionally skips dt spike.
    assert state.update(0.05, _NO_KEYS) is None
    assert state.countdown_timer == saved_timer

    state.update(0.05, _NO_KEYS)
    assert state.countdown_timer < saved_timer


def test_menu_subtitle_uses_win_score(monkeypatch: pytest.MonkeyPatch) -> None:
    """Menu subtitle reflects the configured WIN_SCORE value."""
    monkeypatch.setattr(game_state_module, "WIN_SCORE", 3)
    state = GameState()
    rendered_texts: list[str] = []
    real_font = state._hud_font

    class _FontSpy:
        def render(self, text: str, *args: object, **kwargs: object) -> pygame.Surface:
            rendered_texts.append(text)
            return real_font.render(text, *args, **kwargs)

    state._hud_font = _FontSpy()  # type: ignore[assignment]
    surface = pygame.Surface((state.win_w, state.win_h))
    state.render(surface)

    assert "FIRST TO 3 WINS" in rendered_texts
    assert "FIRST TO 5 WINS" not in rendered_texts


@pytest.mark.parametrize("active_phase", [GamePhase.COUNTDOWN, GamePhase.PLAYING])
def test_window_focus_lost_pauses_active_match(active_phase: GamePhase) -> None:
    """WINDOWFOCUSLOST pauses the game during COUNTDOWN and PLAYING."""
    state = GameState()
    state.start_match(GameMode.TWO_PLAYER)
    state.phase = active_phase

    keep_running = state.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))

    assert keep_running is True
    assert state.phase == GamePhase.PAUSED
    assert state._paused_from == active_phase


@pytest.mark.parametrize(
    "inactive_phase",
    [GamePhase.MENU, GamePhase.PAUSED, GamePhase.AUDIO_SETTINGS, GamePhase.GAME_OVER],
)
def test_window_focus_lost_ignored_outside_active_match(inactive_phase: GamePhase) -> None:
    """WINDOWFOCUSLOST does not alter phase outside COUNTDOWN and PLAYING."""
    state = GameState()
    state.phase = inactive_phase
    state._paused_from = GamePhase.COUNTDOWN

    keep_running = state.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))

    assert keep_running is True
    assert state.phase == inactive_phase
    assert state._paused_from == GamePhase.COUNTDOWN


@pytest.mark.parametrize("size", [(1000, 600), (640, 400), (480, 300)])
def test_all_screens_render_after_resize(size: tuple[int, int]) -> None:
    """Every game phase renders cleanly at default, resized, and minimum window sizes."""
    state = GameState()
    state.resize(*size)
    surface = pygame.Surface((state.win_w, state.win_h))

    state.render(surface)

    state.start_match(GameMode.SINGLE_PLAYER)
    state.render(surface)

    state.phase = GamePhase.PLAYING
    state.render(surface)

    state._paused_from = GamePhase.COUNTDOWN
    state.phase = GamePhase.PAUSED
    state.render(surface)

    state._paused_from = GamePhase.PLAYING
    state.render(surface)

    state._open_audio_settings(GamePhase.MENU)
    state.render(surface)

    state._open_audio_settings(GamePhase.PAUSED)
    state.audio.muted = True
    state.render(surface)

    state.phase = GamePhase.GAME_OVER
    state.winner = "p1"
    state.render(surface)

    state.winner = "p2"
    state.render(surface)

    state.mode = GameMode.TWO_PLAYER
    state.render(surface)
