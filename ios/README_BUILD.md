# Bunny Feeding Frenzy — iOS build

The iOS version is the **same Python/pygame game**, wrapped into an Xcode project
with **[pygame-ios](https://github.com/seekerluke/pygame-ios)**. No game rewrite —
the existing code already handles touch, and the first iOS release is
**touch-only** (tilt and voice are disabled in-app; see below).

> Build on **macOS** with **Xcode** (a Scaleway cloud Mac works). Unlike the
> Android build, this cannot be done on Linux — Apple's toolchain is Mac-only.

---

## Why pygame-ios (and not buildozer/kivy-ios)

The Android build uses **python-for-android**, which ships a **pygame recipe**.
The iOS counterpart, **kivy-ios**, has recipes for SDL2, numpy, plyer, etc. but
**no pygame recipe** — it was built for Kivy, not pygame. So the buildozer flow
does not carry over.

`pygame-ios` instead drops your game into a prebuilt **SDL2 / Python-3.13 iOS
XCFramework** Xcode template (the same Apple-Python tech BeeWare uses). It keeps
the pygame code as-is.

> ⚠️ **Spike first.** pygame-ios is community software; the author notes it is
> "not production ready" and that **App Store builds are untested**. So the plan
> is: get it running on a device, then **validate a TestFlight upload EARLY**
> (see the checklist). If submission is blocked, the fallback is a Kivy-based
> backend on the mature kivy-ios toolchain — the game's `Backend` abstraction is
> already the seam for that.

---

## What's already done in the code (so the iOS build "just works")

These are committed and platform-guarded — desktop and Android are unchanged:

- **Touch-only enforced on iOS.** `config.unsupported_modes()` returns
  `{tilt, voice}` on iOS. Saved settings are coerced to `touch`/`click` on load,
  and the setters refuse those modes. The Settings screen greys the **TILT** and
  **VOICE** buttons (inert, with "coming soon" notes).
- **iOS touch input.** The Android synthesized-mouse-event filter (which fixed a
  tap-misrouting bug) now also covers iOS (`backend.py` `self._touch`).
- **Writable saves.** `main.py` points `BFF_DATA_DIR` at `~/Documents` on iOS.
- **Sound degrades to silence** if numpy isn't present, instead of crashing —
  so the first build can skip the numpy iOS wheel entirely.
- **iOS run loop.** `main.py` defines a module-scope **`_ios_tick`** (one frame
  per call). The normal blocking loop would hang iOS; on iOS the native SDL
  animation callback drives `_ios_tick`. The desktop `main()` is guarded off on
  iOS.

Because it's touch-only, the app needs **no microphone or motion permissions** →
a simpler App Store privacy review.

---

## 1. Prerequisites (on the Mac)

- **macOS + Xcode** from the App Store. Then:
  ```bash
  xcode-select --install                 # command-line tools
  sudo xcodebuild -license accept
  ```
- **Python 3** (Homebrew is fine): `brew install python`
- **pygame-ios**:
  ```bash
  pip install pygame-ios
  ```
- An **Apple Developer Program** membership (you have this) for signing +
  TestFlight/App Store.

## 2. Generate the Xcode project

From this repo checked out on the Mac:

```bash
cd ios
./build_ios.sh
```

`build_ios.sh` stages a **clean copy** of the game into `ios/stage/` (all `*.py`
plus the `screenshots/*.png` the in-game HELP screen shows — the Android build
skips those because it uses a WebView, but iOS uses the picture-help screen), then
runs:

```bash
pygame_ios . main.py 2.5.6
```

- `main.py` becomes the app's `__main__.py`; its `_ios_tick` drives each frame.
- **pygame-ce 2.5.6** is the newest version the template supports today (desktop
  runs 2.5.7 — pygame-ios builds its own pygame, so the platforms stay
  independent; bump this in `build_ios.sh` when the
  [template list](https://github.com/seekerluke/pygame-ios-templates/blob/main/patches/pygame-ce.json)
  adds a newer one).

## 3. In Xcode

Open the generated `.xcodeproj` in `ios/stage/`, then set:

| Setting | Value |
|---------|-------|
| **Display name** | `Bunny Feeding Frenzy` |
| **Bundle Identifier** | `com.tssfaa.bunnyfeedingfrenzy` (matches the Android package) |
| **Version** (`CFBundleShortVersionString`) | `1.0` |
| **Build** (`CFBundleVersion`) | `1` (increment per upload) |
| **Signing → Team** | your R.O.A.R. / TSSFAA Apple Developer team (enable *Automatically manage signing*) |
| **Deployment target** | iOS 13.0+ |
| **Device orientation** | **Landscape only** (uncheck Portrait) — the game is landscape |
| **App icon / Launch screen** | add art in the asset catalog |

> Metadata (name, icon, bundle id) is edited **in Xcode** and is **not** captured
> by `build_ios.sh` — if you delete `ios/stage/` you redo these. Once the icon /
> Info.plist are settled, copy them somewhere persistent or commit an
> `Info.plist` snippet here.

## 4. Run on a device / simulator

- Pick a Simulator or a connected device and press **Run**.
- Verify: title screen taps land on the right buttons, gameplay tap-to-throw
  works, the in-game **HELP** pages show their screenshots, **Settings** shows
  TILT/VOICE greyed with the "coming soon" note, and saves persist across
  relaunches (high scores / difficulty).

## 5. TestFlight / App Store (do this EARLY — it's the risk)

1. In **App Store Connect**, create the app record with bundle id
   `com.tssfaa.bunnyfeedingfrenzy`.
2. You'll need a **privacy policy URL** (required for every app) and basic
   metadata (age rating, screenshots, description — reuse `../ABOUT.md`).
3. In Xcode: **Product → Archive**, then **Distribute App → App Store Connect →
   Upload**.
4. Once processed, add it to the **TestFlight internal** track and confirm it
   installs and runs. This is the make-or-break step for the spike.

---

## Spike checklist (in order — fail fast)

- [ ] `./build_ios.sh` produces an Xcode project without errors
- [ ] App launches in the **Simulator**; title + tap-to-throw work
- [ ] App runs on a **real device** (touch, HELP images, saves)
- [ ] **Archive** succeeds and validates
- [ ] **Upload to App Store Connect** succeeds (this is the untested part)
- [ ] Installs from **TestFlight** and runs

If any of the last three fail and can't be worked around, switch to the
**kivy-ios + Kivy backend** fallback (implement `Backend` on Kivy).

## Known limitations / notes

- pygame-ios is not production-tested; treat build/upload results skeptically.
- **numpy**: skipped for now (sound falls back to silent). To add sound later,
  drop an iOS numpy wheel into the template's `app_packages.iphoneos` /
  `...iphonesimulator` (BeeWare's Anaconda repo publishes iOS wheels).
- **Tilt / voice**: deferred by product decision, and also need iOS backends
  (CoreMotion via pyobjus; a mic source). Re-enable by removing them from
  `config.unsupported_modes()` once those land.
- Keep the game changes here **platform-guarded** so desktop and Android keep
  building unchanged.

---

*Companion docs: [`../android/README_BUILD.md`](../android/README_BUILD.md) ·
[`../android/RELEASE.md`](../android/RELEASE.md) · [`../ABOUT.md`](../ABOUT.md)*
