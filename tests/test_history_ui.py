"""Rendering and formatting tests for the Match History screen."""

import pygame
import pytest

from config import (
    BASE_HEIGHT,
    BASE_WIDTH,
    COLOR_BG,
    COLOR_OVERLAY_BG,
    FONT_BANNER_RATIO,
    FONT_HUD_RATIO,
    FONT_LABEL_RATIO,
    FONT_MENU_RATIO,
    MIN_FONT_BANNER,
    MIN_FONT_HUD,
    MIN_FONT_LABEL,
    MIN_FONT_MENU,
)
from core.storage import (
    MAX_HISTORY_ENTRIES,
    RECORD_MODE_MULTIPLAYER,
    RECORD_MODE_SINGLE,
    MatchResult,
)
from ui.history import (
    _format_mode,
    _format_played_at,
    _format_result,
    _format_score,
    draw_history,
)
from ui.hud import draw_hint_strip


def _font_size(ratio: float, min_size: int, ui_scale: float) -> int:
    """Match GameState proportional font scaling."""
    return max(min_size, round(BASE_HEIGHT * ratio * ui_scale))


def _make_render_env(
    win_w: int,
    win_h: int,
    *,
    back_y_frac: float = 0.815,
) -> dict[str, object]:
    """Create surface, fonts, overlay, hint strip, and back rect for draw_history."""
    ui_scale = min(win_w / BASE_WIDTH, win_h / BASE_HEIGHT)
    surface = pygame.Surface((win_w, win_h))
    surface.fill(COLOR_BG)
    overlay = pygame.Surface((win_w, win_h), pygame.SRCALPHA)
    overlay.fill(COLOR_OVERLAY_BG)

    banner_font = pygame.font.SysFont(
        "consolas", _font_size(FONT_BANNER_RATIO, MIN_FONT_BANNER, ui_scale), bold=True
    )
    menu_font = pygame.font.SysFont(
        "consolas", _font_size(FONT_MENU_RATIO, MIN_FONT_MENU, ui_scale), bold=True
    )
    hud_font = pygame.font.SysFont(
        "consolas", _font_size(FONT_HUD_RATIO, MIN_FONT_HUD, ui_scale)
    )
    label_font = pygame.font.SysFont(
        "consolas", _font_size(FONT_LABEL_RATIO, MIN_FONT_LABEL, ui_scale), bold=True
    )

    hint_h = max(24, round(win_h * 0.06))
    hint_strip = pygame.Surface((win_w, hint_h), pygame.SRCALPHA)
    hint_strip.fill((0, 0, 18, 150))

    back_w = max(140, round(260 * ui_scale))
    back_h = max(26, round(42 * ui_scale))
    back_rect = pygame.Rect(0, 0, back_w, back_h)
    back_rect.center = (win_w // 2, round(win_h * back_y_frac))

    def _hint(target: pygame.Surface) -> None:
        draw_hint_strip(
            target,
            win_h=win_h,
            hint_strip=hint_strip,
            hud_font=hud_font,
            audio_muted=False,
        )

    return {
        "surface": surface,
        "win_w": win_w,
        "win_h": win_h,
        "ui_scale": ui_scale,
        "overlay": overlay,
        "banner_font": banner_font,
        "menu_font": menu_font,
        "hud_font": hud_font,
        "label_font": label_font,
        "back_rect": back_rect,
        "draw_hint_strip": _hint,
    }


def _sample_history() -> list[MatchResult]:
    """Build 10 varied match results covering modes, difficulties, series, and dates."""
    return [
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p1",
            p1_score=5,
            p2_score=3,
            win_score=5,
            series_length=3,
            p1_games=2,
            p2_games=1,
            longest_rally=16,
            difficulty="hard",
            played_at="2026-12-29T08:02:00Z",
        ),
        MatchResult(
            mode=RECORD_MODE_MULTIPLAYER,
            winner="p2",
            p1_score=4,
            p2_score=7,
            win_score=7,
            series_length=5,
            p1_games=1,
            p2_games=3,
            longest_rally=22,
            difficulty=None,
            played_at="2026-12-28T23:45:00+02:00",
        ),
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p2",
            p1_score=1,
            p2_score=5,
            win_score=5,
            series_length=1,
            longest_rally=9,
            difficulty="medium",
            played_at="2026-12-28T19:10:00",
        ),
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p1",
            p1_score=3,
            p2_score=0,
            win_score=3,
            series_length=1,
            longest_rally=5,
            difficulty="easy",
            played_at="",
        ),
        MatchResult(
            mode=RECORD_MODE_MULTIPLAYER,
            winner="p1",
            p1_score=5,
            p2_score=4,
            win_score=5,
            series_length=3,
            p1_games=2,
            p2_games=0,
            longest_rally=13,
            difficulty=None,
            played_at="2026-12-27",
        ),
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p1",
            p1_score=7,
            p2_score=6,
            win_score=7,
            series_length=5,
            p1_games=3,
            p2_games=2,
            longest_rally=27,
            difficulty="hard",
            played_at="2026-12-26T14:20:00Z",
        ),
        MatchResult(
            mode=RECORD_MODE_MULTIPLAYER,
            winner="p2",
            p1_score=2,
            p2_score=3,
            win_score=3,
            series_length=1,
            longest_rally=7,
            difficulty=None,
            played_at="2026-12-25T11:05:00Z",
        ),
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p2",
            p1_score=3,
            p2_score=5,
            win_score=5,
            series_length=3,
            p1_games=0,
            p2_games=2,
            longest_rally=11,
            difficulty=None,
            played_at="",
        ),
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p1",
            p1_score=5,
            p2_score=2,
            win_score=5,
            series_length=1,
            longest_rally=10,
            difficulty="medium",
            played_at="2026-12-24T17:30:00Z",
        ),
        MatchResult(
            mode=RECORD_MODE_MULTIPLAYER,
            winner="p1",
            p1_score=7,
            p2_score=5,
            win_score=7,
            series_length=5,
            p1_games=3,
            p2_games=1,
            longest_rally=18,
            difficulty=None,
            played_at="2026-12-23T20:00:00Z",
        ),
    ]


@pytest.mark.parametrize("size", [(1000, 600), (640, 400), (480, 300)])
@pytest.mark.parametrize("selected_back", [True, False])
def test_draw_history_empty_state_renders(
    size: tuple[int, int],
    selected_back: bool,
) -> None:
    """Empty-state history screen renders cleanly at all supported resolutions."""
    env = _make_render_env(*size)
    surface = env["surface"]
    assert isinstance(surface, pygame.Surface)
    blank_bytes = pygame.image.tobytes(surface, "RGB")

    hint_calls = 0
    orig_hint = env["draw_hint_strip"]

    def _counting_hint(target: pygame.Surface) -> None:
        nonlocal hint_calls
        hint_calls += 1
        orig_hint(target)  # type: ignore[operator]

    env["draw_hint_strip"] = _counting_hint
    draw_history(history=[], selected_back=selected_back, **env)  # type: ignore[arg-type]

    assert hint_calls == 1
    assert pygame.image.tobytes(surface, "RGB") != blank_bytes


@pytest.mark.parametrize("size", [(1000, 600), (640, 400), (480, 300)])
def test_draw_history_full_ten_entries_renders(size: tuple[int, int]) -> None:
    """Full 10-entry mixed history renders cleanly across supported resolutions."""
    env = _make_render_env(*size)
    empty_env = _make_render_env(*size)

    draw_history(history=[], selected_back=True, **empty_env)  # type: ignore[arg-type]
    draw_history(history=_sample_history(), selected_back=True, **env)  # type: ignore[arg-type]

    full_bytes = pygame.image.tobytes(env["surface"], "RGB")  # type: ignore[arg-type]
    empty_bytes = pygame.image.tobytes(empty_env["surface"], "RGB")  # type: ignore[arg-type]
    assert full_bytes != empty_bytes


def test_draw_history_caps_at_max_entries() -> None:
    """Passing more than MAX_HISTORY_ENTRIES draws identically to the first 10."""
    entries = _sample_history()
    extra = entries + [entries[0], entries[1]]
    assert len(extra) == MAX_HISTORY_ENTRIES + 2

    env_ten = _make_render_env(1000, 600)
    env_twelve = _make_render_env(1000, 600)
    draw_history(history=entries, selected_back=True, **env_ten)  # type: ignore[arg-type]
    draw_history(history=extra, selected_back=True, **env_twelve)  # type: ignore[arg-type]

    assert pygame.image.tobytes(env_ten["surface"], "RGB") == pygame.image.tobytes(  # type: ignore[arg-type]
        env_twelve["surface"], "RGB"
    )


def test_draw_history_selected_back_toggles_visual_state() -> None:
    """Changing selected_back visibly updates the Back button."""
    env_selected = _make_render_env(1000, 600)
    env_unselected = _make_render_env(1000, 600)
    sample = _sample_history()
    draw_history(history=sample, selected_back=True, **env_selected)  # type: ignore[arg-type]
    draw_history(history=sample, selected_back=False, **env_unselected)  # type: ignore[arg-type]

    assert pygame.image.tobytes(env_selected["surface"], "RGB") != pygame.image.tobytes(  # type: ignore[arg-type]
        env_unselected["surface"], "RGB"
    )


def test_draw_history_handles_extreme_values_and_tight_back_rect() -> None:
    """Huge scores, long invalid timestamps, and a high back_rect still render safely."""
    env = _make_render_env(480, 300, back_y_frac=0.725)
    extreme = [
        MatchResult(
            mode=RECORD_MODE_SINGLE,
            winner="p1",
            p1_score=9999,
            p2_score=9998,
            win_score=9999,
            series_length=5,
            p1_games=3,
            p2_games=2,
            longest_rally=1234,
            difficulty="medium",
            played_at="not-a-valid-iso-timestamp-at-all-2026",
        )
    ] * MAX_HISTORY_ENTRIES
    draw_history(history=extreme, selected_back=False, **env)  # type: ignore[arg-type]


def test_history_formatting_helpers() -> None:
    """Formatting helpers produce concise labels for all modes, winners, and dates."""
    single_hard = MatchResult(
        mode=RECORD_MODE_SINGLE,
        winner="p2",
        p1_score=2,
        p2_score=5,
        win_score=5,
        series_length=3,
        p1_games=1,
        p2_games=2,
        difficulty="hard",
    )
    single_none = MatchResult(
        mode=RECORD_MODE_SINGLE,
        winner="p1",
        p1_score=5,
        p2_score=1,
        win_score=5,
    )
    multi = MatchResult(
        mode=RECORD_MODE_MULTIPLAYER,
        winner="p2",
        p1_score=3,
        p2_score=5,
        win_score=5,
        series_length=5,
        p1_games=0,
        p2_games=3,
    )

    assert _format_mode(single_hard) == "1P HARD"
    assert _format_mode(single_none) == "1P"
    assert _format_mode(multi) == "2P"

    assert _format_result(single_hard)[0] == "AI WIN"
    assert _format_result(single_none)[0] == "P1 WIN"
    assert _format_result(multi)[0] == "P2 WIN"

    assert _format_score(single_none) == "5-1"
    assert _format_score(single_hard) == "2-5 (1-2)"
    assert _format_score(multi) == "3-5 (0-3)"

    assert _format_played_at("2026-12-29T08:02:00Z") == "12-29 08:02"
    assert _format_played_at("2026-12-29") == "2026-12-29"
    assert _format_played_at("") == "—"
    assert _format_played_at("   ") == "—"
    assert _format_played_at("custom-tag") == "custom-tag"
