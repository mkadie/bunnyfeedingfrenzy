> **Unreviewed ADHD slop / Brain Dump post AI assistant pass**

# Bunny Feeding Frenzy — Android build

The Android version is the **same Python/pygame game**, packaged into an APK with
**Buildozer / python-for-android**. No game rewrite — the existing code already
handles touch input and degrades gracefully where desktop-only features
(microphone "voice fire") aren't available.

> Build on **Linux** (Buildozer requires it — your dedicated Linux box is ideal).
> macOS works via a Linux VM/Docker; native Windows does not.

---

## 1. What's here

- `buildozer.spec` — the build config. It packages the **parent** folder
  (`source.dir = ..`), so the whole game is included; `main.py` is the entry.
- This guide.

The game runs on Android via SDL2; **saves** work because the launcher points
`BFF_DATA_DIR` at the app's private storage, and **mono audio** plays through the
Android stack.

### Input modes (set in-game on the Settings screen, or in `config_basic.py`)

`MODE` is the **aim** method; `FIRE_MODE` is how you **throw**:

| Setup | `MODE` | `FIRE_MODE` | Needs |
|-------|--------|-------------|-------|
| **Touch** | `touch` | `tap` | nothing (default-friendly) |
| **Tilt + "Pew" voice** | `tilt` | `voice` | `plyer` + `audiostream` + RECORD_AUDIO |
| **Tilt + autofire** | `tilt` | `continuous` | `plyer` |

- **Touch** — tap to aim, lift to throw (SDL finger events; touch→mouse emulation
  is disabled in `backend.py`).
- **TILT (IMU)** — tilt the phone to move the reticle (accelerometer via
  **plyer**). The aim recentres to the current orientation at the start of each
  game / after an escape. Tune `TILT_SENSITIVITY` / `TILT_DEADZONE` /
  `TILT_INVERT_Y` in `config.py`. On a device with no sensor it just passes the
  pointer through, so it's harmless on desktop.
- **"Pew" voice fire** — make a sound ("Pew!") into the mic to throw. On Android
  the live mic comes from the **`audiostream`** recipe (add it to `requirements`
  in `buildozer.spec` and keep the `RECORD_AUDIO` permission). It's
  amplitude-based (any sharp vocalization fires), not word recognition.
- **Autofire** (`continuous`) — carrots throw on a timer; the player only aims.
  Great with tilt for users who can't trigger a throw. No extra deps.

> The accelerometer (plyer) and live mic (audiostream) only run on-device — on
> desktop they degrade gracefully (tilt→pointer, voice→sounddevice or click), so
> the rest stays testable. **Verify tilt + voice on a real device.**

---

## 2. Prerequisites (Debian/Ubuntu)

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip \
    autoconf libtool pkg-config zlib1g-dev libncurses-dev \
    libffi-dev libssl-dev build-essential ccache
python3 -m pip install --user --upgrade buildozer cython
# Ensure ~/.local/bin is on PATH (buildozer lives there)
export PATH="$HOME/.local/bin:$PATH"
```

Buildozer downloads the Android SDK/NDK itself on first run.

---

## 3. Build & install

```bash
cd bunny_feeding_frenzy/android
buildozer -v android debug          # first run takes a while (downloads SDK/NDK)
# APK lands in android/bin/*.apk

# Install onto a connected device (USB debugging on):
buildozer android deploy run
# or:  adb install -r bin/*.apk
```

For a release/signed build: `buildozer android release` (then zipalign + sign per
the Buildozer docs).

---

## 4. Caveats & tuning

- **pygame recipe.** `requirements = python3,pygame,numpy` uses p4a's `pygame`
  recipe (SDL2). The desktop code imports plain `pygame`, so either pygame or
  pygame-ce satisfies it. If the `pygame` recipe gives trouble, options:
  - use a recent p4a that ships an updated pygame/SDL2 recipe, or
  - add a local `pygame_ce` recipe under `p4a.local_recipes`, or
  - test against the SDL2 `pygame` recipe first (simplest).
- **numpy** builds via p4a's numpy recipe (used only for the chiptune synth). If
  you want to slim the build, the synth could be swapped for shipped `.wav` files
  and numpy dropped.
- **Orientation** is locked landscape (the game is 320×240 landscape, letterbox-
  scaled to the device). Adjust `orientation` in `buildozer.spec` if needed.
- **Fullscreen** is on; the in-game F11/quit-grab behavior is harmless on Android.
- **Default input on Android**: set `MODE = "touch"` and a touch-friendly
  `FIRE_MODE` (`tap` or `continuous`) in `config_basic.py` (or via the in-game
  Settings screen — it persists).
- **Branding**: add `icon.filename` / `presplash.filename` in `buildozer.spec`
  (e.g. render one from the title bunny sprite).

---

## 5. Roadmap

- This shares 100% of the game logic with desktop and the planned RP2350 build —
  only the platform backend differs.
- **Tilt-to-aim** (accelerometer) is a natural Android `MODE` addition and plugs
  into the same input seam; the open question remains the **fire trigger** on a
  phone (tap-anywhere vs voice vs dwell — see `input_schemes.py`).

*Brought to you by R.O.A.R. — Giving everyone a voice. — TSSFAA.com*
