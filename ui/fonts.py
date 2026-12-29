"""Font loading helpers with bundled TrueType assets and Consolas fallback."""

import io
from pathlib import Path
from typing import Final

import pygame

FONTS_DIR: Final[Path] = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_REGULAR_FILE: Final[str] = "ChakraPetch-Regular.ttf"
FONT_BOLD_FILE: Final[str] = "ChakraPetch-Bold.ttf"
FALLBACK_FONT_NAME: Final[str] = "consolas"


def load_font(
    size: int,
    *,
    bold: bool = False,
    fonts_dir: Path | str | None = None,
) -> pygame.font.Font:
    """Load the bundled Rebound font at ``size``, falling back to Consolas.

    Uses the bundled static bold face when ``bold=True`` and falls back to the
    regular face with synthetic bolding only if the bold file is unavailable.
    If no usable bundled font file can be loaded, falls back to system Consolas.
    """
    safe_size = max(1, int(size))
    directory = Path(fonts_dir) if fonts_dir is not None else FONTS_DIR
    candidates = (FONT_BOLD_FILE, FONT_REGULAR_FILE) if bold else (FONT_REGULAR_FILE,)

    for filename in candidates:
        font_path = directory / filename
        if not font_path.is_file():
            continue
        try:
            data = font_path.read_bytes()
            if not data:
                continue
            font = pygame.font.Font(io.BytesIO(data), safe_size)
            # In pygame-ce 2.5+, Font() can return a NULL-backed object on corrupt data;
            # probing render() detects that safely before callers hit a crash or error.
            font.render(" ", False, (0, 0, 0))
        except (pygame.error, OSError, ValueError):
            continue
        if bold and filename == FONT_REGULAR_FILE:
            font.set_bold(True)
        return font

    return pygame.font.SysFont(FALLBACK_FONT_NAME, safe_size, bold=bold)
