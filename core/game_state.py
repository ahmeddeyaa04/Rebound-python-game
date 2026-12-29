"""Game state machine managing MENU, COUNTDOWN, PLAYING, PAUSED, and GAME_OVER flows."""

from datetime import datetime
from enum import Enum, auto
import math
from pathlib import Path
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
    COLOR_BALL,
    COLOR_BG,
    COLOR_NET,
    COLOR_OVERLAY_BG,
    COLOR_P1,
    COLOR_P1_CORE,
    COLOR_P2,
    COLOR_P2_CORE,
    COLOR_SCORE_WATERMARK,
    COUNTDOWN_DURATION,
    DEFAULT_AI_DIFFICULTY,
    DEFAULT_HEIGHT,
    DEFAULT_SERIES_LENGTH,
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
    SERIES_OPTIONS,
    SHAKE_GOAL_DURATION,
    SHAKE_GOAL_INTENSITY,
    SHAKE_PADDLE_DURATION,
    SHAKE_PADDLE_MAX,
    SHAKE_PADDLE_MIN,
    VOLUME_STEP,
    WIN_SCORE,
    WIN_SCORE_OPTIONS,
)
from core.audio import SoundManager
from core.storage import (
    RECORD_MODE_MULTIPLAYER,
    RECORD_MODE_SINGLE,
    MatchResult,
    ModeRecords,
    SoundSettings,
    append_history,
    load_history,
    load_records,
    load_sound_settings,
    save_mode_records,
    save_sound_settings,
)
from effects import ParticleSystem, ScreenFX
from entities import Ball, Paddle
from entities.ball import BallUpdateResult
from ui import (
    draw_audio_settings,
    draw_countdown,
    draw_game_over,
    draw_hint_strip,
    draw_history,
    draw_match_hud,
    draw_menu,
    draw_paused,
    load_font,
)


class GamePhase(Enum):
    """High-level game loop states."""

    MENU = auto()
    COUNTDOWN = auto()
    PLAYING = auto()
    PAUSED = auto()
    AUDIO_SETTINGS = auto()
    HISTORY = auto()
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

    def __init__(
        self,
        win_w: int = DEFAULT_WIDTH,
        win_h: int = DEFAULT_HEIGHT,
        settings_path: Path | str | None = None,
    ) -> None:
        self.win_w: int = max(MIN_WINDOW_WIDTH, win_w)
        self.win_h: int = max(MIN_WINDOW_HEIGHT, win_h)
        self.ui_scale: float = min(self.win_w / BASE_WIDTH, self.win_h / BASE_HEIGHT)
        self._settings_path: Path | None = (
            Path(settings_path) if settings_path is not None else None
        )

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
        saved_sound = load_sound_settings(self._settings_path)
        self.records: dict[str, ModeRecords] = load_records(self._settings_path)
        self.history: list[MatchResult] = load_history(self._settings_path)
        self.audio: SoundManager = SoundManager(
            music_volume=saved_sound.music_volume,
            sfx_volume=saved_sound.sfx_volume,
            muted=saved_sound.muted,
        )

        self.phase: GamePhase = GamePhase.MENU
        self.mode: GameMode = GameMode.SINGLE_PLAYER
        self.menu_index: int = 0
        self.selected_difficulty: str = DEFAULT_AI_DIFFICULTY
        self.win_score: int = WIN_SCORE
        self.series_length: int = DEFAULT_SERIES_LENGTH
        self._active_ai_preset: AIDifficultyPreset = AI_DIFFICULTIES[self.selected_difficulty]

        self.p1_score: int = 0
        self.p2_score: int = 0
        self.p1_games_won: int = 0
        self.p2_games_won: int = 0
        self.longest_rally: int = 0
        self.series_longest_rally: int = 0
        self.winner: Literal["p1", "p2"] | None = None
        self.series_winner: Literal["p1", "p2"] | None = None

        self.countdown_timer: float = 0.0
        self.pending_serve_dir: Literal[-1, 1] | None = None
        self._paused_from: GamePhase = GamePhase.PLAYING
        self._audio_return_phase: GamePhase = GamePhase.MENU
        self._audio_menu_index: int = 0  # 0: Music, 1: SFX, 2: Mute All, 3: Back
        self._dragging_slider: int | None = None
        self._skip_next_dt: bool = False

        # Dynamic layout, surfaces, and fonts
        self._net_width: int = MIN_NET_WIDTH
        self._net_dash_height: int = MIN_NET_DASH_HEIGHT
        self._net_dash_gap: int = MIN_NET_DASH_GAP
        self._hint_strip_height: int = 36
        self._difficulty_rects: dict[str, pygame.Rect] = {}
        self._win_score_rects: dict[int, pygame.Rect] = {}
        self._series_rects: dict[int, pygame.Rect] = {}
        self._menu_button_rects: list[pygame.Rect] = []
        self._pause_audio_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
        self._audio_row_rects: list[pygame.Rect] = []
        self._audio_bar_rects: dict[int, pygame.Rect] = {}
        self._history_back_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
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
        self._title_font: pygame.font.Font = load_font(
            self._font_size(FONT_TITLE_RATIO, MIN_FONT_TITLE),
            bold=True,
        )
        self._banner_font: pygame.font.Font = load_font(
            self._font_size(FONT_BANNER_RATIO, MIN_FONT_BANNER),
            bold=True,
        )
        self._countdown_font: pygame.font.Font = load_font(
            self._font_size(FONT_COUNTDOWN_RATIO, MIN_FONT_COUNTDOWN),
            bold=True,
        )
        self._watermark_font: pygame.font.Font = load_font(
            self._font_size(FONT_WATERMARK_RATIO, MIN_FONT_WATERMARK),
            bold=True,
        )
        self._menu_font: pygame.font.Font = load_font(
            self._font_size(FONT_MENU_RATIO, MIN_FONT_MENU),
            bold=True,
        )
        self._hud_font: pygame.font.Font = load_font(
            self._font_size(FONT_HUD_RATIO, MIN_FONT_HUD),
        )
        self._label_font: pygame.font.Font = load_font(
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
        widest_label = max(
            widest_label,
            self._menu_font.size("> Sound Settings <")[0],
            self._menu_font.size("> Match History <")[0],
        )
        btn_w = max(round(290 * self.ui_scale), widest_label + pad_x)
        btn_h = max(24, round(40 * self.ui_scale))
        self._menu_button_rects = []
        for idx in range(4):
            rect = pygame.Rect(0, 0, btn_w, btn_h)
            rect.center = (cx, round(self.win_h * (0.34 + idx * 0.095)))
            self._menu_button_rects.append(rect)

        pill_height = max(22, round(34 * self.ui_scale))
        gap = max(4, round(8 * self.ui_scale))
        diff_pill_w = max(50, round(92 * self.ui_scale))
        diff_count = len(AI_DIFFICULTY_ORDER)
        diff_total_w = diff_count * diff_pill_w + (diff_count - 1) * gap

        score_pill_w = max(36, round(64 * self.ui_scale))
        score_count = len(WIN_SCORE_OPTIONS)
        score_total_w = score_count * score_pill_w + (score_count - 1) * gap

        series_pill_w = max(38, round(68 * self.ui_scale))
        series_count = len(SERIES_OPTIONS)
        series_total_w = series_count * series_pill_w + (series_count - 1) * gap

        group_gap = max(16, round(44 * self.ui_scale))
        row_total_w = diff_total_w + group_gap + score_total_w + group_gap + series_total_w
        row_start_x = (self.win_w - row_total_w) // 2
        y = round(self.win_h * 0.755)
        self._difficulty_rects = {
            name: pygame.Rect(row_start_x + i * (diff_pill_w + gap), y, diff_pill_w, pill_height)
            for i, name in enumerate(AI_DIFFICULTY_ORDER)
        }
        score_start_x = row_start_x + diff_total_w + group_gap
        self._win_score_rects = {
            target: pygame.Rect(
                score_start_x + i * (score_pill_w + gap), y, score_pill_w, pill_height
            )
            for i, target in enumerate(WIN_SCORE_OPTIONS)
        }
        series_start_x = score_start_x + score_total_w + group_gap
        self._series_rects = {
            length: pygame.Rect(
                series_start_x + i * (series_pill_w + gap), y, series_pill_w, pill_height
            )
            for i, length in enumerate(SERIES_OPTIONS)
        }

        # Pause overlay clickable Sound Settings row
        pause_btn_w = max(160, round(300 * self.ui_scale))
        pause_btn_h = max(22, round(34 * self.ui_scale))
        self._pause_audio_rect = pygame.Rect(0, 0, pause_btn_w, pause_btn_h)
        self._pause_audio_rect.center = (cx, round(self.win_h * 0.562))

        # Audio settings panel rows & volume slider bars (sized from live font metrics)
        audio_pad_x = max(12, round(18 * self.ui_scale))
        audio_gap = max(8, round(14 * self.ui_scale))
        bar_h = max(10, round(16 * self.ui_scale))
        knob_r = max(5, round(bar_h * 0.65))
        pct_w = self._label_font.size("100%")[0]
        label_w = max(
            self._label_font.size("MUSIC VOLUME")[0],
            self._label_font.size("SFX VOLUME")[0],
        )
        pct_reserve = audio_pad_x + pct_w + knob_r + audio_gap
        bar_w = max(120, round(210 * self.ui_scale))
        min_panel_w = audio_pad_x + label_w + audio_gap + knob_r + bar_w + pct_reserve
        panel_w = max(320, round(520 * self.ui_scale), min_panel_w)
        panel_w = min(panel_w, self.win_w - max(16, round(32 * self.ui_scale)))
        row_h = max(28, round(46 * self.ui_scale))
        self._audio_row_rects = []
        row_y_fracs = (0.37, 0.485, 0.60, 0.725)
        for frac in row_y_fracs:
            r = pygame.Rect(0, 0, panel_w, row_h)
            r.center = (cx, round(self.win_h * frac))
            self._audio_row_rects.append(r)

        max_bar_w = max(80, panel_w - (audio_pad_x + label_w + audio_gap + knob_r + pct_reserve))
        bar_w = min(bar_w, max_bar_w)
        self._audio_bar_rects = {}
        for row_idx in (0, 1):
            row = self._audio_row_rects[row_idx]
            bar_x = row.right - pct_reserve - bar_w
            bar_y = row.centery - bar_h // 2
            self._audio_bar_rects[row_idx] = pygame.Rect(bar_x, bar_y, bar_w, bar_h)

        # History screen Back button with generous clearance for the bottom hint
        back_w = max(140, round(260 * self.ui_scale))
        back_h = max(22, round(38 * self.ui_scale))
        self._history_back_rect = pygame.Rect(0, 0, back_w, back_h)
        self._history_back_rect.center = (cx, round(self.win_h * 0.795))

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
            elif self.phase == GamePhase.HISTORY:
                if self._history_back_rect.collidepoint(event.pos):
                    self._close_history()
            return True

        if event.type == pygame.MOUSEMOTION:
            if self.phase == GamePhase.AUDIO_SETTINGS and self._dragging_slider is not None:
                if event.buttons[0]:
                    self._set_slider_from_x(self._dragging_slider, event.pos[0])
                else:
                    self._dragging_slider = None
                    self._save_sound_settings()
            return True

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.phase == GamePhase.AUDIO_SETTINGS and self._dragging_slider is not None:
                self._finish_slider_drag(event.pos[0])
            else:
                self._dragging_slider = None
            return True

        if event.type != pygame.KEYDOWN:
            return True

        if event.key == pygame.K_v:
            self._toggle_mute()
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
        elif self.phase == GamePhase.HISTORY:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_m):
                self._close_history()
        elif self.phase == GamePhase.GAME_OVER:
            if event.key == pygame.K_ESCAPE:
                return False
            if self.series_winner is None:
                if event.key in (pygame.K_n, pygame.K_RETURN, pygame.K_SPACE):
                    self._start_next_game()
                elif event.key == pygame.K_r:
                    self.start_match(self.mode)
                elif event.key == pygame.K_m:
                    self.return_to_menu()
            else:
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
        self._dragging_slider = None
        self.phase = GamePhase.AUDIO_SETTINGS

    def _open_history(self) -> None:
        """Open the Match History screen from the main menu."""
        self.phase = GamePhase.HISTORY

    def _close_history(self) -> None:
        """Return from the Match History screen to the main menu."""
        self.phase = GamePhase.MENU

    def _save_sound_settings(self) -> None:
        """Persist current music volume, SFX volume, and mute state to disk."""
        save_sound_settings(
            SoundSettings(
                music_volume=self.audio.music_volume,
                sfx_volume=self.audio.sfx_volume,
                muted=self.audio.muted,
            ),
            path=self._settings_path,
        )

    def _record_mode_key(self, mode: GameMode | None = None) -> str:
        """Map a GameMode to its persistent records key."""
        active_mode = self.mode if mode is None else mode
        return (
            RECORD_MODE_SINGLE
            if active_mode == GameMode.SINGLE_PLAYER
            else RECORD_MODE_MULTIPLAYER
        )

    def _games_to_win(self) -> int:
        """Return the number of game wins required to take the active series."""
        return self.series_length // 2 + 1

    def _record_game_result(self, winner: Literal["p1", "p2"], *, count_win: bool) -> None:
        """Persist best rally immediately, and increment win count only when the series ends."""
        mode_key = self._record_mode_key()
        current = self.records.get(mode_key, ModeRecords())
        updated = ModeRecords(
            best_rally=max(current.best_rally, self.series_longest_rally, self.longest_rally),
            p1_wins=current.p1_wins + (1 if count_win and winner == "p1" else 0),
            p2_wins=current.p2_wins + (1 if count_win and winner == "p2" else 0),
        )
        if updated != current:
            self.records[mode_key] = updated
            save_mode_records(mode_key, updated, path=self._settings_path)

    def _finish_game(self, winner: Literal["p1", "p2"]) -> None:
        """Record a game win and conclude the series once games_to_win is reached."""
        self.winner = winner
        self.phase = GamePhase.GAME_OVER
        self.series_longest_rally = max(self.series_longest_rally, self.longest_rally)
        if winner == "p1":
            self.p1_games_won += 1
            games_won = self.p1_games_won
        else:
            self.p2_games_won += 1
            games_won = self.p2_games_won

        series_over = games_won >= self._games_to_win()
        if series_over:
            self.series_winner = winner
        self._record_game_result(winner, count_win=series_over)
        if series_over:
            self.history = append_history(
                MatchResult(
                    mode=self._record_mode_key(),
                    winner=winner,
                    p1_score=self.p1_score,
                    p2_score=self.p2_score,
                    win_score=self.win_score,
                    series_length=self.series_length,
                    p1_games=self.p1_games_won,
                    p2_games=self.p2_games_won,
                    longest_rally=self.series_longest_rally,
                    difficulty=(
                        self.selected_difficulty
                        if self.mode == GameMode.SINGLE_PLAYER
                        else None
                    ),
                    played_at=datetime.now().isoformat(timespec="seconds"),
                ),
                path=self._settings_path,
            )
        self.audio.play_win()

    def _toggle_mute(self) -> None:
        """Toggle mute state and persist the updated sound settings."""
        self.audio.toggle_mute()
        self._save_sound_settings()

    def _close_audio_settings(self) -> None:
        """Return cleanly to whichever screen opened Sound Settings."""
        if self._dragging_slider is not None:
            self._dragging_slider = None
            self._save_sound_settings()
        self.phase = self._audio_return_phase

    def _adjust_music_volume(self, delta: float) -> None:
        """Step music volume cleanly without floating-point drift."""
        target = round(self.audio.music_volume + delta, 2)
        self.audio.set_music_volume(target)
        self._save_sound_settings()

    def _adjust_sfx_volume(self, delta: float) -> None:
        """Step SFX volume cleanly and play a test blip for immediate feedback."""
        target = round(self.audio.sfx_volume + delta, 2)
        self.audio.set_sfx_volume(target)
        self._save_sound_settings()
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
            self._toggle_mute()
        elif key in (pygame.K_LEFT, pygame.K_a):
            if self._audio_menu_index == 0:
                self._adjust_music_volume(-VOLUME_STEP)
            elif self._audio_menu_index == 1:
                self._adjust_sfx_volume(-VOLUME_STEP)
            elif self._audio_menu_index == 2:
                self._toggle_mute()
        elif key in (pygame.K_RIGHT, pygame.K_d):
            if self._audio_menu_index == 0:
                self._adjust_music_volume(VOLUME_STEP)
            elif self._audio_menu_index == 1:
                self._adjust_sfx_volume(VOLUME_STEP)
            elif self._audio_menu_index == 2:
                self._toggle_mute()
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self._audio_menu_index == 2:
                self._toggle_mute()
            elif self._audio_menu_index == 3:
                self._close_audio_settings()

    def _set_slider_from_x(self, row_idx: int, x: int) -> None:
        """Update the Music (0) or SFX (1) slider volume from a horizontal mouse position."""
        bar_rect = self._audio_bar_rects[row_idx]
        ratio = (x - bar_rect.left) / max(1, bar_rect.width)
        clamped_ratio = max(0.0, min(1.0, ratio))
        snapped = round(round(clamped_ratio / VOLUME_STEP) * VOLUME_STEP, 2)
        if row_idx == 0:
            self.audio.set_music_volume(snapped)
        else:
            self.audio.set_sfx_volume(snapped)

    def _finish_slider_drag(self, x: int) -> None:
        """Apply final release position, persist settings, and preview SFX if needed."""
        row_idx = self._dragging_slider
        self._dragging_slider = None
        if row_idx is None:
            return
        self._set_slider_from_x(row_idx, x)
        self._save_sound_settings()
        if row_idx == 1:
            self.audio.play_sfx_preview()

    def _handle_audio_click(self, pos: tuple[int, int]) -> None:
        """Handle mouse clicks on Sound Settings sliders, Mute toggle, and Back."""
        for row_idx, bar_rect in self._audio_bar_rects.items():
            hit_rect = bar_rect.inflate(10, 18)
            if hit_rect.collidepoint(pos):
                self._audio_menu_index = row_idx
                self._dragging_slider = row_idx
                self._set_slider_from_x(row_idx, pos[0])
                return

        for idx, row_rect in enumerate(self._audio_row_rects):
            if row_rect.collidepoint(pos):
                self._audio_menu_index = idx
                if idx == 2:
                    self._toggle_mute()
                elif idx == 3:
                    self._close_audio_settings()
                return

    def _cycle_difficulty(self, step: int) -> None:
        """Cycle selected AI difficulty left (-1) or right (+1)."""
        idx = AI_DIFFICULTY_ORDER.index(self.selected_difficulty)
        self.selected_difficulty = AI_DIFFICULTY_ORDER[(idx + step) % len(AI_DIFFICULTY_ORDER)]

    def _cycle_win_score(self, step: int) -> None:
        """Cycle selected score target across WIN_SCORE_OPTIONS."""
        if self.win_score in WIN_SCORE_OPTIONS:
            idx = WIN_SCORE_OPTIONS.index(self.win_score)
            self.win_score = WIN_SCORE_OPTIONS[(idx + step) % len(WIN_SCORE_OPTIONS)]
        else:
            self.win_score = WIN_SCORE_OPTIONS[0]

    def _cycle_series_length(self, step: int) -> None:
        """Cycle selected series format across SERIES_OPTIONS (BO1, BO3, BO5)."""
        if self.series_length in SERIES_OPTIONS:
            idx = SERIES_OPTIONS.index(self.series_length)
            self.series_length = SERIES_OPTIONS[(idx + step) % len(SERIES_OPTIONS)]
        else:
            self.series_length = SERIES_OPTIONS[0]

    def _handle_menu_click(self, pos: tuple[int, int]) -> None:
        """Handle clicks on main menu buttons and match option selector pills."""
        for idx, rect in enumerate(self._menu_button_rects):
            if rect.collidepoint(pos):
                self.menu_index = idx
                if idx < 2:
                    self.mode = self._MENU_OPTIONS[idx]
                    self.start_match(self.mode)
                elif idx == 2:
                    self._open_audio_settings(GamePhase.MENU)
                else:
                    self._open_history()
                return

        for target, rect in self._win_score_rects.items():
            if rect.collidepoint(pos):
                self.win_score = target
                return

        for length, rect in self._series_rects.items():
            if rect.collidepoint(pos):
                self.series_length = length
                return

        if self.mode == GameMode.SINGLE_PLAYER:
            for name, rect in self._difficulty_rects.items():
                if rect.collidepoint(pos):
                    self.selected_difficulty = name
                    return

    def _handle_menu_key(self, key: int) -> None:
        """Handle navigation and selection inside the main menu."""
        if key in (pygame.K_UP, pygame.K_w):
            self.menu_index = (self.menu_index - 1) % 4
            if self.menu_index < 2:
                self.mode = self._MENU_OPTIONS[self.menu_index]
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.menu_index = (self.menu_index + 1) % 4
            if self.menu_index < 2:
                self.mode = self._MENU_OPTIONS[self.menu_index]
        elif key in (pygame.K_LEFT, pygame.K_a) and self.menu_index == 0:
            self._cycle_difficulty(-1)
        elif key in (pygame.K_RIGHT, pygame.K_d) and self.menu_index == 0:
            self._cycle_difficulty(1)
        elif key == pygame.K_q:
            self._cycle_win_score(-1)
        elif key == pygame.K_e:
            self._cycle_win_score(1)
        elif key == pygame.K_z:
            self._cycle_series_length(-1)
        elif key == pygame.K_c:
            self._cycle_series_length(1)
        elif key == pygame.K_o:
            self._open_audio_settings(GamePhase.MENU)
        elif key == pygame.K_h:
            self._open_history()
        elif key == pygame.K_1:
            self.menu_index = 0
            self.start_match(GameMode.SINGLE_PLAYER)
        elif key == pygame.K_2:
            self.menu_index = 1
            self.start_match(GameMode.TWO_PLAYER)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.menu_index < 2:
                self.start_match(self._MENU_OPTIONS[self.menu_index])
            elif self.menu_index == 2:
                self._open_audio_settings(GamePhase.MENU)
            else:
                self._open_history()

    def _start_next_game(self) -> None:
        """Reset per-game state while keeping the active series score intact."""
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

    def start_match(self, mode: GameMode) -> None:
        """Initialize a fresh match/series and enter the pre-serve countdown."""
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
        self.p1_games_won = 0
        self.p2_games_won = 0
        self.series_longest_rally = 0
        self.series_winner = None
        self._start_next_game()

    def return_to_menu(self) -> None:
        """Reset match and series entities and navigate back to the title menu."""
        self.phase = GamePhase.MENU
        self._skip_next_dt = False
        self.p1_score = 0
        self.p2_score = 0
        self.p1_games_won = 0
        self.p2_games_won = 0
        self.longest_rally = 0
        self.series_longest_rally = 0
        self.winner = None
        self.series_winner = None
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

        if self.phase in (
            GamePhase.MENU,
            GamePhase.PAUSED,
            GamePhase.AUDIO_SETTINGS,
            GamePhase.HISTORY,
        ):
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
            if self.p1_score >= self.win_score:
                self._finish_game("p1")
            else:
                self.audio.play_score()
                self._begin_countdown(serve_direction=1)
        elif result.scorer == "p2":
            self.p2_score += 1
            if self.p2_score >= self.win_score:
                self._finish_game("p2")
            else:
                self.audio.play_score()
                self._begin_countdown(serve_direction=-1)

        return result

    def _draw_world(self, surface: pygame.Surface) -> None:
        """Render background, court net, score watermarks, entities, and particles."""
        surface.fill(COLOR_BG)
        self._draw_center_net(surface)

        show_scores = self.phase not in (GamePhase.MENU, GamePhase.HISTORY) and not (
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
        is_menu_view = self.phase in (GamePhase.MENU, GamePhase.HISTORY) or (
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
        elif self.phase == GamePhase.HISTORY:
            self._draw_history(surface)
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
        p2_text = (
            f"AI ({self.selected_difficulty.upper()})"
            if self.mode == GameMode.SINGLE_PLAYER
            else "P2"
        )
        draw_match_hud(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            side_x=round(self.left_paddle.margin),
            p2_text=p2_text,
            mode_label=self.mode.value.upper(),
            label_font=self._label_font,
            hud_font=self._hud_font,
            rally_count=self.ball.rally_count,
            audio_muted=self.audio.muted,
            show_footer=show_footer,
            series_length=self.series_length,
            p1_games_won=self.p1_games_won,
            p2_games_won=self.p2_games_won,
        )

    def _draw_hint_strip(self, surface: pygame.Surface) -> None:
        """Draw a subtle muted controls hint strip along the bottom edge."""
        draw_hint_strip(
            surface,
            win_h=self.win_h,
            hint_strip=self._hint_strip,
            hud_font=self._hud_font,
            audio_muted=self.audio.muted,
        )

    def _draw_countdown(self, surface: pygame.Surface) -> None:
        """Display the 3.. 2.. 1.. serve countdown and serve direction indicator."""
        draw_countdown(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            countdown_timer=self.countdown_timer,
            pending_serve_dir=self.pending_serve_dir,
            ball_radius=self.ball.radius,
            countdown_font=self._countdown_font,
        )

    def _draw_menu(self, surface: pygame.Surface) -> None:
        """Render the REBOUND title screen and mode selector proportionally."""
        menu_labels = (
            self._MENU_OPTIONS[0].value,
            self._MENU_OPTIONS[1].value,
            "Sound Settings",
            "Match History",
        )
        draw_menu(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            ui_scale=self.ui_scale,
            overlay=self._overlay,
            title_font=self._title_font,
            menu_font=self._menu_font,
            hud_font=self._hud_font,
            label_font=self._label_font,
            menu_labels=menu_labels,
            menu_button_rects=self._menu_button_rects,
            menu_index=self.menu_index,
            ai_active=self.mode == GameMode.SINGLE_PLAYER,
            selected_difficulty=self.selected_difficulty,
            difficulty_rects=self._difficulty_rects,
            win_score=self.win_score,
            win_score_rects=self._win_score_rects,
            series_length=self.series_length,
            series_rects=self._series_rects,
            draw_hint_strip=self._draw_hint_strip,
        )

    def _draw_paused(self, surface: pygame.Surface) -> None:
        """Render the pause overlay with quick access to Sound Settings."""
        draw_paused(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            overlay=self._overlay,
            banner_font=self._banner_font,
            menu_font=self._menu_font,
            hud_font=self._hud_font,
        )

    def _draw_audio_settings(self, surface: pygame.Surface) -> None:
        """Render the Sound Settings overlay with Music/SFX sliders and Mute toggle."""
        draw_audio_settings(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            ui_scale=self.ui_scale,
            overlay=self._overlay,
            banner_font=self._banner_font,
            menu_font=self._menu_font,
            hud_font=self._hud_font,
            label_font=self._label_font,
            row_rects=self._audio_row_rects,
            bar_rects=self._audio_bar_rects,
            selected_index=self._audio_menu_index,
            music_volume=self.audio.music_volume,
            sfx_volume=self.audio.sfx_volume,
            muted=self.audio.muted,
            draw_hint_strip=self._draw_hint_strip,
        )

    def _draw_history(self, surface: pygame.Surface) -> None:
        """Render the Match History screen showing the last 10 completed matches."""
        draw_history(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            ui_scale=self.ui_scale,
            overlay=self._overlay,
            banner_font=self._banner_font,
            menu_font=self._menu_font,
            hud_font=self._hud_font,
            label_font=self._label_font,
            history=self.history,
            back_rect=self._history_back_rect,
            selected_back=True,
            draw_hint_strip=self._draw_hint_strip,
        )

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        """Render the winner banner, match stats, and rematch controls."""
        mode_records = self.records.get(self._record_mode_key(), ModeRecords())
        draw_game_over(
            surface,
            win_w=self.win_w,
            win_h=self.win_h,
            overlay=self._overlay,
            banner_font=self._banner_font,
            title_font=self._title_font,
            menu_font=self._menu_font,
            hud_font=self._hud_font,
            winner=self.winner,
            is_single_player=self.mode == GameMode.SINGLE_PLAYER,
            p1_score=self.p1_score,
            p2_score=self.p2_score,
            longest_rally=self.longest_rally,
            best_rally=mode_records.best_rally,
            p1_wins=mode_records.p1_wins,
            p2_wins=mode_records.p2_wins,
            series_length=self.series_length,
            p1_games_won=self.p1_games_won,
            p2_games_won=self.p2_games_won,
            series_winner=self.series_winner,
        )
