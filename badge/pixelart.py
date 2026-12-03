"""
Badge stand-in for pixelart.py.

The desktop pixelart.py draws every sprite in code as RGBA tuple lists -- too
heavy for MicroPython.  tools/bake_sprites.py runs that code on the PC and
packs the result into assets/sprites.png + sprite_index.py; this module exposes
the same names the game uses (BUSH, CARROT, BUNNY_SETS, ...) as small Sprite
handles into that sheet.  The deploy step installs it as `pixelart.py` in the
badge app folder, in place of the desktop one.
"""

import sprite_index as _idx


class Sprite:
    """A rectangle of the shared sheet.  w/h are logical (== pixel) size."""

    __slots__ = ("name", "x", "y", "w", "h", "scale")

    def __init__(self, name, scale=1):
        x, y, w, h = _idx.SPRITES[name]
        self.name = name
        self.x = x
        self.y = y
        self.scale = scale
        self.w = w * scale
        self.h = h * scale


SHEET = _idx.SHEET

BUSH = Sprite("BUSH")
CARROT = Sprite("CARROT")
CARROT_L = Sprite("CARROT_L")
CLOUD_OUTLINE = Sprite("CLOUD_OUTLINE")
CLOUD_RAIN = Sprite("CLOUD_RAIN")
CLOUD_SLEEP = Sprite("CLOUD_SLEEP")
TITLE_BUNNY = Sprite("TITLE_BUNNY_1X", 2)   # baked at 1x, drawn 2x

# colour -> {(pose, facing_right): Sprite}
BUNNY_SETS = {}
for _colour, _entries in _idx.BUNNY_SETS.items():
    BUNNY_SETS[_colour] = {key: Sprite(name) for key, name in _entries}

BUNNY_IDLE = BUNNY_SETS["normal"][("idle", True)]
BUNNY_HOP = BUNNY_SETS["normal"][("hop", True)]
BUNNY_REAR = BUNNY_SETS["normal"][("rear", True)]
BUNNY_HAPPY = BUNNY_SETS["normal"][("happy", True)]
BUNNY_IDLE_L = BUNNY_SETS["normal"][("idle", False)]
