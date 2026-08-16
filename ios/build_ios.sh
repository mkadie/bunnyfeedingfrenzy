#!/usr/bin/env bash
#
# Stage a clean copy of the game and wrap it into an Xcode project with
# pygame-ios.  RUN THIS ON THE MAC (Scaleway), not on Linux.
#
#   cd ios && ./build_ios.sh
#
# It creates ./stage (only the files the app needs at runtime), then runs
# pygame_ios from there.  The generated Xcode project lands in ./stage.
# See README_BUILD.md for the full walkthrough and the App Store steps.

set -euo pipefail

# --- Config ----------------------------------------------------------------
PYGAME_CE_VERSION="2.5.6"          # latest version the pygame-ios template supports
ENTRY="main.py"                    # pygame-ios renames this to __main__.py
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"      # project root (the parent of ios/)
STAGE="$HERE/stage"

# --- Stage a clean source tree --------------------------------------------
# Keep: all *.py, the screenshots/*.png the in-game HELP screen shows, any data.
# Drop: build dirs, docs, per-user state, VCS/editor metadata, dev-only scripts.
echo "Staging a clean copy into $STAGE ..."
rm -rf "$STAGE"
mkdir -p "$STAGE"
rsync -a \
  --exclude '.git' \
  --exclude '.claude' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude '.venv' --exclude 'venv' --exclude 'env' --exclude 'bin' \
  --exclude 'android' \
  --exclude 'aws' \
  --exclude 'ios' \
  --exclude 'docs' \
  --exclude '*.md' \
  --exclude '.gitignore' \
  --exclude 'settings.json' \
  --exclude 'settings.json.phonebak' \
  --exclude 'highscores.json' \
  --exclude 'screenshots/make_help_shots.py' \
  "$SRC/" "$STAGE/"

echo "Staged files:"
( cd "$STAGE" && find . -maxdepth 2 -type f | sort )

# --- Wrap with pygame-ios --------------------------------------------------
if ! command -v pygame_ios >/dev/null 2>&1; then
  echo
  echo "pygame_ios not found.  Install it first:  pip install pygame-ios"
  echo "Then re-run this script."
  exit 1
fi

echo
echo "Running pygame_ios (pygame-ce $PYGAME_CE_VERSION) ..."
cd "$STAGE"
pygame_ios . "$ENTRY" "$PYGAME_CE_VERSION"

echo
echo "Done.  Xcode project is in $STAGE."
echo "Next (see ios/README_BUILD.md Phase 7-9):"
echo "  * bundle id     com.kadie.bunnyfeedingfrenzy   (NOT the Android com.tssfaa)"
echo "  * project/scheme BunnyFeedingFrenzy"
echo "  * Universal (1,2), iOS 15, landscape-only, no bitcode, STRIP_*=NO"
echo "  * Info.plist: ITSAppUsesNonExemptEncryption=false; no cam/mic/motion keys"
echo "  * 1024x1024 icon with NO alpha (sips -g hasAlpha)"
echo "  * Archive + export/upload with the App Store Connect .p8 API key"
