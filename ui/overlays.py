"""Pause, Sound Settings, and Game Over overlay rendering."""

from collections.abc import Callable
from typing import Literal

import pygame

from config import (
    COLOR_ACCENT,
    COLOR_NET,
    COLOR_P1,
    COLOR_P2,
    COLOR_TEXT,
    COLOR_TEXT_DIM,
)


def draw_paused(
    surface: pygame.Surface,
    *,
    win_w: int,
    win_h: int,
    overlay: pygame.Surface,
    banner_font: pygame.font.Font,
    menu_font: pygame.font.Font,
    hud_font: pygame.font.Font,
) -> None:
    """Render the pause overlay with quick access to Sound Settings."""
    surface.blit(overlay, (0, 0))
    cx = win_w // 2

    title_surf = banner_font.render("PAUSED", True, COLOR_ACCENT)
    surface.blit(title_surf, title_surf.get_rect(center=(cx, round(win_h * 0.34))))

    options = (
        ("Resume", "P / ESC / ENTER", 0.482),
        ("Sound Settings", "O", 0.562),
        ("Restart Match", "R", 0.642),
        ("Main Menu", "M", 0.722),
    )
    for idx, (label, shortcut, y_frac) in enumerate(options):
        text = f"{label}   [{shortcut}]"
        color = COLOR_TEXT if idx == 0 else COLOR_TEXT_DIM
        font = menu_font if idx == 0 else hud_font
        opt_surf = font.render(text, True, color)
        surface.blit(opt_surf, opt_surf.get_rect(center=(cx, round(win_h * y_frac))))


def draw_audio_settings(
    surface: pygame.Surface,
    *,
    win_w: int,
    win_h: int,
    ui_scale: float,
    overlay: pygame.Surface,
    banner_font: pygame.font.Font,
    menu_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    label_font: pygame.font.Font,
    row_rects: list[pygame.Rect],
    bar_rects: dict[int, pygame.Rect],
    selected_index: int,
    music_volume: float,
    sfx_volume: float,
    muted: bool,
    draw_hint_strip: Callable[[pygame.Surface], None],
) -> None:
    """Render the Sound Settings overlay with Music/SFX sliders and Mute toggle."""
    surface.blit(overlay, (0, 0))
    cx = win_w // 2

    title_surf = banner_font.render("SOUND SETTINGS", True, COLOR_ACCENT)
    surface.blit(title_surf, title_surf.get_rect(center=(cx, round(win_h * 0.22))))

    pad_x = max(12, round(18 * ui_scale))
    border_w = max(1, round(2 * ui_scale))
    row_radius = max(4, round(8 * ui_scale))
    bar_radius = max(3, round(6 * ui_scale))

    # Rows 0 & 1: Music Volume and SFX Volume sliders
    slider_specs = (
        (0, "MUSIC VOLUME", music_volume, COLOR_P1),
        (1, "SFX VOLUME", sfx_volume, COLOR_P2),
    )
    for row_idx, label, value, active_color in slider_specs:
        row_rect = row_rects[row_idx]
        bar_rect = bar_rects[row_idx]
        is_selected = selected_index == row_idx

        fill_color = (18, 28, 62) if is_selected else (8, 12, 36)
        border_color = COLOR_ACCENT if is_selected else COLOR_NET
        pygame.draw.rect(surface, fill_color, row_rect, border_radius=row_radius)
        pygame.draw.rect(
            surface, border_color, row_rect, width=border_w, border_radius=row_radius
        )

        lbl_color = COLOR_ACCENT if is_selected else COLOR_TEXT
        lbl_surf = label_font.render(label, True, lbl_color)
        surface.blit(
            lbl_surf, lbl_surf.get_rect(midleft=(row_rect.left + pad_x, row_rect.centery))
        )

        # Track background and filled bar (dimmed visually when muted)
        pygame.draw.rect(surface, (28, 38, 72), bar_rect, border_radius=bar_radius)
        bar_color = COLOR_TEXT_DIM if muted else active_color
        fill_w = round(bar_rect.width * value)
        if fill_w > 0:
            fill_rect = pygame.Rect(bar_rect.left, bar_rect.top, fill_w, bar_rect.height)
            pygame.draw.rect(surface, bar_color, fill_rect, border_radius=bar_radius)

        # Slider knob
        knob_x = bar_rect.left + fill_w
        knob_r = max(5, round(bar_rect.height * 0.65))
        pygame.draw.circle(surface, COLOR_TEXT, (knob_x, bar_rect.centery), knob_r)

        pct_text = f"{round(value * 100):3d}%"
        pct_color = COLOR_TEXT_DIM if muted else COLOR_TEXT
        pct_surf = label_font.render(pct_text, True, pct_color)
        surface.blit(
            pct_surf, pct_surf.get_rect(midright=(row_rect.right - pad_x, row_rect.centery))
        )

    # Row 2: Mute All toggle switch
    mute_row = row_rects[2]
    mute_selected = selected_index == 2
    pygame.draw.rect(
        surface,
        (18, 28, 62) if mute_selected else (8, 12, 36),
        mute_row,
        border_radius=row_radius,
    )
    pygame.draw.rect(
        surface,
        COLOR_ACCENT if mute_selected else COLOR_NET,
        mute_row,
        width=border_w,
        border_radius=row_radius,
    )
    mute_lbl = label_font.render("MUTE ALL", True, COLOR_ACCENT if mute_selected else COLOR_TEXT)
    surface.blit(
        mute_lbl, mute_lbl.get_rect(midleft=(mute_row.left + pad_x, mute_row.centery))
    )

    pill_w = max(58, round(86 * ui_scale))
    pill_h = max(20, round(28 * ui_scale))
    pill_rect = pygame.Rect(0, 0, pill_w, pill_h)
    pill_rect.midright = (mute_row.right - pad_x, mute_row.centery)
    pill_fill = (95, 24, 52) if muted else (18, 72, 92)
    pill_border = COLOR_P2 if muted else COLOR_P1
    pill_text = "ON" if muted else "OFF"
    pygame.draw.rect(surface, pill_fill, pill_rect, border_radius=bar_radius)
    pygame.draw.rect(surface, pill_border, pill_rect, width=border_w, border_radius=bar_radius)
    pill_surf = label_font.render(pill_text, True, COLOR_TEXT)
    surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

    # Row 3: Back button
    back_row = row_rects[3]
    back_selected = selected_index == 3
    pygame.draw.rect(
        surface,
        (18, 28, 62) if back_selected else (8, 12, 36),
        back_row,
        border_radius=row_radius,
    )
    pygame.draw.rect(
        surface,
        COLOR_ACCENT if back_selected else COLOR_NET,
        back_row,
        width=border_w,
        border_radius=row_radius,
    )
    back_label = "> BACK <" if back_selected else "BACK"
    back_surf = menu_font.render(
        back_label, True, COLOR_ACCENT if back_selected else COLOR_TEXT
    )
    surface.blit(back_surf, back_surf.get_rect(center=back_row.center))

    hint = "W/S: Select  •  A/D or ←/→: Adjust  •  M: Mute  •  Esc: Back"
    hint_surf = hud_font.render(hint, True, COLOR_TEXT_DIM)
    surface.blit(hint_surf, hint_surf.get_rect(center=(cx, round(win_h * 0.86))))
    draw_hint_strip(surface)


def draw_game_over(
    surface: pygame.Surface,
    *,
    win_w: int,
    win_h: int,
    overlay: pygame.Surface,
    banner_font: pygame.font.Font,
    title_font: pygame.font.Font,
    menu_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    winner: Literal["p1", "p2"] | None,
    is_single_player: bool,
    p1_score: int,
    p2_score: int,
    longest_rally: int,
    best_rally: int = 0,
    p1_wins: int = 0,
    p2_wins: int = 0,
    series_length: int = 1,
    p1_games_won: int = 0,
    p2_games_won: int = 0,
    series_winner: Literal["p1", "p2"] | None = None,
) -> None:
    """Render the winner banner, match/series stats, saved records, and controls."""
    surface.blit(overlay, (0, 0))
    cx = win_w // 2

    is_series = series_length > 1
    in_progress = is_series and series_winner is None
    game_num = max(1, p1_games_won + p2_games_won)
    games_to_win = series_length // 2 + 1

    if winner == "p1":
        base_winner = "PLAYER 1"
        banner_color = COLOR_P1
    elif is_single_player:
        base_winner = "AI"
        banner_color = COLOR_P2
    else:
        base_winner = "PLAYER 2"
        banner_color = COLOR_P2

    if in_progress:
        banner_text = f"{base_winner} WINS GAME {game_num}!"
    elif is_series:
        banner_text = f"{base_winner} WINS SERIES!"
    else:
        banner_text = f"{base_winner} WINS!"

    banner_surf = banner_font.render(banner_text, True, banner_color)
    surface.blit(banner_surf, banner_surf.get_rect(center=(cx, round(win_h * 0.30))))

    score_text = f"{p1_score}  -  {p2_score}"
    score_surf = title_font.render(score_text, True, COLOR_TEXT)
    surface.blit(score_surf, score_surf.get_rect(center=(cx, round(win_h * 0.45))))

    if is_series and not in_progress:
        stat_text = f"SERIES: {p1_games_won} - {p2_games_won}  •  RALLY: {longest_rally}"
    else:
        stat_text = f"LONGEST RALLY: {longest_rally}"
    rally_surf = menu_font.render(stat_text, True, COLOR_ACCENT)
    surface.blit(rally_surf, rally_surf.get_rect(center=(cx, round(win_h * 0.58))))

    if in_progress:
        sub_stat = f"SERIES: {p1_games_won} - {p2_games_won}  •  FIRST TO {games_to_win} GAMES"
        prompt = "N / ENTER: Next Game   |   R: Restart Series   |   M: Menu"
    else:
        p2_win_label = "AI" if is_single_player else "P2"
        sub_stat = f"BEST RALLY: {best_rally}  •  WINS: P1 {p1_wins} - {p2_win_label} {p2_wins}"
        prompt = "Press R to Rematch   |   Press M for Menu   |   ESC to Quit"

    record_surf = hud_font.render(sub_stat, True, COLOR_TEXT)
    surface.blit(record_surf, record_surf.get_rect(center=(cx, round(win_h * 0.665))))

    prompt_surf = hud_font.render(prompt, True, COLOR_TEXT_DIM)
    surface.blit(prompt_surf, prompt_surf.get_rect(center=(cx, round(win_h * 0.775))))
