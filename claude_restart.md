# Claude Restart — Bunny Feeding Frenzy

Context handoff for resuming work on this project in a fresh session.

## What this is
A 16-bit-style arcade game (pygame on desktop), built to be ported to
CircuitPython on an RP2350 (320×240 LCD). It's an **R.O.A.R. accessibility
project** (tssfaa.com) — design decisions favor assistive-device users.
See `README.md` for gameplay and the full architecture/port table.

## Machine setup (Linux)
This project was written for Windows, but runs here on Linux.

- System Python is PEP 668 externally-managed (`pip --user` is blocked).
- A project venv lives at `.venv/` with `pygame-ce` and `numpy` installed.
- Recreate it if missing:
  ```bash
  python3 -m venv .venv
  .venv/bin/pip install pygame-ce numpy
  ```

## Run it
```bash
cd /home/trex/claude/coder/games/bunny_feeding_frenzy
DISPLAY=:0 .venv/bin/python main.py
```
- Machine has X display `:0` (also `wayland-0`).
- Starts **fullscreen**; set `FULLSCREEN = False` in `config.py` for a window.
- Controls: mouse aims, click throws a carrot, **F11** fullscreen, **Esc** quit prompt.

## Headless smoke test (no display)
```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -c "
import backend, game
be = backend.PygameBackend(); g = game.Game(be)
for _ in range(120):
    g.update(be.tick(), be.poll()); g.draw(); be.present()
be.quit(); print('OK')
"
```

## Architecture quick map
- `config.py` — all tunables + derived helpers (e.g. `ground_top_y()`, `bunny_area_center()`).
- `pixelart.py` — sprites as in-code char grids.
- `entities.py` — Bunny/Carrot/Bush pure logic.
- `game.py` — rules, spawning, scoring, screens, draw calls. State machine: TITLE/PLAYING/PAUSED/CONFIRM_QUIT/ENTER_NAME/GAMEOVER/CONFIG/CREDITS.
- `backend.py` — display/input/audio/timing seam. `PygameBackend` is the only Backend subclass; the RP2350 port reimplements this + `main.py`.
- `input_schemes.py` — fire schemes (click/button/dwell/voice/continuous), decoupled from aiming.

## Work log
- **2026-06-16** — Got the game running on this Linux machine (created venv, installed deps).
- **2026-06-17** — Accessibility: aim cursor now re-centers on the **bunny area**
  `(160, 167)` at game start/restart and after each bunny escape (during the
  reprieve breather). Added `config.bunny_area_center()` and
  `Backend.set_pointer(x, y)` (abstract + pygame impl warps the OS cursor);
  called from `Game.start()` and `Game._on_life_lost()`.

## Notes / next steps
- Keep changes in pure files (`config/entities/game/pixelart`) so the RP2350
  port inherits them; new I/O behavior goes through the `Backend` interface
  (implement the abstract method so the future displayio backend stays in sync).
