#!/usr/bin/env bash
# Build a signed Play Store .aab for Bunny Feeding Frenzy.
#
# Run on Linux / WSL AFTER the one-time system setup in RELEASE.md
# (sudo apt install ... ; pip install --user buildozer cython).
#
#   cd android && ./build_aab.sh
#
# Creates the upload keystore on first run, then builds the release bundle.
set -euo pipefail
cd "$(dirname "$0")"

KEYSTORE="$PWD/bff-upload.keystore"
ALIAS="bffupload"

# buildozer's Gradle needs JDK 17 (newer default JDKs break the build).
if [ -d /usr/lib/jvm/java-17-openjdk-amd64 ]; then
    export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
    export PATH="$JAVA_HOME/bin:$PATH"
fi

# buildozer in a venv (Ubuntu 24.04 blocks system pip -- PEP 668).  Prefer the
# project's ~/bff-venv if it already has buildozer; else make a dedicated one.
if ! command -v buildozer >/dev/null 2>&1; then
    if [ -x "$HOME/bff-venv/bin/buildozer" ]; then
        VENV="$HOME/bff-venv"
    else
        VENV="$HOME/.bff-buildozer-venv"
        if [ ! -x "$VENV/bin/buildozer" ]; then
            echo "Setting up buildozer in a virtualenv at $VENV ..."
            python3 -m venv "$VENV"
            "$VENV/bin/pip" install --upgrade pip buildozer cython
        fi
    fi
    # shellcheck disable=SC1091
    source "$VENV/bin/activate"
fi

if [ ! -f "$KEYSTORE" ]; then
    echo "No upload keystore yet -- creating $KEYSTORE"
    echo "Choose a store password and a key password (SAVE THEM!)."
    keytool -genkey -v -keystore "$KEYSTORE" -alias "$ALIAS" \
        -keyalg RSA -keysize 2048 -validity 10000
fi

export P4A_RELEASE_KEYSTORE="$KEYSTORE"
export P4A_RELEASE_KEYALIAS="$ALIAS"

# Passwords: honour env vars if already set (works without an interactive TTY,
# e.g. `P4A_RELEASE_KEYSTORE_PASSWD=... P4A_RELEASE_KEYALIAS_PASSWD=... ./build_aab.sh`);
# otherwise prompt (hidden).  Run in a real terminal for the prompt to work.
if [ -z "${P4A_RELEASE_KEYSTORE_PASSWD:-}" ]; then
    read -r -s -p "Keystore store password: " P4A_RELEASE_KEYSTORE_PASSWD; echo
fi
if [ -z "${P4A_RELEASE_KEYALIAS_PASSWD:-}" ]; then
    read -r -s -p "Key ($ALIAS) password:    " P4A_RELEASE_KEYALIAS_PASSWD; echo
fi
export P4A_RELEASE_KEYSTORE_PASSWD P4A_RELEASE_KEYALIAS_PASSWD

echo "Building release .aab (first run downloads the SDK/NDK -- be patient)..."
buildozer -v android release

echo
echo "Done. Bundle:"
ls -1 bin/*.aab 2>/dev/null || echo "  (check buildozer output above for errors)"
