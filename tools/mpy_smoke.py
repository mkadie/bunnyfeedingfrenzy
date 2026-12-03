"""
Run the staged badge app's game logic under real MicroPython (unix port),
with no-op stand-ins for the Badgeware drawing builtins.  Catches anything the
badge's Python cannot do (missing modules, CPython-only syntax or calls)
before it reaches the badge.  Drawing is recorded, not rendered.

    tools/deploy.sh --stage-only tools/sim_stage
    micropython tools/mpy_smoke.py tools/sim_stage /tmp/state
"""

import builtins
import os
import sys
import time

APP = sys.argv[1]
STATE = sys.argv[2]


class rect:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h


class _C:
    def __init__(self, *a):
        self.a = a


class color:
    @staticmethod
    def rgb(*a):
        return _C(*a)


class _Font:
    def __init__(self, h):
        self.height = h


class font:
    nope = _Font(8)
    sins = _Font(10)
    smart = _Font(12)
    ziplock = _Font(16)


CALLS = {}


class image:
    def __init__(self, w, h):
        self.width, self.height = w, h
        self.pen = None
        self.font = font.sins
        self.clip = rect(0, 0, w, h)

    @staticmethod
    def load(path, w=None, h=None):
        os.stat(path)              # must exist
        return image(w or 8, h or 8)

    def _n(self, k):
        CALLS[k] = CALLS.get(k, 0) + 1

    def clear(self):
        self._n("clear")

    def rectangle(self, x, y, w, h):
        assert type(x) is int and type(w) is int, (x, w)
        self._n("rectangle")

    def blit(self, *a):
        self._n("blit")

    def measure_text(self, s, size=1):
        return (len(s) * 6 * size, self.font.height * size)

    def text(self, s, x, y, size=1):
        assert type(x) is int and type(y) is int, (x, y)
        self._n("text")


class _Badge:
    def __init__(self):
        self.default_clear = None
        self.now = set()
        self.prev = set()

    def mode(self, m=None):
        return 0

    def held(self, b=None):
        return b in self.now

    def pressed(self, b=None):
        return b in self.now and b not in self.prev

    def update(self):
        self.prev = set(self.now)


bd = _Badge()
builtins.badge = bd
builtins.screen = image(320, 240)
builtins.color = color
builtins.rect = rect
builtins.image = image
builtins.font = font
for n in ("BUTTON_A", "BUTTON_B", "BUTTON_C", "BUTTON_UP", "BUTTON_DOWN", "BUTTON_HOME"):
    setattr(builtins, n, n)
builtins.HIRES, builtins.LORES, builtins.VSYNC = 1, 2, 4

sys.path.insert(0, APP)
os.chdir(APP)
import _compat
assert _compat.IS_BADGE
_compat.BADGE_APP_DIR = APP
_compat.BADGE_STATE_DIR = STATE
for f in ("bunny_settings.json", "bunny_highscores.json"):
    try:
        os.remove(STATE + "/" + f)
    except OSError:
        pass

import config
import game as G
from backend_badge import BadgewareBackend

assert config.MODE == "keys" and config.FIRE_MODE == "button", (config.MODE, config.FIRE_MODE)
be = BadgewareBackend()
g = G.Game(be)


def step(n=1, hold=()):
    for _ in range(n):
        time.sleep_ms(20)
        bd.now = set(hold)
        dt = be.tick()
        g.update(dt, be.poll())
        g.draw()
        be.present()


step(3)
step(1, ("BUTTON_B",)); step(1)
assert g.phase == G.PLAYING, g.phase
step(150)                                  # let bunnies come out and hop
assert g.bunnies, "no bunnies spawned"
step(15, ("BUTTON_A",))
step(1, ("BUTTON_B",))
assert g.carrot is not None
step(40)
step(1, ("BUTTON_A", "BUTTON_C")); step(1)
assert g.phase == G.PAUSED
step(1, ("BUTTON_A", "BUTTON_C")); step(1)
assert g.phase == G.PLAYING
g.lives = 1; g.score = 500
g._on_life_lost(); step(1)
assert g.phase == G.ENTER_NAME
step(1, ("BUTTON_UP",)); step(1)
step(1, ("BUTTON_C",)); step(1)
step(1, ("BUTTON_B",)); step(1)
assert g.phase == G.GAMEOVER, g.phase
step(5)
g._goto_title()
be.set_pointer(*G.BTN_SETTINGS[:2])
step(1, ("BUTTON_B",)); step(1)
assert g.phase == G.CONFIG
for rect_, (label, mode) in zip(G.AIM_RECTS, be.AIM_OPTIONS):
    be.set_pointer(rect_[0] + 4, rect_[1] + 4)
    step(1, ("BUTTON_B",)); step(1)
    assert config.MODE == mode, (config.MODE, mode)
    step(5, ("BUTTON_C",))
for i, (label, mode) in enumerate(be.FIRE_OPTIONS):
    r = g._fire_btn(i)
    be.set_pointer(r[0] + 4, r[1] + 4)
    step(1, ("BUTTON_B",)); step(1)
    assert config.FIRE_MODE == mode, (config.FIRE_MODE, mode)
# play a while in each fire mode
g.start()
step(120)
g._goto_title()
g._open_help(); step(2)
for _ in range(len(G.HELP_PAGES)):
    step(1, ("BUTTON_B",)); step(1)
assert g.phase == G.TITLE, g.phase
g.phase = G.CREDITS; step(5)
import json
print("tables", json.load(open(STATE + "/bunny_highscores.json")))
print("settings", json.load(open(STATE + "/bunny_settings.json")))
print("calls", CALLS)
print("MICROPYTHON SMOKE OK")
