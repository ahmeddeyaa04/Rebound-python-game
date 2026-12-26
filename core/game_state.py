"""Game state machine managing MENU, COUNTDOWN, PLAYING, PAUSED, and GAME_OVER flows."""

from enum import Enum, auto
import math
import random
from typing import Literal

import pygame

from config import (
    AI_DIFFICULTIES,
    AI_DIFFICULTY_ORDER,
    AIDifficultyPreset,
    BALL_BASE_SPEED,
    BALL_MAX_SPEED,
    BALL_SPEED_INCREMENT,
    BASE_HEIGHT,
    BASE_WIDTH,
    COLOR_ACCENT,
    COLOR_BALL,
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
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    FONT_BANNER_RATIO,
    FONT_COUNTDOWN_RATIO,
    FONT_HUD_RATIO,
    FONT_LABEL_RATIO,
    FONT_MENU_RATIO,
    FONT_TITLE_RATIO,
    FONT_WATERMARK_RATIO,
    HITSTOP_GOAL,
    HITSTOP_PADDLE_MAX,
    HITSTOP_PADDLE_MIN,
    MIN_FONT_BANNER,
    MIN_FONT_COUNTDOWN,
    MIN_FONT_HUD,
    MIN_FONT_LABEL,
    MIN_FONT_MENU,
    MIN_FONT_TITLE,
    MIN_FONT_WATERMARK,
    MIN_NET_DASH_GAP,
    MIN_NET_DASH_HEIGHT,
    MIN_NET_WIDTH,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    NET_DASH_GAP_RATIO,
    NET_DASH_HEIGHT_RATIO,
    NET_WIDTH_RATIO,
    PARTICLE_BASE_RADIUS_MAX,
    PARTICLE_BASE_RADIUS_MIN,
    PARTICLE_BASE_SPEED_MAX,
    PARTICLE_BASE_SPEED_MIN,
    PARTICLE_GOAL_COUNT,
    PARTICLE_LIFETIME_MAX,
    PARTICLE_LIFETIME_MIN,
    PARTICLE_PADDLE_COUNT,
    PARTICLE_WALL_COUNT,
    SHAKE_GOAL_DURATION,
    SHAKE_GOAL_INTENSITY,
    SHAKE_PADDLE_DURATION,
    SHAKE_PADDLE_MAX,
    SHAKE_PADDLE_MIN,
    VOLUME_STEP,
    WIN_SCORE,
    WINDOW_TITLE,
)
from core.audio import SoundManager
from effects import ParticleSystem, ScreenFX
from entities import Ball, Paddle
from entities.ball import BallUpdateResult


class GamePhase(Enum):
    """High-level game loop states."""

    MENU = auto()
    COUNTDOWN = auto()
    PLAYING = auto()
    PAUSED = auto()
    AUDIO_SETTINGS = auto()
    GAME_OVER = auto()


class GameMode(Enum):
    """Playable match modes."""

    SINGLE_PLAYER = "Single Mode"
    TWO_PLAYER = "Multiplayer Mode"


class GameState:
    """Coordinates entities, rules, input routing, AI, resizing, and UI rendering."""

    _MENU_OPTIONS: tuple[GameMode, GameMode] = (
        GameMode.SINGLE_PLAYER,
        GameMode.TWO_PLAYER,
    )

    def __init__(self, win_w: int = DEFAULT_WIDTH, win_h: int = DEFAULT_HEIGHT) -> None:
        self.win_w: int = max(MIN_WINDOW_WIDTH, win_w)
        self.win_h: int = max(MIN_WINDOW_HEIGHT, win_h)
        self.ui_scale: float = min(self.win_w / BASE_WIDTH, self.win_h / BASE_HEIGHT)

        self.left_paddle: Paddle = Paddle(
            color=COLOR_P1,
            core_color=COLOR_P1_CORE,
            side="left",
            win_w=self.win_w,
            win_h=self.win_h,
        )
        self.right_paddle: Paddle = Paddle(
            color=COLOR_P2,
            core_color=COLOR_P2_CORE,
            side="right",
            win_w=self.win_w,
            win_h=self.win_h,
        )
        self.ball: Ball = Ball(win_w=self.win_w, win_h=self.win_h)
        self.particles: ParticleSystem = ParticleSystem(win_w=self.win_w, win_h=self.win_h)
        self.screen_fx: ScreenFX = ScreenFX(win_w=self.win_w, win_h=self.win_h)
        self.audio: SoundManager = SoundManager()

        self.phase: GamePhase = GamePhase.MENU
        self.mode: GameMode = GameMode.SINGLE_PLAYER
        self.menu_index: int = 0
        self.selected_difficulty: str = DEFAULT_AI_DIFFICULTY
        self._active_ai_preset: AIDifficultyPreset = AI_DIFFICULTIES[self.selected_difficulty]

        self.p1_score: int = 0
        self.p2_score: int = 0
        self.longest_rally: int = 0
        self.winner: Literal["p1", "p2"] | None = None

        self.countdown_timer: float = 0.0
        self.pending_serve_dir: Literal[-1, 1] | None = None
        self._paused_from: GamePhase = GamePhase.PLAYING
        self._audio_return_phase: GamePhase = GamePhase.MENU
        self._audio_menu_index: int = 0  # 0: Music, 1: SFX, 2: Mute All, 3: Back
        self._skip_next_dt: bool = False

        # Dynamic layout, surfaces, and fonts
        self._net_width: int = MIN_NET_WIDTH
        self._net_dash_height: int = MIN_NET_DASH_HEIGHT
        self._net_dash_gap: int = MIN_NET_DASH_GAP
        self._hint_strip_height: int = 36
        self._difficulty_rects: dict[str, pygame.Rect] = {}
        self._menu_button_rects: list[pygame.Rect] = []
        self._pause_audio_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
        self._audio_row_rects: list[pygame.Rect] = []
        self._audio_bar_rects: dict[int, pygame.Rect] = {}
        self._overlay: pygame.Surface = pygame.Surface((1, 1), pygame.SRCALPHA)
        self._hint_strip: pygame.Surface = pygame.Surface((1, 1), pygame.SRCALPHA)
        self._scene_surface: pygame.Surface = pygame.Surface((1, 1))

        self._rebuild_fonts()
        self._rebuild_layout()
        self.audio.play_music(loop=-1)

    def _font_size(self, ratio: float, min_size: int) -> int:
        """Compute proportional font size clamped to remain legible."""
        return max(min_size, round(BASE_HEIGHT * ratio * self.ui_scale))

    def _rebuild_fonts(self) -> None:
        """Rebuild cached fonts scaled to the current window dimensions."""
        self.ui_scale = min(self.win_w / BASE_WIDTH, self.win_h / BASE_HEIGHT)
        self._title_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_TITLE_RATIO, MIN_FONT_TITLE),
            bold=True,
        )
        self._banner_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_BANNER_RATIO, MIN_FONT_BANNER),
            bold=True,
        )
        self._countdown_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_COUNTDOWN_RATIO, MIN_FONT_COUNTDOWN),
            bold=True,
        )
        self._watermark_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_WATERMARK_RATIO, MIN_FONT_WATERMARK),
            bold=True,
        )
        self._menu_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_MENU_RATIO, MIN_FONT_MENU),
            bold=True,
        )
        self._hud_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_HUD_RATIO, MIN_FONT_HUD),
        )
        self._label_font: pygame.font.Font = pygame.font.SysFont(
            "consolas",
            self._font_size(FONT_LABEL_RATIO, MIN_FONT_LABEL),
            bold=True,
        )

    def _rebuild_layout(self) -> None:
        """Recompute net metrics, overlay surfaces, and clickable menu rects."""
        self._net_width = max(MIN_NET_WIDTH, round(self.win_w * NET_WIDTH_RATIO))
        self._net_dash_height = max(MIN_NET_DASH_HEIGHT, round(self.win_h * NET_DASH_HEIGHT_RATIO))
        self._net_dash_gap = max(MIN_NET_DASH_GAP, round(self.win_h * NET_DASH_GAP_RATIO))

        self._overlay = pygame.Surface((self.win_w, self.win_h), pygame.SRCALPHA)
        self._overlay.fill(COLOR_OVERLAY_BG)
        self._scene_surface = pygame.Surface((self.win_w, self.win_h))

        self._hint_strip_height = max(24, round(self.win_h * 0.06))
        self._hint_strip = pygame.Surface((self.win_w, self._hint_strip_height), pygame.SRCALPHA)
        self._hint_strip.fill((0, 0, 18, 150))

        cx = self.win_w // 2
        pad_x = max(24, round(44 * self.ui_scale))
        widest_label = max(
            self._menu_font.size(f"> {option.value} <")[0] for option in self._MENU_OPTIONS
        )
        widest_label = max(widest_label, self._menu_font.size("> Sound Settings <")[0])
        btn_w = max(round(290 * self.ui_scale), widest_label + pad_x)
        btn_h = max(26, round(46 * self.ui_scale))
        self._menu_button_rects = []
        for idx in range(3):
            rect = pygame.Rect(0, 0, btn_w, btn_h)
            rect.center = (cx, round(self.win_h * (0.40 + idx * 0.10)))
            self._menu_button_rects.append(rect)

        pill_width = max(62, round(104 * self.ui_scale))
        pill_height = max(22, round(34 * self.ui_scale))
        gap = max(6, round(12 * self.ui_scale))
        count = len(AI_DIFFICULTY_ORDER)
        total_width = count * pill_width + (count - 1) * gap
        start_x = (self.win_w - total_width) // 2
        y = round(self.win_h * 0.735)
        self._difficulty_rects = {
            name: pygame.Rect(start_x + i * (pill_width + gap), y, pill_width, pill_height)
            for i, name in enumerate(AI_DIFFICULTY_ORDER)
        }

        # Pause overlay clickable Sound Settings row
        pause_btn_w = max(160, round(300 * self.ui_scale))
        pause_btn_h = max(22, round(34 * self.ui_scale))
        self._pause_audio_rect = pygame.Rect(0, 0, pause_btn_w, pause_btn_h)
        self._pause_audio_rect.center = (cx, round(self.win_h * 0.562))

        # Audio settings panel rows & volume slider bars
        panel_w = max(320, round(520 * self.ui_scale))
        row_h = max(28, round(46 * self.ui_scale))
        self._audio_row_rects = []
        row_y_fracs = (0.37, 0.485, 0.60, 0.725)
        for frac in row_y_fracs:
            r = pygame.Rect(0, 0, panel_w, row_h)
            r.center = (cx, round(self.win_h * frac))
            self._audio_row_rects.append(r)

        bar_w = max(120, round(210 * self.ui_scale))
        bar_h = max(10, round(16 * self.ui_scale))
        pct_reserve = max(42, round(66 * self.ui_scale))
        self._audio_bar_rects = {}
        for row_idx in (0, 1):
            row = self._audio_row_rects[row_idx]
            bar_x = row.right - pct_reserve - bar_w
            bar_y = row.centery - bar_h // 2
            self._audio_bar_rects[row_idx] = pygame.Rect(bar_x, bar_y, bar_w, bar_h)

    def resize(self, win_w: int, win_h: int) -> None:
        """Dynamically resize entities, fonts, surfaces, and layout with no letterboxing."""
        new_w = max(MIN_WINDOW_WIDTH, win_w)
        new_h = max(MIN_WINDOW_HEIGHT, win_h)
        if new_w == self.win_w and new_h == self.win_h:
            return

        scale_x = new_w / max(1.0, float(self.win_w))
        scale_y = new_h / max(1.0, float(self.win_h))

        self.left_paddle.resize(new_w, new_h, scale_x, scale_y)
        self.right_paddle.resize(new_w, new_h, scale_x, scale_y)
        self.ball.resize(new_w, new_h, scale_x, scale_y)
        self.particles.resize(new_w, new_h, scale_x, scale_y)
        self.screen_fx.resize(new_w, new_h)

        # Ensure resizing mid-rally cannot leave the ball trapped inside a paddle
        if self.ball.rect.colliderect(self.left_paddle.rect):
            self.ball.pos.x = self.left_paddle.rect.right + self.ball.radius
        elif self.ball.rect.colliderect(self.right_paddle.rect):
            self.ball.pos.x = self.right_paddle.rect.left - self.ball.radius

        self.win_w = new_w
        self.win_h = new_h
        self._rebuild_fonts()
        self._rebuild_layout()
        self._skip_next_dt = True

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Process a discrete Pygame event. Returns False if the app should quit."""
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.WINDOWFOCUSLOST:
            if self.phase in (GamePhase.COUNTDOWN, GamePhase.PLAYING):
                self._pause_match()
            return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.phase == GamePhase.MENU:
                self._handle_menu_click(event.pos)
            elif self.phase == GamePhase.PAUSED:
                if self._pause_audio_rect.collidepoint(event.pos):
                    self._open_audio_settings(GamePhase.PAUSED)
            elif self.phase == GamePhase.AUDIO_SETTINGS:
                self._handle_audio_click(event.pos)
            return True

        if event.type != pygame.KEYDOWN:
            return True

        if event.key == pygame.K_v:
            self.audio.toggle_mute()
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
            elif event.key == pygame.K_o:
                self._open_audio_settings(GamePhase.PAUSED)
            elif event.key == pygame.K_r:
                self.start_match(self.mode)
            elif event.key == pygame.K_m:
                self.return_to_menu()
        elif self.phase == GamePhase.AUDIO_SETTINGS:
            self._handle_audio_key(event.key)
        elif self.phase == GamePhase.GAME_OVER:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self.start_match(self.mode)
            elif event.key == pygame.K_m:
                self.return_to_menu()

        return True

    def _pause_match(self) -> None:
        """Freeze the active match or countdown, dip music, and show pause overlay."""
        self._paused_from = self.phase
        self.phase = GamePhase.PAUSED
        self.audio.set_music_ducked(True)

    def _resume_match(self) -> None:
        """Return to the paused phase, restore music level, and guard dt spike."""
        self.phase = self._paused_from
        self.audio.set_music_ducked(False)
        self._skip_next_dt = True

    def _open_audio_settings(self, return_phase: GamePhase) -> None:
        """Open the Sound Settings overlay while preserving the caller phase."""
        self._audio_return_phase = return_phase
        self._audio_menu_index = 0
        self.phase = GamePhase.AUDIO_SETTINGS

    def _close_audio_settings(self) -> None:
        """Return cleanly to whichever screen opened Sound Settings."""
        self.phase = self._audio_return_phase

    def _adjust_music_volume(self, delta: float) -> None:
        """Step music volume cleanly without floating-point drift."""
        target = round(self.audio.music_volume + delta, 2)
        self.audio.set_music_volume(target)

    def _adjust_sfx_volume(self, delta: float) -> None:
        """Step SFX volume cleanly and play a test blip for immediate feedback."""
        target = round(self.audio.sfx_volume + delta, 2)
        self.audio.set_sfx_volume(target)
        self.audio.play_sfx_preview()

    def _handle_audio_key(self, key: int) -> None:
        """Handle keyboard navigation and adjustments inside Sound Settings."""
        if key == pygame.K_ESCAPE:
            self._close_audio_settings()
        elif key in (pygame.K_UP, pygame.K_w):
            self._audio_menu_index = (self._audio_menu_index - 1) % 4
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._audio_menu_index = (self._audio_menu_index + 1) % 4
        elif key == pygame.K_m:
            self.audio.toggle_mute()
        elif key in (pygame.K_LEFT, pygame.K_a):
            if self._audio_menu_index == 0:
                self._adjust_music_volume(-VOLUME_STEP)
            elif self._audio_menu_index == 1:
                self._adjust_sfx_volume(-VOLUME_STEP)
            elif self._audio_menu_index == 2:
                self.audio.toggle_mute()
        elif key in (pygame.K_RIGHT, pygame.K_d):
            if self._audio_menu_index == 0:
                self._adjust_music_volume(VOLUME_STEP)
            elif self._audio_menu_index == 1:
                self._adjust_sfx_volume(VOLUME_STEP)
            elif self._audio_menu_index == 2:
                self.audio.toggle_mute()
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self._audio_menu_index == 2:
                self.audio.toggle_mute()
            elif self._audio_menu_index == 3:
                self._close_audio_settings()

    def _handle_audio_click(self, pos: tuple[int, int]) -> None:
        """Handle mouse clicks on Sound Settings sliders, Mute toggle, and Back."""
        for row_idx, bar_rect in self._audio_bar_rects.items():
            hit_rect = bar_rect.inflate(10, 18)
            if hit_rect.collidepoint(pos):
                self._audio_menu_index = row_idx
                ratio = (pos[0] - bar_rect.left) / max(1, bar_rect.width)
                snapped = round(round(ratio / VOLUME_STEP) * VOLUME_STEP, 2)
                if row_idx == 0:
                    self.audio.set_music_volume(snapped)
                else:
                    self.audio.set_sfx_volume(snapped)
                    self.audio.play_sfx_preview()
                return

        for idx, row_rect in enumerate(self._audio_row_rects):
            if row_rect.collidepoint(pos):
                self._audio_menu_index = idx
                if idx == 2:
                    self.audio.toggle_mute()
                elif idx == 3:
                    self._close_audio_settings()
                return

    def _cycle_difficulty(self, step: int) -> None:
        """Cycle selected AI difficulty left (-1) or right (+1)."""
        idx = AI_DIFFICULTY_ORDER.index(self.selected_difficulty)
        self.selected_difficulty = AI_DIFFICULTY_ORDER[(idx + step) % len(AI_DIFFICULTY_ORDER)]

    def _handle_menu_click(self, pos: tuple[int, int]) -> None:
        """Handle clicks on main menu buttons and AI difficulty pills."""
        for idx, rect in enumerate(self._menu_button_rects):
            if rect.collidepoint(pos):
                self.menu_index = idx
                if idx < 2:
                    self.mode = self._MENU_OPTIONS[idx]
                    self.start_match(self.mode)
                else:
                    self._open_audio_settings(GamePhase.MENU)
                return

        if self.mode == GameMode.SINGLE_PLAYER:
            for name, rect in self._difficulty_rects.items():
                if rect.collidepoint(pos):
                    self.selected_difficulty = name
                    return

    def _handle_menu_key(self, key: int) -> None:
        """Handle navigation and selection inside the main menu."""
        if key in (pygame.K_UP, pygame.K_w):
            self.menu_index = (self.menu_index - 1) % 3
            if self.menu_index < 2:
                self.mode = self._MENU_OPTIONS[self.menu_index]
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.menu_index = (self.menu_index + 1) % 3
            if self.menu_index < 2:
                self.mode = self._MENU_OPTIONS[self.menu_index]
        elif key in (pygame.K_LEFT, pygame.K_a) and self.menu_index == 0:
            self._cycle_difficulty(-1)
        elif key in (pygame.K_RIGHT, pygame.K_d) and self.menu_index == 0:
            self._cycle_difficulty(1)
        elif key == pygame.K_o:
            self._open_audio_settings(GamePhase.MENU)
        elif key == pygame.K_1:
            self.menu_index = 0
            self.start_match(GameMode.SINGLE_PLAYER)
        elif key == pygame.K_2:
            self.menu_index = 1
            self.start_match(GameMode.TWO_PLAYER)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.menu_index < 2:
                self.start_match(self._MENU_OPTIONS[self.menu_index])
            else:
                self._open_audio_settings(GamePhase.MENU)

    def start_match(self, mode: GameMode) -> None:
        """Initialize a fresh match and enter the pre-serve countdown."""
        self.mode = mode
        self._active_ai_preset = AI_DIFFICULTIES[self.selected_difficulty]
        if mode == GameMode.SINGLE_PLAYER:
            self.ball.set_speed_profile(
                self._active_ai_preset["ball_base_speed"],
                self._active_ai_preset["ball_speed_increment"],
                self._active_ai_preset["ball_max_speed"],
            )
        else:
            self.ball.set_speed_profile(
                BALL_BASE_SPEED,
                BALL_SPEED_INCREMENT,
                BALL_MAX_SPEED,
            )
        self._skip_next_dt = False
        self.p1_score = 0
        self.p2_score = 0
        self.longest_rally = 0
        self.winner = None
        self.left_paddle.reset()
        self.right_paddle.reset()
        self.particles.clear()
        self.screen_fx.reset()
        self.audio.set_music_ducked(False)
        self.audio.play_music(loop=-1)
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
        self.ball.set_speed_profile(
            BALL_BASE_SPEED,
            BALL_SPEED_INCREMENT,
            BALL_MAX_SPEED,
        )
        self.ball.reset()
        self.particles.clear()
        self.screen_fx.reset()
        self.audio.set_music_ducked(False)
        self.audio.play_music(loop=-1)

    def _begin_countdown(self, serve_direction: Literal[-1, 1] | None) -> None:
        """Center the ball and start the brief serve countdown."""
        self.ball.reset(serve_direction=serve_direction)
        self.pending_serve_dir = 1 if self.ball.vel.x >= 0.0 else -1
        self.countdown_timer = COUNTDOWN_DURATION
        self.phase = GamePhase.COUNTDOWN

    def _trigger_impact_fx(self, result: BallUpdateResult) -> None:
        """Spawn directional spark bursts, hitstop, and micro screen shake from ball events."""
        speed_t = self.ball.speed_ratio

        if result.paddle_hit and result.hit_pos is not None:
            hx, hy = result.hit_pos
            if result.hit_side == "left":
                color = COLOR_P1
                angle_range = (-math.pi * 0.42, math.pi * 0.42)
            else:
                color = COLOR_P2
                angle_range = (math.pi * 0.58, math.pi * 1.42)

            self.particles.emit_burst(
                hx,
                hy,
                random.randint(*PARTICLE_PADDLE_COUNT),
                color,
                speed_range=(
                    PARTICLE_BASE_SPEED_MIN * (0.9 + 0.35 * speed_t),
                    PARTICLE_BASE_SPEED_MAX * (0.9 + 0.45 * speed_t),
                ),
                angle_range=angle_range,
            )
            hitstop = HITSTOP_PADDLE_MIN + (HITSTOP_PADDLE_MAX - HITSTOP_PADDLE_MIN) * speed_t
            shake = SHAKE_PADDLE_MIN + (SHAKE_PADDLE_MAX - SHAKE_PADDLE_MIN) * speed_t
            self.screen_fx.trigger_hitstop(hitstop)
            self.screen_fx.trigger_shake(shake, SHAKE_PADDLE_DURATION)
            self.audio.play_paddle_hit()

        if result.wall_hit:
            if not result.paddle_hit and result.hit_pos is not None:
                wx, wy = result.hit_pos
            else:
                wx = self.ball.pos.x
                wy = 0.0 if self.ball.pos.y <= self.win_h * 0.5 else float(self.win_h)

            if wy <= self.win_h * 0.5:
                angle_range = (math.pi * 0.12, math.pi * 0.88)
            else:
                angle_range = (-math.pi * 0.88, -math.pi * 0.12)

            self.particles.emit_burst(
                wx,
                wy,
                random.randint(*PARTICLE_WALL_COUNT),
                COLOR_BALL,
                speed_range=(PARTICLE_BASE_SPEED_MIN * 0.7, PARTICLE_BASE_SPEED_MAX * 0.7),
                size_range=(PARTICLE_BASE_RADIUS_MIN * 0.85, PARTICLE_BASE_RADIUS_MAX * 0.85),
                angle_range=angle_range,
            )
            self.audio.play_wall_bounce()

        if result.scorer is not None:
            gy = max(10.0, min(float(self.win_h - 10), self.ball.pos.y))
            if result.scorer == "p1":
                gx = float(self.win_w - 2)
                color = COLOR_P1
                angle_range = (math.pi * 0.55, math.pi * 1.45)
            else:
                gx = 2.0
                color = COLOR_P2
                angle_range = (-math.pi * 0.45, math.pi * 0.45)

            self.particles.emit_burst(
                gx,
                gy,
                random.randint(*PARTICLE_GOAL_COUNT),
                color,
                speed_range=(PARTICLE_BASE_SPEED_MIN * 1.25, PARTICLE_BASE_SPEED_MAX * 1.45),
                lifetime_range=(PARTICLE_LIFETIME_MIN * 1.15, PARTICLE_LIFETIME_MAX * 1.25),
                size_range=(PARTICLE_BASE_RADIUS_MIN * 1.1, PARTICLE_BASE_RADIUS_MAX * 1.2),
                angle_range=angle_range,
            )
            self.screen_fx.trigger_hitstop(HITSTOP_GOAL)
            self.screen_fx.trigger_shake(SHAKE_GOAL_INTENSITY, SHAKE_GOAL_DURATION)

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> BallUpdateResult | None:
        """Advance active simulation state by dt seconds."""
        if dt <= 0.0:
            return None

        if self.phase in (GamePhase.MENU, GamePhase.PAUSED, GamePhase.AUDIO_SETTINGS):
            return None

        if self._skip_next_dt:
            self._skip_next_dt = False
            return None

        if self.phase == GamePhase.GAME_OVER:
            self.screen_fx.update(dt)
            self.particles.update(dt)
            return None

        hitstop_active = self.screen_fx.update(dt)
        self.particles.update(dt)
        if hitstop_active:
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
                speed=self._active_ai_preset["speed"],
                reaction_deadzone=self._active_ai_preset["reaction_deadzone"],
                reaction_lag=self._active_ai_preset["reaction_lag"],
                error_margin=self._active_ai_preset["error_margin"],
            )
        else:
            # During countdown in Single Mode, gently glide AI back to center
            self.right_paddle.update_ai(
                self.win_h / 2.0,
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

        if result.paddle_hit or result.wall_hit or result.scorer is not None:
            self._trigger_impact_fx(result)

        if result.scorer == "p1":
            self.p1_score += 1
            if self.p1_score >= WIN_SCORE:
                self.winner = "p1"
                self.phase = GamePhase.GAME_OVER
                self.audio.play_win()
            else:
                self.audio.play_score()
                self._begin_countdown(serve_direction=1)
        elif result.scorer == "p2":
            self.p2_score += 1
            if self.p2_score >= WIN_SCORE:
                self.winner = "p2"
                self.phase = GamePhase.GAME_OVER
                self.audio.play_win()
            else:
                self.audio.play_score()
                self._begin_countdown(serve_direction=-1)

        return result

    def _draw_world(self, surface: pygame.Surface) -> None:
        """Render background, court net, score watermarks, entities, and particles."""
        surface.fill(COLOR_BG)
        self._draw_center_net(surface)

        show_scores = self.phase != GamePhase.MENU and not (
            self.phase == GamePhase.AUDIO_SETTINGS and self._audio_return_phase == GamePhase.MENU
        )
        if show_scores:
            self._draw_score_watermarks(surface)

        self.left_paddle.draw(surface)
        self.right_paddle.draw(surface)
        self.ball.draw(surface)
        self.particles.draw(surface)

    def render(self, surface: pygame.Surface) -> None:
        """Draw the shake-enabled world followed by crisp unshaken HUD and overlays."""
        is_menu_view = self.phase == GamePhase.MENU or (
            self.phase == GamePhase.AUDIO_SETTINGS and self._audio_return_phase == GamePhase.MENU
        )
        offset = (0, 0) if is_menu_view else self.screen_fx.get_offset()
        if offset != (0, 0):
            self._draw_world(self._scene_surface)
            surface.fill(COLOR_BG)
            surface.blit(self._scene_surface, offset)
        else:
            self._draw_world(surface)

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
        elif self.phase == GamePhase.AUDIO_SETTINGS:
            if self._audio_return_phase == GamePhase.PAUSED:
                self._draw_match_hud(surface, show_footer=False)
                if self._paused_from == GamePhase.COUNTDOWN:
                    self._draw_countdown(surface)
            self._draw_audio_settings(surface)
        elif self.phase == GamePhase.GAME_OVER:
            self._draw_match_hud(surface)
            self._draw_game_over(surface)

    def _draw_center_net(self, surface: pygame.Surface) -> None:
        """Draw a crisp dashed neon center line scaled to window dimensions."""
        x = (self.win_w - self._net_width) // 2
        step = self._net_dash_height + self._net_dash_gap
        top_pad = max(6, round(self.win_h * 0.017))
        radius = max(1, self._net_width // 2)
        for y in range(top_pad, self.win_h - top_pad, step):
            pygame.draw.rect(
                surface,
                COLOR_NET,
                (x, y, self._net_width, self._net_dash_height),
                border_radius=radius,
            )

    def _draw_score_watermarks(self, surface: pygame.Surface) -> None:
        """Render large subtle score digits behind the active playfield."""
        p1_surf = self._watermark_font.render(str(self.p1_score), True, COLOR_SCORE_WATERMARK)
        p2_surf = self._watermark_font.render(str(self.p2_score), True, COLOR_SCORE_WATERMARK)

        p1_rect = p1_surf.get_rect(center=(self.win_w * 0.25, self.win_h * 0.5))
        p2_rect = p2_surf.get_rect(center=(self.win_w * 0.75, self.win_h * 0.5))

        surface.blit(p1_surf, p1_rect)
        surface.blit(p2_surf, p2_rect)

    def _draw_match_hud(self, surface: pygame.Surface, *, show_footer: bool = True) -> None:
        """Draw player tags, mode badge, and optional live rally footer."""
        top_y = max(8, round(self.win_h * 0.026))
        side_x = round(self.left_paddle.margin)

        p1_label = self._label_font.render("P1", True, COLOR_P1)
        p2_text = (
            f"AI ({self.selected_difficulty.upper()})"
            if self.mode == GameMode.SINGLE_PLAYER
            else "P2"
        )
        p2_label = self._label_font.render(p2_text, True, COLOR_P2)
        mode_badge = self._label_font.render(self.mode.value.upper(), True, COLOR_TEXT_DIM)

        surface.blit(p1_label, (side_x, top_y))
        surface.blit(p2_label, (self.win_w - side_x - p2_label.get_width(), top_y))
        surface.blit(mode_badge, (self.win_w // 2 - mode_badge.get_width() // 2, top_y))

        if show_footer:
            sfx_label = "OFF" if self.audio.muted else "ON"
            hud_text = (
                f"RALLY: {self.ball.rally_count} | "
                f"[P] Pause [R] Restart [M] Menu [V] SFX:{sfx_label} [F11]"
            )
            hud_surf = self._hud_font.render(hud_text, True, COLOR_TEXT_DIM)
            footer_y = self.win_h - hud_surf.get_height() - max(6, round(self.win_h * 0.017))
            surface.blit(hud_surf, (self.win_w // 2 - hud_surf.get_width() // 2, footer_y))

    def _draw_hint_strip(self, surface: pygame.Surface) -> None:
        """Draw a subtle muted controls hint strip along the bottom edge."""
        strip_rect = self._hint_strip.get_rect(bottomleft=(0, self.win_h))
        surface.blit(self._hint_strip, strip_rect)

        muted_tag = " (MUTED)" if self.audio.muted else ""
        hint_text = f"P1: W/S  •  P2: ↑/↓  •  P: Pause  •  V: Mute{muted_tag}  •  F11: Fullscreen"
        hint_surf = self._hud_font.render(hint_text, True, (110, 125, 160))
        surface.blit(hint_surf, hint_surf.get_rect(center=strip_rect.center))

    def _draw_countdown(self, surface: pygame.Surface) -> None:
        """Display the 3.. 2.. 1.. serve countdown and serve direction indicator."""
        step_duration = COUNTDOWN_DURATION / COUNTDOWN_STEPS
        number = max(1, min(COUNTDOWN_STEPS, math.ceil(self.countdown_timer / step_duration)))

        cx = self.win_w // 2
        cy = self.win_h // 2

        count_surf = self._countdown_font.render(str(number), True, COLOR_ACCENT)
        count_y = cy - round(self.win_h * 0.125)
        surface.blit(count_surf, count_surf.get_rect(center=(cx, count_y)))

        # Draw subtle serve direction chevron scaled next to the ball
        dir_sign = self.pending_serve_dir if self.pending_serve_dir in (-1, 1) else 1
        tip_dist = max(16, round(self.ball.radius * 3.8))
        base_dist = max(10, round(self.ball.radius * 2.4))
        wing = max(4, round(self.ball.radius * 0.9))
        chevron = [
            (cx + dir_sign * tip_dist, cy),
            (cx + dir_sign * base_dist, cy - wing),
            (cx + dir_sign * base_dist, cy + wing),
        ]
        color = COLOR_P2 if dir_sign == 1 else COLOR_P1
        pygame.draw.polygon(surface, color, chevron)

    def _draw_menu(self, surface: pygame.Surface) -> None:
        """Render the REBOUND title screen and mode selector proportionally."""
        surface.blit(self._overlay, (0, 0))
        cx = self.win_w // 2

        # Layered neon title
        title_text = WINDOW_TITLE.upper()
        shadow_offset = max(2, round(4 * self.ui_scale))
        shadow_surf = self._title_font.render(title_text, True, COLOR_P1)
        title_surf = self._title_font.render(title_text, True, COLOR_TEXT)
        title_rect = title_surf.get_rect(center=(cx, round(self.win_h * 0.21)))
        surface.blit(shadow_surf, (title_rect.x + shadow_offset, title_rect.y + shadow_offset))
        surface.blit(title_surf, title_rect)

        subtitle = self._hud_font.render(f"FIRST TO {WIN_SCORE} WINS", True, COLOR_TEXT_DIM)
        surface.blit(subtitle, subtitle.get_rect(center=(cx, round(self.win_h * 0.30))))

        # Mode & Sound selection buttons
        btn_radius = max(4, round(8 * self.ui_scale))
        border_w = max(1, round(2 * self.ui_scale))
        menu_labels = (
            self._MENU_OPTIONS[0].value,
            self._MENU_OPTIONS[1].value,
            "Sound Settings",
        )

        for idx, raw_label in enumerate(menu_labels):
            is_selected = idx == self.menu_index
            button_rect = self._menu_button_rects[idx]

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
            opt_surf = self._menu_font.render(label, True, text_color)
            surface.blit(opt_surf, opt_surf.get_rect(center=button_rect.center))

        # AI Difficulty selector (active for Single Mode, dimmed for Multiplayer Mode)
        ai_active = self.mode == GameMode.SINGLE_PLAYER
        diff_heading_color = COLOR_TEXT_DIM if ai_active else (55, 65, 98)
        diff_heading = self._label_font.render(
            "AI DIFFICULTY (A/D OR LEFT/RIGHT)" if ai_active else "AI DIFFICULTY (SINGLE MODE)",
            True,
            diff_heading_color,
        )
        surface.blit(diff_heading, diff_heading.get_rect(center=(cx, round(self.win_h * 0.70))))

        pill_radius = max(3, round(6 * self.ui_scale))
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

            pygame.draw.rect(surface, fill_color, pill_rect, border_radius=pill_radius)
            pygame.draw.rect(
                surface,
                border_color,
                pill_rect,
                width=border_w,
                border_radius=pill_radius,
            )

            pill_surf = self._label_font.render(name.upper(), True, text_color)
            surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

        # Menu action hint + muted footer controls strip
        menu_hint = "Enter: Select  •  1/2: Quick Start  •  O: Sound  •  Esc: Quit"
        menu_hint_surf = self._label_font.render(menu_hint, True, COLOR_TEXT_DIM)
        surface.blit(menu_hint_surf, menu_hint_surf.get_rect(center=(cx, round(self.win_h * 0.865))))
        self._draw_hint_strip(surface)

    def _draw_paused(self, surface: pygame.Surface) -> None:
        """Render the pause overlay with quick access to Sound Settings."""
        surface.blit(self._overlay, (0, 0))
        cx = self.win_w // 2

        title_surf = self._banner_font.render("PAUSED", True, COLOR_ACCENT)
        surface.blit(title_surf, title_surf.get_rect(center=(cx, round(self.win_h * 0.34))))

        options = (
            ("Resume", "P / ESC / ENTER", 0.482),
            ("Sound Settings", "O", 0.562),
            ("Restart Match", "R", 0.642),
            ("Main Menu", "M", 0.722),
        )
        for idx, (label, shortcut, y_frac) in enumerate(options):
            text = f"{label}   [{shortcut}]"
            color = COLOR_TEXT if idx == 0 else COLOR_TEXT_DIM
            font = self._menu_font if idx == 0 else self._hud_font
            opt_surf = font.render(text, True, color)
            surface.blit(opt_surf, opt_surf.get_rect(center=(cx, round(self.win_h * y_frac))))

    def _draw_audio_settings(self, surface: pygame.Surface) -> None:
        """Render the Sound Settings overlay with Music/SFX sliders and Mute toggle."""
        surface.blit(self._overlay, (0, 0))
        cx = self.win_w // 2

        title_surf = self._banner_font.render("SOUND SETTINGS", True, COLOR_ACCENT)
        surface.blit(title_surf, title_surf.get_rect(center=(cx, round(self.win_h * 0.22))))

        pad_x = max(12, round(18 * self.ui_scale))
        border_w = max(1, round(2 * self.ui_scale))
        row_radius = max(4, round(8 * self.ui_scale))
        bar_radius = max(3, round(6 * self.ui_scale))

        # Rows 0 & 1: Music Volume and SFX Volume sliders
        slider_specs = (
            (0, "MUSIC VOLUME", self.audio.music_volume, COLOR_P1),
            (1, "SFX VOLUME", self.audio.sfx_volume, COLOR_P2),
        )
        for row_idx, label, value, active_color in slider_specs:
            row_rect = self._audio_row_rects[row_idx]
            bar_rect = self._audio_bar_rects[row_idx]
            is_selected = self._audio_menu_index == row_idx

            fill_color = (18, 28, 62) if is_selected else (8, 12, 36)
            border_color = COLOR_ACCENT if is_selected else COLOR_NET
            pygame.draw.rect(surface, fill_color, row_rect, border_radius=row_radius)
            pygame.draw.rect(
                surface, border_color, row_rect, width=border_w, border_radius=row_radius
            )

            lbl_color = COLOR_ACCENT if is_selected else COLOR_TEXT
            lbl_surf = self._label_font.render(label, True, lbl_color)
            surface.blit(
                lbl_surf, lbl_surf.get_rect(midleft=(row_rect.left + pad_x, row_rect.centery))
            )

            # Track background and filled bar (dimmed visually when muted)
            pygame.draw.rect(surface, (28, 38, 72), bar_rect, border_radius=bar_radius)
            bar_color = COLOR_TEXT_DIM if self.audio.muted else active_color
            fill_w = round(bar_rect.width * value)
            if fill_w > 0:
                fill_rect = pygame.Rect(bar_rect.left, bar_rect.top, fill_w, bar_rect.height)
                pygame.draw.rect(surface, bar_color, fill_rect, border_radius=bar_radius)

            # Slider knob
            knob_x = bar_rect.left + fill_w
            knob_r = max(5, round(bar_rect.height * 0.65))
            pygame.draw.circle(surface, COLOR_TEXT, (knob_x, bar_rect.centery), knob_r)

            pct_text = f"{round(value * 100):3d}%"
            pct_color = COLOR_TEXT_DIM if self.audio.muted else COLOR_TEXT
            pct_surf = self._label_font.render(pct_text, True, pct_color)
            surface.blit(
                pct_surf, pct_surf.get_rect(midright=(row_rect.right - pad_x, row_rect.centery))
            )

        # Row 2: Mute All toggle switch
        mute_row = self._audio_row_rects[2]
        mute_selected = self._audio_menu_index == 2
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
        mute_lbl = self._label_font.render(
            "MUTE ALL", True, COLOR_ACCENT if mute_selected else COLOR_TEXT
        )
        surface.blit(
            mute_lbl, mute_lbl.get_rect(midleft=(mute_row.left + pad_x, mute_row.centery))
        )

        pill_w = max(58, round(86 * self.ui_scale))
        pill_h = max(20, round(28 * self.ui_scale))
        pill_rect = pygame.Rect(0, 0, pill_w, pill_h)
        pill_rect.midright = (mute_row.right - pad_x, mute_row.centery)
        pill_fill = (95, 24, 52) if self.audio.muted else (18, 72, 92)
        pill_border = COLOR_P2 if self.audio.muted else COLOR_P1
        pill_text = "ON" if self.audio.muted else "OFF"
        pygame.draw.rect(surface, pill_fill, pill_rect, border_radius=bar_radius)
        pygame.draw.rect(surface, pill_border, pill_rect, width=border_w, border_radius=bar_radius)
        pill_surf = self._label_font.render(pill_text, True, COLOR_TEXT)
        surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

        # Row 3: Back button
        back_row = self._audio_row_rects[3]
        back_selected = self._audio_menu_index == 3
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
        back_surf = self._menu_font.render(
            back_label, True, COLOR_ACCENT if back_selected else COLOR_TEXT
        )
        surface.blit(back_surf, back_surf.get_rect(center=back_row.center))

        hint = "W/S: Select  •  A/D or ←/→: Adjust  •  M: Mute  •  Esc: Back"
        hint_surf = self._hud_font.render(hint, True, COLOR_TEXT_DIM)
        surface.blit(hint_surf, hint_surf.get_rect(center=(cx, round(self.win_h * 0.86))))
        self._draw_hint_strip(surface)

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        """Render the winner banner, match stats, and rematch controls."""
        surface.blit(self._overlay, (0, 0))
        cx = self.win_w // 2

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
        surface.blit(banner_surf, banner_surf.get_rect(center=(cx, round(self.win_h * 0.333))))

        score_text = f"{self.p1_score}  -  {self.p2_score}"
        score_surf = self._title_font.render(score_text, True, COLOR_TEXT)
        surface.blit(score_surf, score_surf.get_rect(center=(cx, round(self.win_h * 0.483))))

        rally_stat = f"LONGEST RALLY: {self.longest_rally}"
        rally_surf = self._menu_font.render(rally_stat, True, COLOR_ACCENT)
        surface.blit(rally_surf, rally_surf.get_rect(center=(cx, round(self.win_h * 0.608))))

        prompt = "Press R to Rematch   |   Press M for Menu   |   ESC to Quit"
        prompt_surf = self._hud_font.render(prompt, True, COLOR_TEXT_DIM)
        surface.blit(prompt_surf, prompt_surf.get_rect(center=(cx, round(self.win_h * 0.758))))
