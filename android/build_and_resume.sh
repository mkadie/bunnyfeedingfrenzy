#!/usr/bin/env bash
# Build the signed .aab and resume the Claude Code session with the output.
#
# Usage (from any directory, after exiting Claude):
#   ~/bff/android/build_and_resume.sh
#
# What it does:
#   1. Prompts for keystore passwords (before any output redirection)
#   2. Runs buildozer android release, capturing output to ~/bff_build_result.txt
#   3. Prints pass/fail summary
#   4. Resumes the Claude Code session with the build output as the first message

set -uo pipefail

RESULT="$HOME/bff_build_result.txt"
CLAUDE_PROJECT="/mnt/c/Users/live/OneDrive/assistive/git/games/bunny_feeding_frenzy"
KEYSTORE="$HOME/bff/android/bff-upload.keystore"
ALIAS="bffupload"

# ── passwords (must be read before redirecting output) ──────────────────────
read -r -s -p "Keystore store password: " STOREPW; echo
read -r -s -p "Key ($ALIAS) password:    " KEYPW;   echo

export P4A_RELEASE_KEYSTORE="$KEYSTORE"
export P4A_RELEASE_KEYSTORE_PASSWD="$STOREPW"
export P4A_RELEASE_KEYALIAS="$ALIAS"
export P4A_RELEASE_KEYALIAS_PASSWD="$KEYPW"

# ── build ────────────────────────────────────────────────────────────────────
source ~/bff-venv/bin/activate
cd ~/bff/android

echo "=== build started $(date) ===" | tee "$RESULT"
buildozer -v android release 2>&1 | tee -a "$RESULT"
BUILD_EXIT=${PIPESTATUS[0]}

echo "" | tee -a "$RESULT"
if [ "$BUILD_EXIT" -eq 0 ]; then
    echo "=== BUILD SUCCEEDED ===" | tee -a "$RESULT"
    ls -lh bin/*.aab 2>/dev/null | tee -a "$RESULT"
else
    echo "=== BUILD FAILED (exit $BUILD_EXIT) ===" | tee -a "$RESULT"
fi

# ── resume Claude ─────────────────────────────────────────────────────────────
cd "$CLAUDE_PROJECT"
echo ""
echo "Resuming Claude session..."
claude -c "Here is the result of build_and_resume.sh (full log also at ~/bff_build_result.txt):

$(cat "$RESULT")"
