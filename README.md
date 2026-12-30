<div align="center">

# REBOUND

**A retro-futuristic neon arcade Ping Pong game built with Python & `pygame-ce`.**

[![Tests](https://github.com/ahmeddeyaa04/Rebound-python-game/actions/workflows/tests.yml/badge.svg)](https://github.com/ahmeddeyaa04/Rebound-python-game/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![pygame-ce](https://img.shields.io/badge/pygame--ce-%3E%3D2.2.0-00DCFF?logo=python&logoColor=black)](https://pyga.me/)
[![Suite](https://img.shields.io/badge/pytest-143%20passed-2ECC71)](#testing--ci)
[![Audio](https://img.shields.io/badge/Audio-Loop%20%2B%2019%20SFX-FFD24B)](#customization--audio)
[![License](https://img.shields.io/badge/License-MIT-FF2D73)](LICENSE)

<p>
  <a href="#features">Features</a> •
  <a href="#screenshots">Screenshots</a> •
  <a href="#controls">Controls</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#persistence">Persistence</a> •
  <a href="#testing--ci">Testing &amp; CI</a> •
  <a href="#customization--audio">Customization</a>
</p>

<br>

<img src="docs/media/gameplay.gif" alt="Rebound live gameplay rally demo" width="760">

</div>

---

## Features

### Visuals & Arcade Feel
- **Neon Arena & Typography:** Deep navy playfield with cyan vs. magenta paddles, cached multi-layer rounded neon glows, dashed center net, oversized score watermarks, and bundled **Chakra Petch** fonts (`Regular` / `Bold`, [SIL OFL 1.1](assets/fonts/OFL.txt)) with automatic fallback to `Consolas`.
- **Dynamic Speed Trail & Glow:** 10-point quadratic-fading ball trail and 3-layer outer glow shift smoothly from crisp white (`#FFFFFF`) to amber gold (`#FFAF2D`) as rally speed ramps toward the cap.
- **Tactile Impact Feedback:** Directional spark bursts on paddle hits (`12–15`), wall bounces (`6–8`), and goals (`20–24`, up to `160` active particles with exponential drag), paired with brief hitstop freeze frames (`25–42 ms`) and world-only decaying screen shake so the HUD and overlays stay rock-solid.
- **Proportional Dynamic Resizing:** Freely resize down to `480×300` or toggle fullscreen (`F11`) — paddles, ball, speeds, trails, particles, fonts, sliders, and tables rescale smoothly with **no letterboxing**.

### Gameplay, Modes & Series
- **Two Modes:** **Single Mode** (vs. AI) and **Multiplayer Mode** (local 2-player).
- **Configurable Rules:** Pick your point target (`3` / `5` / `7` via `Q`/`E` or pill click) and match format (`BO1` / `BO3` / `BO5` via `Z`/`C` or pill click) right from the main menu.
- **Three Difficulty Presets:** Each preset tunes both AI tracking behavior *and* ball pace (reference values at `1000×600`; **Multiplayer Mode** uses Medium ball speeds):

  | Difficulty | AI Speed | Deadzone | Reaction Lag | Error Margin | Serve Speed | Hit Ramp | Max Speed |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | **Easy** | `320 px/s` | `30 px` | `0.16 s` | `±26 px` | `370 px/s` | `+4%` | `760 px/s` |
  | **Medium** *(default)* | `430 px/s` | `16 px` | `0.09 s` | `±10 px` | `440 px/s` | `+6%` | `980 px/s` |
  | **Hard** | `530 px/s` | `8 px` | `0.04 s` | `±3 px` | `520 px/s` | `+8%` | `1180 px/s` |

- **Crisp Sub-Stepped Physics:** Frame-rate-independent loop (`FPS = 60`, `MAX_DT = 0.05 s`), paddle acceleration/deceleration with snappy reversal (`accel + decel`), sub-stepped collision detection (zero tunneling at high rally speeds), randomized serve angles (`6°–25°`), and `±60°` spin bounces based on paddle contact point.
- **Polished Match Flow:** `3.. 2.. 1..` countdown (`2.25 s` total) with serve-direction chevron, fair serves toward the conceding player, paddle positioning allowed during countdown, automatic pause on window focus loss (`WINDOWFOCUSLOST`), mid-series next-game transition (`N`/`Enter`/`Space`), full-series restart (`R`), and a **Match History** screen showing the 10 most recent completed matches.

### Audio & Settings
- **Seamless Background Loop:** `assets/bg_music.wav` plays continuously across menus, rallies, and rematches — ducking subtly to `45%` (`MUSIC_DUCK_FACTOR = 0.45`) while paused instead of restarting.
- **19 Shuffled Sound Effects:** Non-repeating randomized pools for paddle hits (`6`), wall bounces (`5`), point chimes (`5`), and victory fanfares (`3`).
- **Sound Settings Overlay:** Open from the **Main Menu** or **Pause** screen (keeping matches frozen mid-game), featuring draggable **Music** and **SFX** sliders (`0–100%` in `5%` snaps), SFX preview playback on adjustment/drag release, and a **Mute All** toggle that preserves saved levels.
- **Safe Silent Fallback:** Missing `assets/` files or unavailable audio devices fail silently with zero crashes.

---

## Screenshots

<table align="center">
  <tr>
    <td align="center" width="50%">
      <img src="docs/media/menu.png" alt="Rebound Main Menu with difficulty, target, and series selectors" width="100%">
      <br><sub><b>Main Menu</b> — Mode, AI Difficulty, Target (3/5/7) &amp; Series (BO1/BO3/BO5)</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/media/gameplay.png" alt="Rebound live rally with neon ball trail and spark burst" width="100%">
      <br><sub><b>Live Rally</b> — Speed-Tinted Trail, Glow &amp; Directional Sparks</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/media/sound_settings.png" alt="Rebound Sound Settings overlay over a paused match" width="100%">
      <br><sub><b>Sound Settings</b> — Draggable Sliders &amp; Mute Toggle (Match Frozen)</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/media/game_over.png" alt="Rebound Game Over screen showing rally stats and persistent records" width="100%">
      <br><sub><b>Game Over</b> — Winner Banner, Longest Rally &amp; Saved Mode Records</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="docs/media/match_history.png" alt="Rebound Match History screen listing recent completed matches" width="82%">
      <br><sub><b>Match History</b> — Last 10 Completed Matches (Mode, Result, Score/Series, Rally &amp; Date)</sub>
    </td>
  </tr>
</table>

---

## Controls

| Context | Key(s) / Action | Behavior |
|---|---|---|
| **Global** | `V` | Toggle mute / unmute all audio from any screen (saved immediately) |
| **Global** | `F11` | Toggle fullscreen (remembers windowed size) |
| **Global** | Drag window edge | Resize proportionally down to `480×300` |
| **Global** | Window focus lost | Auto-pauses active `COUNTDOWN` or `PLAYING` match |
| **Main Menu** | `W`/`S` or `↑`/`↓` | Navigate buttons (`Single Mode`, `Multiplayer Mode`, `Sound Settings`, `Match History`) |
| **Main Menu** | `A`/`D` or `←`/`→` | Cycle AI difficulty when `Single Mode` is focused *(pills clickable while `Single Mode` is active)* |
| **Main Menu** | `Q`/`E` or Click pill | Cycle point target (`3` / `5` / `7`) |
| **Main Menu** | `Z`/`C` or Click pill | Cycle series format (`BO1` / `BO3` / `BO5`) |
| **Main Menu** | `1` / `2` | Quick-start **Single Mode** / **Multiplayer Mode** |
| **Main Menu** | `O` / `H` | Open **Sound Settings** / **Match History** |
| **Main Menu** | `Enter` / `Space` / Click | Activate highlighted or clicked button |
| **Main Menu** | `Esc` | Quit game |
| **Countdown & Gameplay** | `W` / `S` | Move Player 1 paddle (Cyan) — active during both countdown and rallies |
| **Countdown & Gameplay** | `↑` / `↓` | Move Player 2 paddle (Magenta) in **Multiplayer Mode** *(AI drifts to center in 1P countdown)* |
| **Countdown & Gameplay** | `P` / `Esc` | Pause match (dips music volume to `45%`) |
| **Countdown & Gameplay** | `R` | Restart full match/series (keeps mode, difficulty, target & series) |
| **Countdown & Gameplay** | `M` | Return to Main Menu |
| **Paused** | `P` / `Esc` / `Enter` | Resume match (restores music level) |
| **Paused** | `O` / Click row | Open **Sound Settings** (match remains frozen & ducked) |
| **Paused** | `R` / `M` | Restart full series / Return to Main Menu |
| **Sound Settings** | `W`/`S` or `↑`/`↓` | Navigate rows (`Music Volume`, `SFX Volume`, `Mute All`, `Back`) |
| **Sound Settings** | `A`/`D` or `←`/`→` | Step Music / SFX volume (`±5%`; SFX plays preview blip) or toggle **Mute All** on row 2 |
| **Sound Settings** | Click / Drag slider bar | Snap volume to `5%` steps while dragging; saves on release *(SFX preview plays on release only)* |
| **Sound Settings** | `M` | Toggle **Mute All** from any row (keeps slider levels) |
| **Sound Settings** | `Enter` / `Space` / Click row | Toggle **Mute All** (row 2) or close overlay (row 3: `Back`) |
| **Sound Settings** | `Esc` | Close overlay (cancels any active drag and saves sound settings) |
| **Match History** | `Esc` / `Enter` / `Space` / `M` / Click `BACK` | Return to Main Menu |
| **Game Over (Mid-Series)** | `N` / `Enter` / `Space` | Start next game in `BO3`/`BO5` series (preserves series score) |
| **Game Over (Mid-Series)** | `R` / `M` / `Esc` | Restart full series / Return to Main Menu / Quit game |
| **Game Over (Final)** | `R` / `Enter` / `Space` | Rematch (keeps mode, difficulty, target & series) |
| **Game Over (Final)** | `M` / `Esc` | Return to Main Menu / Quit game |

---

## Quick Start

Run from source — **Python `3.10+`** is required (`X | Y` unions and `@dataclass(slots=True)`). CI runs on **Python `3.13`**; local development runs on **Python `3.15.0`** with **`pygame-ce 2.5.8`**.

<details open>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

</details>

<details>
<summary><b>macOS / Linux</b></summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

</details>

<details>
<summary><b>Install Dev Dependencies &amp; Run Tests</b></summary>

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

</details>

---

## Architecture

### State Machine (`core/game_state.py`)

```mermaid
stateDiagram-v2
    [*] --> MENU

    MENU --> COUNTDOWN : Start match
    MENU --> AUDIO_SETTINGS : O or Sound Settings
    MENU --> HISTORY : H or Match History
    MENU --> [*] : Esc or QUIT

    HISTORY --> MENU : Esc, Enter, Space, M, or Back

    COUNTDOWN --> PLAYING : Timer reaches 0
    COUNTDOWN --> PAUSED : P, Esc, or focus lost
    COUNTDOWN --> COUNTDOWN : R restart series
    COUNTDOWN --> MENU : M menu

    PLAYING --> COUNTDOWN : Point scored below target
    PLAYING --> GAME_OVER : Player reaches target score
    PLAYING --> PAUSED : P, Esc, or focus lost
    PLAYING --> COUNTDOWN : R restart series
    PLAYING --> MENU : M menu

    PAUSED --> COUNTDOWN : Resume paused countdown
    PAUSED --> PLAYING : Resume paused rally
    PAUSED --> AUDIO_SETTINGS : O or Sound Settings
    PAUSED --> COUNTDOWN : R restart series
    PAUSED --> MENU : M menu

    AUDIO_SETTINGS --> MENU : Back or Esc from menu
    AUDIO_SETTINGS --> PAUSED : Back or Esc from pause

    GAME_OVER --> COUNTDOWN : N, Enter, or Space mid-series
    GAME_OVER --> COUNTDOWN : R restart or R, Enter, Space rematch
    GAME_OVER --> MENU : M menu
    GAME_OVER --> [*] : Esc or QUIT
```

### Module Flow

```mermaid
flowchart LR
    main["main.py (Window, F11, Loop)"] --> gs["core/game_state.py (GameState)"]
    cfg["config.py (Ratios, Palette, Tuning)"] --> gs
    cfg --> ent["entities/ (Paddle, Ball)"]
    cfg --> fx["effects/ (ParticleSystem, ScreenFX)"]
    gs --> ent
    gs --> fx
    gs --> audio["core/audio.py (SoundManager)"]
    gs --> store["core/storage.py (~/.rebound.json)"]
    gs --> ui["ui/ (Menu, HUD, Overlays, History, Fonts)"]
    audio --> assets["assets/ (bg_music.wav + 19 SFX)"]
    ui --> fonts["assets/fonts/ (Chakra Petch TTF)"]
```

### Project Layout

```text
Ping Pong/
├── main.py                      # Entry point: RESIZABLE window, F11 fullscreen, dt loop
├── config.py                    # Layout ratios, min clamps, colors, AI/ball/FX/audio constants
├── requirements.txt             # Runtime dependency (pygame-ce>=2.2.0)
├── requirements-dev.txt         # Dev dependency (pytest)
├── LICENSE                      # MIT License (Copyright 2026 Ahmed Diaa)
├── .github/workflows/tests.yml  # GitHub Actions pytest workflow (Python 3.13)
├── core/
│   ├── __init__.py              # Exports GameMode, GamePhase, GameState, SoundManager
│   ├── audio.py                 # Looping music, ducking, shuffled SFX pools, safe fallback
│   ├── game_state.py            # 7-phase state machine, AI routing, input, resize(), rendering
│   └── storage.py               # Atomic ~/.rebound.json persistence & validation
├── entities/
│   ├── __init__.py              # Exports Paddle, Ball
│   ├── paddle.py                # Smooth accel/decel, 1:1 FRect hitbox, cached glow, AI, resize()
│   └── ball.py                  # Sub-stepped physics, ±60° spin bounce, trail/glow, resize()
├── effects/
│   ├── __init__.py              # Exports Particle, ParticleSystem, ScreenFX
│   ├── particles.py             # Directional bursts, exponential drag, scratch sprite cache
│   └── screen_fx.py             # Hitstop freeze timer & ui_scale-aware decaying screen shake
├── ui/
│   ├── __init__.py              # Exports screen drawers & load_font
│   ├── fonts.py                 # Chakra Petch byte-loader, null-render probe, Consolas fallback
│   ├── menu.py                  # Title screen, 4 buttons, difficulty/target/series pill rows
│   ├── hud.py                   # Top HUD tags, series score, rally footer, countdown, hint strip
│   ├── overlays.py              # Pause, Sound Settings sliders/mute toggle, Game Over screen
│   └── history.py               # 10-row Match History table, empty state, truncation/scaling
├── tests/                       # 143 headless pytest tests (isolated temp settings file)
├── assets/
│   ├── bg_music.wav             # Seamless background music loop
│   ├── paddle_hit_1..6.wav      # 6 shuffled paddle bounce SFX
│   ├── wall_bounce_1..5.wav     # 5 shuffled wall bounce SFX
│   ├── score_1..5.wav           # 5 shuffled point chime SFX
│   ├── win_1..3.wav             # 3 shuffled victory fanfare SFX
│   └── fonts/                   # ChakraPetch-Regular/Bold.ttf + OFL.txt (SIL OFL 1.1)
└── docs/media/                  # gameplay.gif + 5 PNG screenshots used in this README
```

---

## Persistence

Sound preferences, per-mode records, and recent match history are stored automatically in **`~/.rebound.json`** by [core/storage.py](core/storage.py). Writes are atomic (temp file + `replace()`), preserve unrelated JSON keys, and fall back safely if the file is missing, corrupt, or unwritable.

- **Sound settings** save immediately on volume step, slider drag release, cancel on `Esc`, or mute toggle (`V`/`M`/click).
- **Per-mode records** (`single` and `multiplayer` kept separate) update `best_rally` after **every game** and increment `p1_wins` / `p2_wins` when a **series finishes**.
- **Match history** prepends each completed **series** (newest first), caps storage at **`10` entries**, normalizes `multiplayer` `difficulty` to `null`, and skips malformed entries silently on load.

<details>
<summary><b>Example <code>~/.rebound.json</code> Schema</b></summary>

```json
{
  "music_volume": 0.35,
  "sfx_volume": 0.65,
  "muted": false,
  "records": {
    "single": {
      "best_rally": 21,
      "p1_wins": 4,
      "p2_wins": 2
    },
    "multiplayer": {
      "best_rally": 14,
      "p1_wins": 3,
      "p2_wins": 1
    }
  },
  "history": [
    {
      "mode": "single",
      "winner": "p1",
      "p1_score": 5,
      "p2_score": 3,
      "win_score": 5,
      "series_length": 3,
      "p1_games": 2,
      "p2_games": 1,
      "longest_rally": 16,
      "difficulty": "medium",
      "played_at": "2026-12-30T01:23:45"
    }
  ]
}
```

| Field | Type / Rules |
|---|---|
| `music_volume`, `sfx_volume` | Finite number clamped to `[0.0, 1.0]` (defaults `0.35` / `0.65`) |
| `muted` | `boolean` (default `false`) |
| `records.<mode>` | Keys `"single"` and `"multiplayer"`; non-negative integers `best_rally`, `p1_wins`, `p2_wins` |
| `history[]` | Up to `10` newest-first entries; `mode` in `("single", "multiplayer")`, `winner` in `("p1", "p2")`, non-negative ints `p1_score`, `p2_score`, `p1_games`, `p2_games`, `longest_rally`, `win_score >= 1`, `series_length` in `(1, 3, 5)`, `difficulty` in `("easy", "medium", "hard", null)` for `single` and `null` for `multiplayer`, `played_at` ISO-8601 string (displayed as `MM-DD HH:MM`, `YYYY-MM-DD` for date-only, or `—` when empty) |

</details>

---

## Testing & CI

Every push and pull request runs `python -m pytest -v` on `ubuntu-latest` with **Python `3.13`** via [.github/workflows/tests.yml](.github/workflows/tests.yml). All tests run headlessly (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`) and [tests/conftest.py](tests/conftest.py) redirects `DEFAULT_SETTINGS_PATH` to a per-test temp file so your real `~/.rebound.json` is never touched.

**Latest run: `143 passed in 3.01s`**

<details>
<summary><b>Test Suite Breakdown (143 tests across 5 modules)</b></summary>

| File | Tests | Coverage |
|---|---:|---|
| [tests/test_game_state.py](tests/test_game_state.py) | `48` | Serve direction, target/BO1–BO5 series flow, pause/resume & `WINDOWFOCUSLOST`, resize rendering (`1000×600` / `640×400` / `480×300`), slider drag/release preview/cancel, per-mode records, Match History open/close & write timing, font fallback & slider clearance |
| [tests/test_storage.py](tests/test_storage.py) | `47` | Sound settings validation/clamping/`OSError` safety, separate mode records & isolation, history parsing/malformed entry skipping, `10`-entry cap, `ValueError` validation, unknown-key preservation |
| [tests/test_fonts.py](tests/test_fonts.py) | `27` | Bundled TTF & `OFL.txt` presence, Regular/Bold loading across all 10 UI sizes, missing/empty/corrupt TTF fallback to `Consolas`, missing Bold synthesis (`set_bold(True)`) |
| [tests/test_history_ui.py](tests/test_history_ui.py) | `13` | Empty state & 10-row layout across 3 resolutions, cap enforcement, Back button highlight, extreme score/timestamp clamping, column format helpers |
| [tests/test_ball.py](tests/test_ball.py) | `8` | Wall bounce & clamping, paddle bounce direction/rally/ramp, `±60°` spin angle, left/right goals, speed cap over 30 hits |

</details>

---

## Customization & Audio

All colors, layout ratios, difficulty presets, physics tuning, FX timings, match rules, and audio paths live in [config.py](config.py).

<details>
<summary><b>Neon Color Palette</b></summary>

| Role | Constant | Swatch |
|---|---|---|
| Arena Background | `COLOR_BG` | ![COLOR_BG](https://img.shields.io/badge/-%2300001C-00001C?style=flat-square) |
| Center Net | `COLOR_NET` | ![COLOR_NET](https://img.shields.io/badge/-%23374678-374678?style=flat-square) |
| Score Watermark | `COLOR_SCORE_WATERMARK` | ![COLOR_SCORE_WATERMARK](https://img.shields.io/badge/-%23141C3E-141C3E?style=flat-square) |
| Primary Text | `COLOR_TEXT` | ![COLOR_TEXT](https://img.shields.io/badge/-%23E1EBFF-E1EBFF?style=flat-square) |
| Dim Text | `COLOR_TEXT_DIM` | ![COLOR_TEXT_DIM](https://img.shields.io/badge/-%23788AAF-788AAF?style=flat-square) |
| Player 1 | `COLOR_P1` / `COLOR_P1_CORE` | ![COLOR_P1](https://img.shields.io/badge/-%2300DCFF-00DCFF?style=flat-square) ![COLOR_P1_CORE](https://img.shields.io/badge/-%23BEF8FF-BEF8FF?style=flat-square) |
| Player 2 / AI | `COLOR_P2` / `COLOR_P2_CORE` | ![COLOR_P2](https://img.shields.io/badge/-%23FF2D73-FF2D73?style=flat-square) ![COLOR_P2_CORE](https://img.shields.io/badge/-%23FFC3DC-FFC3DC?style=flat-square) |
| Selection & Countdown | `COLOR_ACCENT` | ![COLOR_ACCENT](https://img.shields.io/badge/-%23FFD24B-FFD24B?style=flat-square) |
| Ball & Speed Trail | `COLOR_BALL` → `BALL_TRAIL_COLOR_END` | ![COLOR_BALL](https://img.shields.io/badge/-%23FFFFFF-FFFFFF?style=flat-square) ![BALL_TRAIL_COLOR_END](https://img.shields.io/badge/-%23FFAF2D-FFAF2D?style=flat-square) |

</details>

<details>
<summary><b>Bundled Audio Assets &amp; Swapping Files</b></summary>

Drop replacements into `assets/` matching `MUSIC_FILES` or `SFX_FILES` in [config.py](config.py) — missing or unreadable files are skipped silently without code changes:

| Event | Files in `assets/` | Count | Behavior |
|---|---|---:|---|
| **Background Music** | `bg_music.wav` *(searches `.ogg`, `.wav`, `.mp3`)* | `1` | Loops seamlessly; ducks to `45%` when paused |
| **Paddle Hit** | `paddle_hit_1.wav` – `paddle_hit_6.wav` | `6` | Non-repeating shuffle (`paddle_hit_1.wav` also serves as SFX preview) |
| **Wall Bounce** | `wall_bounce_1.wav` – `wall_bounce_5.wav` | `5` | Non-repeating shuffle |
| **Score Chime** | `score_1.wav` – `score_5.wav` | `5` | Non-repeating shuffle |
| **Victory Fanfare** | `win_1.wav` – `win_3.wav` | `3` | Non-repeating shuffle |

</details>

<details>
<summary><b>Key Tuning Constants in <code>config.py</code></b></summary>

| Group | Constants | Defaults |
|---|---|---|
| **Display & Loop** | `DEFAULT_WIDTH`, `DEFAULT_HEIGHT`, `MIN_WINDOW_WIDTH`, `MIN_WINDOW_HEIGHT`, `FPS`, `MAX_DT` | `1000×600`, min `480×300`, `60`, `0.05 s` |
| **Match Rules** | `WIN_SCORE`, `WIN_SCORE_OPTIONS`, `DEFAULT_SERIES_LENGTH`, `SERIES_OPTIONS`, `COUNTDOWN_DURATION`, `COUNTDOWN_STEPS` | `5`, `(3, 5, 7)`, `1`, `(1, 3, 5)`, `2.25 s`, `3` |
| **Paddle & Ball** | `PADDLE_MAX_SPEED`, `PADDLE_ACCEL`, `PADDLE_DECEL`, `BALL_BASE_RADIUS`, `BALL_MAX_BOUNCE_ANGLE_DEG`, `BALL_MIN_SERVE_ANGLE_DEG`, `BALL_SERVE_ANGLE_DEG` | `560 px/s`, `4200`, `4800`, `9 px`, `60°`, `6°–25°` |
| **FX, Hitstop & Shake** | `BALL_TRAIL_LENGTH`, `PARTICLE_MAX_ACTIVE`, `HITSTOP_PADDLE_MIN/MAX`, `HITSTOP_GOAL`, `SHAKE_PADDLE_MIN/MAX`, `SHAKE_GOAL_INTENSITY` | `10`, `160`, `25–40 ms`, `42 ms`, `3–5 px`, `6 px` |
| **Audio Defaults** | `DEFAULT_MUSIC_VOLUME`, `DEFAULT_SFX_VOLUME`, `VOLUME_STEP`, `MUSIC_DUCK_FACTOR` | `0.35`, `0.65`, `0.05`, `0.45` |

</details>

---

## License

Licensed under the [MIT License](LICENSE) — Copyright © 2026 Ahmed Diaa.
Bundled **Chakra Petch** fonts are distributed under the [SIL Open Font License 1.1](assets/fonts/OFL.txt).

<div align="right"><sub><a href="#rebound">↑ Back to top</a></sub></div>
