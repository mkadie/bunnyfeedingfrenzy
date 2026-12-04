"""
A small stand-in for the Badgeware builtins, so the badge port can be driven
and screenshotted on a PC (CPython + Pillow), with scripted button presses.

    python tools/badge_sim.py            # runs the scripted tour, writes PNGs
                                         # to tools/sim_out/

It fakes only what backend_badge.py uses: badge (mode/held/pressed/update),
screen (pen, rectangle, clear, blit, text, measure_text, clip), color.rgb,
rect, image (load / image(w, h)), font.<name>, BUTTON_*, HIRES/LORES/VSYNC.
It is NOT the real firmware: it checks the game logic and layout, not
MicroPython compatibility or speed.  The real check is the badge itself.
"""

import builtins
import os
import sys
import time
import types

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "sim_out")
STAGE = os.path.join(ROOT, "tools", "sim_stage")


# -- fake picovector ---------------------------------------------------------
class rect:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h


class _Color:
    def __init__(self, r, g, b, a=255):
        self.rgba = (r, g, b, a)


class color:
    @staticmethod
    def rgb(r, g, b, a=255):
        return _Color(r, g, b, a)


class _Font:
    def __init__(self, name, px):
        self.name = name
        self.height = px
        self._pil = {}

    def pil(self, scale):
        f = self._pil.get(scale)
        if f is None:
            try:
                f = ImageFont.truetype("DejaVuSansMono-Bold.ttf", self.height * scale)
            except OSError:
                f = ImageFont.load_default()
            self._pil[scale] = f
        return f


class font:
    nope = _Font("nope", 8)
    sins = _Font("sins", 10)
    smart = _Font("smart", 12)
    ziplock = _Font("ziplock", 16)


class image:
    def __init__(self, w, h, _im=None):
        self.im = _im if _im is not None else Image.new("RGBA", (w, h), (0, 0, 0, 255))
        self.width, self.height = self.im.size
        self.pen = _Color(255, 255, 255)
        self.font = font.sins
        self.clip = rect(0, 0, self.width, self.height)

    @staticmethod
    def load(path, w=None, h=None):
        im = Image.open(path).convert("RGBA")
        if w and h:
            im = im.resize((w, h))
        return image(0, 0, im)

    def _box(self):
        c = self.clip
        return (c.x, c.y, c.x + c.w, c.y + c.h)

    def _paste(self, src):
        """Alpha-composite an RGBA layer the size of the screen, clipped."""
        mask = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(mask).rectangle([self._box()[0], self._box()[1],
                                        self._box()[2] - 1, self._box()[3] - 1], fill=255)
        clipped = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        clipped.paste(src, (0, 0), mask)
        self.im = Image.alpha_composite(self.im, clipped)

    def clear(self):
        layer = Image.new("RGBA", self.im.size, self.pen.rgba)
        self._paste(layer)

    def rectangle(self, x, y, w, h):
        layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rectangle([x, y, x + w - 1, y + h - 1], fill=self.pen.rgba)
        self._paste(layer)

    def blit(self, src, a, b=None, c=None):
        if isinstance(a, rect) and isinstance(b, rect):
            sr, dr = a, b
            piece = src.im.crop((sr.x, sr.y, sr.x + sr.w, sr.y + sr.h))
        elif isinstance(a, rect):
            dr = a
            piece = src.im
        else:
            piece = src.im
            dr = rect(a, b, piece.width, piece.height)
        flip = dr.w < 0
        w, x = abs(dr.w), dr.x - (abs(dr.w) if flip else 0)
        piece = piece.resize((w, abs(dr.h)), Image.NEAREST)
        if flip:
            piece = piece.transpose(Image.FLIP_LEFT_RIGHT)
        layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        layer.paste(piece, (x, dr.y))
        self._paste(layer)

    def measure_text(self, s, size=1):
        f = self.font.pil(size or 1)
        x0, y0, x1, y1 = f.getbbox(s or " ")
        return (x1, self.font.height * (size or 1))

    def text(self, s, x, y, size=1):
        layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((x, y), s, font=self.font.pil(size or 1), fill=self.pen.rgba)
        self._paste(layer)


BUTTONS = ["BUTTON_A", "BUTTON_B", "BUTTON_C", "BUTTON_UP", "BUTTON_DOWN", "BUTTON_HOME"]


class _Badge:
    def __init__(self):
        self.default_clear = None
        self._mode = 0
        self.now = set()        # buttons down this frame
        self.prev = set()
        self.ticks = 0

    def mode(self, m=None):
        if m is None:
            return self._mode
        self._mode = m
        # Like firmware bw-1.29.0: a mode change installs a NEW screen image.
        w, h = (320, 240) if m & builtins.HIRES else (160, 120)
        builtins.screen = image(w, h)

    def held(self, b=None):
        return b in self.now if b is not None else list(self.now)

    def pressed(self, b=None):
        if b is None:
            return list(self.now - self.prev)
        return b in self.now and b not in self.prev

    def update(self):
        self.prev = set(self.now)


def install():
    bd = _Badge()
    builtins.badge = bd
    builtins.screen = image(160, 120)       # firmware boots in LORES
    builtins.color = color
    builtins.rect = rect
    builtins.image = image
    builtins.font = font
    for i, name in enumerate(BUTTONS):
        setattr(builtins, name, name)
    builtins.HIRES, builtins.LORES, builtins.VSYNC = 1, 2, 4
    return bd


# -- fake time.ticks_* (CPython has none) -------------------------------------
class _Clock:
    ms = 0


def _ticks_ms():
    return _Clock.ms


time.ticks_ms = _ticks_ms
time.ticks_diff = lambda a, b: a - b
time.ticks_add = lambda a, b: a + b


def stage():
    """Lay the app out the way tools/deploy.sh does, then import from there."""
    import subprocess
    subprocess.check_call(["bash", os.path.join(ROOT, "tools", "deploy.sh"),
                           "--stage-only", STAGE])
    return STAGE


def run_tour():
    app = stage()
    bd = install()
    sys.path.insert(0, app)
    import _compat
    _compat.IS_BADGE = True
    _compat.BADGE_APP_DIR = app
    _compat.BADGE_STATE_DIR = os.path.join(OUT, "state")
    os.makedirs(OUT, exist_ok=True)
    for f in ("bunny_settings.json", "bunny_highscores.json"):
        p = os.path.join(_compat.BADGE_STATE_DIR, f)
        if os.path.exists(p):
            os.remove(p)
    os.chdir(app)
    import config
    from backend_badge import BadgewareBackend
    from game import Game
    import game as G
    be = BadgewareBackend()
    g = Game(be)

    frame = [0]

    def step(n=1, hold=()):
        for _ in range(n):
            _Clock.ms += 33
            bd.now = set(hold)
            dt = be.tick()
            g.update(dt, be.poll())
            g.draw()
            be.present()
            frame[0] += 1

    def shot(name):
        builtins.screen.im.convert("RGB").save(os.path.join(OUT, name + ".png"))
        print("shot", name, "phase", g.phase, "pointer", be.pointer())

    step(3)
    assert config.DIFFICULTY == 1, config.DIFFICULTY     # badge default: Easy
    shot("01_title")
    step(1, hold=["BUTTON_B"])          # nearest button from START = start
    step(1)
    assert g.phase == G.PLAYING, g.phase
    step(40)
    shot("02_play")
    step(20, hold=["BUTTON_A"])         # aim left
    p = be.pointer()
    assert p[0] < 160, p
    step(1, hold=["BUTTON_B"])          # throw
    assert g.carrot is not None
    step(4)
    shot("03_throw")
    step(1, hold=["BUTTON_A", "BUTTON_C"])   # pause chord
    step(1)
    assert g.phase == G.PAUSED, g.phase
    shot("04_pause")
    step(1, hold=["BUTTON_A", "BUTTON_C"])   # resume chord
    step(1)
    assert g.phase == G.PLAYING, g.phase
    # lose the game quickly: drop lives and let it end
    g.lives = 1
    g.score = 999
    g._on_life_lost()
    step(1)
    assert g.phase == G.ENTER_NAME, g.phase
    shot("05_name")
    step(1, hold=["BUTTON_UP"]); step(1)     # A -> B
    step(1, hold=["BUTTON_C"]); step(1)      # new slot 'A'
    step(1, hold=["BUTTON_DOWN"]); step(1)   # A -> space? (wraps to ' ')
    step(1, hold=["BUTTON_DOWN"]); step(1)   # -> '9'
    assert g.name_buf == "B9", repr(g.name_buf)
    shot("06_name_typed")
    step(1, hold=["BUTTON_B"]); step(1)
    assert g.phase == G.GAMEOVER, g.phase
    step(10)
    shot("07_gameover")
    # back to the title, open settings with the pointer + B
    g._goto_title()
    be.set_pointer(*G.BTN_SETTINGS[:2])
    step(1, hold=["BUTTON_B"]); step(1)
    assert g.phase == G.CONFIG, g.phase
    shot("08_settings")
    # pick TILT (no stick in the sim -> keys still aim) and AUTO fire
    be.set_pointer(G.BTN_TOUCH[0] + 5, G.BTN_TOUCH[1] + 5)
    step(1, hold=["BUTTON_B"]); step(1)
    assert config.MODE == "tilt", config.MODE
    shot("09_settings_tilt")
    step(10, hold=["BUTTON_C"])
    assert be.pointer()[0] > G.BTN_TOUCH[0] + 5, be.pointer()
    import json
    with open(os.path.join(_compat.BADGE_STATE_DIR, "bunny_settings.json")) as f:
        saved = json.load(f)
    assert saved["mode"] == "tilt", saved
    # AIM FLIP row (badge only): toggle left/right, check it is saved and drawn
    g._goto_config(); step(1)
    assert not config.TILT_INVERT_X
    be.set_pointer(G.BTN_RES1[0] + G.BTN_RES1[2] // 2, G.BTN_RES1[1] + G.BTN_RES1[3] // 2)
    step(1, hold=["BUTTON_B"]); step(1)
    assert config.TILT_INVERT_X and not config.TILT_INVERT_Y
    shot("10_settings_flip")
    with open(os.path.join(_compat.BADGE_STATE_DIR, "bunny_settings.json")) as f:
        saved = json.load(f)
    assert saved["tilt_invert_x"] is True and saved["tilt_invert_y"] is False, saved
    config.TILT_INVERT_X = False
    config._load_settings()                 # a fresh launch reads it back
    assert config.TILT_INVERT_X is True
    # credits page (dedication + donate line), then QUIT from the title
    g._goto_credits(); step(150)
    shot("11_credits")
    g._goto_title(); step(1)
    shot("12_title_quit")
    be.set_pointer(G.BTN_TQUIT[0] + G.BTN_TQUIT[2] // 2, G.BTN_TQUIT[1] + G.BTN_TQUIT[3] // 2)
    step(1, hold=["BUTTON_B"]); step(1)
    assert g.quit_requested, g.phase
    print("tour ok, frames", frame[0])


if __name__ == "__main__":
    run_tour()
