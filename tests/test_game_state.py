"""Unit tests for GameState match rules, scoring, rematch reset, and pause/resume."""

from collections import defaultdict
import json
from pathlib import Path
from typing import Literal

import pygame
import pytest

from config import WIN_SCORE
from core import GameMode, GamePhase, GameState
import core.game_state as game_state_module
from core.storage import (
    MAX_HISTORY_ENTRIES,
    RECORD_MODE_MULTIPLAYER,
    RECORD_MODE_SINGLE,
    MatchResult,
    ModeRecords,
    load_history,
    load_records,
    load_sound_settings,
)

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
    [
        GamePhase.MENU,
        GamePhase.PAUSED,
        GamePhase.AUDIO_SETTINGS,
        GamePhase.HISTORY,
        GamePhase.GAME_OVER,
    ],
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

    state._open_history()
    state.history = []
    state.render(surface)

    state.history = [
        MatchResult(
            mode=RECORD_MODE_SINGLE if i % 2 == 0 else RECORD_MODE_MULTIPLAYER,
            winner="p1" if i % 3 else "p2",
            p1_score=5,
            p2_score=i % 5,
            win_score=5,
            series_length=3 if i % 2 == 0 else 1,
            p1_games=2 if i % 2 == 0 else 1,
            p2_games=1 if i % 2 == 0 else 0,
            longest_rally=6 + i,
            difficulty="medium" if i % 2 == 0 else None,
            played_at=f"2026-12-29T08:{i:02d}:00",
        )
        for i in range(MAX_HISTORY_ENTRIES)
    ]
    state.render(surface)

    state.phase = GamePhase.GAME_OVER
    state.winner = "p1"
    state.render(surface)

    state.winner = "p2"
    state.render(surface)

    state.mode = GameMode.TWO_PLAYER
    state.render(surface)


def test_drag_music_slider_updates_without_preview(monkeypatch: pytest.MonkeyPatch) -> None:
    """Dragging the music slider tracks mouse X (including clamped ends) without SFX preview."""
    state = GameState()
    state._open_audio_settings(GamePhase.MENU)
    bar = state._audio_bar_rects[0]
    previews = 0

    def _count_preview() -> bool:
        nonlocal previews
        previews += 1
        return True

    monkeypatch.setattr(state.audio, "play_sfx_preview", _count_preview)

    start_pos = (bar.left + round(bar.width * 0.2), bar.centery)
    mid_pos = (bar.left + round(bar.width * 0.8), bar.centery + 40)
    beyond_pos = (bar.right + 120, bar.centery)

    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=start_pos))
    assert state._dragging_slider == 0
    assert state.audio.music_volume == pytest.approx(0.2)

    state.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=mid_pos, rel=(0, 0), buttons=(1, 0, 0))
    )
    assert state.audio.music_volume == pytest.approx(0.8)

    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=beyond_pos))
    assert state._dragging_slider is None
    assert state.audio.music_volume == pytest.approx(1.0)
    assert previews == 0


def test_drag_sfx_slider_plays_preview_on_release_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """SFX preview sound plays once when releasing the slider, not on press or drag."""
    state = GameState()
    state._open_audio_settings(GamePhase.MENU)
    bar = state._audio_bar_rects[1]
    previews = 0

    def _count_preview() -> bool:
        nonlocal previews
        previews += 1
        return True

    monkeypatch.setattr(state.audio, "play_sfx_preview", _count_preview)

    start_pos = (bar.left + round(bar.width * 0.25), bar.centery)
    mid_pos = (bar.left + round(bar.width * 0.5), bar.centery)
    end_pos = (bar.left - 80, bar.centery)

    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=start_pos))
    assert state._dragging_slider == 1
    assert state.audio.sfx_volume == pytest.approx(0.25)
    assert previews == 0

    state.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=mid_pos, rel=(0, 0), buttons=(1, 0, 0))
    )
    assert state.audio.sfx_volume == pytest.approx(0.5)
    assert previews == 0

    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=end_pos))
    assert state._dragging_slider is None
    assert state.audio.sfx_volume == pytest.approx(0.0)
    assert previews == 1


def test_motion_without_left_button_or_active_drag_does_not_adjust_slider() -> None:
    """Unheld motion or dragging started outside a slider leaves volumes unchanged."""
    state = GameState()
    state._open_audio_settings(GamePhase.MENU)
    bar = state._audio_bar_rects[0]
    initial_music = state.audio.music_volume
    initial_sfx = state.audio.sfx_volume

    # Held left button, but drag did not originate on a slider
    state.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=bar.midright, rel=(0, 0), buttons=(1, 0, 0))
    )
    assert state.audio.music_volume == pytest.approx(initial_music)
    assert state.audio.sfx_volume == pytest.approx(initial_sfx)

    # Active drag cleared if left button is no longer held on MOUSEMOTION
    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=bar.center))
    assert state._dragging_slider == 0
    after_press = state.audio.music_volume

    state.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=bar.midleft, rel=(0, 0), buttons=(0, 0, 0))
    )
    assert state._dragging_slider is None
    assert state.audio.music_volume == pytest.approx(after_press)


def test_closing_audio_settings_clears_slider_drag(monkeypatch: pytest.MonkeyPatch) -> None:
    """Escaping out of Sound Settings while dragging cancels the drag cleanly."""
    state = GameState()
    state._open_audio_settings(GamePhase.MENU)
    bar = state._audio_bar_rects[1]
    previews = 0

    def _count_preview() -> bool:
        nonlocal previews
        previews += 1
        return True

    monkeypatch.setattr(state.audio, "play_sfx_preview", _count_preview)

    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=bar.center))
    assert state._dragging_slider == 1
    state.handle_event(_key_event(pygame.K_ESCAPE))
    assert state.phase == GamePhase.MENU
    assert state._dragging_slider is None

    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=bar.center))
    assert previews == 0


def test_sound_settings_survive_restart(tmp_path: Path) -> None:
    """Volumes and mute state adjusted in one GameState load in a fresh GameState."""
    settings_path = tmp_path / ".rebound.json"
    first = GameState(settings_path=settings_path)
    first._open_audio_settings(GamePhase.MENU)

    # Drag music slider to 80% and release
    music_bar = first._audio_bar_rects[0]
    music_pos = (music_bar.left + round(music_bar.width * 0.8), music_bar.centery)
    first.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=music_pos))
    first.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=music_pos))

    # Adjust SFX slider with keyboard down one step (0.65 -> 0.60)
    first._audio_menu_index = 1
    first.handle_event(_key_event(pygame.K_LEFT))

    # Toggle mute globally with V
    first.handle_event(_key_event(pygame.K_v))

    restarted = GameState(settings_path=settings_path)
    assert restarted.audio.music_volume == pytest.approx(0.8)
    assert restarted.audio.sfx_volume == pytest.approx(0.6)
    assert restarted.audio.muted is True


def test_sound_settings_saved_when_dragging_and_closing_with_esc(tmp_path: Path) -> None:
    """Escaping while dragging persists the adjusted slider position."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state._open_audio_settings(GamePhase.MENU)

    music_bar = state._audio_bar_rects[0]
    music_pos = (music_bar.left + round(music_bar.width * 0.2), music_bar.centery)
    state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=music_pos))
    state.handle_event(_key_event(pygame.K_ESCAPE))

    restarted = GameState(settings_path=settings_path)
    assert restarted.audio.music_volume == pytest.approx(0.2)


def _win_match(state: GameState, mode: GameMode, winner: Literal["p1", "p2"], rally: int) -> None:
    """Play through WIN_SCORE goals for winner with a specified longest rally."""
    state.start_match(mode)
    state.longest_rally = rally
    for _ in range(WIN_SCORE):
        _score_goal(state, winner)
    assert state.phase == GamePhase.GAME_OVER
    assert state.winner == winner


def test_match_results_persist_separately_per_mode_and_reload(tmp_path: Path) -> None:
    """Winning updates only the active mode's wins/best rally and reloads on restart."""
    settings_path = tmp_path / ".rebound.json"
    first = GameState(settings_path=settings_path)
    first._toggle_mute()

    _win_match(first, GameMode.SINGLE_PLAYER, "p1", rally=6)
    _win_match(first, GameMode.SINGLE_PLAYER, "p2", rally=3)

    assert first.records[RECORD_MODE_SINGLE] == ModeRecords(best_rally=6, p1_wins=1, p2_wins=1)
    assert first.records[RECORD_MODE_MULTIPLAYER] == ModeRecords()

    reloaded = GameState(settings_path=settings_path)
    assert reloaded.records[RECORD_MODE_SINGLE] == ModeRecords(best_rally=6, p1_wins=1, p2_wins=1)
    assert reloaded.records[RECORD_MODE_MULTIPLAYER] == ModeRecords()
    assert reloaded.audio.muted is True

    _win_match(reloaded, GameMode.TWO_PLAYER, "p2", rally=9)
    _win_match(reloaded, GameMode.TWO_PLAYER, "p1", rally=4)

    expected = {
        RECORD_MODE_SINGLE: ModeRecords(best_rally=6, p1_wins=1, p2_wins=1),
        RECORD_MODE_MULTIPLAYER: ModeRecords(best_rally=9, p1_wins=1, p2_wins=1),
    }
    assert reloaded.records == expected
    assert load_records(settings_path) == expected
    assert load_sound_settings(settings_path).muted is True

    raw = json.loads(settings_path.read_text(encoding="utf-8"))
    assert raw["records"] == {
        "single": {"best_rally": 6, "p1_wins": 1, "p2_wins": 1},
        "multiplayer": {"best_rally": 9, "p1_wins": 1, "p2_wins": 1},
    }


def test_default_settings_path_uses_isolated_file(isolate_settings_file: Path) -> None:
    """Default GameState writes records to the isolated test path, not ~/.rebound.json."""
    state = GameState()
    _win_match(state, GameMode.SINGLE_PLAYER, "p1", rally=5)

    assert isolate_settings_file.exists()
    assert load_records(isolate_settings_file)[RECORD_MODE_SINGLE] == ModeRecords(
        best_rally=5, p1_wins=1, p2_wins=0
    )


def test_game_over_renders_mode_specific_records(tmp_path: Path) -> None:
    """Game Over displays the active mode's saved best rally and win counts."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state.records[RECORD_MODE_SINGLE] = ModeRecords(best_rally=6, p1_wins=2, p2_wins=1)
    state.records[RECORD_MODE_MULTIPLAYER] = ModeRecords(best_rally=9, p1_wins=1, p2_wins=4)

    rendered_texts: list[str] = []
    real_font = state._hud_font

    class _FontSpy:
        def render(self, text: str, *args: object, **kwargs: object) -> pygame.Surface:
            rendered_texts.append(text)
            return real_font.render(text, *args, **kwargs)

    state._hud_font = _FontSpy()  # type: ignore[assignment]
    surface = pygame.Surface((state.win_w, state.win_h))

    state.mode = GameMode.SINGLE_PLAYER
    state.phase = GamePhase.GAME_OVER
    state.winner = "p1"
    state.render(surface)
    assert "BEST RALLY: 6  •  WINS: P1 2 - AI 1" in rendered_texts

    rendered_texts.clear()
    state.mode = GameMode.TWO_PLAYER
    state.winner = "p2"
    state.render(surface)
    assert "BEST RALLY: 9  •  WINS: P1 1 - P2 4" in rendered_texts


def test_score_target_defaults_and_cycles_with_keys_and_clicks() -> None:
    """Default target is WIN_SCORE and can be changed via clicking pills or pressing Q/E."""
    state = GameState()
    assert state.win_score == WIN_SCORE == 5

    # Click pills across both modes
    for target in (3, 7, 5):
        pos = state._win_score_rects[target].center
        state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        assert state.win_score == target

    # Click works even while Multiplayer Mode is active
    state.mode = GameMode.TWO_PLAYER
    state.menu_index = 1
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=state._win_score_rects[3].center
        )
    )
    assert state.win_score == 3

    # Q/E wrap across (3, 5, 7) regardless of menu selection
    state.handle_event(_key_event(pygame.K_q))
    assert state.win_score == 7
    state.handle_event(_key_event(pygame.K_e))
    assert state.win_score == 3
    state.handle_event(_key_event(pygame.K_e))
    assert state.win_score == 5

    # Unknown custom value snaps cleanly back to first option on cycle
    state.win_score = 4
    state.handle_event(_key_event(pygame.K_e))
    assert state.win_score == 3


def test_menu_subtitle_tracks_selected_score_target() -> None:
    """Menu subtitle reflects the player-selected score target (3, 5, or 7)."""
    state = GameState()
    rendered_texts: list[str] = []
    real_font = state._hud_font

    class _FontSpy:
        def render(self, text: str, *args: object, **kwargs: object) -> pygame.Surface:
            rendered_texts.append(text)
            return real_font.render(text, *args, **kwargs)

    state._hud_font = _FontSpy()  # type: ignore[assignment]
    surface = pygame.Surface((state.win_w, state.win_h))

    for target in (3, 5, 7):
        rendered_texts.clear()
        state.win_score = target
        state.render(surface)
        assert f"FIRST TO {target} WINS" in rendered_texts


@pytest.mark.parametrize("target", [3, 7])
def test_match_ends_at_selected_score_target_and_preserves_it(target: int) -> None:
    """Match ends exactly at the chosen score target and keeps it after rematch or menu."""
    state = GameState()
    state.win_score = target
    state.start_match(GameMode.TWO_PLAYER)

    for _ in range(target - 1):
        _score_goal(state, "p1")
        assert state.phase == GamePhase.COUNTDOWN
        assert state.winner is None

    _score_goal(state, "p1")
    assert state.phase == GamePhase.GAME_OVER
    assert state.winner == "p1"
    assert state.p1_score == target

    # Rematch preserves target
    state.handle_event(_key_event(pygame.K_r))
    assert state.phase == GamePhase.COUNTDOWN
    assert state.win_score == target
    assert state.p1_score == 0

    # Returning to menu preserves target
    state.return_to_menu()
    assert state.phase == GamePhase.MENU
    assert state.win_score == target


def test_series_selector_defaults_clicks_and_cycles() -> None:
    """Series format defaults to BO1 and updates cleanly via clicking pills or Z/C keys."""
    state = GameState()
    assert state.series_length == 1

    # Click BO3, BO5, BO1 pills across both modes
    for length in (3, 5, 1):
        pos = state._series_rects[length].center
        state.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        assert state.series_length == length

    state.mode = GameMode.TWO_PLAYER
    state.menu_index = 1
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=state._series_rects[3].center)
    )
    assert state.series_length == 3

    # Z/C cycle and wrap across (1, 3, 5)
    state.handle_event(_key_event(pygame.K_z))
    assert state.series_length == 1
    state.handle_event(_key_event(pygame.K_z))
    assert state.series_length == 5
    state.handle_event(_key_event(pygame.K_c))
    assert state.series_length == 1

    # Unknown value snaps back to BO1 on cycle
    state.series_length = 7
    state.handle_event(_key_event(pygame.K_c))
    assert state.series_length == 1

    # Subtitle reflects BO1 vs BO3/BO5
    rendered_texts: list[str] = []
    real_font = state._hud_font

    class _FontSpy:
        def render(self, text: str, *args: object, **kwargs: object) -> pygame.Surface:
            rendered_texts.append(text)
            return real_font.render(text, *args, **kwargs)

    state._hud_font = _FontSpy()  # type: ignore[assignment]
    surface = pygame.Surface((state.win_w, state.win_h))

    state.series_length = 1
    state.render(surface)
    assert f"FIRST TO {state.win_score} WINS" in rendered_texts

    for length in (3, 5):
        rendered_texts.clear()
        state.series_length = length
        state.render(surface)
        assert f"FIRST TO {state.win_score}  •  BEST OF {length}" in rendered_texts


def _win_game(state: GameState, winner: Literal["p1", "p2"], rally: int = 0) -> None:
    """Play through win_score goals for winner inside the active game."""
    state.longest_rally = rally
    for _ in range(state.win_score):
        _score_goal(state, winner)
    assert state.phase == GamePhase.GAME_OVER
    assert state.winner == winner


def test_bo3_full_series_flow_hud_and_records(tmp_path: Path) -> None:
    """BO3 tracks games won in HUD, waits until 2 game wins to increment record wins, and saves."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state.win_score = 3
    state.series_length = 3
    state.start_match(GameMode.SINGLE_PLAYER)

    # Game 1 -> P1 wins (1-0): series still open, win count not incremented yet, PB rally saved
    _win_game(state, "p1", rally=8)
    assert state.p1_games_won == 1
    assert state.p2_games_won == 0
    assert state.series_winner is None
    assert state.records[RECORD_MODE_SINGLE] == ModeRecords(best_rally=8, p1_wins=0, p2_wins=0)

    # HUD displays games won for BO3
    rendered_labels: list[str] = []
    real_label_font = state._label_font

    class _LabelSpy:
        def render(self, text: str, *args: object, **kwargs: object) -> pygame.Surface:
            rendered_labels.append(text)
            return real_label_font.render(text, *args, **kwargs)

    state._label_font = _LabelSpy()  # type: ignore[assignment]
    surface = pygame.Surface((state.win_w, state.win_h))
    state.render(surface)
    assert "P1  [1]" in rendered_labels
    assert "[0]  AI (MEDIUM)" in rendered_labels
    assert "SINGLE MODE  •  BO3" in rendered_labels
    state._label_font = real_label_font

    # Enter advances to Game 2 while keeping games won
    state.handle_event(_key_event(pygame.K_RETURN))
    assert state.phase == GamePhase.COUNTDOWN
    assert state.p1_games_won == 1
    assert state.p2_games_won == 0
    assert state.p1_score == 0
    assert state.longest_rally == 0

    # Game 2 -> AI wins (1-1): series still open, win counts still 0
    _win_game(state, "p2", rally=4)
    assert state.p1_games_won == 1
    assert state.p2_games_won == 1
    assert state.series_winner is None
    assert state.records[RECORD_MODE_SINGLE] == ModeRecords(best_rally=8, p1_wins=0, p2_wins=0)

    # N advances to Game 3
    state.handle_event(_key_event(pygame.K_n))
    assert state.phase == GamePhase.COUNTDOWN

    # Game 3 -> P1 wins (2-1): series ends and record wins increment once
    _win_game(state, "p1", rally=5)
    assert state.p1_games_won == 2
    assert state.p2_games_won == 1
    assert state.series_winner == "p1"
    expected = ModeRecords(best_rally=8, p1_wins=1, p2_wins=0)
    assert state.records[RECORD_MODE_SINGLE] == expected
    assert load_records(settings_path)[RECORD_MODE_SINGLE] == expected


def test_bo5_requires_three_games_to_win(tmp_path: Path) -> None:
    """BO5 requires three game wins before declaring series_winner and saving a win."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state.win_score = 3
    state.series_length = 5
    state.start_match(GameMode.TWO_PLAYER)

    _win_game(state, "p2", rally=3)
    assert state.series_winner is None
    assert state.p2_games_won == 1
    state.handle_event(_key_event(pygame.K_SPACE))

    _win_game(state, "p2", rally=6)
    assert state.series_winner is None
    assert state.p2_games_won == 2
    assert state.records[RECORD_MODE_MULTIPLAYER].p2_wins == 0
    state.handle_event(_key_event(pygame.K_n))

    _win_game(state, "p2", rally=4)
    assert state.series_winner == "p2"
    assert state.p2_games_won == 3
    assert state.records[RECORD_MODE_MULTIPLAYER] == ModeRecords(
        best_rally=6, p1_wins=0, p2_wins=1
    )


def test_restart_mid_series_and_return_to_menu_reset_games_won() -> None:
    """Pressing R mid-series or returning to menu clears games won while keeping BO setting."""
    state = GameState()
    state.win_score = 3
    state.series_length = 3
    state.start_match(GameMode.TWO_PLAYER)

    _win_game(state, "p1", rally=4)
    assert state.p1_games_won == 1
    assert state.series_winner is None

    # R mid-series restarts the whole series
    state.handle_event(_key_event(pygame.K_r))
    assert state.phase == GamePhase.COUNTDOWN
    assert state.p1_games_won == 0
    assert state.p2_games_won == 0
    assert state.series_winner is None
    assert state.series_length == 3
    assert state.win_score == 3

    _win_game(state, "p2", rally=2)
    assert state.p2_games_won == 1

    # Return to menu clears games won and keeps BO3 + target
    state.return_to_menu()
    assert state.phase == GamePhase.MENU
    assert state.p1_games_won == 0
    assert state.p2_games_won == 0
    assert state.series_winner is None
    assert state.series_length == 3
    assert state.win_score == 3


@pytest.mark.parametrize("size", [(1000, 600), (640, 400), (480, 300)])
def test_series_screens_render_after_resize(size: tuple[int, int]) -> None:
    """BO3 menu, HUD, mid-series Game Over, and series-over Game Over render at all sizes."""
    state = GameState()
    state.series_length = 3
    state.resize(*size)
    surface = pygame.Surface((state.win_w, state.win_h))

    state.render(surface)

    state.start_match(GameMode.SINGLE_PLAYER)
    state.phase = GamePhase.PLAYING
    state.p1_games_won = 1
    state.p2_games_won = 0
    state.render(surface)

    state.phase = GamePhase.GAME_OVER
    state.winner = "p1"
    state.series_winner = None
    state.render(surface)

    state.p1_games_won = 2
    state.series_winner = "p1"
    state.render(surface)


def test_history_open_and_close_via_menu_and_shortcuts() -> None:
    """Match History opens via button click, Enter, or H and closes via keys or Back click."""
    state = GameState()

    # Click Match History button (index 3)
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=state._menu_button_rects[3].center)
    )
    assert state.phase == GamePhase.HISTORY
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=state._history_back_rect.center)
    )
    assert state.phase == GamePhase.MENU

    # Navigate up from 0 wraps to index 3, open with Enter, close with Esc
    state.menu_index = 0
    state.handle_event(_key_event(pygame.K_UP))
    assert state.menu_index == 3
    state.handle_event(_key_event(pygame.K_RETURN))
    assert state.phase == GamePhase.HISTORY
    state.handle_event(_key_event(pygame.K_ESCAPE))
    assert state.phase == GamePhase.MENU

    # Open with H, close with M / Enter / Space
    for close_key in (pygame.K_m, pygame.K_RETURN, pygame.K_SPACE):
        state.handle_event(_key_event(pygame.K_h))
        assert state.phase == GamePhase.HISTORY
        state.handle_event(_key_event(close_key))
        assert state.phase == GamePhase.MENU


def test_bo1_match_appends_history_and_reloads(tmp_path: Path) -> None:
    """Completing a BO1 match records one history entry that persists across restarts."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state.selected_difficulty = "hard"
    state.win_score = 3
    state.start_match(GameMode.SINGLE_PLAYER)

    _score_goal(state, "p2")
    _win_game(state, "p1", rally=11)

    assert len(state.history) == 1
    entry = state.history[0]
    assert entry.mode == RECORD_MODE_SINGLE
    assert entry.winner == "p1"
    assert entry.p1_score == 3
    assert entry.p2_score == 1
    assert entry.win_score == 3
    assert entry.series_length == 1
    assert entry.p1_games == 1
    assert entry.p2_games == 0
    assert entry.longest_rally == 11
    assert entry.difficulty == "hard"
    assert entry.played_at

    reloaded = GameState(settings_path=settings_path)
    assert reloaded.history == state.history
    assert load_history(settings_path) == state.history


def test_bo3_appends_one_history_entry_when_series_finishes(tmp_path: Path) -> None:
    """Mid-series games do not write history; series completion writes one summary entry."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state.win_score = 3
    state.series_length = 3
    state.start_match(GameMode.TWO_PLAYER)

    _win_game(state, "p1", rally=9)
    assert state.history == []
    assert load_history(settings_path) == []

    state.handle_event(_key_event(pygame.K_n))
    _win_game(state, "p2", rally=4)
    assert state.history == []
    assert load_history(settings_path) == []

    state.handle_event(_key_event(pygame.K_n))
    _score_goal(state, "p2")
    _win_game(state, "p1", rally=6)

    assert len(state.history) == 1
    entry = state.history[0]
    assert entry.mode == RECORD_MODE_MULTIPLAYER
    assert entry.winner == "p1"
    assert entry.p1_score == 3
    assert entry.p2_score == 1
    assert entry.series_length == 3
    assert entry.p1_games == 2
    assert entry.p2_games == 1
    assert entry.longest_rally == 9
    assert entry.difficulty is None


def test_history_keeps_last_ten_matches_newest_first(tmp_path: Path) -> None:
    """Completing 12 matches keeps only the 10 most recent entries, newest first."""
    settings_path = tmp_path / ".rebound.json"
    state = GameState(settings_path=settings_path)
    state.win_score = 3

    for match_idx in range(1, 13):
        state.start_match(GameMode.TWO_PLAYER)
        _win_game(state, "p1", rally=match_idx)

    assert len(state.history) == MAX_HISTORY_ENTRIES
    assert [entry.longest_rally for entry in state.history] == list(range(12, 2, -1))
    assert load_history(settings_path) == state.history


def test_game_state_uses_custom_font_and_falls_back_to_consolas(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GameState builds fonts via load_font (Chakra Petch) and falls back cleanly if missing."""
    import ui.fonts as fonts_module

    bundled = GameState()
    assert "chakra petch" in bundled._title_font.name.lower()
    assert "chakra petch" in bundled._hud_font.name.lower()
    surface = pygame.Surface((bundled.win_w, bundled.win_h))
    bundled.render(surface)

    monkeypatch.setattr(fonts_module, "FONTS_DIR", tmp_path / "missing_fonts")
    fallback = GameState()
    assert "chakra petch" not in fallback._title_font.name.lower()
    fallback.render(surface)


@pytest.mark.parametrize("size", [(1000, 600), (640, 400), (480, 300)])
def test_audio_slider_clears_labels_at_extremes(size: tuple[int, int]) -> None:
    """At 0% and 100%, the slider knob clears both row labels and the '100%' text."""
    state = GameState()
    state.resize(*size)
    pad_x = max(12, round(18 * state.ui_scale))
    pct_w = state._label_font.size("100%")[0]

    for row_idx, label in ((0, "MUSIC VOLUME"), (1, "SFX VOLUME")):
        row = state._audio_row_rects[row_idx]
        bar = state._audio_bar_rects[row_idx]
        knob_r = max(5, round(bar.height * 0.65))
        label_right = row.left + pad_x + state._label_font.size(label)[0]
        pct_left = row.right - pad_x - pct_w

        assert bar.left - knob_r > label_right
        assert bar.right + knob_r < pct_left
