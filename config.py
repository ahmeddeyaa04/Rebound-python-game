"""Game configuration, display settings, colors, and physics constants."""

from typing import Final, TypedDict


class AIDifficultyPreset(TypedDict):
    """Tuning parameters for an AI difficulty preset."""

    speed: float              # Max paddle tracking speed (px/s)
    reaction_deadzone: float  # Vertical tolerance before moving (px)
    reaction_lag: float       # Seconds between target updates
    error_margin: float       # Random vertical aim offset range (+/- px)

# Display & Timing
WINDOW_WIDTH: Final[int] = 1000
WINDOW_HEIGHT: Final[int] = 600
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

# Center Net Layout
NET_WIDTH: Final[int] = 4
NET_DASH_HEIGHT: Final[int] = 16
NET_DASH_GAP: Final[int] = 14

# Paddle Geometry & Movement
PADDLE_WIDTH: Final[int] = 16
PADDLE_HEIGHT: Final[int] = 120
PADDLE_MARGIN: Final[int] = 36
PADDLE_MAX_SPEED: Final[float] = 560.0   # px/s
PADDLE_ACCEL: Final[float] = 4200.0      # px/s^2
PADDLE_DECEL: Final[float] = 4800.0      # px/s^2

# AI Tuning (1P Mode — data-driven presets)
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

# Ball Geometry & Physics
BALL_RADIUS: Final[int] = 9
BALL_BASE_SPEED: Final[float] = 440.0    # px/s
BALL_SPEED_INCREMENT: Final[float] = 1.06  # +6% speed per paddle hit
BALL_MAX_SPEED: Final[float] = 980.0     # px/s cap
BALL_MAX_BOUNCE_ANGLE_DEG: Final[float] = 60.0
BALL_MIN_SERVE_ANGLE_DEG: Final[float] = 6.0
BALL_SERVE_ANGLE_DEG: Final[float] = 25.0

# Match Rules & Flow
WIN_SCORE: Final[int] = 5
COUNTDOWN_DURATION: Final[float] = 2.25  # 3.. 2.. 1.. at 0.75s per step
COUNTDOWN_STEPS: Final[int] = 3
