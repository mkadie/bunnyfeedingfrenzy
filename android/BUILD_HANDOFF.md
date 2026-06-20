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

## Current state — BUILD IS WORKING ✓
The `buildozer android release` pipeline fully succeeds.  `~/bff/android/bin/`
contains a 44 MB `bunnyfeedingfrenzy-1.0-arm64-v8a_armeabi-v7a-release.aab`.
To get the **signed** AAB for Play Store upload run `./build_aab.sh` (reads
keystore at `~/bff/android/bff-upload.keystore`, prompts for passwords).

### Fixes required (already in repo)
All of these are committed; the spec + local recipe are the source of truth.

1. **`hostpython3` version must be pinned explicitly** — p4a 2026-05 defaults
   `hostpython3` to 3.14.2 and validates it matches `python3`; must add
   `hostpython3==3.11.5` alongside `python3==3.11.5` in `requirements`.

2. **pygame 2.1.0 Cython output is Python-3.10-ABI-only** — `src_c/_sdl2/sdl2.c`
   uses removed/renamed symbols (`PyCode_New` argc, `PyFrameObject` layout,
   `CO_NOFREE`, `recursion_depth`).  Fix: local recipe that bumps pygame to
   **2.1.3** (which regenerated the Cython output for Python 3.11).
   Located at `android/local_recipes/pygame/__init__.py`;
   activated via `p4a.local_recipes = ./local_recipes` in the spec.

3. **setuptools 82 broke distutils** — pygame 2.1.3 `setup.py` relies on
   `CCompiler.dry_run` and module-level `distutils.ccompiler.spawn`, both
   removed in setuptools 80+.  Fix: `SETUPTOOLS_USE_DISTUTILS=stdlib` in the
   local recipe's `get_recipe_env()`.

4. **pip 23.2.1 bundled in Python 3.11.5's `ensurepip` is broken** — has a
   mismatched resolvelib (missing `RequirementInformation`).  Fix: download
   pip ≥24 wheel and patch `ensurepip/__init__.py _PIP_VERSION` in the
   hostpython3 build directory **once** (after hostpython3 is compiled):
   ```bash
   HP=~/.buildozer/.../hostpython3/.../native-build/root/usr/local
   $HP/bin/python -m pip download "pip>=24" -d /tmp/pipwhl --no-deps -q
   cp /tmp/pipwhl/pip-*.whl $HP/lib/python3.11/ensurepip/_bundled/
   rm $HP/lib/python3.11/ensurepip/_bundled/pip-23.2.1*.whl
   sed -i 's/_PIP_VERSION = "23.2.1"/_PIP_VERSION = "26.1.2"/' \
       $HP/lib/python3.11/ensurepip/__init__.py
   ```
   This is already done in `~/bff`; only redo if `buildozer android clean`
   wipes the hostpython3 build.

5. **Inline `#` comment on `android.numeric_version`** — buildozer passes the
   raw value into `build.gradle` as `versionCode`; Groovy rejects `#`.
   Fixed: the spec now has the comment on a separate line.

## How to build
```bash
source ~/bff-venv/bin/activate
cd ~/bff/android
buildozer android clean          # after any requirements change (keeps ~/.buildozer SDK)
buildozer -v android release     # or ./build_aab.sh for keystore + signed build
```

## App facts (so recipe choices make sense)
- Pure pygame; `import pygame` (pygame OR pygame-ce both satisfy it).
- Requirements: `pygame` (SDL2 bootstrap), `numpy` (sound synthesis only),
  `plyer` (accelerometer → TILT aim), optional `audiostream` (live mic → "Pew"
  voice fire). `main.py` is the entry; `source.dir = ..` packages the parent.
- Target API 34, `android.release_artifact = aab`.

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
