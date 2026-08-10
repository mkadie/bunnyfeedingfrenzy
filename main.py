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
    # iOS sandbox home is writable; Documents is the standard spot for saves.
    _ios_data = os.path.expanduser("~/Documents")
    try:
        os.makedirs(_ios_data, exist_ok=True)
    except OSError:
        _ios_data = os.path.expanduser("~")
    os.environ.setdefault("BFF_DATA_DIR", _ios_data)

# Make sibling modules importable no matter how we're launched.  pygame-ios runs
# this file as app/<pkg>/__main__.py, so the package's own directory is NOT on
# sys.path and absolute imports (`from backend import ...`) would fail.  Harmless
# on desktop/Android where the dir is already first on the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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
#
# Crash visibility: TestFlight testers have no dev tools, and iOS buries Python
# tracebacks in a generic crash report.  So any exception (at setup or in a
# frame) is written to ~/Documents/bff_error.log AND painted on screen, instead
# of crashing to the springboard -- a tester can just screenshot it.
if sys.platform == "ios":
    _ios_be = None
    _ios_game = None
    _ios_error = None

    def _ios_log_error(tb):
        try:
            with open(os.path.expanduser("~/Documents/bff_error.log"), "w") as f:
                f.write(tb)
        except OSError:
            pass

    def _ios_show_error(tb):
        """Best-effort on-screen traceback (own display; no game backend needed)."""
        try:
            import pygame
            if not pygame.get_init():
                pygame.init()
            screen = pygame.display.get_surface() or pygame.display.set_mode((0, 0))
            screen.fill((20, 20, 32))
            font = pygame.font.Font(None, 20)   # bundled font; SysFont needs fontconfig
            y = 12
            for line in tb.splitlines()[-26:]:
                screen.blit(font.render(line[:84], True, (255, 120, 120)), (8, y))
                y += 22
            pygame.display.flip()
        except Exception:
            pass

    try:
        _ios_be = PygameBackend()
        _ios_game = Game(_ios_be)
    except Exception:
        import traceback
        _ios_error = traceback.format_exc()
        _ios_log_error(_ios_error)

    def _ios_tick():
        global _ios_error
        if _ios_error is not None:
            _ios_show_error(_ios_error)
            return
        try:
            _step(_ios_be, _ios_game)
        except Exception:
            import traceback
            _ios_error = traceback.format_exc()
            _ios_log_error(_ios_error)
            _ios_show_error(_ios_error)


# Desktop / embedded entry point.  Skipped on iOS (pygame-ios renames this file
# to __main__.py, so guard on the platform, not just __name__).
if __name__ == "__main__" and sys.platform != "ios":
    main()
