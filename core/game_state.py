"""Game state machine managing MENU, COUNTDOWN, PLAYING, and GAME_OVER flows."""

from enum import Enum, auto
import math
from typing import Literal

import pygame

from config import (
    AI_DIFFICULTIES,
    AI_DIFFICULTY_ORDER,
    AIDifficultyPreset,
    COLOR_ACCENT,
    COLOR_BG,
    COLOR_NET,
    COLOR_OVERLAY_BG,
    COLOR_P1,
    COLOR_P1_CORE,
    COLOR_P2,
    COLOR_P2_CORE,
    COLOR_SCORE_WATERMARK,
    COLOR_TEXT,
    COLOR_TEXT_DIM,
    COUNTDOWN_DURATION,
    COUNTDOWN_STEPS,
    DEFAULT_AI_DIFFICULTY,
    NET_DASH_GAP,
    NET_DASH_HEIGHT,
    NET_WIDTH,
    PADDLE_HEIGHT,
    PADDLE_MARGIN,
    PADDLE_WIDTH,
    WIN_SCORE,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)
from entities import Ball, Paddle
from entities.ball import BallUpdateResult


class GamePhase(Enum):
    """High-level game loop states."""

    MENU = auto()
    COUNTDOWN = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()


class GameMode(Enum):
    """Playable match modes."""

    SINGLE_PLAYER = "1P vs AI"
    TWO_PLAYER = "2P Local"


class GameState:
    """Coordinates entities, rules, input routing, AI, countdowns, and UI rendering."""

    _MENU_OPTIONS: tuple[GameMode, GameMode] = (
        GameMode.SINGLE_PLAYER,
        GameMode.TWO_PLAYER,
    )

    def __init__(self) -> None:
        paddle_start_y = (WINDOW_HEIGHT - PADDLE_HEIGHT) / 2.0
        self.left_paddle: Paddle = Paddle(
            x=float(PADDLE_MARGIN),
            y=paddle_start_y,
            width=PADDLE_WIDTH,
            height=PADDLE_HEIGHT,
            color=COLOR_P1,
            core_color=COLOR_P1_CORE,
            side="left",
        )
        self.right_paddle: Paddle = Paddle(
            x=float(WINDOW_WIDTH - PADDLE_MARGIN - PADDLE_WIDTH),
            y=paddle_start_y,
            width=PADDLE_WIDTH,
            height=PADDLE_HEIGHT,
            color=COLOR_P2,
            core_color=COLOR_P2_CORE,
            side="right",
        )
        self.ball: Ball = Ball()

        self.phase: GamePhase = GamePhase.MENU
        self.mode: GameMode = GameMode.SINGLE_PLAYER
        self.menu_index: int = 0
        self.selected_difficulty: str = DEFAULT_AI_DIFFICULTY
        self._active_ai_preset: AIDifficultyPreset = AI_DIFFICULTIES[self.selected_difficulty]
        self._difficulty_rects: dict[str, pygame.Rect] = self._build_difficulty_rects()

        self.p1_score: int = 0
        self.p2_score: int = 0
        self.longest_rally: int = 0
        self.winner: Literal["p1", "p2"] | None = None

        self.countdown_timer: float = 0.0
        self.pending_serve_dir: Literal[-1, 1] | None = None
        self._paused_from: GamePhase = GamePhase.PLAYING
        self._skip_next_dt: bool = False

        # Cached fonts & translucent overlay surface
        self._title_font: pygame.font.Font = pygame.font.SysFont("consolas", 76, bold=True)
        self._banner_font: pygame.font.Font = pygame.font.SysFont("consolas", 54, bold=True)
        self._countdown_font: pygame.font.Font = pygame.font.SysFont("consolas", 96, bold=True)
        self._watermark_font: pygame.font.Font = pygame.font.SysFont("consolas", 180, bold=True)
        self._menu_font: pygame.font.Font = pygame.font.SysFont("consolas", 28, bold=True)
        self._hud_font: pygame.font.Font = pygame.font.SysFont("consolas", 18)
        self._label_font: pygame.font.Font = pygame.font.SysFont("consolas", 16, bold=True)

        self._overlay: pygame.Surface = pygame.Surface(
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        self._overlay.fill(COLOR_OVERLAY_BG)
        self._hint_strip: pygame.Surface = pygame.Surface((WINDOW_WIDTH, 36), pygame.SRCALPHA)
        self._hint_strip.fill((0, 0, 18, 150))

    @staticmethod
    def _build_difficulty_rects() -> dict[str, pygame.Rect]:
        """Compute clickable rects for the Easy / Medium / Hard selector row."""
        pill_width = 104
        pill_height = 36
        gap = 12
        total_width = len(AI_DIFFICULTY_ORDER) * pill_width + (len(AI_DIFFICULTY_ORDER) - 1) * gap
        start_x = (WINDOW_WIDTH - total_width) // 2
        y = 432
        return {
            name: pygame.Rect(start_x + i * (pill_width + gap), y, pill_width, pill_height)
            for i, name in enumerate(AI_DIFFICULTY_ORDER)
        }

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Process a discrete Pygame event. Returns False if the app should quit."""
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.phase == GamePhase.MENU and self.mode == GameMode.SINGLE_PLAYER:
                self._handle_menu_click(event.pos)
            return True

        if event.type != pygame.KEYDOWN:
            return True

        if self.phase == GamePhase.MENU:
            if event.key == pygame.K_ESCAPE:
                return False
            self._handle_menu_key(event.key)
        elif self.phase in (GamePhase.COUNTDOWN, GamePhase.PLAYING):
            if event.key in (pygame.K_p, pygame.K_ESCAPE):
                self._pause_match()
            elif event.key == pygame.K_m:
                self.return_to_menu()
            elif event.key == pygame.K_r:
                self.start_match(self.mode)
        elif self.phase == GamePhase.PAUSED:
            if event.key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                self._resume_match()
            elif event.key == pygame.K_r:
                self.start_match(self.mode)
            elif event.key == pygame.K_m:
                self.return_to_menu()
        elif self.phase == GamePhase.GAME_OVER:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self.start_match(self.mode)
            elif event.key == pygame.K_m:
                self.return_to_menu()

        return True

    def _pause_match(self) -> None:
        """Freeze the active match or countdown and show the pause overlay."""
        self._paused_from = self.phase
        self.phase = GamePhase.PAUSED

    def _resume_match(self) -> None:
        """Return to the paused phase and guard against a post-pause dt spike."""
        self.phase = self._paused_from
        self._skip_next_dt = True

    def _cycle_difficulty(self, step: int) -> None:
        """Cycle selected AI difficulty left (-1) or right (+1)."""
        idx = AI_DIFFICULTY_ORDER.index(self.selected_difficulty)
        self.selected_difficulty = AI_DIFFICULTY_ORDER[(idx + step) % len(AI_DIFFICULTY_ORDER)]

    def _handle_menu_click(self, pos: tuple[int, int]) -> None:
        """Allow clicking a difficulty pill while 1P vs AI is selected."""
        for name, rect in self._difficulty_rects.items():
            if rect.collidepoint(pos):
                self.selected_difficulty = name
                return

    def _handle_menu_key(self, key: int) -> None:
        """Handle navigation and selection inside the main menu."""
        if key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
            self.menu_index = 1 - self.menu_index
            self.mode = self._MENU_OPTIONS[self.menu_index]
        elif key in (pygame.K_LEFT, pygame.K_a) and self.mode == GameMode.SINGLE_PLAYER:
            self._cycle_difficulty(-1)
        elif key in (pygame.K_RIGHT, pygame.K_d) and self.mode == GameMode.SINGLE_PLAYER:
            self._cycle_difficulty(1)
        elif key == pygame.K_1:
            self.menu_index = 0
            self.start_match(GameMode.SINGLE_PLAYER)
        elif key == pygame.K_2:
            self.menu_index = 1
            self.start_match(GameMode.TWO_PLAYER)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self.start_match(self._MENU_OPTIONS[self.menu_index])

    def start_match(self, mode: GameMode) -> None:
        """Initialize a fresh match and enter the pre-serve countdown."""
        self.mode = mode
        self._active_ai_preset = AI_DIFFICULTIES[self.selected_difficulty]
        self._skip_next_dt = False
        self.p1_score = 0
        self.p2_score = 0
        self.longest_rally = 0
        self.winner = None
        self.left_paddle.reset()
        self.right_paddle.reset()
        self._begin_countdown(serve_direction=None)

    def return_to_menu(self) -> None:
        """Reset entities and navigate back to the title menu."""
        self.phase = GamePhase.MENU
        self._skip_next_dt = False
        self.p1_score = 0
        self.p2_score = 0
        self.longest_rally = 0
        self.winner = None
        self.left_paddle.reset()
        self.right_paddle.reset()
        self.ball.reset()

    def _begin_countdown(self, serve_direction: Literal[-1, 1] | None) -> None:
        """Center the ball and start the brief serve countdown."""
        self.ball.reset(serve_direction=serve_direction)
        self.pending_serve_dir = 1 if self.ball.vel.x >= 0.0 else -1
        self.countdown_timer = COUNTDOWN_DURATION
        self.phase = GamePhase.COUNTDOWN

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> BallUpdateResult | None:
        """Advance active simulation state by dt seconds."""
        if dt <= 0.0:
            return None

        if self.phase in (GamePhase.MENU, GamePhase.PAUSED, GamePhase.GAME_OVER):
            return None

        if self._skip_next_dt:
            self._skip_next_dt = False
            return None

        # Allow players to position paddles immediately during countdown & play
        p1_dir = float(keys[pygame.K_s] - keys[pygame.K_w])
        self.left_paddle.move(p1_dir, dt)

        if self.mode == GameMode.TWO_PLAYER:
            p2_dir = float(keys[pygame.K_DOWN] - keys[pygame.K_UP])
            self.right_paddle.move(p2_dir, dt)
        elif self.phase == GamePhase.PLAYING:
            self.right_paddle.update_ai(
                self.ball.pos.y,
                self.ball.vel.x,
                dt,
                **self._active_ai_preset,
            )
        else:
            # During countdown in 1P mode, gently glide AI back to center
            self.right_paddle.update_ai(
                WINDOW_HEIGHT / 2.0,
                -1.0,
                dt,
                reaction_deadzone=self._active_ai_preset["reaction_deadzone"],
                reaction_lag=self._active_ai_preset["reaction_lag"],
                error_margin=0.0,
            )

        if self.phase == GamePhase.COUNTDOWN:
            self.countdown_timer -= dt
            if self.countdown_timer <= 0.0:
                self.countdown_timer = 0.0
                self.phase = GamePhase.PLAYING
            return None

        # PLAYING phase ball physics
        result = self.ball.update(dt, self.left_paddle, self.right_paddle)
        if self.ball.rally_count > self.longest_rally:
            self.longest_rally = self.ball.rally_count

        if result.scorer == "p1":
            self.p1_score += 1
            if self.p1_score >= WIN_SCORE:
                self.winner = "p1"
                self.phase = GamePhase.GAME_OVER
            else:
                self._begin_countdown(serve_direction=1)
        elif result.scorer == "p2":
            self.p2_score += 1
            if self.p2_score >= WIN_SCORE:
                self.winner = "p2"
                self.phase = GamePhase.GAME_OVER
            else:
                self._begin_countdown(serve_direction=-1)

        return result

    def render(self, surface: pygame.Surface) -> None:
        """Draw the arena, entities, HUD, and active state overlay."""
        surface.fill(COLOR_BG)
        self._draw_center_net(surface)

        if self.phase != GamePhase.MENU:
            self._draw_score_watermarks(surface)

        self.left_paddle.draw(surface)
        self.right_paddle.draw(surface)
        self.ball.draw(surface)

        if self.phase == GamePhase.MENU:
            self._draw_menu(surface)
        elif self.phase == GamePhase.COUNTDOWN:
            self._draw_match_hud(surface, show_footer=False)
            self._draw_countdown(surface)
            self._draw_hint_strip(surface)
        elif self.phase == GamePhase.PLAYING:
            self._draw_match_hud(surface)
        elif self.phase == GamePhase.PAUSED:
            self._draw_match_hud(surface, show_footer=self._paused_from != GamePhase.COUNTDOWN)
            if self._paused_from == GamePhase.COUNTDOWN:
                self._draw_countdown(surface)
                self._draw_hint_strip(surface)
            self._draw_paused(surface)
        elif self.phase == GamePhase.GAME_OVER:
            self._draw_match_hud(surface)
            self._draw_game_over(surface)

    def _draw_center_net(self, surface: pygame.Surface) -> None:
        """Draw a crisp dashed neon center line."""
        x = (WINDOW_WIDTH - NET_WIDTH) // 2
        step = NET_DASH_HEIGHT + NET_DASH_GAP
        for y in range(10, WINDOW_HEIGHT - 10, step):
            pygame.draw.rect(
                surface,
                COLOR_NET,
                (x, y, NET_WIDTH, NET_DASH_HEIGHT),
                border_radius=2,
            )

    def _draw_score_watermarks(self, surface: pygame.Surface) -> None:
        """Render large subtle score digits behind the active playfield."""
        p1_surf = self._watermark_font.render(str(self.p1_score), True, COLOR_SCORE_WATERMARK)
        p2_surf = self._watermark_font.render(str(self.p2_score), True, COLOR_SCORE_WATERMARK)

        p1_rect = p1_surf.get_rect(center=(WINDOW_WIDTH * 0.25, WINDOW_HEIGHT * 0.5))
        p2_rect = p2_surf.get_rect(center=(WINDOW_WIDTH * 0.75, WINDOW_HEIGHT * 0.5))

        surface.blit(p1_surf, p1_rect)
        surface.blit(p2_surf, p2_rect)

    def _draw_match_hud(self, surface: pygame.Surface, *, show_footer: bool = True) -> None:
        """Draw player tags, mode badge, and optional live rally/speed footer."""
        p1_label = self._label_font.render("P1", True, COLOR_P1)
        if self.mode == GameMode.SINGLE_PLAYER:
            p2_text = f"AI ({self.selected_difficulty.upper()})"
        else:
            p2_text = "P2"
        p2_label = self._label_font.render(p2_text, True, COLOR_P2)
        mode_badge = self._label_font.render(self.mode.value.upper(), True, COLOR_TEXT_DIM)

        surface.blit(p1_label, (PADDLE_MARGIN, 16))
        surface.blit(p2_label, (WINDOW_WIDTH - PADDLE_MARGIN - p2_label.get_width(), 16))
        surface.blit(mode_badge, (WINDOW_WIDTH // 2 - mode_badge.get_width() // 2, 16))

        if show_footer:
            hud_text = (
                f"RALLY: {self.ball.rally_count}  |  "
                f"SPEED: {int(self.ball.speed)} px/s  |  "
                f"[P/ESC] Pause  [R] Restart  [M] Menu"
            )
            hud_surf = self._hud_font.render(hud_text, True, COLOR_TEXT_DIM)
            surface.blit(hud_surf, (WINDOW_WIDTH // 2 - hud_surf.get_width() // 2, WINDOW_HEIGHT - 28))

    def _draw_hint_strip(self, surface: pygame.Surface) -> None:
        """Draw a subtle muted controls hint strip along the bottom edge."""
        strip_rect = self._hint_strip.get_rect(bottomleft=(0, WINDOW_HEIGHT))
        surface.blit(self._hint_strip, strip_rect)

        hint_text = "P1: W/S  •  P2: ↑/↓  •  P: Pause"
        hint_surf = self._hud_font.render(hint_text, True, (110, 125, 160))
        surface.blit(hint_surf, hint_surf.get_rect(center=strip_rect.center))

    def _draw_countdown(self, surface: pygame.Surface) -> None:
        """Display the 3.. 2.. 1.. serve countdown and serve direction indicator."""
        step_duration = COUNTDOWN_DURATION / COUNTDOWN_STEPS
        number = max(1, min(COUNTDOWN_STEPS, math.ceil(self.countdown_timer / step_duration)))

        count_surf = self._countdown_font.render(str(number), True, COLOR_ACCENT)
        count_rect = count_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 75))
        surface.blit(count_surf, count_rect)

        # Draw subtle serve direction chevron next to the ball
        cx = WINDOW_WIDTH // 2
        cy = WINDOW_HEIGHT // 2
        dir_sign = self.pending_serve_dir if self.pending_serve_dir in (-1, 1) else 1
        tip_x = cx + dir_sign * 34
        base_x = cx + dir_sign * 22
        chevron = [(tip_x, cy), (base_x, cy - 8), (base_x, cy + 8)]
        color = COLOR_P2 if dir_sign == 1 else COLOR_P1
        pygame.draw.polygon(surface, color, chevron)

    def _draw_menu(self, surface: pygame.Surface) -> None:
        """Render the REBOUND title screen and mode selector."""
        surface.blit(self._overlay, (0, 0))

        # Layered neon title
        title_text = WINDOW_TITLE.upper()
        shadow_surf = self._title_font.render(title_text, True, COLOR_P1)
        title_surf = self._title_font.render(title_text, True, COLOR_TEXT)
        title_rect = title_surf.get_rect(center=(WINDOW_WIDTH // 2, 165))
        surface.blit(shadow_surf, (title_rect.x + 4, title_rect.y + 4))
        surface.blit(title_surf, title_rect)

        subtitle = self._hud_font.render("FIRST TO 5 WINS", True, COLOR_TEXT_DIM)
        surface.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 225)))

        # Mode selection buttons
        for idx, option in enumerate(self._MENU_OPTIONS):
            is_selected = idx == self.menu_index
            button_rect = pygame.Rect(0, 0, 290, 52)
            button_rect.center = (WINDOW_WIDTH // 2, 285 + idx * 70)

            border_color = COLOR_ACCENT if is_selected else COLOR_NET
            fill_color = (18, 28, 62) if is_selected else (8, 12, 36)
            text_color = COLOR_ACCENT if is_selected else COLOR_TEXT

            pygame.draw.rect(surface, fill_color, button_rect, border_radius=8)
            pygame.draw.rect(surface, border_color, button_rect, width=2, border_radius=8)

            label = f"> {option.value} <" if is_selected else option.value
            opt_surf = self._menu_font.render(label, True, text_color)
            surface.blit(opt_surf, opt_surf.get_rect(center=button_rect.center))

        # AI Difficulty selector (active for 1P vs AI, dimmed for 2P Local)
        ai_active = self.mode == GameMode.SINGLE_PLAYER
        diff_heading_color = COLOR_TEXT_DIM if ai_active else (55, 65, 98)
        diff_heading = self._label_font.render(
            "AI DIFFICULTY (A/D OR LEFT/RIGHT)" if ai_active else "AI DIFFICULTY (1P ONLY)",
            True,
            diff_heading_color,
        )
        surface.blit(diff_heading, diff_heading.get_rect(center=(WINDOW_WIDTH // 2, 412)))

        for name in AI_DIFFICULTY_ORDER:
            pill_rect = self._difficulty_rects[name]
            is_current = name == self.selected_difficulty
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

            pygame.draw.rect(surface, fill_color, pill_rect, border_radius=6)
            pygame.draw.rect(surface, border_color, pill_rect, width=2, border_radius=6)

            pill_surf = self._label_font.render(name.upper(), True, text_color)
            surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

        # Menu action hint + muted footer controls strip
        menu_hint = "Enter: Play  •  1/2: Quick Start  •  Esc: Quit"
        menu_hint_surf = self._label_font.render(menu_hint, True, COLOR_TEXT_DIM)
        surface.blit(menu_hint_surf, menu_hint_surf.get_rect(center=(WINDOW_WIDTH // 2, 515)))
        self._draw_hint_strip(surface)

    def _draw_paused(self, surface: pygame.Surface) -> None:
        """Render the minimal pause overlay."""
        surface.blit(self._overlay, (0, 0))

        title_surf = self._banner_font.render("PAUSED", True, COLOR_ACCENT)
        surface.blit(title_surf, title_surf.get_rect(center=(WINDOW_WIDTH // 2, 220)))

        options = (
            ("Resume", "P / ESC / ENTER"),
            ("Restart Match", "R"),
            ("Main Menu", "M"),
        )
        for idx, (label, shortcut) in enumerate(options):
            text = f"{label}   [{shortcut}]"
            color = COLOR_TEXT if idx == 0 else COLOR_TEXT_DIM
            opt_surf = self._menu_font.render(text, True, color) if idx == 0 else self._hud_font.render(text, True, color)
            surface.blit(opt_surf, opt_surf.get_rect(center=(WINDOW_WIDTH // 2, 310 + idx * 46)))

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        """Render the winner banner, match stats, and rematch controls."""
        surface.blit(self._overlay, (0, 0))

        if self.winner == "p1":
            banner_text = "PLAYER 1 WINS!"
            banner_color = COLOR_P1
        elif self.mode == GameMode.SINGLE_PLAYER:
            banner_text = "AI WINS!"
            banner_color = COLOR_P2
        else:
            banner_text = "PLAYER 2 WINS!"
            banner_color = COLOR_P2

        banner_surf = self._banner_font.render(banner_text, True, banner_color)
        surface.blit(banner_surf, banner_surf.get_rect(center=(WINDOW_WIDTH // 2, 200)))

        score_text = f"{self.p1_score}  -  {self.p2_score}"
        score_surf = self._title_font.render(score_text, True, COLOR_TEXT)
        surface.blit(score_surf, score_surf.get_rect(center=(WINDOW_WIDTH // 2, 290)))

        rally_stat = f"LONGEST RALLY: {self.longest_rally}"
        rally_surf = self._menu_font.render(rally_stat, True, COLOR_ACCENT)
        surface.blit(rally_surf, rally_surf.get_rect(center=(WINDOW_WIDTH // 2, 365)))

        prompt = "Press R to Rematch   |   Press M for Menu   |   ESC to Quit"
        prompt_surf = self._hud_font.render(prompt, True, COLOR_TEXT_DIM)
        surface.blit(prompt_surf, prompt_surf.get_rect(center=(WINDOW_WIDTH // 2, 455)))
