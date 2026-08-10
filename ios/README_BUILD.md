# Bunny Feeding Frenzy — iOS build & release (AWS EC2 Mac)

Port the game to iOS → TestFlight → App Store, on an **AWS EC2 Mac** driven over
**SSH from the Linux box** (VNC only for the few unavoidable GUI dialogs).

> **This game is pygame, not Kivy.** Both prep handoffs called it "a Kivy game"
> and pointed at kivy-ios — but there's no Kivy in this repo and **kivy-ios has no
> pygame recipe**. We use the **[pygame-ios](https://github.com/seekerluke/pygame-ios)**
> wrapper (SDL2 / Python-3.13 iOS XCFramework). This means we **skip the entire
> kivy-ios `toolchain build`** (the 2–4 h step in the handoffs). Only the infra
> (AWS, SSH, tmux, API-key signing, hard rules) is reused.
>
> *(Scaleway was tried first and abandoned — no Apple-silicon capacity; one attempt
> provisioned Asahi Linux, not macOS.)*

---

## Fixed facts (do not re-derive)

| Item | Value |
|---|---|
| App name | Bunny Feeding Frenzy |
| **iOS Bundle ID** | **`com.kadie.bunnyfeedingfrenzy`** (≠ Android's `com.tssfaa.…`; independent) |
| Xcode project/scheme | `BunnyFeedingFrenzy` |
| Apple Developer | Individual, active, paid; App Store Connect fully set up |
| Signing | App Store Connect **API key** (`.p8` + Key ID + Issuer ID) — user has it |
| v1.0 scope | **Touch only** (tilt + voice deferred to v1.1) |
| Devices | **Universal** — iPhone + iPad (`TARGETED_DEVICE_FAMILY = 1,2`) |
| Min iOS | **15.0** |
| Cloud Mac | **AWS EC2 `mac2.metal`** (M1, 16 GiB), us-east-1 / `use1-az2` |
| pygame-ce (iOS) | **2.5.6** (newest the pygame-ios template supports) |

### Our live instance (2026-08-10)

- Dedicated Host **`h-09811d34a56b18d96`**, AZ ID **`use1-az2`**, `mac2.metal`.
- **macOS 15.7.7 / arm64**, user **`ec2-user`**.
- Connect: **`ssh awsmac`** (entry already in `~/.ssh/config` on the Linux box).
  HostName currently `ec2-32-193-225-65.compute-1.amazonaws.com`.
- Key: **`ios/bff-mac.pem`** (chmod 400, gitignored via `*.pem`).

## Hard rules

- **Never enable FileVault** (locks out a headless box).
- **Run every long job in `tmux`** — SSH drops on long compiles/downloads.
- **The user enters all credentials** — Apple ID, 2FA, AWS console, App Store
  Connect. Prompt them; never attempt these.
- v1.0 requests **no camera, mic, or motion** permissions. (Already enforced:
  `config.unsupported_modes()` disables tilt/voice on iOS.)
- **Billing is per-HOST** (~$0.65/hr) and runs even while the instance is
  stopped. **Only releasing the host stops it.** To tear down: terminate instance
  → wait ~1 h hardware scrub (still billing) → **release the host** → confirm it
  disappears. Remind the user before any terminate/release. $100 promo credit
  (~6 days) — move at pace; idle time is pure waste.

---

## What the code prep already did (branch `ios-prep`, all platform-guarded)

Desktop and Android are unchanged. On iOS:
- Touch-only enforced (`config.unsupported_modes()` → `{tilt, voice}`; settings
  coerce to touch/click; Settings screen greys them "coming soon").
- Synthesized-mouse-event filter extended to iOS (`backend.self._touch`).
- `BFF_DATA_DIR` → `~/Documents` for writable saves.
- **Sound degrades to silence** if numpy is absent (skip the numpy iOS wheel).
- **`_ios_tick`** per-frame entry + a **crash-visibility wrapper**: any exception
  writes `~/Documents/bff_error.log` and paints the traceback on screen (a
  TestFlight tester can screenshot it) instead of crashing to springboard.

---

## Phase 1 — AWS: allocate host + launch instance (user, in console)

Billing starts at **host allocation**, not instance launch — so once the host is
Available, launch promptly.

1. **EC2 → Dedicated Hosts → Allocate** (if not already): family `mac2`, AZ, done.
2. **Select the host → Actions → "Launch instance(s) onto host."** This pre-fills
   tenancy/host/AZ/VPC so they can't drift — the usual cause of the
   *"no host with matching configuration and sufficient capacity"* error.

Four fields that MUST match the host (the capacity error is almost always #1):

| Field | Value | Note |
|---|---|---|
| **Tenancy** (Advanced details) | **Dedicated host** | collapsed by default; silently resets to "Shared" |
| **Subnet AZ** | maps to the host's **AZ ID** (`use1-az2`) | AZ *names* (us-east-1a/b/c) are shuffled per account — check VPC → Subnets → "Availability Zone ID" |
| **Instance type** | **`mac2.metal`** | not `mac2-m2.metal`, not `mac1.metal` |
| **AMI architecture** | **64-bit (Mac-Arm) / ARM64** | an Intel macOS AMI gives the same capacity error |

Other launch settings:
- **AMI:** Amazon-provided **macOS Sequoia 15.6+** (needed for Xcode 26 / the iOS
  26 SDK, required for App Store uploads since 2026-04-28).
- **Key pair:** create new, **RSA**, `.pem`, download (shown once).
- **Auto-assign public IP:** Enable.
- **Security group:** new, *in the same VPC as the subnet*, allow **SSH (22) from
  My IP** only (never `0.0.0.0/0`). No static IP → when your address changes SSH
  times out; fix by re-selecting "My IP" on the inbound rule.
- **Root EBS:** **200 GiB gp3**.

Boot takes 5–10 min; "running" shows before macOS finishes booting
(connection-refused during that window is normal).

## Phase 2 — Connect (from the Linux box)

```bash
mv ~/Downloads/bff-mac.pem ~/claude/coder/games/bunny_feeding_frenzy/ios/   # or wherever
chmod 400 ios/bff-mac.pem
```

Add to `~/.ssh/config` (already done for our instance as `awsmac`):

```
Host awsmac
    HostName <PUBLIC_DNS_OR_IP>
    User ec2-user
    IdentityFile /home/trex/claude/coder/games/bunny_feeding_frenzy/ios/bff-mac.pem
    ServerAliveInterval 60
    ServerAliveCountMax 10
    StrictHostKeyChecking accept-new
```

> The public DNS/IP **changes on stop/start** — update `HostName` if SSH starts
> timing out. `ServerAlive*` is required or long compiles drop silently.

**Verify OS before anything else** (this caught the Scaleway/Asahi mistake):

```bash
ssh awsmac 'sw_vers && uname -m'      # must print macOS 15.6+ and arm64
```

### SSH troubleshooting

| Symptom | Cause |
|---|---|
| Refused/timeout right after launch | Still booting — wait 10 min |
| Timeout persists | Security group no longer allows :22 from your current IP |
| No public IP | Auto-assign was off — attach an Elastic IP |
| Permission denied (publickey) | Wrong user (`ec2-user`) or `.pem` not `chmod 400` |

## Phase 3 — Disk

The AWS macOS AMI **auto-expands** the APFS container to the full EBS volume — on
our box `df -h /` already showed the full **200 GiB**, so no resize was needed.
Only if `df -h /` shows far less than the volume:

```bash
PDISK=$(diskutil list physical external | head -n1 | cut -d" " -f1)
APFSCONT=$(diskutil list | grep "Apple_APFS" | tr -s " " | cut -d" " -f8)
yes | sudo diskutil repairDisk $PDISK
sudo diskutil apfs resizeContainer $APFSCONT 0
df -h /      # confirm the full volume before proceeding
```

## Phase 4 — Provision (over SSH)

Homebrew ships preinstalled on the AWS AMI at `/opt/homebrew/bin/brew` (it's just
not on the non-interactive PATH until you load its shellenv):

```bash
ssh awsmac
eval "$(/opt/homebrew/bin/brew shellenv)"
grep -q "brew shellenv" ~/.zprofile || echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
brew install tmux python@3.13
```

**xcodes** (the Xcode installer CLI): the Homebrew formula **fails to compile**
with only Command Line Tools (a chicken-and-egg — building it needs Swift/Xcode).
Install the **prebuilt binary** instead:

```bash
cd /tmp
URL=$(curl -sL https://api.github.com/repos/XcodesOrg/xcodes/releases/latest | grep -o 'https://[^"]*xcodes.zip' | head -1)
curl -sL "$URL" -o xcodes.zip && unzip -o xcodes.zip && chmod +x xcodes
mv -f xcodes /opt/homebrew/bin/xcodes
xcodes version
```

*(Done on our box: Homebrew 6.0.15, tmux 3.7b, Python 3.13.15, xcodes 2.0.3.)*

## Phase 5 — Xcode 26 (~45 GB, hours — USER, interactive)

`xcodes install` needs an **Apple ID + 2FA prompt in the terminal**, so the **user**
runs this in their own SSH session, inside tmux:

```bash
ssh awsmac
tmux new -s xcode          # detach: Ctrl-b d   reattach: tmux attach -t xcode
xcodes install --latest    # enter Apple ID + 2FA (any Apple ID works for download)
```

After it finishes:

```bash
sudo xcodebuild -license accept
sudo xcode-select -s /Applications/Xcode*.app/Contents/Developer
xcodebuild -runFirstLaunch
xcodebuild -version                    # must read 26.x
xcodebuild -showsdks | grep iphoneos   # must list an iOS 26 SDK
```

Both checks must pass before building — App Store uploads require Xcode 26 + the
iOS 26 SDK (Apple, since 2026-04-28).

## Phase 6 — Get the code + pygame-ios (NO kivy toolchain build)

```bash
python3.13 -m pip install --upgrade pip
python3.13 -m pip install pygame-ios
git clone https://github.com/mkadie/bunnyfeedingfrenzy.git ~/bff
cd ~/bff && git checkout ios-prep          # (or main, once PR #1 is merged)
```

> Alternative if you have uncommitted local changes — rsync from Linux:
> `rsync -avz -e "ssh -i ios/bff-mac.pem" --exclude '.git' --exclude '.venv' \
> --exclude '__pycache__' --exclude 'android/.buildozer' \
> ~/claude/coder/games/bunny_feeding_frenzy/ ec2-user@<PUBLIC_DNS>:~/bff/`

## Phase 7 — Generate & configure the Xcode project

```bash
cd ~/bff/ios
./build_ios.sh            # stages a clean copy + runs: pygame_ios . main.py 2.5.6
```

Output: an Xcode project under `~/bff/ios/stage/`. Don't hand-edit what
`build_ios.sh` controls — re-running overwrites. One-time project settings (Xcode
over VNC, or CLI where possible):

| Setting | Value | Why |
|---|---|---|
| `PRODUCT_BUNDLE_IDENTIFIER` | `com.kadie.bunnyfeedingfrenzy` | must match App Store Connect |
| Display name | `Bunny Feeding Frenzy` | |
| Project/scheme | `BunnyFeedingFrenzy` | confirm with `xcodebuild -list` |
| `TARGETED_DEVICE_FAMILY` | `1,2` | Universal (iPad Air 3 + iPhones) |
| `IPHONEOS_DEPLOYMENT_TARGET` | `15.0` | App Store minimum |
| Orientation | Landscape L+R only | game is landscape |
| `ENABLE_BITCODE` | `NO` | not supported / deprecated |
| `STRIP_*` | `NO` | stripping breaks the embedded Python runtime |
| Version / Build | `1.0` / `1` | bump Build per upload |

Info.plist:

```bash
PL=~/bff/ios/stage/.../Info.plist        # the app target's Info.plist
/usr/libexec/PlistBuddy -c "Add :ITSAppUsesNonExemptEncryption bool false" "$PL"
```

Confirm **no** `NSCameraUsageDescription`, `NSMicrophoneUsageDescription`, or
`NSMotionUsageDescription` (v1.0 requests none).

## Phase 8 — App icon (1024×1024, NO alpha)

Alpha/transparency is an automatic upload rejection.

```bash
sips -g hasAlpha icon.png                # must report: hasAlpha: no
sips -s format jpeg icon.png --out /tmp/i.jpg && sips -s format png /tmp/i.jpg --out icon_noalpha.png
```

Add it to the asset catalog in Xcode. *(Ask Claude to generate a 1024 no-alpha
icon from the title art on the Linux side and rsync it over.)*

## Phase 9 — Sign, archive, upload (API key)

Ask the user for the **`.p8` path, Key ID, Issuer ID, Team ID**. Place the key:

```bash
mkdir -p ~/.appstoreconnect/private_keys
cp /path/AuthKey_XXXX.p8 ~/.appstoreconnect/private_keys/
```

Archive (confirm the scheme with `xcodebuild -list`):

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

Export + upload in one step via an ExportOptions.plist:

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

> Upload commands drift across Xcode versions — **confirm on the installed
> version**. Fallbacks: `xcrun altool --upload-app -f <ipa> -t ios --apiKey
> <KEYID> --apiIssuer <ISSUERID>` (deprecated but works), or the **Transporter**
> app over VNC.

## Phase 10 — VNC (only for GUI-only steps)

```bash
# on the Mac
sudo /System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart \
  -activate -configure -access -on -restart -agent -privs -all
```

```bash
# from Linux — tunnel; do NOT open 5900 in the security group
ssh -i ios/bff-mac.pem -L 5900:localhost:5900 ec2-user@<PUBLIC_DNS>
# then connect a VNC viewer to localhost:5900  (~60-70ms; fine for dialogs)
```

## Phase 11 — TestFlight

App Store Connect → app → **TestFlight**; wait for *Processing*. Confirm **App
Privacy** = no data collected (+ privacy policy URL). Add internal testers
(daughters' Apple IDs); install via the TestFlight app.

---

## Spike checklist (fail fast — the upload is the real risk)

- [x] Mac up, `ssh awsmac` verified macOS 15.7.7 / arm64
- [x] Homebrew / tmux / Python 3.13 / xcodes installed
- [ ] Xcode 26 installed; `xcodebuild -version` = 26.x + iOS 26 SDK
- [ ] `./build_ios.sh` produces an Xcode project, no errors
- [ ] App runs on a **real device** (touch, HELP images, saves)
- [ ] **Archive** succeeds and validates
- [ ] **Upload to App Store Connect** succeeds  ← untested by the wrapper author
- [ ] Installs from **TestFlight** and runs

If the last two fail and can't be worked around, fall back to **kivy-ios + a
custom pygame recipe** (pygame-ce's deps — sdl2, sdl2_mixer/image/ttf, freetype,
libpng, libjpeg — all have kivy-ios recipes), or a Kivy backend rewrite.

## Known landmines

- **xcodes brew formula fails to compile** with only CLT → use the prebuilt
  binary (Phase 4).
- **Public DNS/IP changes on stop/start**; **SG allows SSH from "My IP" only** —
  re-add your IP after it changes.
- **Simulator on Apple silicon** may mismatch the prebuilt slice — try once, then
  go straight to device + TestFlight; don't sink hours.
- **numpy** skipped (sound silent); add an iOS numpy wheel later (BeeWare Anaconda
  repo) into the template's `app_packages.iphoneos` / `...iphonesimulator`.
- **pygame-ios maturity**: community tool, App Store builds untested by author —
  hence spike-first.

## Screenshots (App Store submission, later)

Exact pixels validated. iPhone 6.9": **1320×2868**; iPad 13": **2064×2752**
(portrait). Resize a capture on Linux:
`convert in.png -resize 1320x2868^ -gravity center -extent 1320x2868 out.png`.

## Stop and ask the user

Apple ID / 2FA · any AWS console action · any App Store Connect web action ·
**before terminating the instance or releasing the host** · if a recipe/feature
drop is needed · if elapsed runtime nears the $100 credit without a working build.

---

*Companion: [`../android/README_BUILD.md`](../android/README_BUILD.md) ·
[`../claude_restart.md`](../claude_restart.md) §9 · [`../ABOUT.md`](../ABOUT.md)*
