"""
Screenshots for the guides: the badge app on a PC (badge_sim's fake Badgeware, the real
sprite sheet, a stand-in font), with a Qw/ST Pad plugged in and advanced bunnies on.

    python tools/doc_shots.py <out dir>      # writes bff_*.png there
"""

import os
import random
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import badge_sim as sim  # noqa: E402
from pad_sim import FakePad  # noqa: E402


def main(out):
    out = os.path.abspath(out)
    os.makedirs(out, exist_ok=True)
    app = sim.stage()
    sim.install()
    sys.path.insert(0, app)
    import _compat
    _compat.IS_BADGE = True
    _compat.BADGE_APP_DIR = app
    _compat.BADGE_STATE_DIR = tempfile.mkdtemp()
    os.chdir(app)
    sys.modules["machine"] = types.SimpleNamespace(reset=lambda: None)
    import builtins
    import config
    import backend_badge
    import game as G
    random.seed(7)
    pad = FakePad()
    backend_badge.make_pad = lambda: pad
    be = backend_badge.BadgewareBackend()
    g = G.Game(be)

    def run(n=1, down=None):
        for _ in range(n):
            if down is not None:
                pad.down = set(down)
            sim._Clock.ms += 33
            dt = be.tick()
            g.update(dt, be.poll())
            g.draw()
            be.present()

    def shot(name):
        builtins.screen.im.convert("RGB").save(os.path.join(out, "bff_%s.png" % name))
        print("wrote bff_%s.png (phase %s)" % (name, g.phase))

    run(3, down=())
    shot("title")

    for _ in range(2):                                  # START -> CREDITS -> SETTINGS
        run(1, down={"L"}); run(1, down=())
    run(1, down={"+"}); run(2, down=())
    run(1, down={"U"}); run(1, down=())                 # BACK -> FLIP L/R
    shot("settings")

    g._goto_title(); run(1)
    g.start()
    g.level = 3
    g.reprieve = g.start_grace = 0.0
    config.PURPLE_CHANCE = config.BLUE_CHANCE = 0.35
    g.rain_ready = True                                 # a charged Rain cloud
    from entities import Bunny
    for i, col in enumerate(("blue", "purple", "normal")):   # one of each, staggered
        bush = g.bushes[(i * 2 + 1) % len(g.bushes)]
        g.bunnies.append(Bunny(bush.cx, bush.y, g.level, col))
        run(12)
    g.spawn_timer = 99.0
    run(25)
    g.score = 120
    hop = [b for b in g.bunnies if b.state == b.HOPPING]
    target = hop[0] if hop else None
    if target is not None:
        x, y = target.draw_pos()
        be._mouse = (int(x) + 16, int(y) + 12)
        g._on_fire(*be._mouse)
    run(12)
    shot("play")

    run(1, down={"L", "R"}); run(2, down=())            # pause chord
    shot("pause")
    run(1, down={"-"}); run(2, down=())                 # - : quit to menu?
    shot("quit")

    g._goto_title(); run(1)
    g._open_help(); run(1)
    shot("help")

    g.score = 0
    g._show_gameover(); run(int(6 / 0.033))            # past the "please wait" lock
    shot("gameover")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "screenshots_out")
