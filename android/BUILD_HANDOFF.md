# Android build handoff (for the WSL Claude Code instance)

You're running natively in **WSL Ubuntu-24.04**, so you can do what the Windows
instance can't: actually run buildozer, see each error, edit the spec, and retry.

## Mission
Produce a **signed Google Play `.aab`** of *Bunny Feeding Frenzy* (a pure-Python
**pygame** game) via **buildozer / python-for-android**, then it'll go to a Play
internal-testing track.

## Where things are
- **Canonical git repo** (source of truth): `/mnt/c/Users/live/OneDrive/assistive/git/games/bunny_feeding_frenzy`
- **Build working copy** (native FS — build HERE, not on `/mnt/c`): `~/bff`
- **buildozer venv**: `~/bff-venv` (`source ~/bff-venv/bin/activate`)
- **SDK/NDK cache** (already downloaded — don't wipe): `~/.buildozer`
- **Build dir / artifacts**: `~/bff/android/.buildozer`, output `~/bff/android/bin/*.aab`
- **Upload keystore**: `~/bff/android/bff-upload.keystore` (env vars
  `P4A_RELEASE_KEYSTORE`, `_KEYSTORE_PASSWD`, `_KEYALIAS`, `_KEYALIAS_PASSWD`).

## Current state — BUILD WORKS *AND RUNS ON DEVICE* ✓
The `buildozer android {debug,release}` pipeline fully succeeds, and the app now
**runs on a Pixel 10 Pro** (boots to the title screen and plays) — the earlier
instant-launch crash is fixed (see fix #2 below: switched to pygame-ce).
For Play upload, `./build_aab.sh` produces the **signed** AAB (reads the keystore
at `~/bff/android/bff-upload.keystore`, prompts for passwords).

### Fixes required (already in repo)
All of these are committed; the spec + local recipe are the source of truth.

1. **`hostpython3` version must be pinned explicitly** — p4a 2026-05 defaults
   `hostpython3` to 3.14.2 and validates it matches `python3`; must add
   `hostpython3==3.11.5` alongside `python3==3.11.5` in `requirements`.

2. **Use pygame-ce 2.4.1, not upstream pygame** — TWO reasons, both in the local
   recipe (`android/local_recipes/pygame/__init__.py`, activated via
   `p4a.local_recipes = ./local_recipes`):
   a. **On-device crash.** Upstream pygame 2.1.x's `Setup.Android.SDL2.in` builds
      the `surface` module without the `simd_*_avx2.c` sources that *define*
      `pg_has_avx2` (surface_fill.c only references it) → on ARM `surface.so`
      fails to `dlopen`: *cannot locate symbol "pg_has_avx2"* → every pygame
      submodule fails → `pygame.display` unavailable → app dies on launch.
      pygame-ce compiles the SIMD sources into surface/transform, so the symbol
      is self-contained.  (Upstream 2.1.0 also had a Python-3.10-only Cython ABI
      problem; pygame-ce 2.4.1's sdist ships Cython-3.0.0 `_sdl2/*.c`, ABI-safe.)
   b. **`-mavx2` cross-compile bug.** pygame-ce's setup.py adds the x86-only
      `-mavx2` to the AVX2 files based on `platform.machine()` — the x86_64 BUILD
      HOST, not the aarch64 target → `clang: unsupported option '-mavx2'`.  Fix:
      set `MAC_ARCH=arm64` in `get_recipe_env()` (trips pygame-ce's existing
      macOS-arm guard, suppressing `-mavx2`; the AVX2 files still compile and
      export `pg_has_avx2` returning 0).
   We pull the **PyPI sdist** (pre-generated `_sdl2/*.c`), not the GitHub archive
   (which ships only `.pyx` and would need a Cython 3 step).

3. **setuptools 82 broke distutils** — pygame's Setup-based `setup.py` relies on
   `CCompiler.dry_run` and module-level `distutils.ccompiler.spawn`, both
   removed in setuptools 80+.  Fix: `SETUPTOOLS_USE_DISTUTILS=stdlib` in the
   local recipe's `get_recipe_env()`.

4. **pip 23.2.1 bundled in Python 3.11.5's `ensurepip` is broken** — has a
   mismatched resolvelib (`ImportError: cannot import name 'RequirementInformation'`).
   It surfaces when p4a creates its build venv with that pip and tries to
   install requirements. Fix once, **after** hostpython3 compiles (the build
   fails at the `pythonforandroid.toolchain create` step):
   ```bash
   # hostpython3 lives UNDER the per-build dir, not ~/.buildozer:
   HP=$(find ~/bff/android/.buildozer -path "*hostpython3*native-build/root/usr/local" -type d | head -1)
   # The host pip is ALSO broken, so download the replacement with a WORKING pip:
   rm -rf /tmp/pipwhl
   ~/bff-venv/bin/pip download "pip>=24" -d /tmp/pipwhl --no-deps -q
   cp /tmp/pipwhl/pip-*.whl "$HP/lib/python3.11/ensurepip/_bundled/"
   rm "$HP"/lib/python3.11/ensurepip/_bundled/pip-23.2.1*.whl
   sed -i 's/_PIP_VERSION = "23.2.1"/_PIP_VERSION = "26.1.2"/' \
       "$HP/lib/python3.11/ensurepip/__init__.py"
   # The broken venv already exists — delete it so p4a recreates it with good pip:
   rm -rf ~/bff/android/.buildozer/android/platform/build-*/build/venv
   ```
   Then re-run `buildozer -v android debug` (or release). Only redo this if
   `buildozer android clean` wipes the hostpython3 build.

5. **Inline `#` comment on `android.numeric_version`** — buildozer passes the
   raw value into `build.gradle` as `versionCode`; Groovy rejects `#`.
   Fixed: the spec now has the comment on a separate line.

## Fresh Linux box — environment gotchas (verified 2026-06-20)

These are NOT in the spec; they're about how you invoke the build. A clean
debug build on a brand-new Ubuntu 24.04 machine took ~40 min after hitting all
three of these in sequence:

A. **Use JDK 17, not 21.** Ubuntu may ship/prefer OpenJDK 21, which breaks
   buildozer's Gradle. `sudo apt install -y openjdk-17-jdk`, then for every
   build shell:
   ```bash
   export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
   export PATH="$JAVA_HOME/bin:$PATH"
   ```

B. **`source` the venv — don't just call its binary.** Running
   `~/bff-venv/bin/buildozer` directly (without activating) makes buildozer
   (1) not find `cython` (it searches `PATH` for the executable) and
   (2) run `pip install --user`, which fails inside a venv
   ("Can not perform a '--user' install"). Fix: `source ~/bff-venv/bin/activate`
   first (sets `VIRTUAL_ENV`, puts the venv `bin` on `PATH`).

C. **Accept the SDK licenses** or the build silently skips `build-tools` and
   dies later with "Aidl not found". The spec has no `android.accept_sdk_license`,
   and buildozer's auto-accept misses the build-tools prompt. Accept once:
   ```bash
   SDK=~/.buildozer/android/platform/android-sdk
   yes | "$SDK/tools/bin/sdkmanager" --sdk_root="$SDK" --licenses
   ```

After each fix, just re-run the build command — buildozer resumes; it does NOT
redo the SDK/NDK download or hostpython3 compile.

## How to build
```bash
source ~/bff-venv/bin/activate
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64   # JDK 17, see gotcha A
export PATH="$JAVA_HOME/bin:$PATH"
cd ~/bff/android
buildozer android clean          # after any requirements change (keeps ~/.buildozer SDK)
buildozer -v android debug       # installable APK for device testing (no keystore)
buildozer -v android release     # or ./build_aab.sh for keystore + signed AAB
```

**Debug vs release:** `android debug` produces
`bin/bunnyfeedingfrenzy-1.0-*-debug.apk` (~46 MB) — install via
`adb install -r <apk>` to test/diagnose on a device, no keystore needed.
`android release` produces the signed `.aab` for Play (needs the upload keystore).

## App facts (so recipe choices make sense)
- Pure pygame; `import pygame` (pygame OR pygame-ce both satisfy it).
- Requirements: `pygame` (SDL2 bootstrap), `numpy` (sound synthesis only),
  `plyer` (accelerometer → TILT aim), optional `audiostream` (live mic → "Pew"
  voice fire). `main.py` is the entry; `source.dir = ..` packages the parent.
- Target API 35 (`android.api = 35`, `minapi`/`ndk_api = 24`),
  `android.release_artifact = aab`.

## Rebuilding from scratch (after a clean)
If `buildozer android clean` or a machine wipe forces a full rebuild:
1. Recipes compile fully automatically — no manual steps needed.
2. **After** hostpython3 finishes (look for "Building jpeg for arm64-v8a" in log),
   apply the ensurepip/pip fix from §4 above (one-time per hostpython3 build).
3. The rest of the build will succeed without further intervention.

`buildozer android clean` only wipes the recipe build dirs, not the SDK/NDK in
`~/.buildozer`.  Don't `rm -rf ~/bff` (wipes everything including SDK).

## Known non-fatal warnings (safe to ignore)
- `ERROR: Can not use any platform or abi specific options` — numpy pip dry-run
- `ERROR: Could not find a version that satisfies numpy==2.3.0` (armeabi-v7a) —
  numpy falls back to meson build which succeeds
- grpmodule.c compiler warnings — non-fatal Python 3.11 build noise

## Finish
- `./build_aab.sh` creates the keystore (first run) and produces the signed
  `.aab`. Output: `~/bff/android/bin/bunnyfeedingfrenzy-1.0-*-release.aab`.
- Then: Play Console → internal testing (see `RELEASE.md §3`).

## When something works
**Copy the final working `android/buildozer.spec` (and any new local recipes)
back into the repo** at `/mnt/c/.../bunny_feeding_frenzy/android/` and
`git commit` it, so the Windows side stays the source of truth. Don't echo
keystore passwords into logs/commits.
