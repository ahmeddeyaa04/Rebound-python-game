# Rebound

A retro-futuristic neon arcade Ping Pong game built with Python and `pygame-ce`, featuring smooth physics, proportional window resizing, visual juice effects, and optional audio support.

## Features

- **Game Modes:** Play **1P vs AI** (with `Easy`, `Medium`, and `Hard` difficulty presets) or **2P Local** multiplayer.
- **Responsive Physics:** Delta-time loop, smooth paddle acceleration/deceleration, sub-stepped ball collision (zero tunneling), progressive rally speed (`+6%` per paddle hit), randomized serve angles (`6°–25°`), and `±60°` spin bounces.
- **Match Flow:** Main menu, `3.. 2.. 1..` pre-serve countdown with direction chevron, pause overlay (`P` / `Esc`), longest-rally tracking, and instant rematch (`R`).
- **Dynamic Resizing & Fullscreen:** Fully resizable window (down to `480×300`) and `F11` fullscreen toggle with proportional entity, speed, font, and effect scaling—no black letterbox bars.
- **Visual Juice:** Speed-tinted ball motion trail & outer glow, layered neon paddle glow, directional impact spark bursts, brief hitstop freeze frames, and micro screen shake (world-only so HUD/overlays remain crisp).
- **Safe Audio Support:** Optional `.wav` SFX playback via `pygame.mixer` with automatic silent fallback if no audio device or sound files are present, plus a global mute toggle (`V`).

## Controls

| Screen / Context | Keys / Action | Description |
|---|---|---|
| **Main Menu** | `W`/`S` or `↑`/`↓` | Switch between **1P vs AI** and **2P Local** |
| **Main Menu (1P)** | `A`/`D`, `←`/`→`, or Click Pill | Select AI difficulty (`Easy` / `Medium` / `Hard`) |
| **Main Menu** | `1` / `2` | Quick start 1P or 2P match |
| **Main Menu** | `Enter` / `Space` | Start selected match |
| **Main Menu** | `Esc` | Quit |
| **Gameplay** | `W` / `S` | Move Player 1 paddle |
| **Gameplay (2P)** | `↑` / `↓` | Move Player 2 paddle |
| **Gameplay / Countdown** | `P` / `Esc` | Pause match |
| **Gameplay / Countdown** | `R` | Restart match (keeps mode & AI difficulty) |
| **Gameplay / Countdown** | `M` | Return to main menu |
| **Paused** | `P` / `Esc` / `Enter` | Resume match |
| **Paused** | `R` / `M` | Restart match / Main menu |
| **Game Over** | `R` / `Enter` / `Space` | Rematch (keeps mode & AI difficulty) |
| **Game Over** | `M` / `Esc` | Main menu / Quit |
| **Global** | `V` | Toggle SFX mute |
| **Global** | `F11` | Toggle fullscreen |

## Setup & Run

### Requirements
- Python 3.10+ (developed with Python 3.15 and `pygame-ce 2.5.8`)
- `pygame-ce>=2.2.0`

### Windows (PowerShell with `.venv`)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Optional Audio Assets

Audio is disabled silently if no `assets/` directory or `.wav` files are present. To enable sound effects, create an `assets/` folder in the project root containing any or all of these files:

- `assets/paddle_hit.wav` — played on paddle bounces
- `assets/wall_bounce.wav` — played on top/bottom wall bounces
- `assets/score.wav` — played when a player scores a point

Default SFX volume is `0.6` (`SFX_VOLUME` in `config.py`), and missing or unreadable files are skipped gracefully without interrupting gameplay.

## Project Structure

```text
Ping Pong/
├── main.py              # Entry point: resizable window, F11 fullscreen, dt loop
├── config.py            # Reference ratios, min clamps, colors, AI presets, physics, FX, audio
├── requirements.txt     # Runtime dependency (pygame-ce>=2.2.0)
├── core/
│   ├── __init__.py      # Exports GameMode, GamePhase, GameState, SoundManager
│   ├── audio.py         # Safe optional WAV SFX loader/player with silent fallback
│   └── game_state.py    # State machine, AI routing, stats, FX triggers, HUD/menus, resize()
├── entities/
│   ├── __init__.py      # Exports Paddle, Ball
│   ├── paddle.py        # Smooth accel/decel, neon glow, 1:1 FRect hitbox, AI, resize()
│   └── ball.py          # Sub-stepped collision, spin bounce, trail/glow, serve variety, resize()
├── effects/
│   ├── __init__.py      # Exports Particle, ParticleSystem, ScreenFX
│   ├── particles.py     # Directional spark burst manager with resize() support
│   └── screen_fx.py     # Hitstop timer and ui_scale-aware decaying screen shake
├── ping_pong.py         # Legacy turtle implementation (kept untouched)
└── test_game.py         # Legacy test file (kept untouched)
```
