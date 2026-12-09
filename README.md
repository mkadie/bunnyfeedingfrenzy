# Bunny Feeding Frenzy

A cute, 16-bit-style arcade game inspired by *Duck Hunt*. Bunnies pop out of the
bushes and hop across the field — throw carrots to feed them before they escape!
Feed a bunny and it munches the carrot, then floats up to the top of the screen
with a big smile.

Built in Python with pygame on Windows, and **designed from the ground up to be
ported to CircuitPython on an RP2350** with a 320×240 colour LCD and mono audio.

📖 **More:** [About](ABOUT.md) · [How to Play](HOW_TO_PLAY.md) ·
[Seeking Testers](SEEKING_TESTERS.md) (help test the Android build!)

---

## Run it (Windows)

```powershell
python -m pip install -r requirements.txt
python main.py
```

- **Aim** with the mouse (a red crosshair follows it).
- **Click** to throw a carrot.
- **Click** to start / restart on the title and game-over screens.
- **Space** or the on-screen ❚❚ button pauses; the ☰ button (or **Esc**) opens a
  **Quit to menu?** prompt (Y/N). From the title screen, **Esc** quits the app.
- **HELP** (title row and pause screen) opens an illustrated how-to-play guide:
  an **in-game, picture-per-page screen** on desktop (always on top of the
  full-screen game; click/puff to page, X or Esc to close), and an in-app WebView
  of [`docs/help.html`](docs/help.html) on Android. Regenerate the in-game
  screenshots with `python screenshots/make_help_shots.py` and the Android page
  with `python docs/build_help.py`.
- **F11** toggles fullscreen.

Lose a life and the field clears for a short **breather** (`REPRIEVE_PAUSE`,
default 2s) before bunnies return — you stay on the same level.

It starts **fullscreen** (the mouse is confined to the window, so clicks near
the edge don't drop focus or switch apps). The internal resolution is the target
hardware's native **320×240**, letterbox-scaled to fill the monitor — so what
you see matches the embedded LCD. Set `FULLSCREEN = False` in `config.py` for a
plain `SCALE`× window.

---

## How it plays

- Bunnies hop out of the bushes and always head for the far side of the screen.
  **Up to `level` bunnies share the screen at once** — at level 2 the second
  pops out when the first is about halfway across, level 3 adds a third, etc.
- Bunnies hop in straight lines and, with a random chance, **stop, rear up on
  their back feet, and head off in a new direction**.
- Carrots are *lobbed* and take ~1–2 hops to land, so you have to **lead** a
  moving bunny — aim where it's going.
- Feed a bunny → score (points grow with the bunny's speed); it munches the
  carrot and **zips up to the top of the screen** with a big smile. Let one
  escape off the far edge → lose a life. **3 lives** and it's game over.
- **Clearing a level** is configurable (`LEVEL_ADVANCE_MODE`): by **count**
  (feed N bunnies), by **timer** (survive the countdown — shown as the bar up
  top), or **whichever happens first** (default). Each level raises bunny
  speed, the points per feed, and the max bunnies on screen.
- Beat a top score and you'll enter **5-letter initials** (filtered for
  profanity) onto the **high-score table**, saved between runs.

## Accessibility

Built for assistive-device users (this is an [R.O.A.R.](https://tssfaa.com) project):

- **`ASSISTIVE_MODE`** — slows everything down and makes bunnies less twitchy by
  `ASSISTIVE_FACTOR` (default 2×), and auto-switches level advancement to simple
  bunny **count** (no timer pressure).
- **`CLOSE_ENOUGH_START`** — a "close enough" aid: a near-miss still feeds the
  bunny. The bonus hit radius starts this many pixels wide and shrinks by 1 each
  level until it reaches 0 (set to 0 to disable).

### Input modes (`MODE` / `FIRE_MODE`)

Aiming and firing are decoupled from *how* they're produced, so the same game
logic drives mouse, touch, tilt, or assistive hardware — only the backend's
input scheme changes. `MODE` selects aiming (`mouse`, `touch`, or `tilt` —
tilt/touch are live on Android); **`FIRE_MODE`** selects how a throw triggers:

| `FIRE_MODE` | Throw triggers on… | For |
|-------------|--------------------|-----|
| `click` / `tap` | a click / screen tap | desktop, touch |
| `button` | any (non-space) key / hardware button | the Stim device |
| `dwell` | holding the aim still ~`DWELL_TIME`s (a ring fills) | switch-free / eye-gaze |
| `voice` | **making any sound** (mic loudness > `VOICE_THRESHOLD`) | nonverbal users — *"give everyone a voice"* |

Try them on desktop by setting `FIRE_MODE` in `config_basic.py`. `voice` needs
`pip install sounddevice` and a microphone (it falls back to click otherwise).
Tilt-to-aim (shared by the future RP2350 Stim and phone apps) plugs into this
same seam.

On the Tufty badge the game also takes Pimoroni's **Qw/ST Pad**: either direction pad
(the D-pad, or X/B/Y/A by position) acts as the arrow buttons, **+ or − throws**, − held
1.5 s recentres the tilt (holding + and − together just throws; HOME is the badge's
button or the title's QUIT). With a pad and no Sip-N-Puff cap
the aim defaults to TILT from the Multi-Sensor Stick (the keys aim when no stick
answers). On the menu screens (title, settings, pause, quit, help, credits, game over)
the directions step a yellow frame between the buttons, + picks, and a short − goes back
(on the title it leaves the game). AIM FLIP keeps one pair for TILT and one for the cap's
HEAD, so a flip set for one never reverses the other. `python tools/pad_sim.py` checks
this on a PC.

On the badge, **advanced bunnies** (blue/purple bunnies and the Rain/Sleep clouds) are on
by default; badge settings saved before this change get it switched on once.
`python tools/doc_shots.py <dir>` writes the screenshots used by the player's guide in
Badgeware_Tufty's `docs/`.

---

## Tuning

**Everything** you might want to tweak lives in [`config.py`](config.py) with
comments: bunny size (`BUNNY_SCALE`), ground height, number of bushes, lives,
level-advance mode/threshold/time, base & per-level speed, hop distance & arc,
direction-change chance, rear time, max bunnies on screen (`MAX_CONCURRENT_CAP`),
spawn stagger & respawn delay, float speed, carrot flight time & hit radius,
scoring, and the wasted-carrot penalty (`MISS_PENALTY`). Change a value, re-run —
no other files need touching.

---

## Architecture (and the port path)

The game logic never touches pygame directly; it talks to a thin **Backend**.

| File | Role | Reused on RP2350? |
|------|------|-------------------|
| `config.py`   | All gameplay tunables + derived pacing helpers | ✅ as-is |
| `pixelart.py` | Sprites as in-code char-grid bitmaps + palette | ✅ as-is |
| `entities.py` | Bunny state machine, Carrot, Bush — pure logic | ✅ as-is |
| `game.py`     | Rules, spawning, scoring, screens, drawing calls | ✅ as-is |
| `backend.py`  | Display / input / audio / timing | 🔁 reimplement |
| `main.py`     | The tiny game loop | 🔁 reimplement |

To port: implement a `Backend` subclass over `displayio` (sprites become
`Bitmap` + `Palette` `TileGrid`s — the char-grid art maps over directly), read a
touch/cursor for the pointer, and drive a single PWM channel for the mono sound
effects (ship short WAVs in place of the desktop numpy synthesis). The other
~four files run unchanged.

### Bunny states
`EMERGING → HOPPING ⇄ REARING` and, when fed, `EATING → FLOATING → GONE`
(or `HOPPING → GONE` with outcome `escaped` if it reaches the far edge).

## License

[PolyForm Noncommercial 1.0.0](LICENSE.md): free for any noncommercial use; ask for
commercial use. See [NOTICE.md](NOTICE.md).
