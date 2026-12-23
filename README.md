<div align="center">

# REBOUND

**A fast, retro-futuristic neon arcade Ping Pong game built with Python & `pygame-ce`.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5.8-00D8FF?logo=python&logoColor=white)](https://pyga.me/)
[![Resolution](https://img.shields.io/badge/Window-Resizable%20%7C%20F11-FF2D73)](#features)
[![Audio](https://img.shields.io/badge/Audio-Synthwave%20%2B%2019%20SFX-FFD24B)](#customization--audio)
[![Status](https://img.shields.io/badge/Status-Playable-2ECC71)](#quick-start)

<br>

<p align="center">
  <img src="docs/media/gameplay.gif" alt="Rebound Gameplay Demo" width="760">
</p>

</div>

---

## ✨ Features

### Visuals & Juice
- **Retro-Futuristic Neon Aesthetic:** Deep navy arena with cyan vs. magenta paddles, subtle layered neon glows, dashed center net, and oversized background score watermarks.
- **Dynamic Speed Trail & Glow:** 10-point fading ball trail and outer glow shift smoothly from crisp white to orange/gold as rally speed climbs.
- **Impact Feedback:** Directional spark bursts on paddle hits, wall bounces, and goals, paired with brief hitstop freeze frames (`25–42 ms`) and world-only micro screen shake so the HUD stays rock-solid.

### Gameplay & AI
- **Two Modes:** **1P vs AI** and **2P Local** multiplayer (first to **5 points** wins).
- **Three Difficulty Presets:** Each preset scales both AI tracking behavior *and* ball pace:

  | Difficulty | AI Speed | AI Reaction | Serve Speed | Hit Ramp | Max Speed |
  |---|---:|---:|---:|---:|---:|
  | **Easy** | `320 px/s` | Relaxed | `370 px/s` | `+4%` | `760 px/s` |
  | **Medium** *(also 2P default)* | `430 px/s` | Balanced | `440 px/s` | `+6%` | `980 px/s` |
  | **Hard** | `530 px/s` | Sharp | `520 px/s` | `+8%` | `1180 px/s` |

- **Crisp Arcade Physics:** Frame-rate-independent delta-time loop (`MAX_DT = 0.05 s`), smooth paddle acceleration/deceleration, sub-stepped collision detection (zero tunneling), randomized serve angles (`6°–25°`), and `±60°` spin bounces based on paddle contact point.
- **Smooth Match Flow:** `3.. 2.. 1..` pre-serve countdown with serve-direction chevron, fair serving toward the conceding player, pause overlay, longest-rally stat on Game Over, and instant rematch (`R`) that keeps your mode and difficulty.

### Audio & Settings
- **Looping Neon Soundtrack:** Seamless `128 BPM` retro-arcade synthwave loop that plays smoothly across menus, rallies, and rematches without restarting on every point — and subtly dips while paused.
- **19 Shuffled Sound Effects:** Non-repeating randomized pools for paddle hits (`6`), wall bounces (`5`), point chimes (`5`), and victory fanfares (`3`).
- **Sound Settings Overlay:** Accessible from both the **Main Menu** and **Pause** screen (keeping matches frozen when opened mid-game), featuring clickable **Music** & **SFX** sliders (`0–100%`), an instant SFX preview blip, and a **Mute All** toggle that preserves your saved slider levels.
- **Safe Silent Fallback:** If `assets/` is empty or `pygame.mixer` cannot initialize, the game runs silently without crashing.

### Window & Display
- **Proportional Dynamic Resizing:** Drag to resize freely down to `480×300` or press `F11` for fullscreen — paddles, ball, speeds, trails, particles, fonts, and overlays scale smoothly with **no black letterbox bars**.

---

## 🎮 Controls

| Context | Key(s) / Action | Action |
|---|---|---|
| **Main Menu** | `W`/`S` or `↑`/`↓` | Navigate buttons (`1P vs AI`, `2P Local`, `Sound Settings`) |
| **Main Menu (1P)** | `A`/`D`, `←`/`→`, or Click Pill | Select AI difficulty (`Easy` / `Medium` / `Hard`) |
| **Main Menu** | `1` / `2` | Quick start **1P vs AI** / **2P Local** |
| **Main Menu** | `O` / Click button | Open **Sound Settings** |
| **Main Menu** | `Enter` / `Space` / Click | Select highlighted option |
| **Main Menu** | `Esc` | Quit |
| **Gameplay** | `W` / `S` | Move Player 1 paddle (Cyan) |
| **Gameplay (2P)** | `↑` / `↓` | Move Player 2 paddle (Magenta) |
| **Gameplay / Countdown** | `P` / `Esc` | Pause match |
| **Gameplay / Countdown** | `R` | Restart match (keeps mode & difficulty) |
| **Gameplay / Countdown** | `M` | Return to Main Menu |
| **Paused** | `P` / `Esc` / `Enter` | Resume match |
| **Paused** | `O` / Click row | Open **Sound Settings** (match stays frozen) |
| **Paused** | `R` / `M` | Restart match / Return to Main Menu |
| **Sound Settings** | `W`/`S` or `↑`/`↓` | Navigate sliders & options |
| **Sound Settings** | `A`/`D`, `←`/`→`, or Click Bar | Adjust Music / SFX volume (`±5%` steps) |
| **Sound Settings** | `M` / `Enter` / `Space` / Click | Toggle **Mute All** (`ON` / `OFF`) |
| **Sound Settings** | `Esc` / Select **Back** | Return to Main Menu or Pause screen |
| **Game Over** | `R` / `Enter` / `Space` | Rematch (keeps mode & difficulty) |
| **Game Over** | `M` / `Esc` | Main Menu / Quit |
| **Global** | `V` | Quick mute / unmute all audio from anywhere |
| **Global** | `F11` | Toggle fullscreen |

---

## 🚀 Quick Start

**Requirements:** Python `3.10+` *(developed and tested with Python `3.15.0` and `pygame-ce 2.5.8`)*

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

---

## 🖼️ Screenshots

<p align="center">
  <table>
    <tr>
      <td align="center" width="50%">
        <img src="docs/media/menu.png" alt="Rebound Main Menu" width="100%">
        <br><sub><b>Main Menu &amp; Difficulty Selector</b></sub>
      </td>
      <td align="center" width="50%">
        <img src="docs/media/gameplay.png" alt="Rebound Gameplay Rally" width="100%">
        <br><sub><b>Live Rally with Neon Trail &amp; Sparks</b></sub>
      </td>
    </tr>
    <tr>
      <td align="center" width="50%">
        <img src="docs/media/sound_settings.png" alt="Rebound Sound Settings" width="100%">
        <br><sub><b>Sound Settings Overlay (Paused Match)</b></sub>
      </td>
      <td align="center" width="50%">
        <img src="docs/media/game_over.png" alt="Rebound Game Over Screen" width="100%">
        <br><sub><b>Game Over &amp; Longest Rally Stat</b></sub>
      </td>
    </tr>
  </table>
</p>

---

## 🗂️ Project Architecture

```text
Ping Pong/
├── main.py              # Entry point: RESIZABLE window, F11 fullscreen, dt main loop
├── config.py            # Layout ratios, min clamps, colors, AI/ball presets, FX & audio config
├── requirements.txt     # Runtime dependency (pygame-ce>=2.2.0)
├── core/
│   ├── __init__.py      # Exports GameMode, GamePhase, GameState, SoundManager
│   ├── audio.py         # Looping music, shuffled SFX pools, independent volumes, safe fallback
│   └── game_state.py    # State machine, AI routing, overlays, Sound Settings UI, resize()
├── entities/
│   ├── __init__.py      # Exports Paddle, Ball
│   ├── paddle.py        # Smooth accel/decel, cached neon glow, 1:1 FRect hitbox, AI, resize()
│   └── ball.py          # Sub-stepped collision, spin bounce, speed-tinted trail/glow, resize()
├── effects/
│   ├── __init__.py      # Exports Particle, ParticleSystem, ScreenFX
│   ├── particles.py     # Directional spark bursts with damping, scratch surfaces, resize()
│   └── screen_fx.py     # Hitstop timer and ui_scale-aware decaying screen shake
├── assets/
│   ├── bg_music.wav     # 128 BPM seamless retro-neon synthwave loop
│   ├── paddle_hit_*.wav # 6 shuffled paddle bounce SFX variations
│   ├── wall_bounce_*.wav# 5 shuffled wall bounce SFX variations
│   ├── score_*.wav      # 5 shuffled point chime variations
│   └── win_*.wav        # 3 shuffled match victory fanfares
├── docs/
│   └── media/           # README screenshots & gameplay GIF
├── ping_pong.py         # Legacy turtle implementation (kept untouched)
└── test_game.py         # Legacy test script (kept untouched)
```

---

## ⚙️ Customization & Audio

### Tuning Gameplay & Visuals
All key parameters live in [config.py](config.py):
- **Palette:** `COLOR_BG`, `COLOR_P1`, `COLOR_P2`, `COLOR_BALL`, `COLOR_ACCENT`, `COLOR_NET`.
- **Difficulty & Ball Speed:** Edit `AI_DIFFICULTIES` (`easy`, `medium`, `hard`) for AI tracking and per-difficulty ball serve/ramp/max speeds; edit `BALL_BASE_SPEED`, `BALL_SPEED_INCREMENT`, and `BALL_MAX_SPEED` for **2P Local** defaults.
- **Visual Juice:** Tune `BALL_TRAIL_LENGTH`, particle counts/lifetimes/drag, `HITSTOP_*`, and `SHAKE_*`.
- **Match Rules:** Adjust `WIN_SCORE`, `COUNTDOWN_DURATION`, and `COUNTDOWN_STEPS`.
- **Default Audio Levels:** Adjust `DEFAULT_MUSIC_VOLUME` (`0.35`), `DEFAULT_SFX_VOLUME` (`0.65`), `VOLUME_STEP` (`0.05`), and `MUSIC_DUCK_FACTOR` (`0.45`).

### Swapping Sound Effects & Music
Drop custom audio files into `assets/` using the filenames configured in `MUSIC_FILES` and `SFX_FILES`:
- **Background music** (first match found loads automatically): `bg_music.ogg`, `bg_music.wav`, or `bg_music.mp3`.
- **SFX pools** (played in non-repeating shuffle order): `paddle_hit_1..6.wav`, `wall_bounce_1..5.wav`, `score_1..5.wav`, `win_1..3.wav`.
- Missing, corrupt, or unplayable files are skipped silently — no code changes required.
