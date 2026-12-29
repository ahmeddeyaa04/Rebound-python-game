"""In-game HUD, countdown, and bottom controls hint strip rendering."""

import math
from typing import Literal

import pygame

from config import (
    COLOR_ACCENT,
    COLOR_P1,
    COLOR_P2,
    COLOR_TEXT_DIM,
    COUNTDOWN_DURATION,
    COUNTDOWN_STEPS,
)


def draw_match_hud(
    surface: pygame.Surface,
    *,
    win_w: int,
    win_h: int,
    side_x: int,
    p2_text: str,
    mode_label: str,
    label_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    rally_count: int,
    audio_muted: bool,
    show_footer: bool = True,
    series_length: int = 1,
    p1_games_won: int = 0,
    p2_games_won: int = 0,
) -> None:
    """Draw player tags, mode badge, optional series score, and live rally footer."""
    top_y = max(8, round(win_h * 0.026))

    if series_length > 1:
        p1_text = f"P1  [{p1_games_won}]"
        p2_display = f"[{p2_games_won}]  {p2_text}"
        badge_text = f"{mode_label}  •  BO{series_length}"
    else:
        p1_text = "P1"
        p2_display = p2_text
        badge_text = mode_label

    p1_label = label_font.render(p1_text, True, COLOR_P1)
    p2_label = label_font.render(p2_display, True, COLOR_P2)
    mode_badge = label_font.render(badge_text, True, COLOR_TEXT_DIM)

    surface.blit(p1_label, (side_x, top_y))
    surface.blit(p2_label, (win_w - side_x - p2_label.get_width(), top_y))
    surface.blit(mode_badge, (win_w // 2 - mode_badge.get_width() // 2, top_y))

    if show_footer:
        sfx_label = "OFF" if audio_muted else "ON"
        hud_text = (
            f"RALLY: {rally_count} | "
            f"[P] Pause [R] Restart [M] Menu [V] SFX:{sfx_label} [F11]"
        )
        hud_surf = hud_font.render(hud_text, True, COLOR_TEXT_DIM)
        footer_y = win_h - hud_surf.get_height() - max(6, round(win_h * 0.017))
        surface.blit(hud_surf, (win_w // 2 - hud_surf.get_width() // 2, footer_y))


def draw_hint_strip(
    surface: pygame.Surface,
    *,
    win_h: int,
    hint_strip: pygame.Surface,
    hud_font: pygame.font.Font,
    audio_muted: bool,
) -> None:
    """Draw a subtle muted controls hint strip along the bottom edge."""
    strip_rect = hint_strip.get_rect(bottomleft=(0, win_h))
    surface.blit(hint_strip, strip_rect)

    muted_tag = " (MUTED)" if audio_muted else ""
    hint_text = f"P1: W/S  •  P2: ↑/↓  •  P: Pause  •  V: Mute{muted_tag}  •  F11: Fullscreen"
    hint_surf = hud_font.render(hint_text, True, (110, 125, 160))
    surface.blit(hint_surf, hint_surf.get_rect(center=strip_rect.center))


def draw_countdown(
    surface: pygame.Surface,
    *,
    win_w: int,
    win_h: int,
    countdown_timer: float,
    pending_serve_dir: Literal[-1, 1] | None,
    ball_radius: int,
    countdown_font: pygame.font.Font,
) -> None:
    """Display the 3.. 2.. 1.. serve countdown and serve direction indicator."""
    step_duration = COUNTDOWN_DURATION / COUNTDOWN_STEPS
    number = max(1, min(COUNTDOWN_STEPS, math.ceil(countdown_timer / step_duration)))

    cx = win_w // 2
    cy = win_h // 2

    count_surf = countdown_font.render(str(number), True, COLOR_ACCENT)
    count_y = cy - round(win_h * 0.125)
    surface.blit(count_surf, count_surf.get_rect(center=(cx, count_y)))

    # Draw subtle serve direction chevron scaled next to the ball
    dir_sign = pending_serve_dir if pending_serve_dir in (-1, 1) else 1
    tip_dist = max(16, round(ball_radius * 3.8))
    base_dist = max(10, round(ball_radius * 2.4))
    wing = max(4, round(ball_radius * 0.9))
    chevron = [
        (cx + dir_sign * tip_dist, cy),
        (cx + dir_sign * base_dist, cy - wing),
        (cx + dir_sign * base_dist, cy + wing),
    ]
    color = COLOR_P2 if dir_sign == 1 else COLOR_P1
    pygame.draw.polygon(surface, color, chevron)
