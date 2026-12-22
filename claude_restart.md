# Claude restart context — Bunny Feeding Frenzy

Read this at the start of a new Claude Code session to restore full context.

---

## 1. What this project is

A Python/pygame arcade game (duck-hunt style: throw carrots to feed bunnies),
built accessibility-first.  Targets:
- **Desktop** (Linux/Windows/Mac) — working
- **Android** (Play Store) — building, installing, and **running on device** (title,
  play, tilt, voice, on-screen keyboard, in-app help)
- **iOS** (App Store) — **prep done** (touch-only first release via the pygame-ios
  wrapper); build/upload happens on a cloud Mac. See §9.
- **RP2350 T-Rex Talker Stim device** — future port

Repo: `https://github.com/mkadie/bunnyfeedingfrenzy` (private)

---

## 2. Current state (2026-08-09)

| Area | Status |
|------|--------|
| Game (desktop) | ✅ Complete and working |
| Android build | ✅ Builds on THIS Linux box (debug + signed release AAB), now at **API 36** |
| App on device | ✅ v7 (API 36) runs on a Pixel 10 Pro: title, play, tilt, voice, on-screen keyboard, in-app help (verified via debug APK 2026-07-25) |
| Touch accessibility | ✅ Menu taps reliable (nearest-button); illustrated in-app HELP with on-screen CLOSE |
| **Signed AAB** | ✅ **v7 built & verified 2026-07-25**: `~/bff/android/bin/bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-release.aab` (~47 MB), `jar verified`, signed CN=Michael Kadie / TSSFAA.COM, **versionCode 7** / **targetSdk 36** / minSdk 24 / versionName 1.0. |
| Play Store | ⏳ App + internal-testing track exist (had crashing v4; v6 was installed for testing). **Next: upload the v7 AAB.** |
| **iOS build** | 🚀 **On TestFlight** (2026-08-10, AWS EC2 Mac). Builds **1.0 (1)** + **1.0 (2)** (build 2 adds Bluetooth purpose string) uploaded & VALID; app ASC id 6799762826. Build 2 **submitted for Beta App Review — WAITING_FOR_REVIEW**. Internal + external groups set (see §9). Branch **`ios-prep`** / PR #1. Manage testers/review from Linux via the ASC API key. |
| Git | ✅ Android work on `origin/main`; **iOS prep on `origin/ios-prep` (PR #1, not yet merged)** |

**Primary task**: Upload the built **v7** AAB (path above) to the Play
internal-testing track (Play Console → Testing → Internal testing → new release).
Then test on device, then closed testing → production.  Build it fresh anytime
with `~/bff/android/build_aab.sh` (incremental; prompts for the keystore pw).
The spec is already bumped to **versionCode 8** for the *next* upload after v7.

> **Note (2026-07-25):** the phone currently has the **v7 debug APK** installed
> (I uninstalled the Play v6 to sideload it — debug vs release signing conflict).
> Reinstall from the Play internal-test link after uploading v7 to get back on the
> Play-signed track.

### UI / accessibility / help work this session (2026-06-21, all on `origin/main`)
- **Illustrated HELP** — the **HELP** button (title row + pause screen,
  `game._open_help`) is **platform-split**:
  - **Android** → the self-contained `docs/help.html` (regenerate with
    `docs/build_help.py`; screenshots base64-embedded; picture-first, branches into
    Tilt+Voice / Touch / Mouse with the trainer backstory) in an **in-app WebView
    dialog with an overlaid "X CLOSE"** (`backend._android_help_runnable_cls`).
  - **Desktop / embedded** → an **in-game HELP screen** (`game.HELP` phase,
    `_draw_help`): a 7-page picture-per-page slideshow that advances on click/puff,
    with an **X close button** (corner) and Esc; returns to title or pause. A browser
    tab would open *behind* the full-screen game, so it's rendered in-game instead.
    Pages use `Backend.image()` (load/cache + blit a scaled PNG) over screenshots
    staged by `screenshots/make_help_shots.py` (clean basic-mode field/throw/happy/
    lives scenes). `config_basic.HELP_URL` can point at a hosted page instead.
- **Touch hit-testing made reliable** (`game.py`): busy screens (title, Settings)
  use **`_nearest()`** — a tap activates the *closest* button (Voronoi regions: no
  dead zones, no overlap), far better than padded rects on a cramped layout. Other
  screens use `_tap()` (TAP_SLOP=16 padding). HELP moved out of the corner "?" into
  the title's SETTINGS|CREDITS|HELP row (corners sit in the edge-gesture zone).
- **Android stray-mouse fix** (`backend.poll`): on Android a touch also produced a
  synthesized mouse-down at **(0,0)**; with nearest-button that routed *every* tap
  to the leftmost button (Settings). Now **mouse events are ignored on Android**
  (touch uses FINGER events) — this was the "everything goes to Settings" bug.
- **jnius/WebView lessons** (in `_android_help_runnable_cls`): build the
  `PythonJavaClass` proxies **once** (re-defining per call crashes jnius); **guard
  the UI-thread `run()`** so no exception crosses back into JNI (else native crash);
  `setContentView(WebView)` renders but wrapping it in a FrameLayout leaves it
  blank — overlay the button with `addContentView`; and `setText` needs an explicit
  Java `String` cast to `CharSequence` (a bare `str` won't match the overload).

### Gameplay/feature work prior session (all on `origin/main`)
- **On-screen keyboard** for high-score initials on Android (`Backend.set_text_input`
  + TEXTINPUT in `poll()`); the original ENTER_NAME had no way to type on a phone.
- **Touch = tap-to-throw** at the touched point, independent of FIRE_MODE
  (`backend.poll` FINGERDOWN fires directly; tilt excluded).
- **Tilt aiming** (`aim_schemes.TiltAim`): landscape axis fix (roll→horizontal,
  pitch→vertical), `TILT_INVERT_X/Y`, `TILT_SMOOTHING` (jitter low-pass); tilt
  mode also eases pace via `TILT_SPEED_FACTOR`/`TILT_BUNNY_FACTOR` (½ speed, ½
  on-screen bunnies, min 1) in `config.bunny_speed`/`target_concurrent`.
- **Voice "Pew" fire** on Android via `audiostream` (`input_schemes.VoiceFire`):
  must call `mic.poll()` every frame + valid `buffersize` (else the ring buffer
  just overflows and the callback never fires). `VOICE_THRESHOLD=0.05`; the
  backend mutes the mic for `VOICE_SFX_SUPPRESS` (0.45s) after each SFX so our
  own sounds don't false-fire or mask a real "Pew".
- **Carrot rain** now feeds every feedable bunny each frame while active, so
  bunnies that emerge mid-shower get fed too (`game.update`).
- **Defaults**: 640×480 (`RES_SCALE=2`); control defaults are touch / level 3
  (tilt+voice selectable in the in-game Settings).

### Known issue (deferred)
**Black screen after app-switch / backgrounding** on Android: the GL/display
surface is lost on background and pygame-ce 2.4.1 can't recover it from Python
(`set_mode` on resume didn't help and caused a flicker storm — reverted). The
game loop keeps running; only rendering is dead. Doesn't affect normal play.
Likely needs an SDL-level fix or newer pygame-ce.

> **Launch crash root cause + fix (resolved).** Upstream pygame 2.1.x's Android
> Setup omitted the `simd_*_avx2.c` sources that *define* `pg_has_avx2` from the
> `surface` module → `dlopen: cannot locate symbol "pg_has_avx2"` → app died.
> Fixed by building **pygame-ce 2.4.1** (PyPI sdist) in the local recipe, plus
> `MAC_ARCH=arm64` to suppress the x86-only `-mavx2` flag pygame-ce's setup.py
> wrongly added when cross-compiling for ARM. See
> `android/local_recipes/pygame/__init__.py` for the full write-up.

> The desktop/Android merge was tested in mouse mode on this machine and pushed
> to `origin/main` on 2026-06-20.  Latest desktop changes in the merge:
> `aim_schemes.py` (pluggable aiming behind the Backend seam) and accessibility
> cursor re-centering (`Backend.set_pointer()`, called on game start/restart and
> after each bunny escape — parks the crosshair at `config.bunny_area_center()`).

---

## 2b. Desktop dev on this machine (after reboot)

The live working repo on this machine is at:

```
/home/trex/claude/coder/games/bunny_feeding_frenzy
```

It has its own desktop venv (`.venv/`, gitignored) with `pygame-ce` + `numpy`.
Recreate it if missing: `python3 -m venv .venv && .venv/bin/pip install pygame-ce numpy`.

Run the desktop build (machine has X display `:0`):

```bash
cd /home/trex/claude/coder/games/bunny_feeding_frenzy
DISPLAY=:0 .venv/bin/python main.py        # mouse aims, click throws, F11 fullscreen, Esc quits
```

Headless smoke test (no display): prefix with
`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`.

**Launcher scripts** in `~/claude/` re-open Claude Code in a project (continue
last session by default, `-n`/`--new` for fresh):
`bunny_start.sh`, `talker_start.sh`, `leno_start.sh`, and the generic
`claude_start.sh <project>`.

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
source ~/bff-venv/bin/activate          # MUST source (sets VIRTUAL_ENV) — see Fix 0
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64   # JDK 17, NOT 21 — see Fix 0
export PATH="$JAVA_HOME/bin:$PATH"
cd ~/bff/android
buildozer -v android debug              # installable APK for crash testing (no keystore)
./build_aab.sh                          # OR: signed release AAB (prompts for keystore pw)
```

- Debug output: `android/bin/bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-debug.apk`
- Release output: `android/bin/bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-release.aab`

---

## 4. Critical one-time fixes after first build on a new machine

> Full detail + rationale for all of these is in `android/BUILD_HANDOFF.md`.
> A clean debug build on a fresh Ubuntu 24.04 box (2026-06-20) hit Fix 0 then
> Fix A, in that order; after each, just re-run the build (buildozer resumes —
> it does NOT redo the SDK/NDK/hostpython3 work).

### Fix 0 — environment gotchas on a fresh Linux box

- **JDK 17, not 21.** OpenJDK 21 breaks buildozer's Gradle. `apt install
  openjdk-17-jdk`, then `export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`.
- **`source` the venv** (don't call `~/bff-venv/bin/buildozer` directly) — else
  buildozer can't find `cython` and runs `pip install --user` (fails in a venv).
- **Accept SDK licenses** or build-tools is skipped → "Aidl not found":
  ```bash
  SDK=~/.buildozer/android/platform/android-sdk
  yes | "$SDK/tools/bin/sdkmanager" --sdk_root="$SDK" --licenses
  ```

### Fix A — pip 23.2.1 in ensurepip is broken

Build fails at `pythonforandroid.toolchain create` with `ImportError: cannot
import name 'RequirementInformation'`. The host pip is broken too, so download
the replacement with the WORKING `bff-venv` pip:

```bash
HP=$(find ~/bff/android/.buildozer -path "*/hostpython3/*/native-build/root/usr/local" -type d | head -1)
rm -rf /tmp/pipwhl
~/bff-venv/bin/pip download "pip>=24" -d /tmp/pipwhl --no-deps -q
cp /tmp/pipwhl/pip-*.whl "$HP/lib/python3.11/ensurepip/_bundled/"
rm "$HP"/lib/python3.11/ensurepip/_bundled/pip-23.2.1*.whl
sed -i 's/_PIP_VERSION = "23.2.1"/_PIP_VERSION = "26.1.2"/' "$HP/lib/python3.11/ensurepip/__init__.py"
rm -rf ~/bff/android/.buildozer/android/platform/build-*/build/venv   # recreate with good pip
```

Only needed once per hostpython3 build (i.e. after `buildozer android clean`
or a fresh machine).

### Fix B — dist project.properties must match android.api (after first dist build)

buildozer preserves the dist's `project.properties` across builds, so when you
**bump `android.api`** (e.g. 35 → 36) also update this file, or the dist keeps
compiling against the old target:

```bash
echo "target=android-36" > \
  ~/bff/android/.buildozer/android/platform/build-arm64-v8a_armeabi-v7a/dists/bunnyfeedingfrenzy/project.properties
```

Also make sure the SDK platform is installed + licensed:
`sdkmanager "platforms;android-36"` and `yes | sdkmanager --licenses`.

### Fix C — pygame-ce + `-mavx2` (the on-device launch crash)

Already baked into `android/local_recipes/pygame/__init__.py`; listed here so a
fresh machine knows why the recipe looks the way it does:
- The recipe builds **pygame-ce 2.4.1** (PyPI sdist), not upstream pygame 2.1.x.
  Upstream's Android Setup omits the `simd_*_avx2.c` sources that define
  `pg_has_avx2`, so `surface.so` fails to `dlopen` on ARM and the app dies on
  launch.
- It sets `MAC_ARCH=arm64` in `get_recipe_env` so pygame-ce's setup.py does NOT
  add the x86-only `-mavx2` flag (it keys off the build host's arch, not the
  target → `clang: unsupported option '-mavx2' for aarch64` otherwise).
- To rebuild just pygame after a recipe change (no full clean): `rm -rf` the
  per-build `build/other_builds/pygame`, `build/python-installs/*/*/pygame`, and
  `dists/bunnyfeedingfrenzy`, then re-run the build.

See `android/BUILD_HANDOFF.md` for the full explanation of all build fixes.

---

## 5. ADB install + on-device verification (crash RESOLVED)

The launch crash is fixed (see §2 / Fix C). This is the verified procedure to
install a debug APK and confirm it runs.  USB worked fine on this Linux box
(plug in, accept the "Allow USB debugging?" prompt on the phone):

```bash
PKG=com.tssfaa.bunnyfeedingfrenzy
APK=~/bff/android/bin/bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-debug.apk
adb devices                                   # phone shows as `device`

# A debug-signed APK can't overwrite the Play (release-signed) install:
#   INSTALL_FAILED_UPDATE_INCOMPATIBLE -> uninstall first, then install.
adb uninstall "$PKG" 2>/dev/null
adb install "$APK"

adb logcat -c
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1   # launch
adb logcat -d > ~/run.log                     # dump; python stdout is tag `python`
adb exec-out screencap -p > ~/shot.png        # visual proof it rendered

# Wireless ADB alternative (Settings -> Developer options -> Wireless debugging):
#   adb pair <ip>:<pair-port>   (enter 6-digit code) ; adb connect <ip>:<connect-port>
```

Gotchas:
- **Keep the screen awake.** SDL pauses the app when the screen locks, which
  stalls Python output mid-startup (looks like a hang; it isn't).
- First launch unpacks the whole `_python_bundle` (numpy + pygame) to private
  storage — takes a few seconds before `main.py` runs.
- The pygame text banner isn't routed to logcat in this p4a config; a screenshot
  of the title/GAME-OVER screen is the real proof (rendering needs
  display/surface/font/image/draw all working).

If a future build crashes again, look for: `cannot locate symbol` (recipe/link
issue), `signal 11 (SIGSEGV)`, `signal 6 (SIGABRT)`, or Python `Traceback` lines
under the `python` tag.

---

## 6. Play Store status

- Package: `com.tssfaa.bunnyfeedingfrenzy`
- Keystore alias: `bffupload`; keystore at `~/bff/android/bff-upload.keystore`
  (NOT in repo — transferred from the WSL box)
- Spec now: versionCode **8** / **API 36** (target Android 16), staged for the
  *next* upload.  Google Play requires new apps & updates to target API 36 from
  **2026-08-31**.  History: v4 (crashing, on the internal track); v5
  (built-never-uploaded, API 35); v6 (built & verified 2026-06-22, API 35,
  installed for testing); **v7** (built & verified 2026-07-25, API 36) — *the AAB
  to upload now*.
- **v7 signed AAB** (2026-07-25): `~/bff/android/bin/bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-release.aab`,
  `jar verified`, CN=Michael Kadie / TSSFAA.COM, versionCode 7 / targetSdk 36.
- Build with `~/bff/android/build_aab.sh` (incremental; honours `P4A_RELEASE_*`
  env vars or prompts for the keystore pw — run in a real terminal for the prompt).
  The `android-36` platform is installed + licensed and the dist `project.properties`
  is set to `target=android-36`.  **Note:** the spec is now versionCode **8**, so a
  fresh `build_aab.sh` run would produce v8 — only re-run it after v7 is uploaded.
- Next milestone: **upload v7** → test on device → closed test (12 testers ×
  14 days) → apply for production.  **Bump `android.numeric_version` for every upload
  (already at 8 for the round after v7).**
- To check an AAB without the keystore pw: `jarsigner -verify <aab>` (signature),
  and `find .buildozer -path '*dists/bunnyfeedingfrenzy*' -name AndroidManifest.xml`
  → `grep versionCode` (confirms the code that shipped).

---

## 7. Build script notes

- `android/build_aab.sh` — signed release build.  Pins JAVA_HOME to JDK 17,
  reuses `~/bff-venv`, and takes the keystore passwords either at the hidden
  prompt (run in a **real terminal**, not Claude's `!` — no TTY there) OR via
  env vars `P4A_RELEASE_KEYSTORE_PASSWD` / `P4A_RELEASE_KEYALIAS_PASSWD`.
  Output: `~/bff/android/bin/*-release.aab`.  Verify: `jarsigner -verify <aab>`.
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
| `main.py` | Entry point / game loop; `_step()` (one frame) shared by the desktop loop and the iOS `_ios_tick` callback; sets `BFF_DATA_DIR` per platform |
| `backend.py` | Display, input, audio, timing (pygame); `set_pointer()`, `set_text_input()` (soft keyboard), touch tap-to-throw, SFX mic-suppress, `open_url()`/`open_help_file()` (Android in-app help WebView); ignores mouse events on touch platforms (Android **+ iOS**, `self._touch`); sound falls back to silent if numpy is absent |
| `game.py` (input) | `_nearest()` / `_tap()` menu hit-testing; `_open_help()`; HELP buttons (title + pause) |
| `input_schemes.py` | Fire modes: tap, button, dwell, voice (sounddevice/audiostream), autofire |
| `aim_schemes.py` | Aiming behind the Backend seam: mouse/touch, tilt (accel; landscape axes, smoothing, invert) |
| `config_basic.py` | Caregiver-facing knobs (mode, fire, difficulty, a11y) |
| `config.py` | Advanced tuning + difficulty presets + settings persistence; `platform_name()` + `unsupported_modes()` (touch-only enforcement on iOS) |
| `pixelart.py` | All sprites drawn procedurally (no image files) |
| `entities.py` | Bunny state machine, Carrot, Bush |
| `game.py` | Rules, screens, power-ups, scoring, credits |
| `highscores.py` | Per-(difficulty, mode) high-score tables |
| `sponsors.py` | Reads `Sponsors.txt` for credits/marquee |

### Accessibility notes

- Internal resolution 320×240 (or 640×480 at `RES_SCALE=2`), letterboxed to fill screen
- Touch: a **tap throws** a carrot at the touched point (no drag/lift), independent
  of FIRE_MODE; menu taps use nearest-button/`_tap` hit-testing
- `FIRE_MODE` in `config_basic.py` or Settings screen:
  `click`, `button`, `dwell`, `voice`, `continuous`
- `ASSISTIVE_MODE = True` — slower, easier, wider hit radius
- Audio is mono (matches T-Rex Talker Stim hardware)

### Android-specific behaviour

- `plyer` (+ the `android` module) provides the accelerometer for tilt-aim mode
- `sounddevice` not available on Android — voice "Pew" uses `audiostream` instead
- In-app help renders in a WebView via `pyjnius` (no browser can read app-private files)
- `source.dir = ..` — buildozer packages the parent directory
- Requirements: `python3==3.11.5, hostpython3==3.11.5, pygame, numpy, plyer, audiostream, android`
- Local recipe at `android/local_recipes/pygame/` builds **pygame-ce 2.4.1** (fixes
  the `pg_has_avx2` launch crash) with `MAC_ARCH=arm64` (suppresses `-mavx2`) and
  `SETUPTOOLS_USE_DISTUTILS=stdlib`

---

## 9. iOS build (touch-only first release — pygame-ios)

### ✅ SHIPPED IN 1.0(3) — 2026-08-15 (credits + rain rarity)

Build **1.0 (3)** uploaded from the Tahoe Mac, VALID, submitted for external Beta
Review (WAITING_FOR_REVIEW); internal testers get it automatically. Includes the
credits cleanup (+ 'FOR BEING AMAZING: Angel, Nova, Aryana') and the make-it-rain
rarity change. App Store screenshots generated: `screenshots/appstore/` (iPhone
6.5" 2688x1242, iPad 13" 2732x2048; regenerate via `screenshots/make_appstore_shots.py`).
Gotcha fixed: a stray `aws/` (AWS CLI installer) in the project got packaged as
Linux-ELF frameworks -> upload rejected; now excluded in build_ios.sh + gitignored.

<details><summary>(historical) pre-1.0(3) pending list</summary>

### ⚠️ PENDING FOR NEXT BUILD (committed to `ios-prep`, NOT in shipped 1.0(2))

These are in the repo but not in the TestFlight build yet. They ship in the next
iOS build (**1.0 (3)**) and the next Android build — the next `build_ios.sh` run
picks them up automatically (remember to bump the build number). As of 2026-08-15:
1. **Credits cleaned + personal thank-you** — removed the fake sponsor names;
   CREDITS empty-state now reads *"Thank-yous to our supporters are coming with
   the next update."*, and always shows a **"FOR BEING AMAZING — Angel, Nova,
   Aryana"** block (`Sponsors.txt`, `sponsors.py`; commits `8b3e5f3` + credits
   thank-you). Add real tiers to `Sponsors.txt` to list supporters.
2. **Make-it-rain gets rarer as levels climb** — while actively raining
   (`rain_timer > 0`), a rolled make-it-rain (BLUE) bunny stays blue only if
   `roll==100` or `roll > level`, else becomes the GOLD multiplier bunny (rain
   ~100% at lvl 1 → ~1% floor at lvl 100+). Doesn't touch the cloud-charged
   (`rain_ready`→gold) case or normal blue spawns. (`game.py:_roll_color`;
   commits `f977396` / `93f39e3` / `7d72cfb`).

</details>

### ☀️ MORNING SUMMARY — overnight run 2026-08-10 (🚀 SHIPPED TO TESTFLIGHT)

**Bunny Feeding Frenzy is BUILT, SIGNED, and UPLOADED to App Store Connect /
TestFlight** — fully autonomous. `xcodebuild` reported "Upload succeeded / EXPORT
SUCCEEDED"; app **"Bunny Feeding Frenzy" (ASC id 6799762826)**, build **1.0 (1)**.
When you read this it should be finished *Processing* in App Store Connect →
TestFlight (ingest takes a few min–1 hr).

Along the way: the pygame game builds and **runs** on the iOS 26.5 simulator
(title screen renders — bunny, CLICK TO START, menus, "Giving everyone a voice",
600+ frames, no errors). pygame-ios validated under Xcode 26.

**What got done (all on the AWS Mac, driven over `ssh awsmac`):**
- Xcode **26.6** activated; iOS **26.5** SDK + the 8.5 GB platform runtime installed.
- pygame-ios generated the Xcode project; it **bundles pygame + numpy** for iOS
  (so sound works too — no numpy wheel needed).
- Configured: bundle id **com.kadie.bunnyfeedingfrenzy**, Universal (1,2), iOS 15,
  landscape-only, v1.0, `ITSAppUsesNonExemptEncryption=false`, 1024² no-alpha icon.
- **Simulator build + run: SUCCESS.** Device (arm64) Release build: **SUCCESS**.
  Unsigned archive packages the `.app` with correct id/version/name.

**Two code fixes (committed, platform-guarded, desktop/Android unchanged):**
- `7edb269` — `main.py`: insert the module's own dir on `sys.path` (pygame-ios
  runs us as `app/<pkg>/__main__.py`, so `from backend import …` failed with
  ModuleNotFoundError).
- `16b6aa6` — `backend.py` + `main.py`: **font fallback**. `pygame.font.SysFont`
  shells out to fontconfig via `subprocess`, which iOS forbids → every text render
  threw → black screen. Now falls back to `pygame.font.Font(None,size)` (bundled).

**Signing (the hard part — now solved & scripted):** used the ASC API key
(`.p8` KJ3CY7HWBX / issuer b5ca160b… / team **G2LH9HFSJ4**). Automatic signing
failed headlessly (no devices for a dev profile, no default keychain), so we do
**manual distribution signing**: create a build keychain + an iOS Distribution
cert + an **App Store** provisioning profile via the API, import the full cert
chain (leaf → WWDR CA G3 → Apple Root CA) so codesign can build the chain, open
the key ACL (`set-key-partition-list apple-tool:,apple:`), archive manual, export
+ upload. Also had to **strip build junk** from `app_packages` (the template
bundles `.a`/`.o`/meson `.p` dirs → App Store "Invalid bundle structure"). All of
this is captured in **`ios/sign_and_upload.sh`** + **`ios/mk_signing.py`**.

**REMAINING (user, in App Store Connect — a few min):**
1. TestFlight → wait for build **1.0 (1)** to finish Processing.
2. Fill **Test Information** (what to test) + confirm the **App Privacy** answers.
   Export compliance is pre-answered (`ITSAppUsesNonExemptEncryption=false`).
3. Add testers: your Apple ID / daughters' Apple IDs to **Internal Testing**
   (instant once processed). External testers need a quick beta review.
4. **Gameplay/touch not yet exercised** (simctl can't tap) — first real
   play-test happens here on device. Watch for `~/Documents/bff_error.log`
   (our crash wrapper) if anything misbehaves.

**For the NEXT build (v-next):** bump `CFBundleVersion` (Build number — ASC
rejects duplicates), then on the Mac: `cd ~/bff/ios && ./build_ios.sh &&
./configure_xcode.sh`, then `BFF_ASC_KEY_ID=… BFF_ASC_ISSUER_ID=… BFF_ASC_TEAM_ID=…
./sign_and_upload.sh`.

### 🔄 REBUILD ON A FRESH MAC (Mac torn down to stop billing)

**Nothing important is lost by teardown.** The shipped app, TestFlight
groups/testers, uploaded builds, bundle ID, and App Store certs all live in
**App Store Connect (cloud)**. The build kit + all code fixes are in this repo.
The ONE irreplaceable local secret is the **ASC API key**
`ios/AuthKey_KJ3CY7HWBX.p8` (gitignored, on THIS Linux box) — guard it; if lost,
make a new key in ASC → Users and Access → Integrations. (The build keychain +
distribution cert on the Mac ARE lost, but `sign_and_upload.sh`/`mk_signing.py`
recreate them — mk_signing.py now auto-revokes the stale dist cert first, so
rebuilds never hit Apple's cert cap.)

**Fixed IDs:** app **6799762826** · bundle `com.kadie.bunnyfeedingfrenzy` · team
**G2LH9HFSJ4** · ASC key **KJ3CY7HWBX** / issuer
**b5ca160b-9f6e-47be-b908-c8fae1b77a1d**. **Last shipped build number = 3** →
next build = **4**. AWS acct 879807128113, dedicated host `h-0ed56f53d1597e756`,
key pair `bff-mac`.

**⚡ GO STRAIGHT TO THE LATEST macOS.** The current Xcode requires the latest
macOS (macOS 26 Tahoe; the macOS-15 box couldn't install Xcode 26.6, forcing a
reprovision). `ios/aws_provision.sh` auto-picks the newest macOS AMI, so this
won't recur.

**Steps to cut a new build later (mostly scripted):**
1. **Provision (latest macOS, one command, from Linux):** ensure a mac2 host is
   allocated + available, then `./ios/aws_provision.sh`. It finds the newest
   macOS arm64 AMI, launches it onto the host, waits for boot, and repoints
   `awsmac` in `~/.ssh/config`. Verify: `ssh awsmac 'sw_vers && uname -m'`.
2. **Set up the Mac:** `eval "$(/opt/homebrew/bin/brew shellenv)"; brew install
   tmux python@3.13`; install the **xcodes prebuilt binary** (brew formula fails
   on CLT-only — curl the release zip → `/opt/homebrew/bin/xcodes`). Then USER
   runs `xcodes install --latest` (Apple ID + 2FA). After: `sudo xcodebuild
   -license accept` / `sudo xcode-select -s /Applications/Xcode*.app/Contents/Developer`
   / `sudo xcodebuild -runFirstLaunch`; then `xcodebuild -downloadPlatform iOS`.
3. **Code + tools onto the Mac** (repo is PRIVATE → rsync from Linux, lean —
   exclude android/docs/aws): `rsync -az --exclude .git --exclude .venv
   --exclude __pycache__ --exclude android --exclude docs --exclude 'ios/stage'
   --exclude '*.pem' --exclude ios-danger.sh ./ awsmac:~/bff/` ; then on the Mac
   `/opt/homebrew/bin/python3.13 -m venv ~/pgvenv && ~/pgvenv/bin/pip install
   pygame-ios pyjwt cryptography requests`; copy `.p8` →
   `~/.appstoreconnect/private_keys/`.
4. **Build + configure** (bump build number): `cd ~/bff/ios &&
   PATH="$HOME/pgvenv/bin:$PATH" ./build_ios.sh && BFF_BUILD_NUMBER=4 ./configure_xcode.sh`.
5. **Sign + upload (one command):** `cd ~/bff/ios && BFF_ASC_KEY_ID=KJ3CY7HWBX
   BFF_ASC_ISSUER_ID=b5ca160b-9f6e-47be-b908-c8fae1b77a1d
   BFF_ASC_TEAM_ID=G2LH9HFSJ4 ./sign_and_upload.sh`. (Recreates keychain + dist
   cert + App Store profile via the API, trusts the Apple root so codesign works
   headless, archives, uploads. Keychain pass `bff-build-2026`.)
6. **TestFlight** (submit for review / manage testers) — from THIS Linux box via
   the ASC API key; no Mac needed (see below).

**App Store screenshots:** 12 real emulator captures in `screenshots/appstore/`
(iPhone 6.5in 2778x1284 + iPad 13in 2752x2064; scenes title/field/throw/happy/
end/help). Regenerate via the `BFF_SHOT=<scene>` sim capture flow (see
`shots.py`). Two minor touch-text items deferred: game-over "CLICK TO PLAY AGAIN"
+ help "Click / puff for more" still say "click" (title already fixed to "TAP").

### TestFlight setup (2026-08-10)

- **App:** Bunny Feeding Frenzy · ASC app id **6799762826** · bundle
  `com.kadie.bunnyfeedingfrenzy` · team **G2LH9HFSJ4**.
- **Builds uploaded:** 1.0 (1); **1.0 (2)** adds the Bluetooth purpose string
  (fixes ITMS-90683). Current = build **2**.
- **Internal group "FriendsAndFamily":** trex@tssfaa.com (account holder),
  chrisjensen996@gmail.com (Chris), lovett7646@gmail.com (Danielle — accepted her
  user invite). Internal testers get ALL builds automatically, install instantly
  (no review) — pick 1.0 (2) in the TestFlight app.
- **External group "Friends & Family (External)":** testers
  **chrisjensen996@gmail.com**, **lovett7646@gmail.com** (Danielle Lovett),
  **metalmaster2000@yahoo.com** (Paul Lee), **nova.b.mai@gmail.com** (Nova Mai)
  [+ docu_pro_solutions@icloud.com, added outside this flow]. Build 2 submitted for **Beta App
  Review** — **as of 2026-08-10 still `WAITING_FOR_REVIEW`** (first external
  review takes hours–~48h). After Apple approves, these testers get an email
  invite; then NEW external testers install immediately (no re-review), and new
  *builds* need only a quick re-review. Beta review contact + "what to test" set.
- **Marketing-user invites** (to enable INTERNAL testing): **Danielle Lovett —
  ACCEPTED**, now an account user and added to internal. **Paul Lee
  (metalmaster2000@yahoo.com) — PENDING** (expires 2026-08-13) and **Nova Mai
  (nova.b.mai@gmail.com) — PENDING** (expires 2026-08-14); add each to internal
  once they accept. (A separate pending invite,
  docu_pro_solutions@icloud.com, was created outside this flow.)

#### ⏭ TestFlight pending / resume actions
1. **Check review:** `GET /v1/builds?filter[app]=6799762826` then per build
   `GET /v1/builds/{id}/betaAppReviewSubmission` → `betaReviewState`
   (WAITING_FOR_REVIEW → IN_REVIEW → APPROVED). When APPROVED, external invites
   auto-send.
2. **After Danielle/Paul accept their user invites** (check `GET /v1/users`):
   add each to internal → `POST /v1/betaGroups/{internalId}/relationships/betaTesters`
   with their `betaTesters` id. (Direct add before acceptance returns 409
   STATE_ERROR.)
3. **Add future testers** (external, instant): `POST /v1/betaTesters` with
   betaGroups=[external group id]. All doable FROM LINUX (no Mac).

**Manage TestFlight FROM THIS LINUX BOX** (no Mac needed) — the ASC API key does
it all:
- Key: `ios/AuthKey_KJ3CY7HWBX.p8` (gitignored). Key ID `KJ3CY7HWBX`, Issuer
  `b5ca160b-9f6e-47be-b908-c8fae1b77a1d`. `.venv` has pyjwt+cryptography+requests.
- **Add a tester:** `POST https://api.appstoreconnect.apple.com/v1/betaTesters`
  with attributes {firstName,lastName,email} + relationship betaGroups=[external
  group id] (resolve via `GET /v1/betaGroups?filter[app]=6799762826`). Returns 201.
- Check build/review state: `GET /v1/builds?filter[app]=6799762826` and
  `GET /v1/builds/{id}/betaAppReviewSubmission`.
- The Mac (`ssh awsmac`) is only needed to BUILD/sign a new binary, not for
  tester/review management. A reboot keeps the same IP; the build keychain
  re-locks (unlock with `bff-build-2026`) but the dist cert/profile persist.

**Reproducible build:** on the Mac, `cd ~/bff/ios && ./build_ios.sh &&
./configure_xcode.sh` regenerates + configures the project from the committed repo
(the code fixes are in the repo, so no manual patching). Working project currently
lives at `~/bff/ios/stage/pygame-ios-template/`.

**Notes / minor follow-ups:** touch + gameplay not yet exercised (simctl can't
inject taps — verify on-device via TestFlight); Xcode logs "add
UIApplicationSupportsIndirectInputEvents for mouse support" (harmless for touch);
`std-nslog` (stdout→console) crashed to install and was removed — used file-based
`~/Documents/bff_diag.log` / `bff_error.log` (our crash wrapper) for debugging.

---

Status **2026-08-10**: code prep done + build kit written (branch **`ios-prep`**,
**PR #1**, not merged). Build runs on an **AWS EC2 Mac**, driven over SSH from
this Linux box. Full walkthrough: **`ios/README_BUILD.md`** (now fully AWS — 11
phases, matches the LIVE STATE below).

### LIVE AWS state — ⛔ TORN DOWN 2026-08-16 (no Mac running; billing stopped)

Instance `i-048c666799c3b4f0c` terminated and dedicated host `h-0ed56f53d1597e756` **RELEASED** 2026-08-16 — **billing stopped**. To build
again: allocate a mac2 host (AWS console or CLI), then **`./ios/aws_provision.sh`**
(latest macOS, auto-repoints `ssh awsmac`), then the pipeline in "REBUILD ON A
FRESH MAC" above. Build 1.0(3) is live on TestFlight; screenshots done; next build = 4.

<details><summary>(historical) last running-box details</summary>

### LIVE AWS state (resume here — updated 2026-08-15; relaunched via AWS CLI)
- **Box is UP (FRESH/bare) & verified macOS:** `mac2.metal` (M1), **macOS 26.6 (Tahoe)**,
  **arm64**, user **`ec2-user`**. Dedicated Host **`h-0ed56f53d1597e756`**,
  instance **`i-048c666799c3b4f0c`**, **us-east-1 / us-east-1b**. (Prior host
  h-09811… was released on teardown; this is a new host + instance.)
- **Connect:** `ssh awsmac` (config repointed). HostName
  `ec2-34-201-46-78.compute-1.amazonaws.com` / IP `34.201.46.78` (**changes on
  stop/start**). SG `sg-015599bf05935fafd` allows SSH from the Linux box IP
  (172.58.210.166/32) — re-authorize if the Linux IP changes.
- **AWS CLI now configured on the Linux box** (account 879807128113, user
  `trex_linux_full_access` + AmazonEC2FullAccess) — provision/terminate via
  `aws ec2` from here. **Provision recipe used:** `run-instances --instance-type
  mac2.metal --image-id <latest amzn-ec2-macos-15.x-arm64> --key-name bff-mac
  --subnet-id subnet-047c115845aec115c --security-group-ids sg-015599bf05935fafd
  --placement HostId=h-0ed56f53d1597e756,Tenancy=host --block-device-mappings
  200GiB gp3 on /dev/sda1`; wait `instance-status-ok`.
- **Key:** `ios/bff-mac.pem` (chmod 400, gitignored). Key pair `bff-mac` persists
  in AWS across teardowns.
- **Billing:** per-HOST (~$0.65/hr) — stop won't help; **release host
  `h-0ed56f53d1597e756`** to end (terminate instance → ~1hr scrub → release host).
- **FRESH box — nothing installed yet.** Follow "🔄 REBUILD ON A FRESH MAC" above:
  brew tmux+python@3.13, xcodes prebuilt binary, **Xcode 26 (user Apple ID+2FA)**,
  `-downloadPlatform iOS`, then build_ios.sh + `BFF_BUILD_NUMBER=3` configure_xcode.sh
  + sign_and_upload.sh. Reprovisioned to macOS 26 (Tahoe) 2026-08-15 because latest Xcode 26.6 now requires macOS 26.2 (the 15.7.8 box couldn't install it). AMI ami-00581768de76ab4d1.

</details>

### ✅ OVERNIGHT AUTONOMOUS PLAN — COMPLETED 2026-08-10 (historical; DO NOT re-run)

> **This plan is DONE.** The build was shipped to TestFlight (builds 1.0(1) +
> 1.0(2)) — see the **MORNING SUMMARY** and **TestFlight setup** sections above.
> If a launcher (`ios-danger.sh`) re-fires the "build end to end" prompt, DO NOT
> re-run steps 1–6 (Xcode is installed, icon generated, app built/signed/
> uploaded). The only live work is TestFlight state: check Beta App Review, and
> add testers who've accepted their user invites to the internal group — all
> from Linux via the ASC API key. Rebuild ONLY if app code actually changed
> (then bump CFBundleVersion). Original plan kept below for history.

Goal: drive the **pygame-ios** build as far toward a **TestFlight upload** as
possible without the user. Commit progress to `ios-prep` as you go.

**Depends on the user having, before sleeping:**
- **Xcode 26 installing** in tmux session `xcode` on `awsmac` (they enter Apple
  ID + 2FA once; then it runs unattended for hours).
- **`.p8` API key** copied to `~/.appstoreconnect/private_keys/AuthKey_*.p8` on
  the Mac, and **Key ID / Issuer ID / Team ID** provided (identifiers, not secret
  — user pastes them on resume; fill here: KEY_ID=`____` ISSUER=`____` TEAM=`____`).
- Instance **left RUNNING** (don't stop it — stopping changes the public DNS and
  doesn't save money since billing is per-host).

**Autonomous task order:**
1. Poll until Xcode is ready: `ssh awsmac 'ls -d /Applications/Xcode*.app 2>/dev/null && xcodebuild -version'`.
   When present: `sudo xcodebuild -license accept`;
   `sudo xcode-select -s /Applications/Xcode*.app/Contents/Developer`;
   `xcodebuild -runFirstLaunch`; verify **26.x** + `xcodebuild -showsdks | grep iphoneos` (**iOS 26 SDK**).
2. Generate a **1024² no-alpha icon** from `pixelart.TITLE_BUNNY` (happy bunny +
   carrot) on the Linux box; verify `sips -g hasAlpha`=no; rsync to the Mac.
3. On the Mac: `git clone https://github.com/mkadie/bunnyfeedingfrenzy.git ~/bff && cd ~/bff && git checkout ios-prep`;
   `python3.13 -m pip install pygame-ios`; `cd ios && ./build_ios.sh`.
4. Configure the generated project (bundle id `com.kadie.bunnyfeedingfrenzy`,
   scheme `BunnyFeedingFrenzy`, family `1,2`, iOS 15, landscape, `ENABLE_BITCODE=NO`,
   `STRIP_*=NO`, `ITSAppUsesNonExemptEncryption=false`, add icon) via PlistBuddy /
   pbxproj / `xcodebuild` build settings.
5. `xcodebuild build` for a device destination — **ITERATE on errors** (pygame-ios
   under Xcode 26 is unverified; this is the main debugging task). Log findings in §9.
6. Archive + export/upload with the API key (Phase 9) → TestFlight.
7. Leave a **morning summary** at the top of §9: what built, what uploaded, blockers.

**GUARDRAILS (dangerous mode):**
- **NEVER terminate the instance or release the host** — leave it running.
- Cannot do Apple ID / 2FA / AWS console / App Store Connect **web** actions — if
  blocked on one, document it here and move to other tasks.
- Keep long jobs in **tmux**/background; commit often; **`.p8` is secret** (gitignored).
- TestFlight upload of the user's OWN app to their OWN account is the authorized goal.

### Fixed facts (do not re-derive) + hard rules
- **iOS Bundle ID `com.kadie.bunnyfeedingfrenzy`** (≠ Android's `com.tssfaa.…` —
  independent), Xcode project/scheme **`BunnyFeedingFrenzy`**.
- Apple Developer = **Individual**, active/paid; App Store Connect fully set up
  (record, agreements, App Privacy = no data collected, age rating, EU trader).
  An **App Store Connect API key** (`.p8` + Key ID + Issuer ID) exists → CLI
  signing/upload via `xcodebuild -authenticationKey*`.
- **Universal** (iPhone + iPad, family `1,2`), **min iOS 15**. Test device: iPad
  Air 3 + daughters' iPhones via TestFlight.
- **Hard rules:** never FileVault the Mac; long jobs in **tmux** (SSH drops);
  **user enters all credentials** (Apple ID / 2FA / AWS console / ASC); v1.0
  requests **no camera/mic/motion**. **To stop AWS billing:** terminate instance
  → ~1hr scrub → **release the host** (remind user before any terminate/release).

> Note: an earlier handoff called this "a Kivy game" and pointed at kivy-ios —
> **wrong, it's pygame** (see below). We took its infrastructure, not its engine.

### Toolchain decision (important)
The Android build uses python-for-android, which ships a **pygame recipe**. Its
iOS counterpart **kivy-ios has NO pygame recipe** (it's for Kivy/SDL2, not
pygame) — so the buildozer flow does **not** carry over. We package the pygame
game with the **[pygame-ios](https://github.com/seekerluke/pygame-ios)** wrapper
(SDL2 / Python-3.13 iOS XCFramework, the BeeWare Apple-Python tech).

> ⚠️ **Spike-first.** pygame-ios is community software; the author says it's "not
> production ready" and **App Store builds are untested**. Plan: run it on the
> Mac, then **validate a TestFlight/App Store upload EARLY** (the risk step). If
> that's blocked, fall back to a **Kivy backend on kivy-ios** — the game's
> `Backend` abstraction is already the seam for that.

### First release is TOUCH-ONLY (product decision)
Tilt and voice are deferred (they also need iOS backends: CoreMotion via pyobjus;
a mic source). They're disabled in-app and can be re-enabled later by dropping
entries from `config.unsupported_modes()`. **Bonus:** touch-only ⇒ **no mic/motion
permissions** ⇒ simpler App Store privacy review.

### What the prep changed (all platform-guarded; desktop & Android unchanged)
- **`config.py`** — `platform_name()` (`android`/`ios`/`desktop`) +
  `unsupported_modes()` (returns `{tilt, voice}` on iOS). Saved settings coerce
  to `touch`/`click` on load; `set_mode`/`set_fire_mode` refuse unsupported modes.
- **`backend.py`** — the Android synthesized-mouse-event filter now also covers
  iOS via **`self._touch`** (`= _android or sys.platform == "ios"`), so the
  stray-(0,0)/tap-misroute bug can't recur. **Sound degrades to silence** if
  numpy is absent (was an unconditional `import numpy` → crash) so the first iOS
  build can skip the numpy iOS wheel.
- **`game.py`** — Settings screen greys **TILT/VOICE** (inert, "coming soon"
  header note); taps on them are absorbed (`_config_buttons` uses no-ops),
  `_rect_button` gained an `enabled=` param.
- **`main.py`** — `BFF_DATA_DIR` → `~/Documents` on iOS (writable saves); a
  module-scope **`_ios_tick`** runs one frame per call (pygame-ios drives it via
  the native SDL animation callback — a blocking loop hangs iOS); the desktop
  `main()` is guarded off on iOS. `_step()` is the shared per-frame function.
  Also a **crash-visibility wrapper**: any exception (setup or per-frame) writes
  `~/Documents/bff_error.log` and paints the traceback on screen (a TestFlight
  tester can screenshot it) instead of crashing to springboard.

### Build kit (in `ios/`, run on the Mac)
- **`ios/build_ios.sh`** — stages a **clean copy** (all `*.py` + the
  `screenshots/*.png` the in-game HELP screen needs — Android excludes those
  because it uses the WebView help; iOS uses the picture-help), then runs
  `pygame_ios . main.py 2.5.6`. Output Xcode project lands in `ios/stage/`
  (gitignored).
- **`ios/README_BUILD.md`** — the full SSH-first walkthrough (Phases: SSH key →
  Scaleway → Xcode → pygame-ios → generate/configure → icon → API-key archive &
  upload → TestFlight). Key Xcode settings: bundle id
  **`com.kadie.bunnyfeedingfrenzy`**, project **BunnyFeedingFrenzy**, **Universal
  (1,2)**, **iOS 15**, landscape-only, `ENABLE_BITCODE=NO`, `STRIP_*=NO`,
  `ITSAppUsesNonExemptEncryption=false`, **no** cam/mic/motion keys, 1024² icon
  **with no alpha**. Ends with a spike checklist (Simulator → device → Archive →
  **App Store Connect upload** ← the untested risk → TestFlight).

### Version note
iOS pins **pygame-ce 2.5.6** (newest the pygame-ios template supports today);
desktop runs 2.5.7 and Android builds 2.4.1 — each platform is independent, no
downgrade. Bump the version in `build_ios.sh` when the
[template list](https://github.com/seekerluke/pygame-ios-templates/blob/main/patches/pygame-ce.json)
adds a newer one.

### Next steps (resume from LIVE AWS state above)
1. **DONE:** box up (macOS 15.7.7 / arm64); `ssh awsmac` works; installed
   Homebrew 6.0.15, tmux 3.7b, **python@3.13 (3.13.15)**, **xcodes 2.0.3**
   (prebuilt binary — the brew formula failed to compile with only CLT).
2. **USER — install Xcode 26 (interactive; needs Apple ID + 2FA).** In a real
   terminal on this Linux box: `ssh awsmac`, then `tmux new -s xcode`, then
   `xcodes install --latest` (enter Apple ID + 2FA; any Apple ID works). After:
   `sudo xcodebuild -license accept` ·
   `sudo xcode-select -s /Applications/Xcode*.app/Contents/Developer` ·
   `xcodebuild -runFirstLaunch`. Verify `xcodebuild -version` (**26.x**) and
   `xcodebuild -showsdks | grep iphoneos` (**iOS 26 SDK**). ~45 GB, hours — tmux.
3. **Build (pygame-ios — NOT kivy):** put the repo on the Mac (`git clone
   https://github.com/mkadie/bunnyfeedingfrenzy.git ~/bff && cd ~/bff &&
   git checkout ios-prep`), then `python3.13 -m pip install pygame-ios`, then
   `cd ios && ./build_ios.sh` (runs `pygame_ios . main.py 2.5.6`). NO kivy-ios
   `toolchain build` — that step is skipped on this path.
4. **Configure the Xcode project:** bundle id `com.kadie.bunnyfeedingfrenzy`,
   project/scheme `BunnyFeedingFrenzy`, Universal (1,2), iOS 15, landscape-only,
   no-alpha 1024² icon, `ITSAppUsesNonExemptEncryption=false`, no cam/mic/motion,
   `ENABLE_BITCODE=NO`, `STRIP_*=NO`.
5. **Sign + archive + upload EARLY** with the `.p8` API key (`xcodebuild …
   -authenticationKeyPath/-authenticationKeyID/-authenticationKeyIssuerID`) — this
   validates the ASC upload, the pygame-ios risk. If blocked → kivy-ios + custom
   pygame recipe, or Kivy backend rewrite.
6. **TestFlight**; merge PR #1 once validated.

---

*R.O.A.R. — Giving everyone a voice. — TSSFAA.com*
