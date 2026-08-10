# Bunny Feeding Frenzy — iOS build & release

Port the game to iOS → TestFlight → App Store. Work runs on a rented **Scaleway
Apple-silicon Mac mini**, driven over **SSH from the Linux box** (VNC only for the
few unavoidable GUI dialogs).

> **This game is pygame, not Kivy.** An earlier prep handoff called it "a
> Kivy/Python game" and pointed at kivy-ios — but there is no Kivy in this repo,
> and **kivy-ios has no pygame recipe**. So we use the
> **[pygame-ios](https://github.com/seekerluke/pygame-ios)** wrapper instead
> (SDL2 / Python-3.13 iOS XCFramework). Everything else from the handoff — SSH,
> tmux, Scaleway, API-key signing, the hard rules — still applies and is folded
> in below.

---

## Fixed facts (do not re-derive)

| Item | Value |
|---|---|
| App name | Bunny Feeding Frenzy |
| **iOS Bundle ID** | **`com.kadie.bunnyfeedingfrenzy`** (≠ Android's `com.tssfaa.…`; they're independent) |
| Xcode project/scheme | `BunnyFeedingFrenzy` (CamelCase, alphanumeric) |
| Apple Developer | Individual, active, paid; App Store Connect fully set up |
| Signing | App Store Connect **API key** (`.p8` + Key ID + Issuer ID) — user has it |
| v1.0 scope | **Touch only** (tilt + voice deferred to v1.1) |
| Devices | **Universal** — iPhone + iPad (`TARGETED_DEVICE_FAMILY = 1,2`) |
| Min iOS | **15.0** |
| Cloud Mac | Scaleway Apple silicon **M1**, **fr-par**, ~€0.11/hr, 24h min lease |
| pygame-ce (iOS) | **2.5.6** (newest the pygame-ios template supports) |

## Hard rules

- **Never enable FileVault** on the Mac mini (permanently locks out a headless box).
- **Never delete/recreate the Mac mini** (reinstall wipes the disk — hours of setup).
- **Do not enable Scaleway "auto-delete after 24h"** at creation.
- **The user enters all credentials** — Apple ID, 2FA, payments, App Store Connect.
  Prompt them; never attempt these yourself.
- **Run every long job inside `tmux`** — Paris SSH sessions drop.
- v1.0 must request **no camera, mic, or motion** permissions. Disable a code path
  rather than add a permission. (Already handled: `config.unsupported_modes()`
  disables tilt/voice on iOS.)

---

## What the code prep already did (branch `ios-prep`, all platform-guarded)

Desktop and Android are unchanged. On iOS:
- Touch-only enforced (`config.unsupported_modes()` → `{tilt, voice}`; settings
  coerce to touch/click; Settings screen greys them "coming soon").
- Synthesized-mouse-event filter extended to iOS (`backend.self._touch`) — no
  tap-misroute.
- `BFF_DATA_DIR` → `~/Documents` for writable saves.
- **Sound degrades to silence** if numpy is absent (skip the numpy iOS wheel).
- **`_ios_tick`** per-frame entry with a **crash-visibility wrapper**: any
  exception writes `~/Documents/bff_error.log` and paints the traceback on screen
  (a TestFlight tester can just screenshot it) instead of crashing to springboard.

---

## Phase 1 — SSH key (on the Linux box)

```bash
ls -la ~/.ssh/id_ed25519.pub 2>/dev/null || \
  ssh-keygen -t ed25519 -C "scaleway-mac" -f ~/.ssh/id_ed25519   # empty passphrase ok
cat ~/.ssh/id_ed25519.pub
```

The public key **must be uploaded to Scaleway BEFORE the Mac is created** — it's
injected at install time; if missing, the only fix is a full reinstall.

## Phase 2 — Scaleway (user, in browser)

1. `console.scaleway.com` → Organization → **SSH Keys** → add the Phase 1 key; confirm it lists.
2. Bare Metal → **Apple silicon → Create Mac mini**: model **M1** (it's always
   macOS Sonoma), zone **fr-par**, **auto-delete after 24h = OFF**.
   - ⚠️ **Pick the plain macOS Mac mini, NOT "Mac mini with Asahi Linux."**
     Asahi is a *Linux* image (M2-Pro only) with no Xcode — useless for iOS. The
     M1 product is always macOS, so choosing **M1** avoids the trap. You can't
     reinstall macOS over Asahi; a wrong-OS box must be deleted + recreated.
3. Wait ~10–15 min. Report back **IP**, **username**, **VNC port** from Overview.
4. **Verify OS before anything else:** `ssh macmini 'sw_vers && uname -m'` must
   print macOS version + `arm64`. If it says `Linux` / Asahi, stop and recreate.

## Phase 3 — SSH config (Linux)

```bash
cat >> ~/.ssh/config <<'EOF'

Host macmini
    HostName <IP>
    User <USERNAME>
    IdentityFile ~/.ssh/id_ed25519
    ServerAliveInterval 60
    ServerAliveCountMax 10
EOF
ssh macmini 'sw_vers && uname -m'          # expect macOS info + arm64
```

The `ServerAlive*` lines are not optional — LA↔Paris sessions die silently without them.

## Phase 4 — Provision the Mac (over SSH)

```bash
ssh macmini
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
# follow the PATH note Homebrew prints (adds /opt/homebrew/bin)
brew install tmux git python@3.13
tmux new -s bff        # detach: Ctrl-b d   reattach: tmux attach -t bff
```

## Phase 5 — Xcode (~40 GB, hours — inside tmux)

```bash
brew install xcodesorg/made/xcodes
xcodes install --latest        # prompts for an Apple ID + 2FA -> HAND TO USER
sudo xcodebuild -license accept
sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
xcodebuild -runFirstLaunch
xcodebuild -showsdks | grep iphoneos        # MUST print an iphoneos SDK
```

Any Apple ID works for the download; it need not be the developer account.

## Phase 6 — Get the code + pygame-ios (NO kivy toolchain build)

Unlike the kivy-ios plan, there is **no multi-hour `toolchain build`** — pygame-ios
ships a prebuilt template.

```bash
python3.13 -m pip install --upgrade pip
python3.13 -m pip install pygame-ios
git clone https://github.com/mkadie/bunnyfeedingfrenzy.git ~/bff
cd ~/bff && git checkout ios-prep          # (or main, once PR #1 is merged)
```

> Alternative to `git clone` if you have uncommitted local changes: rsync from
> Linux — `rsync -avz --exclude '.git' --exclude '.venv' --exclude '__pycache__' \
> --exclude 'android/.buildozer' ~/claude/coder/games/bunny_feeding_frenzy/ macmini:~/bff/`

## Phase 7 — Generate & configure the Xcode project

```bash
cd ~/bff/ios
./build_ios.sh            # stages a clean copy + runs: pygame_ios . main.py 2.5.6
```

Output: an Xcode project under `~/bff/ios/stage/`. **Don't edit the generated
project by hand for things `build_ios.sh` controls** — re-running it overwrites.
The one-time project settings below are set in Xcode (VNC) or via CLI:

| Setting | Value | Why |
|---|---|---|
| `PRODUCT_BUNDLE_IDENTIFIER` | `com.kadie.bunnyfeedingfrenzy` | must match App Store Connect exactly |
| Display name | `Bunny Feeding Frenzy` | |
| Project/scheme name | `BunnyFeedingFrenzy` | confirm with `xcodebuild -list` |
| `TARGETED_DEVICE_FAMILY` | `1,2` | Universal (iPad Air 3 + iPhones) |
| `IPHONEOS_DEPLOYMENT_TARGET` | `15.0` | App Store minimum |
| Orientation | Landscape L+R only | game is landscape |
| `ENABLE_BITCODE` | `NO` | not supported / deprecated |
| `STRIP_*` | `NO` | stripping breaks the embedded Python runtime |
| Version / Build | `1.0` / `1` | bump Build per upload |

Info.plist (set via `/usr/libexec/PlistBuddy` or Xcode):

```bash
PL=~/bff/ios/stage/.../Info.plist   # find the app target's Info.plist
/usr/libexec/PlistBuddy -c "Add :ITSAppUsesNonExemptEncryption bool false" "$PL"
```

Verify there is **no** `NSCameraUsageDescription`, `NSMicrophoneUsageDescription`,
or `NSMotionUsageDescription` (v1.0 requests none).

## Phase 8 — App icon (1024×1024, NO alpha)

Alpha/transparency is an automatic upload rejection.

```bash
sips -g hasAlpha icon.png            # must report: hasAlpha: no
# strip alpha if needed:
sips -s format jpeg icon.png --out icon.jpg && sips -s format png icon.jpg --out icon_noalpha.png
```

Add it to the asset catalog in Xcode (VNC), or use a generator. (I can produce a
1024 no-alpha icon from the title art on the Linux side and rsync it over.)

## Phase 9 — Signing, archive, upload (API key)

Ask the user for the **`.p8` path, Key ID, Issuer ID, Team ID**. Place the key:

```bash
mkdir -p ~/.appstoreconnect/private_keys
cp /path/AuthKey_XXXX.p8 ~/.appstoreconnect/private_keys/
```

Archive (confirm the scheme name first with `xcodebuild -list`):

```bash
cd ~/bff/ios/stage
xcodebuild -project BunnyFeedingFrenzy.xcodeproj -scheme BunnyFeedingFrenzy \
  -configuration Release -destination 'generic/platform=iOS' \
  -archivePath ~/build/BunnyFeedingFrenzy.xcarchive \
  -allowProvisioningUpdates \
  -authenticationKeyPath ~/.appstoreconnect/private_keys/AuthKey_XXXX.p8 \
  -authenticationKeyID <KEYID> -authenticationKeyIssuerID <ISSUERID> \
  archive
```

Export **and upload** in one step via an ExportOptions.plist:

```bash
cat > ~/build/ExportOptions.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>method</key><string>app-store-connect</string>   <!-- older Xcode: app-store -->
  <key>destination</key><string>upload</string>
  <key>teamID</key><string>TEAMID</string>
</dict></plist>
EOF

xcodebuild -exportArchive -archivePath ~/build/BunnyFeedingFrenzy.xcarchive \
  -exportPath ~/build/export -exportOptionsPlist ~/build/ExportOptions.plist \
  -allowProvisioningUpdates \
  -authenticationKeyPath ~/.appstoreconnect/private_keys/AuthKey_XXXX.p8 \
  -authenticationKeyID <KEYID> -authenticationKeyIssuerID <ISSUERID>
```

> The `xcodebuild` upload commands change across Xcode versions — **confirm on the
> installed version** (`xcodebuild -help`). Fallbacks: `xcrun altool --upload-app
> -f <ipa> -t ios --apiKey <KEYID> --apiIssuer <ISSUERID>` (deprecated but works),
> or drag the `.ipa` into the **Transporter** app over VNC.

## Phase 10 — VNC (only for GUI-only steps)

Port is **randomly assigned** (not 5900) — from the Scaleway Overview. Tunnel it:

```bash
ssh -L 5901:localhost:<VNC_PORT> macmini
# then connect a VNC viewer to localhost:5901  (~150ms latency; fine for dialogs)
```

## Phase 11 — TestFlight

App Store Connect → app → **TestFlight**; wait for *Processing*. Fill Test
Information + confirm **App Privacy** = no data collected (+ privacy policy URL).
Add internal testers (you + daughters' Apple IDs); install via the TestFlight app.

---

## Spike checklist (fail fast — the upload is the real risk)

- [ ] `./build_ios.sh` produces an Xcode project, no errors
- [ ] App runs on a **real device** (touch, HELP images, saves) — see the
      Simulator landmine below before spending time there
- [ ] **Archive** succeeds and validates
- [ ] **Upload to App Store Connect** succeeds  ← untested by the wrapper author
- [ ] Installs from **TestFlight** and runs

If the last two fail and can't be worked around, fall back to **kivy-ios + a custom
pygame recipe** (pygame-ce's deps — sdl2, sdl2_mixer/image/ttf, freetype, libpng,
libjpeg — all have kivy-ios recipes), or a Kivy backend rewrite.

## Known landmines

- **Simulator on Apple silicon.** The prebuilt slice may mismatch the M1 arm64
  simulator (`building for iOS simulator, but linking object built for iOS`).
  **Try once; if it fails, go straight to device + TestFlight** — don't sink hours.
- **numpy**: skipped (sound is silent). To add sound later, drop an iOS numpy
  wheel (BeeWare's Anaconda repo) into the template's
  `app_packages.iphoneos` / `...iphonesimulator`.
- **pygame-ios maturity**: community tool, App Store builds untested by author —
  hence spike-first.

## Screenshots (App Store submission, later)

Exact pixels are validated. iPhone 6.9": **1320×2868**; iPad 13": **2064×2752**
(portrait). Resize a capture on Linux:
`convert in.png -resize 1320x2868^ -gravity center -extent 1320x2868 out.png`.

## Stop and ask the user

Apple ID / 2FA prompts · payments · any App Store Connect web action · before
deleting the Mac mini · if a recipe/feature drop is needed · if Scaleway runtime
nears a week with no working build.

---

*Companion: [`../android/README_BUILD.md`](../android/README_BUILD.md) ·
[`../claude_restart.md`](../claude_restart.md) §9 · [`../ABOUT.md`](../ABOUT.md)*
