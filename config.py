"""Game configuration, proportional layout ratios, colors, and physics constants."""

from typing import Final, TypedDict


class AIDifficultyPreset(TypedDict):
    """Tuning parameters for an AI difficulty preset (at reference resolution)."""

    speed: float              # Max paddle tracking speed (px/s)
    reaction_deadzone: float  # Vertical tolerance before moving (px)
    reaction_lag: float       # Seconds between target updates
    error_margin: float       # Random vertical aim offset range (+/- px)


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

# AI Tuning (1P Mode — baseline values scaled dynamically with window height)
AI_RETURN_SPEED: Final[float] = 240.0    # Calm drift back to center
DEFAULT_AI_DIFFICULTY: Final[str] = "medium"
AI_DIFFICULTY_ORDER: Final[tuple[str, ...]] = ("easy", "medium", "hard")
AI_DIFFICULTIES: Final[dict[str, AIDifficultyPreset]] = {
    "easy": {
        "speed": 320.0,
        "reaction_deadzone": 30.0,
        "reaction_lag": 0.16,
        "error_margin": 26.0,
    },
    "medium": {
        "speed": 430.0,
        "reaction_deadzone": 16.0,
        "reaction_lag": 0.09,
        "error_margin": 10.0,
    },
    "hard": {
        "speed": 530.0,
        "reaction_deadzone": 8.0,
        "reaction_lag": 0.04,
        "error_margin": 3.0,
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
COUNTDOWN_DURATION: Final[float] = 2.25  # 3.. 2.. 1.. at 0.75s per step
COUNTDOWN_STEPS: Final[int] = 3
