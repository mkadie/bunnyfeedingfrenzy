# Buildozer spec for Bunny Feeding Frenzy (Android).
#
# Run from THIS directory on a Linux build box:
#     cd android && buildozer -v android debug
# The whole game is packaged from the parent folder (source.dir = ..); the
# existing pygame code runs as-is (touch input works, voice mode falls back to
# click since sounddevice isn't available on Android).
#
# See README_BUILD.md for prerequisites and caveats.

[app]
title = Bunny Feeding Frenzy
package.name = bunnyfeedingfrenzy
package.domain = com.tssfaa

# Package the parent project (the actual game lives one level up).
source.dir = ..
source.main = main.py
source.include_exts = py,txt,json,html
# Don't ship the build dir, screenshots, git/editor metadata, or per-user data.
source.exclude_dirs = android, screenshots, .git, .claude, __pycache__, .venv, venv, env, bin
source.exclude_patterns = settings.json, highscores.json

version = 1.0
# versionCode — bump by 1 for every Play Store upload
android.numeric_version = 8

# python3 + pygame (SDL2) + numpy (sound synthesis) + plyer (accelerometer for
# TILT aim).  For the "Pew" VOICE fire mode add `audiostream` here too (the live
# mic source on Android) -- see README_BUILD.md.
#
# Python is PINNED to 3.11 and hostpython3 must match.  The local_recipes/pygame
# override builds pygame-ce 2.4.1 (the stock p4a recipe's pygame 2.1.0 crashes on
# launch with an undefined `pg_has_avx2` symbol -- see local_recipes/pygame).
# numpy 2.3.0 requires Python >= 3.11 to build, so 3.10.x is not an option.
requirements = python3==3.11.5,hostpython3==3.11.5,pygame,numpy,plyer,audiostream,android
# audiostream provides the Android mic for "Pew" VOICE fire (RECORD_AUDIO below).
# `android` ships the helper module plyer needs to resolve the activity class
# (org.kivy.android.PythonActivity) for TILT/accelerometer; without it plyer
# falls back to the obsolete org.renpy.android and the accelerometer is disabled.

# Local recipe overrides p4a's bundled pygame to build pygame-ce 2.4.1 instead
# of upstream pygame 2.1.0 (fixes the on-device dlopen/pg_has_avx2 crash).
p4a.local_recipes = ./local_recipes

orientation = landscape
fullscreen = 1

# Mic permission for the "Pew" voice fire mode (harmless if voice isn't used).
android.permissions = RECORD_AUDIO

# 64-bit + 32-bit. Drop armeabi-v7a if you only target modern devices.
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = 1

# --- Play Store release (.aab) ---------------------------------------------
# `buildozer android release` produces an .aab with this set (vs an .apk).
android.release_artifact = aab
# Google Play target API policy: from 2026-08-31 new apps AND updates must
# target Android 16 (API 36) or higher, so we target 36.  minapi stays at 24
# (Android 7.0) for broad device coverage.
android.api = 36
android.minapi = 24
android.ndk_api = 24
# Release signing is read from env vars at build time (see RELEASE.md):
#   P4A_RELEASE_KEYSTORE, P4A_RELEASE_KEYSTORE_PASSWD,
#   P4A_RELEASE_KEYALIAS,  P4A_RELEASE_KEYALIAS_PASSWD

# Uncomment + provide assets to brand the app:
# icon.filename = %(source.dir)s/android/icon.png
# presplash.filename = %(source.dir)s/android/presplash.png

[buildozer]
log_level = 2
warn_on_root = 1
