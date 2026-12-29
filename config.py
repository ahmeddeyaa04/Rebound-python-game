"""Game configuration, proportional layout ratios, colors, and physics constants."""

from typing import Final, TypedDict


class AIDifficultyPreset(TypedDict):
    """Tuning parameters for a difficulty preset (at reference resolution)."""

    speed: float                # Max AI paddle tracking speed (px/s)
    reaction_deadzone: float    # Vertical tolerance before moving (px)
    reaction_lag: float         # Seconds between target updates
    error_margin: float         # Random vertical aim offset range (+/- px)
    ball_base_speed: float      # Serve speed (px/s)
    ball_speed_increment: float # Multiplier per paddle hit
    ball_max_speed: float       # Max rally speed cap (px/s)


# Display & Timing
DEFAULT_WIDTH: Final[int] = 1000
DEFAULT_HEIGHT: Final[int] = 600
BASE_WIDTH: Final[int] = DEFAULT_WIDTH
BASE_HEIGHT: Final[int] = DEFAULT_HEIGHT
MIN_WINDOW_WIDTH: Final[int] = 480
MIN_WINDOW_HEIGHT: Final[int] = 300
WINDOW_TITLE: Final[str] = "Rebound"
FPS: Final[int] = 60
MAX_DT: Final[float] = 0.05  # Clamp dt (seconds) to avoid physics jumps on window drag

# Colors (Retro-Futuristic Neon Arcade)
COLOR_BG: Final[tuple[int, int, int]] = (0, 0, 28)
COLOR_NET: Final[tuple[int, int, int]] = (55, 70, 120)
COLOR_TEXT: Final[tuple[int, int, int]] = (225, 235, 255)
COLOR_TEXT_DIM: Final[tuple[int, int, int]] = (120, 138, 175)

COLOR_P1: Final[tuple[int, int, int]] = (0, 220, 255)       # Neon Cyan / Blue
COLOR_P1_CORE: Final[tuple[int, int, int]] = (190, 248, 255)
COLOR_P2: Final[tuple[int, int, int]] = (255, 45, 115)      # Neon Crimson / Magenta
COLOR_P2_CORE: Final[tuple[int, int, int]] = (255, 195, 220)
COLOR_BALL: Final[tuple[int, int, int]] = (255, 255, 255)
COLOR_ACCENT: Final[tuple[int, int, int]] = (255, 210, 75)     # Neon Gold (selection / countdown)
COLOR_SCORE_WATERMARK: Final[tuple[int, int, int]] = (20, 28, 62)
COLOR_OVERLAY_BG: Final[tuple[int, int, int, int]] = (0, 0, 20, 180)

# Center Net Proportional Layout (with minimum pixel clamps)
NET_WIDTH_RATIO: Final[float] = 4 / BASE_WIDTH
MIN_NET_WIDTH: Final[int] = 2
NET_DASH_HEIGHT_RATIO: Final[float] = 16 / BASE_HEIGHT
MIN_NET_DASH_HEIGHT: Final[int] = 6
NET_DASH_GAP_RATIO: Final[float] = 14 / BASE_HEIGHT
MIN_NET_DASH_GAP: Final[int] = 5

# Paddle Proportional Geometry (with minimum pixel clamps) & Baseline Movement
PADDLE_WIDTH_RATIO: Final[float] = 16 / BASE_WIDTH
MIN_PADDLE_WIDTH: Final[int] = 6
PADDLE_HEIGHT_RATIO: Final[float] = 120 / BASE_HEIGHT
MIN_PADDLE_HEIGHT: Final[int] = 44
PADDLE_MARGIN_RATIO: Final[float] = 36 / BASE_WIDTH
MIN_PADDLE_MARGIN: Final[int] = 12

PADDLE_MAX_SPEED: Final[float] = 560.0   # px/s at BASE_HEIGHT
PADDLE_ACCEL: Final[float] = 4200.0      # px/s^2 at BASE_HEIGHT
PADDLE_DECEL: Final[float] = 4800.0      # px/s^2 at BASE_HEIGHT

# AI Tuning (Single Mode — baseline values scaled dynamically with window height)
AI_RETURN_SPEED: Final[float] = 240.0    # Calm drift back to center
DEFAULT_AI_DIFFICULTY: Final[str] = "medium"
AI_DIFFICULTY_ORDER: Final[tuple[str, ...]] = ("easy", "medium", "hard")
AI_DIFFICULTIES: Final[dict[str, AIDifficultyPreset]] = {
    "easy": {
        "speed": 320.0,
        "reaction_deadzone": 30.0,
        "reaction_lag": 0.16,
        "error_margin": 26.0,
        "ball_base_speed": 370.0,
        "ball_speed_increment": 1.04,
        "ball_max_speed": 760.0,
    },
    "medium": {
        "speed": 430.0,
        "reaction_deadzone": 16.0,
        "reaction_lag": 0.09,
        "error_margin": 10.0,
        "ball_base_speed": 440.0,
        "ball_speed_increment": 1.06,
        "ball_max_speed": 980.0,
    },
    "hard": {
        "speed": 530.0,
        "reaction_deadzone": 8.0,
        "reaction_lag": 0.04,
        "error_margin": 3.0,
        "ball_base_speed": 520.0,
        "ball_speed_increment": 1.08,
        "ball_max_speed": 1180.0,
    },
}

# Ball Proportional Geometry & Baseline Physics
BALL_BASE_RADIUS: Final[int] = 9         # px at reference resolution
MIN_BALL_RADIUS: Final[int] = 4
BALL_BASE_SPEED: Final[float] = 440.0    # px/s at reference resolution
BALL_SPEED_INCREMENT: Final[float] = 1.06  # +6% speed per paddle hit
BALL_MAX_SPEED: Final[float] = 980.0     # px/s cap at reference resolution
BALL_MAX_BOUNCE_ANGLE_DEG: Final[float] = 60.0
BALL_MIN_SERVE_ANGLE_DEG: Final[float] = 6.0
BALL_SERVE_ANGLE_DEG: Final[float] = 25.0

# Visual FX (Step 3 — scaled proportionally to window size)
BALL_TRAIL_LENGTH: Final[int] = 10
BALL_TRAIL_COLOR_START: Final[tuple[int, int, int]] = (255, 255, 255)
BALL_TRAIL_COLOR_END: Final[tuple[int, int, int]] = (255, 175, 45)
BALL_TRAIL_MIN_ALPHA: Final[int] = 24
BALL_TRAIL_MAX_ALPHA: Final[int] = 140
BALL_GLOW_RADIUS_MULT: Final[float] = 2.6
BALL_GLOW_MIN_ALPHA: Final[int] = 36
BALL_GLOW_MAX_ALPHA: Final[int] = 115

PADDLE_GLOW_LAYERS: Final[int] = 3
PADDLE_GLOW_MAX_ALPHA: Final[int] = 68

PARTICLE_PADDLE_COUNT: Final[tuple[int, int]] = (12, 15)
PARTICLE_WALL_COUNT: Final[tuple[int, int]] = (6, 8)
PARTICLE_GOAL_COUNT: Final[tuple[int, int]] = (20, 24)
PARTICLE_LIFETIME_MIN: Final[float] = 0.25
PARTICLE_LIFETIME_MAX: Final[float] = 0.35
PARTICLE_DRAG: Final[float] = 4.5
PARTICLE_BASE_SPEED_MIN: Final[float] = 110.0  # px/s at reference resolution
PARTICLE_BASE_SPEED_MAX: Final[float] = 340.0  # px/s at reference resolution
PARTICLE_BASE_RADIUS_MIN: Final[float] = 2.0   # px at reference resolution
PARTICLE_BASE_RADIUS_MAX: Final[float] = 4.5   # px at reference resolution
PARTICLE_MAX_ACTIVE: Final[int] = 160

HITSTOP_PADDLE_MIN: Final[float] = 0.025  # seconds (25 ms)
HITSTOP_PADDLE_MAX: Final[float] = 0.040  # seconds (40 ms)
HITSTOP_GOAL: Final[float] = 0.042        # seconds (42 ms)
SHAKE_PADDLE_MIN: Final[float] = 3.0      # px at reference resolution
SHAKE_PADDLE_MAX: Final[float] = 5.0      # px at reference resolution
SHAKE_PADDLE_DURATION: Final[float] = 0.15
SHAKE_GOAL_INTENSITY: Final[float] = 6.0  # px at reference resolution
SHAKE_GOAL_DURATION: Final[float] = 0.22

# Font Ratios (relative to window height, scaled by min aspect factor, with min clamps)
FONT_TITLE_RATIO: Final[float] = 76 / BASE_HEIGHT
MIN_FONT_TITLE: Final[int] = 28
FONT_BANNER_RATIO: Final[float] = 54 / BASE_HEIGHT
MIN_FONT_BANNER: Final[int] = 22
FONT_COUNTDOWN_RATIO: Final[float] = 96 / BASE_HEIGHT
MIN_FONT_COUNTDOWN: Final[int] = 36
FONT_WATERMARK_RATIO: Final[float] = 180 / BASE_HEIGHT
MIN_FONT_WATERMARK: Final[int] = 64
FONT_MENU_RATIO: Final[float] = 28 / BASE_HEIGHT
MIN_FONT_MENU: Final[int] = 14
FONT_HUD_RATIO: Final[float] = 18 / BASE_HEIGHT
MIN_FONT_HUD: Final[int] = 11
FONT_LABEL_RATIO: Final[float] = 16 / BASE_HEIGHT
MIN_FONT_LABEL: Final[int] = 10

# Match Rules & Flow
WIN_SCORE: Final[int] = 5
WIN_SCORE_OPTIONS: Final[tuple[int, ...]] = (3, 5, 7)
DEFAULT_SERIES_LENGTH: Final[int] = 1
SERIES_OPTIONS: Final[tuple[int, ...]] = (1, 3, 5)
COUNTDOWN_DURATION: Final[float] = 2.25  # 3.. 2.. 1.. at 0.75s per step
COUNTDOWN_STEPS: Final[int] = 3

# Audio (optional WAV/OGG/MP3 assets placed in assets/)
DEFAULT_MUSIC_VOLUME: Final[float] = 0.35
DEFAULT_SFX_VOLUME: Final[float] = 0.65
VOLUME_STEP: Final[float] = 0.05
MUSIC_DUCK_FACTOR: Final[float] = 0.45  # Subtle dip while match is paused
MUSIC_FILES: Final[tuple[str, ...]] = (
    "bg_music.ogg",
    "bg_music.wav",
    "bg_music.mp3",
)
SFX_FILES: Final[dict[str, tuple[str, ...]]] = {
    "paddle_hit": (
        "paddle_hit_1.wav",
        "paddle_hit_2.wav",
        "paddle_hit_3.wav",
        "paddle_hit_4.wav",
        "paddle_hit_5.wav",
        "paddle_hit_6.wav",
    ),
    "wall_bounce": (
        "wall_bounce_1.wav",
        "wall_bounce_2.wav",
        "wall_bounce_3.wav",
        "wall_bounce_4.wav",
        "wall_bounce_5.wav",
    ),
    "score": (
        "score_1.wav",
        "score_2.wav",
        "score_3.wav",
        "score_4.wav",
        "score_5.wav",
    ),
    "win": (
        "win_1.wav",
        "win_2.wav",
        "win_3.wav",
    ),
}
