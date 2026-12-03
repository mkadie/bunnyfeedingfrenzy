"""
Platform shims so the shared game files run on CPython (desktop / Android) and
on MicroPython (the Badgeware Tufty 2350 badge).

MicroPython has no os.environ and no os.path, so every file path the game
builds goes through here instead.  On the badge the app folder is read-only
while the app runs from it is not guaranteed, so writable data (settings,
high scores) goes under /state, next to the stock apps' State files.
"""

import os
import sys

IS_BADGE = sys.implementation.name == "micropython"

try:
    _ENV = os.environ
except AttributeError:          # MicroPython
    _ENV = {}


def getenv(name, default=None):
    return _ENV.get(name, default)


def is_android():
    return "ANDROID_ARGUMENT" in _ENV


def dirname(path):
    i = path.rfind("/")
    j = path.rfind("\\")
    i = max(i, j)
    if i < 0:
        return "."
    return path[:i] if i > 0 else path[:1]


def join(*parts):
    out = ""
    for p in parts:
        if not out or p.startswith("/"):
            out = p
        elif out.endswith("/") or out.endswith("\\"):
            out = out + p
        else:
            out = out + "/" + p
    return out


def app_dir():
    """Folder that holds the game's source and bundled files."""
    if IS_BADGE:
        return BADGE_APP_DIR
    return dirname(os.path.abspath(__file__))


# Set by the badge entry point before the game modules are imported.
BADGE_APP_DIR = "/system/apps/bunny_feeding_frenzy"
BADGE_STATE_DIR = "/state"


def data_path(name):
    """Writable location for a data file (settings.json, highscores.json)."""
    if IS_BADGE:
        try:
            os.stat(BADGE_STATE_DIR)
        except OSError:
            try:
                os.mkdir(BADGE_STATE_DIR)
            except OSError:
                pass
        return join(BADGE_STATE_DIR, "bunny_" + name)
    base = getenv("BFF_DATA_DIR") or app_dir()
    return join(base, name)


def bundled_path(*parts):
    """Read-only file shipped with the game (Sponsors.txt, screenshots...)."""
    return join(app_dir(), *parts)
