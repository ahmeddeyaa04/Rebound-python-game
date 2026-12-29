"""Match history screen rendering for Rebound."""

from collections.abc import Callable, Sequence
from datetime import datetime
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
from core.storage import (
    MAX_HISTORY_ENTRIES,
    RECORD_MODE_SINGLE,
    MatchResult,
)

# Column specifications: (header, start_frac, width_frac, alignment)
_COLUMNS: tuple[tuple[str, float, float, Literal["left", "center", "right"]], ...] = (
    ("#", 0.00, 0.06, "center"),
    ("MODE", 0.07, 0.19, "left"),
    ("RESULT", 0.27, 0.16, "left"),
    ("SCORE", 0.44, 0.21, "left"),
    ("RALLY", 0.66, 0.11, "right"),
    ("DATE", 0.78, 0.22, "right"),
)


def _format_mode(entry: MatchResult) -> str:
    """Format a match result's mode and optional difficulty label."""
    if entry.mode == RECORD_MODE_SINGLE:
        if entry.difficulty:
            return f"1P {entry.difficulty.upper()}"
        return "1P"
    return "2P"


def _format_result(entry: MatchResult) -> tuple[str, tuple[int, int, int]]:
    """Return the winner label and accent color for a match result."""
    if entry.winner == "p1":
        return "P1 WIN", COLOR_P1
    if entry.mode == RECORD_MODE_SINGLE:
        return "AI WIN", COLOR_P2
    return "P2 WIN", COLOR_P2


def _format_score(entry: MatchResult) -> str:
    """Format point score plus series games score when Best-of-3/5."""
    base = f"{entry.p1_score}-{entry.p2_score}"
    if entry.series_length > 1:
        return f"{base} ({entry.p1_games}-{entry.p2_games})"
    return base


def _format_played_at(played_at: str) -> str:
    """Format an ISO-8601 timestamp into a compact display label."""
    cleaned = played_at.strip()
    if not cleaned:
        return "—"
    try:
        dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError:
        return cleaned
    if "T" in cleaned or " " in cleaned:
        return f"{dt.month:02d}-{dt.day:02d} {dt.hour:02d}:{dt.minute:02d}"
    return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"


def _render_cell_text(
    font: pygame.font.Font,
    text: str,
    color: tuple[int, int, int],
    max_w: int,
    max_h: int,
) -> pygame.Surface:
    """Render text cleanly clamped to fit inside a cell without clipping or overlap."""
    display = text
    if max_w > 0 and font.size(display)[0] > max_w:
        ellipsis = ".."
        if font.size(ellipsis)[0] >= max_w:
            display = ""
        else:
            trimmed = display
            while trimmed and font.size(trimmed + ellipsis)[0] > max_w:
                trimmed = trimmed[:-1]
            display = (trimmed + ellipsis) if trimmed else ellipsis

    surf = font.render(display, True, color)
    w, h = surf.get_size()
    if w <= 0 or h <= 0:
        return surf

    scale = 1.0
    if max_w > 0 and w > max_w:
        scale = min(scale, max_w / w)
    if max_h > 0 and h > max_h:
        scale = min(scale, max_h / h)
    if scale < 1.0:
        new_w = max(1, round(w * scale))
        new_h = max(1, round(h * scale))
        surf = pygame.transform.smoothscale(surf, (new_w, new_h))
    return surf


def _blit_aligned(
    surface: pygame.Surface,
    text_surf: pygame.Surface,
    cell_x: int,
    cell_w: int,
    center_y: int,
    align: Literal["left", "center", "right"],
) -> None:
    """Blit a rendered text surface inside a column cell using the requested alignment."""
    if align == "left":
        rect = text_surf.get_rect(midleft=(cell_x, center_y))
    elif align == "right":
        rect = text_surf.get_rect(midright=(cell_x + cell_w, center_y))
    else:
        rect = text_surf.get_rect(center=(cell_x + cell_w // 2, center_y))
    surface.blit(text_surf, rect)


def draw_history(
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
    history: Sequence[MatchResult],
    back_rect: pygame.Rect,
    selected_back: bool,
    draw_hint_strip: Callable[[pygame.Surface], None],
) -> None:
    """Render the Match History table (up to 10 entries), empty state, and Back button."""
    surface.blit(overlay, (0, 0))
    cx = win_w // 2

    title_surf = banner_font.render("MATCH HISTORY", True, COLOR_ACCENT)
    title_rect = title_surf.get_rect(center=(cx, round(win_h * 0.105)))
    surface.blit(title_surf, title_rect)

    border_w = max(1, round(2 * ui_scale))
    panel_radius = max(4, round(8 * ui_scale))
    pad_x = max(8, round(18 * ui_scale))

    margin_x = max(12, round(40 * ui_scale))
    panel_w = min(win_w - margin_x, max(448, round(860 * ui_scale)))
    panel_top = title_rect.bottom + max(6, round(12 * ui_scale))
    panel_bottom = back_rect.top - max(8, round(14 * ui_scale))
    panel_h = max(40, panel_bottom - panel_top)
    panel_rect = pygame.Rect(0, 0, panel_w, panel_h)
    panel_rect.midtop = (cx, panel_top)

    pygame.draw.rect(surface, (8, 12, 36), panel_rect, border_radius=panel_radius)

    visible_entries = list(history[:MAX_HISTORY_ENTRIES])
    if not visible_entries:
        empty_max_w = max(1, panel_rect.width - pad_x * 2)
        empty_max_h = max(1, round(panel_rect.height * 0.34))
        empty_surf = _render_cell_text(
            menu_font, "NO MATCHES PLAYED YET", COLOR_TEXT_DIM, empty_max_w, empty_max_h
        )
        surface.blit(
            empty_surf,
            empty_surf.get_rect(center=(panel_rect.centerx, panel_rect.centery - round(panel_h * 0.08))),
        )
        sub_surf = _render_cell_text(
            label_font,
            "PLAY A MATCH TO RECORD RESULTS",
            (82, 98, 136),
            empty_max_w,
            max(1, round(panel_rect.height * 0.22)),
        )
        surface.blit(
            sub_surf,
            sub_surf.get_rect(center=(panel_rect.centerx, panel_rect.centery + round(panel_h * 0.10))),
        )
    else:
        inner_top = panel_rect.top + border_w
        inner_h = max(20, panel_rect.height - border_w * 2)
        header_h = max(14, min(round(inner_h * 0.115), max(14, round(30 * ui_scale))))
        rows_area_top = inner_top + header_h
        rows_area_h = max(10, inner_h - header_h)
        row_h = rows_area_h / MAX_HISTORY_ENTRIES

        table_x = panel_rect.left + pad_x
        table_w = max(1, panel_rect.width - pad_x * 2)

        header_rect = pygame.Rect(
            panel_rect.left + border_w,
            inner_top,
            panel_rect.width - border_w * 2,
            header_h,
        )
        pygame.draw.rect(
            surface,
            (16, 24, 58),
            header_rect,
            border_top_left_radius=max(1, panel_radius - border_w),
            border_top_right_radius=max(1, panel_radius - border_w),
        )
        divider_y = rows_area_top
        pygame.draw.line(
            surface,
            COLOR_NET,
            (panel_rect.left + border_w, divider_y),
            (panel_rect.right - border_w - 1, divider_y),
            1,
        )

        header_max_h = max(1, header_h - 2)
        header_cy = inner_top + header_h // 2
        for col_name, start_frac, width_frac, align in _COLUMNS:
            cell_x = table_x + round(table_w * start_frac)
            cell_w = max(1, round(table_w * width_frac))
            hdr_surf = _render_cell_text(
                label_font, col_name, COLOR_ACCENT, cell_w, header_max_h
            )
            _blit_aligned(surface, hdr_surf, cell_x, cell_w, header_cy, align)

        row_font = hud_font if hud_font.get_height() + 4 <= row_h else label_font
        row_max_h = max(1, int(row_h) - 1)
        for idx, entry in enumerate(visible_entries):
            y0 = round(rows_area_top + idx * row_h)
            y1 = round(rows_area_top + (idx + 1) * row_h)
            if idx == MAX_HISTORY_ENTRIES - 1:
                y1 = panel_rect.bottom - border_w
            band_h = max(1, y1 - y0)
            row_rect = pygame.Rect(
                panel_rect.left + border_w,
                y0,
                panel_rect.width - border_w * 2,
                band_h,
            )
            band_color = (12, 18, 46) if idx % 2 == 0 else (8, 12, 36)
            if idx == MAX_HISTORY_ENTRIES - 1:
                pygame.draw.rect(
                    surface,
                    band_color,
                    row_rect,
                    border_bottom_left_radius=max(1, panel_radius - border_w),
                    border_bottom_right_radius=max(1, panel_radius - border_w),
                )
            else:
                pygame.draw.rect(surface, band_color, row_rect)

            result_text, result_color = _format_result(entry)
            cells = (
                (str(idx + 1), COLOR_TEXT_DIM),
                (_format_mode(entry), COLOR_TEXT),
                (result_text, result_color),
                (_format_score(entry), COLOR_TEXT),
                (str(entry.longest_rally), COLOR_ACCENT),
                (_format_played_at(entry.played_at), COLOR_TEXT_DIM),
            )
            row_cy = y0 + band_h // 2
            for (_, start_frac, width_frac, align), (cell_text, cell_color) in zip(
                _COLUMNS, cells
            ):
                cell_x = table_x + round(table_w * start_frac)
                cell_w = max(1, round(table_w * width_frac))
                txt_surf = _render_cell_text(
                    row_font, cell_text, cell_color, cell_w, row_max_h
                )
                _blit_aligned(surface, txt_surf, cell_x, cell_w, row_cy, align)

    pygame.draw.rect(
        surface, COLOR_NET, panel_rect, width=border_w, border_radius=panel_radius
    )

    # Back button matching ui/overlays.py styling
    pygame.draw.rect(
        surface,
        (18, 28, 62) if selected_back else (8, 12, 36),
        back_rect,
        border_radius=panel_radius,
    )
    pygame.draw.rect(
        surface,
        COLOR_ACCENT if selected_back else COLOR_NET,
        back_rect,
        width=border_w,
        border_radius=panel_radius,
    )
    back_label = "> BACK <" if selected_back else "BACK"
    back_surf = _render_cell_text(
        menu_font,
        back_label,
        COLOR_ACCENT if selected_back else COLOR_TEXT,
        max(1, back_rect.width - max(12, round(24 * ui_scale))),
        max(1, back_rect.height - 4),
    )
    surface.blit(back_surf, back_surf.get_rect(center=back_rect.center))

    # Action hint positioned cleanly between Back button and bottom hint strip
    hint_strip_top = win_h - max(24, round(win_h * 0.06))
    hint_gap = max(1, hint_strip_top - back_rect.bottom)
    hint_font = hud_font if hud_font.get_height() + 6 <= hint_gap else label_font
    hint_cy = back_rect.bottom + hint_gap // 2
    hint_surf = _render_cell_text(
        hint_font,
        "Esc / Enter / M: Back",
        COLOR_TEXT_DIM,
        max(1, win_w - margin_x),
        max(1, hint_gap - 2),
    )
    surface.blit(hint_surf, hint_surf.get_rect(center=(cx, hint_cy)))
    draw_hint_strip(surface)
