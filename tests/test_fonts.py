"""Tests for bundled font assets and ui.fonts.load_font fallback behavior."""

from pathlib import Path

import pygame
import pytest

from ui.fonts import (
    FALLBACK_FONT_NAME,
    FONT_BOLD_FILE,
    FONT_REGULAR_FILE,
    FONTS_DIR,
    load_font,
)


def test_bundled_font_files_and_license_exist() -> None:
    """Verify bundled TrueType fonts and a non-empty license file are present."""
    regular_path = FONTS_DIR / FONT_REGULAR_FILE
    bold_path = FONTS_DIR / FONT_BOLD_FILE
    license_path = FONTS_DIR / "OFL.txt"

    assert regular_path.is_file()
    assert bold_path.is_file()
    assert regular_path.stat().st_size > 0
    assert bold_path.stat().st_size > 0
    assert license_path.is_file()
    license_text = license_path.read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE" in license_text
    assert len(license_text.strip()) > 0


@pytest.mark.parametrize("size", [10, 11, 14, 16, 18, 28, 54, 76, 96, 180])
@pytest.mark.parametrize("bold", [False, True])
def test_load_bundled_font_across_sizes_and_weights(
    size: int,
    bold: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bundled font loads without fallback and renders crisp non-empty surfaces."""

    def fail_fallback(*args: object, **kwargs: object) -> None:
        raise AssertionError("Unexpected fallback to SysFont for bundled assets")

    monkeypatch.setattr(pygame.font, "SysFont", fail_fallback)

    font = load_font(size, bold=bold)
    surf = font.render("REBOUND 05 • P2: ↑/↓", True, (225, 235, 255))

    assert isinstance(font, pygame.font.Font)
    assert surf.get_width() > 0
    assert surf.get_height() > 0


def test_bold_and_regular_use_distinct_bundled_faces() -> None:
    """Regular and bold weights load distinct static bundled faces."""
    regular = load_font(36, bold=False)
    bold = load_font(36, bold=True)

    # SDL_ttf reports the static bold face's embedded style flag via get_bold().
    assert not regular.get_bold()
    assert bold.get_bold()
    assert bold.size("REBOUND")[0] > regular.size("REBOUND")[0]


def test_missing_fonts_dir_falls_back_to_consolas(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing fonts directory falls back cleanly to system Consolas."""
    calls: list[tuple[object, int, bool]] = []
    real_sysfont = pygame.font.SysFont

    def spy_sysfont(
        name: object,
        size: int,
        bold: bool = False,
        italic: bool = False,
    ) -> pygame.font.Font:
        calls.append((name, size, bold))
        return real_sysfont(name, size, bold=bold, italic=italic)

    monkeypatch.setattr(pygame.font, "SysFont", spy_sysfont)

    missing_dir = tmp_path / "does-not-exist"
    font = load_font(18, bold=True, fonts_dir=missing_dir)
    surf = font.render("FALLBACK", True, (255, 255, 255))

    assert calls == [(FALLBACK_FONT_NAME, 18, True)]
    assert surf.get_width() > 0
    assert surf.get_height() > 0


@pytest.mark.parametrize(
    "bad_payload",
    [
        b"not a valid ttf file",
        b"",
        (FONTS_DIR / FONT_REGULAR_FILE).read_bytes()[:1024],
    ],
    ids=["garbage", "empty", "truncated"],
)
def test_corrupt_ttf_falls_back_to_consolas(
    bad_payload: bytes,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Corrupt, empty, or truncated .ttf files fall back safely to Consolas."""
    (tmp_path / FONT_REGULAR_FILE).write_bytes(bad_payload)
    (tmp_path / FONT_BOLD_FILE).write_bytes(bad_payload)

    calls: list[tuple[object, int, bool]] = []
    real_sysfont = pygame.font.SysFont

    def spy_sysfont(
        name: object,
        size: int,
        bold: bool = False,
        italic: bool = False,
    ) -> pygame.font.Font:
        calls.append((name, size, bold))
        return real_sysfont(name, size, bold=bold, italic=italic)

    monkeypatch.setattr(pygame.font, "SysFont", spy_sysfont)

    reg_font = load_font(16, bold=False, fonts_dir=tmp_path)
    bold_font = load_font(28, bold=True, fonts_dir=tmp_path)

    assert calls == [
        (FALLBACK_FONT_NAME, 16, False),
        (FALLBACK_FONT_NAME, 28, True),
    ]
    assert reg_font.render("OK", True, (255, 255, 255)).get_width() > 0
    assert bold_font.render("OK", True, (255, 255, 255)).get_width() > 0


def test_missing_bold_falls_back_to_regular_with_set_bold(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If only the regular face exists, bold=True enables synthetic bold."""
    (tmp_path / FONT_REGULAR_FILE).write_bytes((FONTS_DIR / FONT_REGULAR_FILE).read_bytes())

    def fail_fallback(*args: object, **kwargs: object) -> None:
        raise AssertionError("Should use regular TTF before SysFont fallback")

    monkeypatch.setattr(pygame.font, "SysFont", fail_fallback)

    font = load_font(24, bold=True, fonts_dir=tmp_path)
    assert font.get_bold()
    assert font.render("BOLD", True, (255, 255, 255)).get_width() > 0
