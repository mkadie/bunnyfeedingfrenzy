# Bunny Feeding Frenzy — Recreation Spec

This document has enough design + architecture detail to **recreate the game from
scratch**. It's the "what and why"; the repo is the "exactly how."

---

## 1. Concept

A cute, 16-bit-style arcade game inspired by *Duck Hunt*. Bunnies hop out of
bushes and run across a field; the player throws carrots to **feed** them before
they escape. A fed bunny eats the carrot and floats up happily. Miss too many and
it's game over.

**Design pillars**
- **Accessibility-first.** Built for assistive-device users; multiple aim/fire
  schemes, slower/easier modes, generous hit detection.
- **Embedded target.** Native internal resolution **320×240**, mono audio. Meant
  to port to a **T-Rex Talker Stim (RP2350, CircuitPython)** and later Android/iOS.
- **No external assets.** All art and audio are **generated in code** (procedural
  pixel art + chiptune synthesis), so the whole thing is self-contained.
- **A fundraiser.** Brought to you by **R.O.A.R.** ("Giving everyone a voice",
  TSSFAA.com); shows sponsors/donors on the end + credits screens.

## 2. Tech stack

- Python 3.10+; **pygame-ce** (SDL2) for the desktop host; **numpy** for sound
  synthesis; **sounddevice** (optional) for the mic "voice fire" mode.
- One logical screen of **320×240**, letterbox-scaled to the window/monitor.

## 3. Architecture — the two seams

The game logic never touches pygame directly. Two abstraction seams make it
portable:

1. **Backend** (`backend.py`): display, input, audio, timing. The game calls only
   this interface. The desktop impl is `PygameBackend`. The RP2350/phone ports
   reimplement the same ~20 methods over displayio/audiopwmio/touch.
2. **Fire scheme** (`input_schemes.py`): turns raw input into a unified
   `("fire", x, y)` signal, so *how you fire* (click, button, dwell, voice,
   continuous) is decoupled from aiming and from the game.

**Module map**

| File | Responsibility | Port-reuse |
|------|----------------|-----------|
| `main.py` | Tiny loop: `tick → poll → update → draw → present` | reimplement |
| `backend.py` | pygame display/input/audio/timing + sound synth | reimplement |
| `input_schemes.py` | Fire schemes (click/button/dwell/voice/continuous) | reimplement |
| `config_basic.py` | Everyday knobs (mode, fire, difficulty, accessibility) | reuse |
| `config.py` | Advanced tuning + difficulty presets + settings persistence | reuse |
| `pixelart.py` | Procedural sprites (Canvas of ellipses + auto-outline) | reuse |
| `entities.py` | Bunny state machine, Carrot, Bush | reuse |
| `game.py` | Rules, phases/screens, power-ups, scoring, HUD | reuse |
| `highscores.py` | Per-(difficulty, mode) tables, profanity filter | reuse |
| `sponsors.py` | Parses `Sponsors.txt` for credits/marquee | reuse |

Everything is read as `import config as cfg`. Coordinates and sizes are in the
320×240 logical space; times in seconds; speeds in px/sec.

## 4. Rendering pipeline

- The backend draws everything to a 320×240 surface, then **letterbox-scales** it
  to the actual window/fullscreen (preserve aspect, center with black bars).
- Mouse/touch positions are mapped back to logical coords (subtract letterbox
  offset, divide by scale).
- Starts **fullscreen** and **grabs the cursor** so edge taps don't drop focus;
  F11 toggles, Esc opens a quit prompt.

## 5. Art system (`pixelart.py`)

- A tiny **`Canvas`**: `ellipse(cx,cy,rx,ry,col)`, `set(x,y,col)`, and
  `outline(col)` which **auto-adds a 1px dark border** around the silhouette
  (any transparent pixel touching a filled pixel becomes outline). Round filled
  ellipses + auto-outline = cute shapes far nicer than pixel-doubled art.
- A **`Sprite`** is `w, h, pixels` (flat RGBA list). Helpers: `flipped_h()`
  (left-facing mirror), `scaled(n)` (nearest-neighbour), `from_rows()` (char-grid
  art for the carrot).
- Bunnies are authored on a **36×36** canvas with a ≥2px margin (so ears/nose
  never clip the auto-outline). Poses: **idle, hop, rear, happy**. Built once at
  import; left-facing variants are mirrored.
- **Colour variants** via `recolor(sprite, {old:new})`: blue, purple, gold; plus
  `rainbowize()` (horizontal rainbow bands). Stored as
  `BUNNY_SETS[color][(pose, facing_right)]`.
- Other sprites: **carrot** (char-grid, ~14×22), **bush** (clustered green
  ellipses), **clouds** (filled when charged / outline-only when empty), and a big
  **title bunny** holding a carrot for the intro backdrop.

## 6. Audio (`backend.py::_build_sounds`)

- Square-wave **chiptune** synthesis with numpy (mono, matching the embedded PWM
  speaker). A `tone(freqs, dur, vol, duty)` helper with attack/decay envelope;
  `seq()` concatenates.
- SFX: `throw, miss, eat, happy, escape, level, start, gameover`, plus a looping
  **`music`** ditty for the double-points bonus.
- `play(name)` (respects a master `SOUND` toggle); `play_music()/stop_music()`
  loop on a dedicated channel.

## 7. Entities (`entities.py`)

**Bunny** is a state machine: `EMERGING → HOPPING ⇄ REARING`, and when fed
`EATING → FLOATING → GONE` (or `HOPPING → GONE` with `outcome="escaped"`).

- Emerges from a bush, always heads toward the **far horizontal edge**.
- Hops in straight lines: each hop lerps over `HOP_DISTANCE` with a parabolic
  visual arc; `hop_duration = HOP_DISTANCE / speed`.
- At the end of a hop, `dir_change_chance()` → **rear up** (`REARING`) then pick a
  new heading (still toward the far side, optional vertical component within the
  ground band).
- Fed → `EATING` for `EAT_TIME`, then `FLOATING` up at `FLOAT_SPEED` (happy
  sprite), then `GONE` (fed). Reaches far edge while hopping → `GONE` (escaped).
- `color` ∈ {normal, blue, purple, gold, rainbow}; `frozen` flag (sleep cloud).
- Vertical roam band keeps the bunny's feet above the bottom launcher strip.

**Carrot**: lobs from a bottom-center launcher to the aim point over
`carrot_flight_time(level)` (≈1–2 bunny-hops) with a sine arc. **Bush**: position
only.

## 8. Game flow (`game.py`) — phases

`TITLE, PLAYING, PAUSED, CONFIRM_QUIT, ENTER_NAME, GAMEOVER, CONFIG, CREDITS`.

- **TITLE**: full-screen happy-bunny backdrop (dimmed) + title + START / SETTINGS
  / CREDITS buttons + R.O.A.R. credit (clickable TSSFAA.com link).
- **PLAYING**: the field. Top HUD: ☰ menu + ❚❚ pause buttons, SCORE, LV + level
  timer bar, lives (carrots). Bottom: launcher carrot on a clean strip. Crosshair
  follows the aim.
- **PAUSED**: dim overlay, resume on tap/space, QUIT button.
- **CONFIRM_QUIT**: "QUIT TO MENU? YES/NO" (Esc or ☰ from play).
- **ENTER_NAME**: 5-char initials with a **SAVE button that's inactive until you
  type** (so a stray click can't skip it).
- **GAMEOVER**: locked **≥5s** before restart; high-score table (labeled by
  difficulty + classic/advanced); scrolling **THANK YOU + donors** marquee; credit.
- **CONFIG / CREDITS**: settings screen; slow-scrolling sponsor credits page.

## 9. Game rules

- **One→many bunnies.** Up to `level` bunnies on screen (capped). New bunnies
  stagger in every `cross_time(level)/target` × `SPAWN_STAGGER` seconds; after a
  bunny leaves the field empties to refill quickly (`RESPAWN_DELAY`).
- **Throw**: one carrot in flight at a time. On landing, feed the nearest feedable
  bunny within `CARROT_HIT_RADIUS + close_enough(level)` px, else a **wasted
  carrot** costs `MISS_PENALTY` (floored at `SCORE_MIN`).
- **Lives**: start `START_LIVES` (3). A bunny reaching the far edge = lose a life;
  the field **clears** and pauses `REPRIEVE_PAUSE` (2s, "GET READY!") before
  resuming on the same level. 0 lives → game over.
- **Levels** advance by `LEVEL_ADVANCE_MODE` = count (`BUNNIES_PER_LEVEL`), timer
  (`LEVEL_TIME`), or **first** of the two. Higher level → faster, twitchier
  bunnies, more concurrent, more points.
- **Scoring**: `score_for(level) = SCORE_BASE + bunny_speed(level)*SCORE_SPEED_BONUS`,
  ×`double_mult` during a double-points bonus.
- **Aim recenters** to the middle of the bunny area on start and after each escape
  (accessibility).
- **Start grace**: a 0.2s no-fire window when entering play so the START/RESUME
  click doesn't also throw.

## 10. Difficulty (`config.apply_difficulty`)

`DIFFICULTY` 1–5, interpolated between three anchor presets (2 and 4 sit midway).
Drives base speed, per-level speed ramp, direction-change chance, bunnies-per-
level, and level time:

| | base | per-lvl | dir | bunnies/lvl | level time |
|--|--|--|--|--|--|
| 1 Easy | 34 | 5 | .20 | 6 | 80 |
| 3 Medium | 46 | 7 | .30 | 5 | 60 |
| 5 Hard | 54 | 11 | .40 | 3 | 40 |

Hard advances levels ~50% faster than Medium. Assistive mode divides speed and
dir-change by `ASSISTIVE_FACTOR` and forces count-based leveling.

## 11. Power-ups ("Advanced Bunnies", level 2+, toggleable)

Each new bunny rolls (gated by `_powerups_active`): `PURPLE_CHANCE` purple, else
`BLUE_CHANCE` blue, else `RAINBOW_CHANCE` rainbow, else normal. **If a color's
cloud is already charged, that bunny spawns GOLD instead** (this is what makes
gold appear and prevents endlessly re-charging a cloud).

- **Blue** fed → charges the **RAIN** cloud (top-right). Tap the charged cloud →
  feeds all present bunnies once + a 3s carrot-shower visual.
- **Purple** fed → charges the **SLEEP** cloud (top-left). Tap → screen flashes
  purple twice and all bunnies **freeze 5s**.
- A charged cloud shows a flashing **"TAP!"** prompt; can't re-fire while active.
- **Gold** fed → **DOUBLE POINTS** for 10s; **stacks** (feed another gold → ×4,
  ×8…). During it: grass turns gold, "×N POINTS!" in the mid-sky, music loops.
- **Rainbow** fed → **+1 life** (extra carrot), capped at `LIVES_MAX`.
- Game over **immediately stops the music and clears all power-up timers**.

## 12. Input modes & fire schemes

- `MODE` (aim): `mouse` (now); planned `assistive`, `touch`, `tilt`. Touch nudges
  some timings (`TOUCH_TIMING_FACTOR`).
- **Touchscreen** uses real SDL finger events (touch→mouse emulation disabled);
  press tracks, **lift throws** (drag to fine-tune).
- `FIRE_MODE` (selectable in Settings, persisted): `click`/`tap`, `button` (any
  non-space key/hardware button), `dwell` (hold the aim still — a ring fills),
  `voice` (mic loudness over `VOICE_THRESHOLD` — "give everyone a voice"),
  `continuous` (auto-throws on a timer; player only aims). HUD shows a dwell/voice
  charge ring.

## 13. Accessibility features (the point)

Assistive mode, close-enough hit aid (shrinks per level), difficulty 1–5,
mouse/touch, fire modes incl. dwell/voice/continuous, aim auto-recenter, generous
pacing, post-escape breather, no-fail name entry, in-game Settings for all of it.

## 14. Persistence & data

- `settings.json` — runtime settings (difficulty, mode, advanced bunnies, fire
  mode); auto-saved on change, loaded at startup. Delete to reset.
- `highscores.json` — `{ "d3_reg": [[name, score], ...], "d5_adv": [...] }`, one
  table per **(difficulty, classic/advanced)**. Names: 5 chars, upper-cased,
  profanity-filtered. Migrates an old flat list into `d3_reg`.
- `Sponsors.txt` — one tier per line: `Amount, Tier, {name1, name2, ...}`. Sorted
  most-expensive first for the credits page + end-screen marquee.

## 15. Recreation checklist

1. Backend seam (320×240 frame, letterbox scale, input→logical, fill/blit/text/
   crosshair, chiptune synth) + tiny main loop.
2. `Canvas`/`Sprite` + procedural bunny/carrot/bush/cloud art and color variants.
3. Bunny state machine + Carrot + Bush.
4. Spawner, throw/feed/escape, lives + reprieve, levels, scoring.
5. Phases & screens (title/play/pause/confirm/name/gameover/config/credits).
6. Difficulty presets + settings persistence.
7. Fire-scheme seam + the five schemes.
8. Power-ups (advanced bunnies, clouds, gold/double-points, rainbow).
9. High-score tables + sponsors + credits/marquee.
10. Accessibility passes (recenter, start-grace, close-enough, assistive).

---

*Brought to you by R.O.A.R. — Giving everyone a voice. — TSSFAA.com*
