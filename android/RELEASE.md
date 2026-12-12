> **Unreviewed ADHD slop / Brain Dump post AI assistant pass**

# Bunny Feeding Frenzy — building the Play Store `.aab`

This produces a signed **Android App Bundle (`.aab`)** for Google Play.

> Must run on **Linux**. You have two options:
> - **WSL Ubuntu** on this Windows box (`wsl -d Ubuntu-24.04`), or
> - your **dedicated Linux box**.
>
> A few steps need **`sudo` (your password)** and the **first build takes
> 30–90 min** (it downloads the Android SDK/NDK). That's why it can't be done
> unattended for you — but every command is below, copy-paste.
>
> **WSL tip:** don't build on the Windows mount (`/mnt/c/...`) — it's slow and
> trips up buildozer (symlinks/permissions). Copy the project into WSL's native
> filesystem first and build there:
> ```bash
> cp -r "/mnt/c/Users/live/OneDrive/assistive/git/games/bunny_feeding_frenzy" ~/bff
> cd ~/bff/android
> ```

---

## 0. One-time system setup  *(needs sudo — you type your password)*

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-venv \
    autoconf libtool pkg-config zlib1g-dev libncurses-dev cmake \
    libffi-dev libssl-dev build-essential ccache libltdl-dev
```

```bash
# buildozer + cython in a virtualenv (Ubuntu 24.04 blocks system pip -- PEP 668)
python3 -m venv ~/bff-venv
source ~/bff-venv/bin/activate            # re-run this each new shell
pip install --upgrade buildozer cython
```

> `build_aab.sh` will set up + use its own venv (`~/.bff-buildozer-venv`)
> automatically if `buildozer` isn't already on the PATH, so you can skip the
> manual venv above and just run the script.

---

## 1. Create your upload key  *(once — keep it forever)*

Google Play uses **Play App Signing**: you sign the `.aab` with an **upload
key**; Google re-signs with the app key. Create the upload keystore once:

```bash
cd <repo>/android
keytool -genkey -v -keystore bff-upload.keystore \
    -alias bffupload -keyalg RSA -keysize 2048 -validity 10000
# Choose a strong store password + key password and SAVE THEM SECURELY.
```

⚠️ **Back up `bff-upload.keystore` and its passwords.** It's already git-ignored
(see below) so it won't be committed. If you lose it, you can reset the upload
key via Play Console, but don't make a habit of it.

---

## 2. Build the signed bundle

```bash
cd <repo>/android

# Point buildozer at your keystore (these are read during a release build):
export P4A_RELEASE_KEYSTORE="$PWD/bff-upload.keystore"
export P4A_RELEASE_KEYSTORE_PASSWD="<store password>"
export P4A_RELEASE_KEYALIAS="bffupload"
export P4A_RELEASE_KEYALIAS_PASSWD="<key password>"

buildozer -v android release
```

When it finishes, the bundle is at:

```
android/bin/bunnyfeedingfrenzy-1.0-<archs>-release.aab
```

(There's a `./build_aab.sh` helper that runs steps 1–2 with prompts.)

---

## 3. Upload to Google Play

1. **Play Console** → *Create app* (name, language, **Game**, free/paid).
2. Complete the required forms: privacy policy URL, content rating
   questionnaire, target audience, data-safety, store listing (icon, feature
   graphic, screenshots — use the ones in `../screenshots/`).
3. **Release → Setup → App signing**: keep **Play App Signing** on (default).
4. **Testing → Internal testing → Create release** → upload the `.aab` → add
   testers → roll out. Validate on real devices first.
5. Promote Internal → Closed/Open → Production when you're happy.

For an **update** later: bump `version` and `android.numeric_version` (+1) in
`buildozer.spec`, rebuild, upload.

---

## 4. Caveats / likely first-build fixes

- **pygame recipe.** `requirements` uses p4a's `pygame` (SDL2). If it errors,
  try a newer buildozer/p4a, or pin a known-good pygame recipe. The game imports
  plain `pygame`, so pygame or pygame-ce both satisfy it.
- **numpy / plyer** build via p4a recipes. **audiostream** (for the "Pew" voice
  fire) is the fussiest — it's only needed for `FIRE_MODE = voice`; if it blocks
  the build, drop it from `requirements` and ship with touch / tilt+autofire,
  then add it back later.
- **Target API 34** is set for Play. The first build downloads SDK platform-34 +
  NDK (large, slow). Subsequent builds are fast.
- **App icon / splash**: add `icon.filename` / `presplash.filename` in
  `buildozer.spec` before a public release (render from the title bunny).
- **Accessibility**: this is the selling point — describe the input modes
  (touch, tilt, voice "Pew", autofire, dwell, assistive, difficulty) in the
  store listing.

*Brought to you by R.O.A.R. — Giving everyone a voice. — TSSFAA.com*
