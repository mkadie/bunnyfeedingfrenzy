# Claude restart context — Bunny Feeding Frenzy

Read this at the start of a new Claude Code session to restore full context.

---

## 1. What this project is

A Python/pygame arcade game (duck-hunt style: throw carrots to feed bunnies),
built accessibility-first.  Targets:
- **Desktop** (Linux/Windows/Mac) — working
- **Android** (Play Store) — build working, **app crashes on launch** (see §4)
- **RP2350 T-Rex Talker Stim device** — future port

Repo: `https://github.com/mkadie/bunnyfeedingfrenzy` (private)

---

## 2. Current state (2026-06-20)

| Area | Status |
|------|--------|
| Game (desktop) | ✅ Complete and working |
| Android build | ✅ Signed AAB produced via `./android/build_aab.sh` |
| Play Store | ✅ App created, internal testing track active |
| App on device | ❌ Crashes immediately on Pixel 10 Pro — **root cause unknown** |
| ADB debugging | ⏳ Not yet captured logcat — moved to Linux machine for easier ADB |

**Primary task**: Connect Android phone via ADB, capture logcat, diagnose and
fix the crash.

---

## 3. Android build setup (on this Linux machine)

### Prerequisites

```bash
sudo apt update
sudo apt install -y python3-venv python3-dev build-essential \
    git zip unzip openjdk-17-jdk autoconf libtool pkg-config \
    libssl-dev libffi-dev adb
```

### Repo + venv

```bash
git clone https://github.com/mkadie/bunnyfeedingfrenzy.git ~/bff
python3 -m venv ~/bff-venv
source ~/bff-venv/bin/activate
pip install --upgrade pip
pip install buildozer cython
```

### Keystore (transfer from WSL machine — NEVER commit this)

```bash
# On WSL machine:
scp ~/bff/android/bff-upload.keystore linux-user@linux-box:~/bff/android/
```

### Build

```bash
source ~/bff-venv/bin/activate
cd ~/bff/android
./build_aab.sh          # prompts for keystore passwords
```

Output: `android/bin/bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-release.aab`

---

## 4. Critical one-time fixes after first build on a new machine

### Fix A — pip 23.2.1 in ensurepip is broken (MUST DO after hostpython3 compiles)

Watch the build log; when you see "Building jpeg for arm64-v8a", hostpython3
is done.  At that point run (in a second terminal):

```bash
HP=$(find ~/bff/android/.buildozer -path "*/hostpython3/*/native-build/root/usr/local" -type d | head -1)
$HP/bin/python -m pip download "pip>=24" -d /tmp/pipwhl --no-deps -q
cp /tmp/pipwhl/pip-*.whl $HP/lib/python3.11/ensurepip/_bundled/
rm $HP/lib/python3.11/ensurepip/_bundled/pip-23.2.1*.whl
sed -i 's/_PIP_VERSION = "23.2.1"/_PIP_VERSION = "26.1.2"/' \
    $HP/lib/python3.11/ensurepip/__init__.py
```

Only needed once per hostpython3 build (i.e. after `buildozer android clean`
or a fresh machine).

### Fix B — project.properties must target API 35 (after first dist build)

```bash
echo "target=android-35" > \
  ~/bff/android/.buildozer/android/platform/build-arm64-v8a_armeabi-v7a/dists/bunnyfeedingfrenzy/project.properties
```

buildozer preserves this file on subsequent builds.

See `android/BUILD_HANDOFF.md` for the full explanation of all 5 build fixes.

---

## 5. ADB crash debugging (primary task)

The app crashes immediately on a Pixel 10 Pro.  Steps to diagnose:

```bash
# Wireless ADB (no USB passthrough issues on Linux)
# Phone: Settings → Developer options → Wireless debugging
# Tap "Pair device with pairing code":
adb pair <ip>:<pair-port>         # enter 6-digit code when prompted
# Back on main Wireless debugging screen, note the IP:port shown there:
adb connect <ip>:<connect-port>
adb devices                       # confirm device listed

# Capture crash log while launching the app on phone:
adb logcat | grep -E "python|pygame|bunnyfeed|AndroidRuntime|FATAL|signal"
```

Common causes to look for in the log:
- Import errors (missing module, incompatible code path)
- `signal 11 (SIGSEGV)` — native crash in SDL2 or pygame
- `signal 6 (SIGABRT)` — assert / abort in native lib
- Python traceback lines starting with `File`

---

## 6. Play Store status

- Package: `com.tssfaa.bunnyfeedingfrenzy`
- Keystore alias: `bffupload`  (keystore NOT in repo)
- Current versionCode in spec: **4** / targetSdkVersion: **35**
- Internal testing: active — but app crashes on device
- Next milestone: fix crash → re-upload versionCode 4 AAB → test on device
- After that: closed test (12 testers × 14 days) → apply for production

---

## 7. Build script notes

- `android/build_aab.sh` — interactive signed build (prompts for passwords)
- `android/build_and_resume.sh` — build + auto-resumes Claude session with output:
  ```bash
  ~/bff/android/build_and_resume.sh
  ```
  Prompts for passwords first, then captures full build log to
  `~/bff_build_result.txt`, then runs `claude -c "..."` with the log.

---

## 8. Game architecture (for context)

| File | Role |
|------|------|
| `main.py` | Entry point / game loop |
| `backend.py` | Display, input, audio, timing (pygame impl) |
| `input_schemes.py` | Fire modes: tap, button, dwell, voice, autofire |
| `config_basic.py` | Caregiver-facing knobs (mode, fire, difficulty, a11y) |
| `config.py` | Advanced tuning + difficulty presets + settings persistence |
| `pixelart.py` | All sprites drawn procedurally (no image files) |
| `entities.py` | Bunny state machine, Carrot, Bush |
| `game.py` | Rules, screens, power-ups, scoring, credits |
| `highscores.py` | Per-(difficulty, mode) high-score tables |
| `sponsors.py` | Reads `Sponsors.txt` for credits/marquee |

### Accessibility notes

- Internal resolution 320×240, letterboxed to fill screen
- Touch: `FINGERDOWN/MOTION/UP` events; drag to aim, lift to throw
- `FIRE_MODE` in `config_basic.py` or Settings screen:
  `click`, `button`, `dwell`, `voice`, `continuous`
- `ASSISTIVE_MODE = True` — slower, easier, wider hit radius
- Audio is mono (matches T-Rex Talker Stim hardware)

### Android-specific behaviour

- `plyer` provides accelerometer for tilt-aim mode
- `sounddevice` not available on Android — voice mode falls back to click
- `source.dir = ..` — buildozer packages the parent directory
- Requirements: `python3==3.11.5, hostpython3==3.11.5, pygame, numpy, plyer`
- Local recipe at `android/local_recipes/pygame/` overrides pygame to 2.1.3
  (Python 3.11 Cython ABI fix) and sets `SETUPTOOLS_USE_DISTUTILS=stdlib`

---

*R.O.A.R. — Giving everyone a voice. — TSSFAA.com*
