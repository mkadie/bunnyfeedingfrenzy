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


if __name__ == "__main__":
    main()
