"""
Bunny Feeding Frenzy -- Badgeware (Tufty 2350) app entry.

The launcher imports this package from /system/apps/bunny_feeding_frenzy (the
folder name is the menu name).  Same loop as the desktop main.py: poll ->
update -> draw -> present, with BadgewareBackend in place of pygame.
HOME returns to the launcher (the firmware's interrupt resets the badge).
"""

import gc
import os
import sys

APP_DIR = "/system/apps/bunny_feeding_frenzy"
os.chdir(APP_DIR)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import _compat  # noqa: E402

_compat.BADGE_APP_DIR = APP_DIR

from backend_badge import BadgewareBackend  # noqa: E402
from game import Game  # noqa: E402

gc.collect()


def main():
    be = BadgewareBackend()
    game = Game(be)
    gc.collect()
    print("[bff] started, free %d" % gc.mem_free())
    try:
        while True:
            dt = be.tick()
            events = be.poll()
            game.update(dt, events)
            game.draw()
            be.present()
            if game.quit_requested:
                break
    finally:
        be.quit()


main()
