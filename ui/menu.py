"""Main menu screen rendering for Rebound."""

from collections.abc import Callable

import pygame

from config import (
    AI_DIFFICULTY_ORDER,
    COLOR_ACCENT,
    COLOR_NET,
    COLOR_P1,
    COLOR_TEXT,
    COLOR_TEXT_DIM,
    SERIES_OPTIONS,
    WIN_SCORE_OPTIONS,
    WINDOW_TITLE,
)


def draw_menu(
    surface: pygame.Surface,
    *,
    win_w: int,
    win_h: int,
    ui_scale: float,
    overlay: pygame.Surface,
    title_font: pygame.font.Font,
    menu_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    label_font: pygame.font.Font,
    menu_labels: tuple[str, ...],
    menu_button_rects: list[pygame.Rect],
    menu_index: int,
    ai_active: bool,
    selected_difficulty: str,
    difficulty_rects: dict[str, pygame.Rect],
    win_score: int,
    win_score_rects: dict[int, pygame.Rect],
    series_length: int = 1,
    series_rects: dict[int, pygame.Rect] | None = None,
    draw_hint_strip: Callable[[pygame.Surface], None],
) -> None:
    """Render the REBOUND title screen, mode buttons, and match option selectors."""
    surface.blit(overlay, (0, 0))
    cx = win_w // 2

    # Layered neon title
    title_text = WINDOW_TITLE.upper()
    shadow_offset = max(2, round(4 * ui_scale))
    shadow_surf = title_font.render(title_text, True, COLOR_P1)
    title_surf = title_font.render(title_text, True, COLOR_TEXT)
    title_rect = title_surf.get_rect(center=(cx, round(win_h * 0.165)))
    surface.blit(shadow_surf, (title_rect.x + shadow_offset, title_rect.y + shadow_offset))
    surface.blit(title_surf, title_rect)

    subtitle_text = (
        f"FIRST TO {win_score}  •  BEST OF {series_length}"
        if series_length > 1
        else f"FIRST TO {win_score} WINS"
    )
    subtitle = hud_font.render(subtitle_text, True, COLOR_TEXT_DIM)
    surface.blit(subtitle, subtitle.get_rect(center=(cx, round(win_h * 0.255))))

    # Mode & Sound selection buttons
    btn_radius = max(4, round(8 * ui_scale))
    border_w = max(1, round(2 * ui_scale))

    for idx, raw_label in enumerate(menu_labels):
        is_selected = idx == menu_index
        button_rect = menu_button_rects[idx]

        border_color = COLOR_ACCENT if is_selected else COLOR_NET
        fill_color = (18, 28, 62) if is_selected else (8, 12, 36)
        text_color = COLOR_ACCENT if is_selected else COLOR_TEXT

        pygame.draw.rect(surface, fill_color, button_rect, border_radius=btn_radius)
        pygame.draw.rect(
            surface,
            border_color,
            button_rect,
            width=border_w,
            border_radius=btn_radius,
        )

        label = f"> {raw_label} <" if is_selected else raw_label
        opt_surf = menu_font.render(label, True, text_color)
        surface.blit(opt_surf, opt_surf.get_rect(center=button_rect.center))

    # Side-by-side AI Difficulty, Score Target, and Series selectors
    heading_y = round(win_h * 0.72)
    pill_radius = max(3, round(6 * ui_scale))

    diff_rects = [difficulty_rects[name] for name in AI_DIFFICULTY_ORDER]
    diff_cx = (diff_rects[0].left + diff_rects[-1].right) // 2
    diff_heading_color = COLOR_TEXT_DIM if ai_active else (55, 65, 98)
    diff_heading = label_font.render(
        "AI DIFFICULTY (A/D)" if ai_active else "AI DIFFICULTY (1P)",
        True,
        diff_heading_color,
    )
    surface.blit(diff_heading, diff_heading.get_rect(center=(diff_cx, heading_y)))

    for name in AI_DIFFICULTY_ORDER:
        pill_rect = difficulty_rects[name]
        is_current = name == selected_difficulty
        if ai_active and is_current:
            fill_color = (26, 36, 74)
            border_color = COLOR_ACCENT
            text_color = COLOR_ACCENT
        elif ai_active:
            fill_color = (8, 12, 36)
            border_color = COLOR_NET
            text_color = COLOR_TEXT
        else:
            fill_color = (5, 8, 24)
            border_color = (34, 42, 70)
            text_color = (60, 70, 102)

        pygame.draw.rect(surface, fill_color, pill_rect, border_radius=pill_radius)
        pygame.draw.rect(
            surface,
            border_color,
            pill_rect,
            width=border_w,
            border_radius=pill_radius,
        )

        pill_surf = label_font.render(name.upper(), True, text_color)
        surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

    score_rects = [win_score_rects[target] for target in WIN_SCORE_OPTIONS]
    score_cx = (score_rects[0].left + score_rects[-1].right) // 2
    score_heading = label_font.render("TARGET (Q/E)", True, COLOR_TEXT_DIM)
    surface.blit(score_heading, score_heading.get_rect(center=(score_cx, heading_y)))

    for target in WIN_SCORE_OPTIONS:
        pill_rect = win_score_rects[target]
        is_current = target == win_score
        fill_color = (26, 36, 74) if is_current else (8, 12, 36)
        border_color = COLOR_ACCENT if is_current else COLOR_NET
        text_color = COLOR_ACCENT if is_current else COLOR_TEXT

        pygame.draw.rect(surface, fill_color, pill_rect, border_radius=pill_radius)
        pygame.draw.rect(
            surface,
            border_color,
            pill_rect,
            width=border_w,
            border_radius=pill_radius,
        )

        pill_surf = label_font.render(str(target), True, text_color)
        surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

    if series_rects:
        s_rects = [series_rects[length] for length in SERIES_OPTIONS]
        series_cx = (s_rects[0].left + s_rects[-1].right) // 2
        series_heading = label_font.render("SERIES (Z/C)", True, COLOR_TEXT_DIM)
        surface.blit(series_heading, series_heading.get_rect(center=(series_cx, heading_y)))

        for length in SERIES_OPTIONS:
            pill_rect = series_rects[length]
            is_current = length == series_length
            fill_color = (26, 36, 74) if is_current else (8, 12, 36)
            border_color = COLOR_ACCENT if is_current else COLOR_NET
            text_color = COLOR_ACCENT if is_current else COLOR_TEXT

            pygame.draw.rect(surface, fill_color, pill_rect, border_radius=pill_radius)
            pygame.draw.rect(
                surface,
                border_color,
                pill_rect,
                width=border_w,
                border_radius=pill_radius,
            )

            pill_surf = label_font.render(f"BO{length}", True, text_color)
            surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

    # Menu action hint + muted footer controls strip
    menu_hint = "Enter: Select  •  1/2: Play  •  O: Sound  •  H: History  •  Esc: Quit"
    menu_hint_surf = label_font.render(menu_hint, True, COLOR_TEXT_DIM)
    surface.blit(menu_hint_surf, menu_hint_surf.get_rect(center=(cx, round(win_h * 0.875))))
    draw_hint_strip(surface)
