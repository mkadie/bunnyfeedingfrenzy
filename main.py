"""
Bunny Feeding Frenzy -- desktop entry point.

    python main.py

The game loop here is intentionally tiny: create a backend, build the Game,
then pump input -> update -> draw -> present.  The embedded RP2350 port reuses
game.py / entities.py / pixelart.py / config.py unchanged and only swaps the
backend and this loop.
"""

import os
import sys

# On mobile the app bundle is read-only -- point our writable data (settings,
# high scores) at the app's private storage so saves work.  Must happen before
# importing config/game.
if "ANDROID_ARGUMENT" in os.environ:
    # python-for-android: ANDROID_PRIVATE is the app's private files dir.
    os.environ.setdefault(
        "BFF_DATA_DIR",
        os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~"))
elif sys.platform == "ios":
    # kivy-ios: the sandbox home is writable; Documents is the standard spot.
    _ios_data = os.path.expanduser("~/Documents")
    try:
        os.makedirs(_ios_data, exist_ok=True)
    except OSError:
        _ios_data = os.path.expanduser("~")
    os.environ.setdefault("BFF_DATA_DIR", _ios_data)

from backend import PygameBackend
from game import Game


def _step(be, game):
    """Run exactly one frame: input -> update -> draw -> present.

    Returns False once the game wants to exit (a quit event, or Esc from the
    title screen).  Shared by the desktop blocking loop and the iOS per-frame
    callback so both drive the game identically."""
    dt = be.tick()
    events = be.poll()
    for ev in events:
        if ev[0] == "quit":
            return False
    game.update(dt, events)
    game.draw()
    be.present()
    return not game.quit_requested


def main():
    be = PygameBackend()
    game = Game(be)
    try:
        while _step(be, game):
            pass
    finally:
        be.quit()


# On iOS (packaged with pygame-ios) the native SDL run loop drives the game one
# frame at a time via a module-scope `_ios_tick` -- a blocking while-loop would
# hang the iOS UI.  Set up the game once here and expose the per-frame callback;
# do NOT enter the desktop loop below.
if sys.platform == "ios":
    _ios_be = PygameBackend()
    _ios_game = Game(_ios_be)

    def _ios_tick():
        _step(_ios_be, _ios_game)


# Desktop / embedded entry point.  Skipped on iOS (pygame-ios renames this file
# to __main__.py, so guard on the platform, not just __name__).
if __name__ == "__main__" and sys.platform != "ios":
    main()
