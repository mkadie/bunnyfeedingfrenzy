# Claude Code handoff: Bunny Feeding Frenzy on the Pimoroni Tufty 2350

Read this at the start of a Claude Code session on the machine that has the
badge plugged in. It was written on 2026-12-03 by a Claude chat session that
read the source repo but had no hardware. Everything marked UNVERIFIED must be
checked on the real badge before code depends on it.

---

## 1. Mission and deadline

- Port *Bunny Feeding Frenzy* (BFF) to the Pimoroni Badgeware **Tufty 2350**
  badge (STEM kit edition).
- It is the primary entry for the Printables contest "Pimoroni Badgeware
  Cyberdecks": https://www.printables.com/contest/536-pimoroni-badgeware-cyberdecks
- **Entries close 2026-12-09 23:59 UTC** (15:59 Pacific). The entry is judged
  as a 3D-printed design, so the game must be playable and photographed with
  days to spare. Software "done" target: **Sunday 2026-12-06**.
- The T-Rex Talker + DFPlayer audio add-on is the second entry and is out of
  scope for this session.

## 2. Read these first

In the source repo: `claude_restart.md`, `claude_create.md` (section 3, "the two
seams"), `README.md` (the porting table), `backend.py` (the `Backend` ABC),
`aim_schemes.py`, `input_schemes.py`, `main.py`.

Key facts already confirmed by reading the code:

- Logical screen is 320x240 (`config.SCREEN_W/H`), with `RES_SCALE = 1` as the
  embedded art set. The badge screen is 320x240.
- `entities.py` and the game logic import no pygame.
- Everything hardware-specific is behind `Backend` in `backend.py`
  (`clear`, `fill_rect`, `fill_rect_alpha`, `blit`, `crosshair`, `text`,
  `text_width`, `image`, `clip`, `present`, `poll`, `pointer`, `set_pointer`,
  `play`, `play_music`, `stop_music`, `ticks_ms`, plus scheme rebuild hooks).
- Menus are pointer-driven: a cursor position plus a `("down", x, y)` event
  operates title, settings and pause screens.
- Art is generated in code (`pixelart.py`) as flat lists of RGBA tuples.

## 3. Decisions already made (do not reopen without the user)

| Topic | Decision |
|---|---|
| Repo | Branch `badgeware-port` in `mkadie/bunnyfeedingfrenzy`, not a fork |
| Desktop build | Must keep working on the branch (`python main.py`) |
| Key controls | A = left, C = right, UP/DOWN = up/down, hold to accelerate; B = throw |
| Tilt aim | IMU from the kit's Multi-Sensor Stick, clipped to the cap brim, on Qw/ST |
| Hands-free throw | Sip or puff from the cap device over I2C; dwell and auto-fire as no-hardware options |
| Sound | None. The badge has no speaker; `play*` are no-ops |
| Cut for v1 | Voice fire, the HTML help page, on-screen keyboard |
| Initials entry | Replace with a five-button letter picker |

## 4. Repo setup

Work happens on the branch `badgeware-port` of the existing repo. This file
lives at the repo root on that branch.

```bash
git clone https://github.com/mkadie/bunnyfeedingfrenzy
cd bunnyfeedingfrenzy
git fetch origin
git checkout badgeware-port   # if missing: git checkout -b badgeware-port origin/main
```

Pull game fixes from `main` with `git merge origin/main`. Do not merge the
branch into `main` without the user's say-so.

## 5. Hardware facts

| Item | Value | Status |
|---|---|---|
| MCU | RP2350B, 16 MB flash, 8 MB PSRAM | From product listings |
| Display | 2.8 in IPS, 320x240; a 160x120 mode also exists | From product listings and a community README |
| Buttons | A, B, C on the front bottom edge; UP, DOWN on the side; HOME/BOOT and RESET on the back | From product listings and forum posts |
| Firmware | Pimoroni Badgeware MicroPython | From product listings |
| Qw/ST port | I2C0, SDA = GP4, SCL = GP5 | UNVERIFIED (from TinyGo's board definition) |
| RTC | PCF85063A on the same I2C bus | UNVERIFIED (same source) |
| IMU | LSM6DS3TR-C on the Multi-Sensor Stick | From Pimoroni's tutorial |
| Disk mode | Double-press RESET mounts the badge as a drive; apps are folders under `apps/` | UNVERIFIED (from community repos) |
| Battery | 1000 mAh LiPo, USB-C charge | From product listings |

API fragments seen in forum posts and docs, all UNVERIFIED for the installed
firmware: an app loop that draws then calls `badge.update()`; button checks of
the form `io.BUTTON_UP in io.pressed`; drawing via a `screen` object;
`from badgeware import ...`. Do not write code against these from memory.
Read the docs for the installed firmware version first:

- https://github.com/pimoroni/badgeware-docs
- https://github.com/pimoroni/tufty2350 (firmware, board definitions, examples)
- https://github.com/pimoroni/badgeware-simulator (desktop simulator)
- https://badgewa.re/
- https://learn.pimoroni.com/article/using-i2c-sensors-with-badgeware

## 6. Step 0: bring-up checks on the real badge

Do these before writing port code, and record the results in this file.

1. **Back up the badge.** Put it in disk mode and copy the whole drive
   somewhere safe. Do not modify stock system files until this exists.
2. **REPL access.** Confirm `mpremote` (or Thonny) connects. Record the
   firmware version string and the output of `help('modules')`.
3. **Run a trivial app** from a folder under `apps/` and confirm it appears in
   the launcher and exits cleanly back to it.
4. **Buttons.** Print which names fire for A, B, C, UP, DOWN, and whether
   held-state (not just pressed-edge) is available. Hold-to-accelerate needs
   held-state.
5. **I2C scan** with the Multi-Sensor Stick plugged in. Confirm the bus pins
   and record every address found.
6. **IMU read.** Read accelerometer X/Y/Z at rest and tilted, using the
   firmware's own driver if one is built in.
7. **Blit benchmark.** Draw a full-screen clear plus 12 sprites of about 32x32
   with transparency and some text, every frame. Record frames per second at
   320x240 and at 160x120. Target is 20 fps or better at 320x240.
8. **Image loading.** Find out which sprite formats the API can blit fast
   (PNG, raw RGB565, palette-indexed) and whether it supports a colour key or
   alpha. This decides the sprite pipeline in section 7.

Physical actions (pressing buttons, replugging, tilting the cap) need the
user. Ask for them in one batch, not one at a time.

### Step 0 results (2026-12-03, measured on the badge)

1. **Backup:** whole drive (1.7 MB, 193 files) copied to
   `Badgeware_Tufty/backups/tufty-20261203-163016` (gitignored); `diff -rq` clean.
2. **Firmware:** `MicroPython bw-1.29.0-gc, on 2026-09-23`, machine
   `Pimoroni Tufty 2350 with RP2350`. `mpremote` connects, but the builtins (`badge`,
   `screen`, `font`, ...) exist only after `import badgeware`; they never show in
   `dir(builtins)` and are reached as bare names. `help('modules')` includes
   `badgeware/*`, `picovector`, `lsm6ds3`, `qwstpad`, `pimoroni_i2c`, `st7789`, `ulab`.
   Fonts: absolute ark awesome bacteria badgeware badgewaremax compass corset curse
   desert fear futile holotype hungry ignore kobold lookout loser manticore match memo
   more nope outflank saga salty sins smart teatime torch troll unfair vest winds
   yesterday yolk ziplock. `badge.mode()` at the REPL = 2.
3. **App:** `apps/bunny_feeding_frenzy` imports and runs from the REPL (import 1.2 s).
   Launcher test pending.
5. **I2C0 (GP4/GP5) scan:** with the Multi-Sensor Stick on the Qw/ST port:
   `0x23 0x51 0x6a 0x76` (0x51 = RTC; 0x6A = LSM6DS3). A first scan made **before
   `import badgeware`** saw only 0x51 -- the port comes up once badgeware is imported
   (apps always run after that).
6. **IMU:** firmware `lsm6ds3.LSM6DS3(i2c, mode=NORMAL_MODE_104HZ).get_readings()`
   returns (ax, ay, az, gx, gy, gz) raw; ~16400 LSB/g (+-2 g). Stick held as it will
   sit: level x~+800 y~0 z~+17200; left tilt y=+14800, right y=-14000, forward (nose
   down) x=+14700. Y = roll, X = pitch; `aim_imu.STICK_SIGN_Y = -1` so left tilt moves
   the crosshair left.
7. **Frame rate (the real game, HIRES 320x240 + VSYNC):** title 29 fps (worst frame
   35 ms), play 43.9 fps (worst 23 ms); 6-7 MB heap free. The 20 fps gate passes;
   `lores=True` is not needed. (A first run reported 44 fps on the title too, but it
   was drawing into the stale 160x120 screen -- see the note below.)

**`badge.mode()` replaces the `screen` builtin** with a new image of the new size
(measured: 160x120 before `badge.mode(HIRES|VSYNC)`, a different 320x240 object after).
Code that keeps a reference to `screen` must take it after the mode change. The first
build cached it before, drew 320x240 into the 160x120 image, and the badge showed a
quarter of the title over noise. Fixed in `backend_badge.py`; `tools/badge_sim.py`
now swaps the screen on `mode()` the same way. Also: `/system` is read-only over
`mpremote` (disk mode is the way to install), `/state` is writable, and
`screenshot.save('/state/x.bmp')` takes about 4 s (PNG much longer).

## 7. Port plan

New files on the branch; existing game files change as little as possible.

| File | Purpose |
|---|---|
| `badge/backend_badge.py` | `BadgewareBackend`: the `Backend` methods over the Badgeware drawing and input API |
| `badge/__init__.py` (the app entry) | The main loop: poll, `game.update`, `game.draw`, present |
| `badge/aim_keys.py` | `KeyAim`: moves the pointer from held A/C/UP/DOWN with acceleration and edge clamp |
| `badge/aim_imu.py` | `ImuTiltAim`: same maths as `TiltAim` (zero capture, deadzone, sensitivity, low-pass, invert flags), fed from the IMU |
| `badge/fire_badge.py` | `ButtonFire` on B; `SipPuffFire` from the I2C report in section 8 |
| `tools/bake_sprites.py` | Runs on the PC: imports `pixelart` at `RES_SCALE = 1` and writes each sprite (both facings) in the fast format found in step 0.8 |
| `tools/deploy.sh` or `.ps1` | Copies the app folder and baked sprites to the badge |

Work items:

- **Sprites.** Do not generate art on the badge. RGBA tuple lists are too
  heavy for MicroPython. Bake on the PC and load packed data.
- **MicroPython compatibility.** Expect to patch: `abc` (drop the ABC base),
  `os.environ` use in `main.py` and `config.py`, the settings and high-score
  file paths, and anything `help('modules')` shows as missing. Keep patches
  behind a platform check so the desktop build still runs.
- **Text.** Map `Backend.text` and `text_width` to the badge's fonts. Check
  that the title, HUD and settings screens still fit; they were laid out for
  an 8 px font.
- **`fill_rect_alpha`.** If the API has no alpha fill, substitute a dither or
  a solid dim colour.
- **Menus.** `KeyAim` plus B as `("down", x, y)` should operate every existing
  screen. Check the nearest-button hit-testing still behaves with a cursor.
- **Settings.** Default `MODE` to keys and `FIRE_MODE` to button. Add tilt to
  the CONTROL choices and sip/puff to the FIRE choices. Hide voice.
- **Initials entry.** Letter picker: UP/DOWN change the letter, A/C move
  position, B confirms.
- **Exit.** Returning to the launcher must work from the title screen.
- **Tilt recentre.** Give recentre a button chord or a pause-menu item.

## 8. Cap device I2C report (proposed, not yet implemented on the cap)

The badge is the I2C controller and polls one fixed 8-byte report at 50 to
100 Hz. Bus speed 100 kHz. Proposed target address 0x42; confirm it is free in
the step 0.5 scan.

| Byte | Content |
|---|---|
| 0 | Protocol version (high nibble), rolling counter (low nibble) |
| 1 | Buttons held, one bit each (bit 0 = sip, bit 1 = puff) |
| 2 | Buttons pressed since the last read; latched, cleared on read |
| 3-4 | X, signed 16-bit, full scale = full range |
| 5-6 | Y, signed 16-bit |
| 7 | Flags: bit 0 = X/Y valid, bit 1 = device fault |

Badge-side rules: every read has a timeout; a missing or frozen device (rolling
counter not advancing) falls back to keys without stalling the game. The cap
firmware is a separate task and the user owns it. Until it exists, test
`SipPuffFire` with a second microcontroller or a stub.

Wiring note for the user: ground, SDA and SCL only when the cap has its own
battery. The badge's 3.3 V wire stays unconnected.

## 9. Acceptance gates

Stop and report after each gate.

1. Branch checked out, desktop build still runs from it.
2. Step 0 results are written into this file.
3. Title screen draws on the badge.
4. A full game is playable with the five keys at 20 fps or better.
5. Tilt aim works with the Multi-Sensor Stick, including recentre.
6. Dwell and auto-fire work with tilt (hands-free with no cap firmware).
7. High scores and settings persist across a power cycle.
8. Sip/puff fire works against the I2C report (real cap or stub).
9. Clean exit to the launcher; app survives 15 minutes of play without a
   memory error.

If the 320x240 frame rate misses the target after sprite baking, try the
160x120 mode with a 2x logical scale before cutting features, and tell the
user what was traded.

## 10. Working rules

- Commit small and often to `badgeware-port`. No force-push. Never commit to `main`.
- Do not flash different firmware (for example CircuitPython) without asking.
  The stock MicroPython firmware is the target.
- Keep the desktop build green; run it after any change to shared files.
- Do not invent Badgeware API calls. If the docs and the device disagree, the
  device wins; write down what you found.
- When blocked on a physical action or a decision, ask the user and continue
  with anything that does not depend on the answer.

## 11. Not in this session, but needed for the entry

- The printed deck: a badge stand or arm at eye level, a cap clip for the
  Multi-Sensor Stick, mouthpiece holder and tube routing, cable strain relief.
  The user's print rules: no supports, 45 degree chamfers, a flat face on the
  bed for every part, 0.15 mm total clearance on mating parts.
- Photos of the printed parts in use, and the Printables write-up.

## 12. Open questions for the user

1. Which processor and firmware is on the cap device, for the I2C target side?
2. Should the repo or the badge app be public by contest day, and under which licence?
