"""
The Qw/ST Pad path of the badge backend, on a PC: badge_sim's fake builtins plus a
fake pad, scripted.  Checks the button mapping, the launch-press block, the aim
profile (pad -> TILT, falling back to the keys without a stick), - held = recentre,
L+R = pause, and + and - held together only throw (no reset).

    python tools/pad_sim.py
"""

import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import badge_sim as sim  # noqa: E402  (fakes the Badgeware builtins and time.ticks_*)


class FakePad:
    def __init__(self):
        self.down = set()
        self.held = None

    @property
    def alive(self):
        return self.held is not None

    def poll(self, now=None):
        self.held = set(self.down)
        return self.held


def main():
    app = sim.stage()
    bd = sim.install()
    sys.path.insert(0, app)
    import _compat
    _compat.IS_BADGE = True
    _compat.BADGE_APP_DIR = app
    _compat.BADGE_STATE_DIR = os.path.join(sim.OUT, "pad_state")
    os.makedirs(_compat.BADGE_STATE_DIR, exist_ok=True)
    for f in os.listdir(_compat.BADGE_STATE_DIR):
        os.remove(os.path.join(_compat.BADGE_STATE_DIR, f))
    os.chdir(app)
    resets = []
    sys.modules["machine"] = types.SimpleNamespace(reset=lambda: resets.append(sim._Clock.ms))
    import config
    import backend_badge
    pad = FakePad()
    pad.down = {"+"}                          # the + that launched the game
    backend_badge.make_pad = lambda: pad
    be = backend_badge.BadgewareBackend()

    def frames(n=1, down=None):
        ev = []
        for _ in range(n):
            if down is not None:
                pad.down = set(down)
            sim._Clock.ms += 33
            be.tick()
            ev += be.poll()
            be.present()
        return ev

    ev = frames(5)
    assert config.MODE == "tilt", config.MODE         # pad, no cap: TILT
    assert not [e for e in ev if e[0] == "down"], ev  # the launch + is ignored
    frames(1, down=())
    ev = frames(1, down={"+"})
    assert [e for e in ev if e[0] == "down"], ev       # + throws
    frames(1, down=())
    ev = frames(1, down={"-"})
    assert [e for e in ev if e[0] == "down"], ev       # - throws too
    frames(1, down=())
    x0 = be.pointer()[0]
    frames(15, down={"A"})                             # face A = right (no stick: keys aim)
    assert be.pointer()[0] > x0 + 5, (x0, be.pointer())
    frames(15, down={"Y"})                             # face Y = left
    x1 = be.pointer()
    frames(1, down=())
    ev = frames(2, down={"L", "R"})                    # pause chord
    assert ("char", " ") in ev, ev
    frames(1, down=())
    frames(int(backend_badge.PAD_RECAL_MS / 33) + 3, down={"-"})
    centre = (be.W // 2, (config.ground_top_y() + be.H - config.BOTTOM_MARGIN) // 2)
    assert be.pointer() == centre and x1 != centre, (x1, be.pointer())
    frames(1, down=())
    assert not resets
    frames(int(3000 / 33), down={"+", "-"})            # both throws held 3 s: no reset
    assert not resets, "+ and - held must not reset the game"
    pad.held = None
    print("pad sim ok: mode %s, pointer %s, no reset on + and -" % (config.MODE, be.pointer()))
    menus(be, pad, config)


def menus(be, pad, config):
    """The game's own screens with the pad: directions step between buttons, + clicks,
    a short - goes back (on the title: out of the game), and the words say +."""
    import backend_badge
    import game as G
    pad.down = set()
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

    def tap(*keys):
        run(1, down=set(keys))
        run(1, down=())

    def shot(name):                     # tools/sim_out/pad_*.png, to look at the words
        import builtins
        builtins.screen.im.convert("RGB").save(os.path.join(sim.OUT, "pad_" + name + ".png"))

    c = G._centre
    run(3, down=())
    assert g.phase == G.TITLE and be.pointer() == c(G.BTN_START), be.pointer()
    assert g.hints["start"] == be.PAD_HINTS["start"], g.hints["start"]
    shot("title")
    tap("R")
    assert be.pointer() == c(G.BTN_HELP), be.pointer()
    tap("Y"); tap("L")                                  # face Y = left, then the d-pad
    assert be.pointer() == c(G.BTN_SETTINGS), be.pointer()
    tap("+")
    run(1)
    assert g.phase == G.CONFIG and be.pointer() == c(G.BTN_BACK), (g.phase, be.pointer())
    tap("U")
    assert be.pointer() == c(G.BTN_RES1), be.pointer()  # FLIP L/R
    shot("settings")
    assert config.MODE == "tilt" and not config.TILT_INVERT_X
    head_x = config.HEAD_INVERT_X
    tap("+")
    assert config.TILT_INVERT_X and config.HEAD_INVERT_X == head_x   # the tilt pair only
    tap("+")
    assert not config.TILT_INVERT_X
    run(int(backend_badge.PAD_RECAL_MS / 33) + 3, down={"-"})    # held: recentre, not back
    run(1, down=())
    assert g.phase == G.CONFIG, g.phase
    tap("-")
    run(1)
    assert g.phase == G.TITLE and be.pointer() == c(G.BTN_START), (g.phase, be.pointer())
    tap("+")
    assert g.phase == G.PLAYING, g.phase
    tap("L", "R")                                       # pause chord
    run(1)
    assert g.phase == G.PAUSED and be.pointer() == (160, 60), (g.phase, be.pointer())
    assert g.hints["resume"] == be.PAD_HINTS["resume"]
    shot("pause")
    tap("-")
    run(1)
    assert g.phase == G.CONFIRM_QUIT and be.pointer() == c(G.BTN_YES), (g.phase, be.pointer())
    tap("+")
    run(1)
    assert g.phase == G.TITLE, g.phase
    assert not g.quit_requested
    tap("-")
    assert g.quit_requested, "- on the title leaves the game"
    pad.held = None
    print("pad menus ok: title, settings, flip, pause, quit")


if __name__ == "__main__":
    main()
