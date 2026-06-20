"""
Programmatic 16-bit-style pixel art.

Two authoring styles live here:

* Small props (the carrot) are hand-authored character grids -- see PALETTE and
  Sprite.from_rows.
* The bunnies and bushes are *drawn* at native 32x32-ish resolution with a tiny
  Canvas of filled ellipses + an automatic 1px outline.  Round shapes read as
  much cuter than pixel-doubled 16x16 art, and it's all still plain bitmap data
  that maps directly onto a displayio Bitmap + Palette for the RP2350 port.

Everything faces RIGHT; left-facing variants are mirrored copies.
"""

import config as cfg

# Resolution / detail multiplier for the generated art (1 = 320x240 native,
# 2 = the 640x480 higher-detail set).  Sprites keep LOGICAL w/h (so game logic is
# unchanged) but store pixel data at this multiplier; the backend renders at it.
_RES = max(1, int(getattr(cfg, "RES_SCALE", 1)))


# --------------------------------------------------------------------------
# Char-grid palette (used by the carrot)
# --------------------------------------------------------------------------
PALETTE = {
    '.': (0, 0, 0, 0),
    'K': (60, 48, 54, 255),
    'o': (245, 140, 40, 255),
    'O': (210, 105, 25, 255),
    'G': (96, 184, 84, 255),
    'd': (60, 132, 60, 255),
}


class Sprite:
    """Little bitmap with a transparent colour key.

    `w`/`h` are LOGICAL (320x240-space) dims; `pixels` is the actual bitmap at
    `pw`/`ph` = w/h * _RES.  At _RES=1 logical and pixel sizes are identical.
    """

    __slots__ = ("w", "h", "pw", "ph", "pixels")

    def __init__(self, w, h, pw, ph, pixels):
        self.w = w
        self.h = h
        self.pw = pw          # pixel width  (== w * res)
        self.ph = ph          # pixel height (== h * res)
        self.pixels = pixels  # flat list, len == pw*ph, of (r,g,b,a)

    @classmethod
    def from_rows(cls, rows, res=None):
        if res is None:
            res = _RES
        h = len(rows)
        w = len(rows[0])
        base = []
        for row in rows:
            assert len(row) == w, "ragged sprite row: %r" % (row,)
            for ch in row:
                base.append(PALETTE[ch])
        if res == 1:
            return cls(w, h, w, h, base)
        pw, ph = w * res, h * res
        out = [None] * (pw * ph)
        for y in range(ph):
            srow = (y // res) * w
            for x in range(pw):
                out[y * pw + x] = base[srow + x // res]
        return cls(w, h, pw, ph, out)

    def flipped_h(self):
        out = [None] * (self.pw * self.ph)
        for y in range(self.ph):
            base = y * self.pw
            for x in range(self.pw):
                out[base + (self.pw - 1 - x)] = self.pixels[base + x]
        return Sprite(self.w, self.h, self.pw, self.ph, out)

    def scaled(self, n):
        """Nearest-neighbour enlarge by integer factor n (logical + pixels)."""
        if n == 1:
            return self
        nw, nh, npw, nph = self.w * n, self.h * n, self.pw * n, self.ph * n
        out = [None] * (npw * nph)
        for y in range(nph):
            srow = (y // n) * self.pw
            for x in range(npw):
                out[y * npw + x] = self.pixels[srow + x // n]
        return Sprite(nw, nh, npw, nph, out)


# --------------------------------------------------------------------------
# Colours for the drawn (bunny / bush) sprites
# --------------------------------------------------------------------------
CLEAR = (0, 0, 0, 0)
OUT = (74, 58, 64, 255)        # soft dark outline
BODY = (248, 239, 221, 255)    # cream
SHADE = (222, 206, 181, 255)   # body shade
WHITE = (255, 253, 249, 255)   # tail / belly
PINK = (250, 190, 200, 255)    # inner ear
BLUSH = (255, 168, 180, 255)   # cheeks
EYE = (62, 50, 56, 255)
SPARK = (255, 255, 255, 255)
NOSE = (233, 138, 150, 255)
MOUTH = (206, 92, 112, 255)
GREEN = (104, 186, 92, 255)
GREEN_D = (70, 146, 70, 255)
OUT_G = (42, 94, 48, 255)
CARROT_O = (245, 150, 55, 255)   # carrot body
CARROT_D = (212, 108, 30, 255)   # carrot shade / ridges
CARROT_HI = (255, 184, 96, 255)  # carrot highlight


class Canvas:
    """Drawing surface: filled ellipses + an automatic silhouette outline.

    Authored in LOGICAL coordinates; everything is rendered onto a pixel grid
    `res` times larger, so the same build code produces a higher-detail (smoother)
    sprite set when _RES > 1.
    """

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.res = _RES
        self.pw = w * self.res
        self.ph = h * self.res
        self.px = [CLEAR] * (self.pw * self.ph)

    def set(self, x, y, col):
        # One logical pixel = a res x res block.
        bx, by = int(x * self.res), int(y * self.res)
        for j in range(self.res):
            ry = by + j
            if 0 <= ry < self.ph:
                base = ry * self.pw
                for i in range(self.res):
                    rx = bx + i
                    if 0 <= rx < self.pw:
                        self.px[base + rx] = col

    def ellipse(self, cx, cy, rx, ry, col):
        s = self.res
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        for y in range(max(0, int(cy - ry)), min(self.ph, int(cy + ry) + 1)):
            for x in range(max(0, int(cx - rx)), min(self.pw, int(cx + rx) + 1)):
                dx = (x - cx) / rx
                dy = (y - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    self.px[y * self.pw + x] = col

    def outline(self, col):
        """Add a res-px border around the current silhouette."""
        for _ in range(self.res):
            self._outline_pass(col)

    def _outline_pass(self, col):
        src = self.px[:]
        w, h = self.pw, self.ph
        for y in range(h):
            for x in range(w):
                if src[y * w + x][3] != 0:
                    continue
                hit = False
                for dy in (-1, 0, 1):
                    yy = y + dy
                    if yy < 0 or yy >= h:
                        continue
                    for dx in (-1, 0, 1):
                        xx = x + dx
                        if 0 <= xx < w and src[yy * w + xx][3] != 0:
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    self.px[y * w + x] = col

    def blit_sprite(self, sp, x, y):
        """Stamp another sprite's opaque pixels (pixel-for-pixel) at logical x,y."""
        ox, oy = int(x * self.res), int(y * self.res)
        for pyy in range(sp.ph):
            ty = oy + pyy
            if not (0 <= ty < self.ph):
                continue
            srow, trow = pyy * sp.pw, ty * self.pw
            for pxx in range(sp.pw):
                px = sp.pixels[srow + pxx]
                if px[3]:
                    tx = ox + pxx
                    if 0 <= tx < self.pw:
                        self.px[trow + tx] = px

    def to_sprite(self):
        return Sprite(self.w, self.h, self.pw, self.ph, self.px[:])


def _arc(c, cx, cy, hw, depth, col, thick=1):
    """A parabolic arc (smile / smiling eye), opening upward."""
    for dx in range(-hw, hw + 1):
        yy = cy + depth * (1 - (dx / hw) ** 2)
        for t in range(thick):
            c.set(cx + dx, int(round(yy)) - t, col)


# --------------------------------------------------------------------------
# Bunny poses (32x32, facing right)
# --------------------------------------------------------------------------
def _eye(c, x, y):
    c.ellipse(x, y, 2.0, 2.4, EYE)
    c.set(x + 1, y - 1, SPARK)
    c.set(x + 1, y, SPARK)


# All bunny poses share a 36x36 canvas with a >=2px margin so ears/noses never
# touch the edge (which would clip them and leave the auto-outline no room).
def build_idle():
    c = Canvas(36, 36)
    c.ellipse(9, 24, 3.6, 3.6, WHITE)     # tail
    c.ellipse(13, 30, 5, 3, BODY)         # haunch
    c.ellipse(18, 25, 9, 8, BODY)         # body
    c.ellipse(24, 17, 7.6, 7, BODY)       # head
    c.ellipse(23, 31, 3, 2.4, BODY)       # front paw
    c.ellipse(20, 8, 2.3, 7, BODY)        # back ear
    c.ellipse(26, 8, 2.3, 7, BODY)        # front ear
    c.outline(OUT)
    c.ellipse(18, 31, 5, 1.8, SHADE)      # soft belly shade
    c.ellipse(20, 8, 1.1, 4.6, PINK)      # inner ears
    c.ellipse(26, 8, 1.1, 4.6, PINK)
    c.ellipse(22, 20, 2.2, 1.3, BLUSH)    # cheek
    _eye(c, 26, 16)
    c.set(30, 17, NOSE)                   # nose
    c.set(31, 17, NOSE)
    c.set(30, 18, NOSE)
    c.set(29, 20, MOUTH)                  # tiny smile
    c.set(30, 20, MOUTH)
    return c.to_sprite()


def build_hop():
    c = Canvas(36, 36)
    c.ellipse(7, 22, 3.2, 3.2, WHITE)     # tail
    c.ellipse(10, 26, 5, 2.4, BODY)       # back legs (extended)
    c.ellipse(17, 22, 11, 6, BODY)        # stretched body
    c.ellipse(28, 21, 6.2, 6, BODY)       # head forward
    c.ellipse(32, 25, 2.4, 2, BODY)       # front paw reaching
    c.ellipse(22, 13, 5.5, 2.2, BODY)     # ears swept back
    c.ellipse(25, 11, 5.5, 2.2, BODY)
    c.outline(OUT)
    c.ellipse(22, 13, 3.2, 1.1, PINK)
    c.ellipse(25, 11, 3.2, 1.1, PINK)
    _eye(c, 30, 20)
    c.set(33, 21, NOSE)
    c.set(32, 22, MOUTH)
    return c.to_sprite()


def build_rear():
    c = Canvas(36, 36)
    c.ellipse(11, 31, 3.2, 3.2, WHITE)    # tail
    c.ellipse(16, 31, 6, 3.5, BODY)       # hind legs / base
    c.ellipse(18, 24, 6.2, 8, BODY)       # upright body
    c.ellipse(19, 16, 6.2, 6, BODY)       # head up
    c.ellipse(16, 8, 2.2, 6, BODY)        # ears up
    c.ellipse(22, 8, 2.2, 6, BODY)
    c.ellipse(25, 22, 2.6, 2.4, BODY)     # raised paws
    c.ellipse(25, 26, 2.6, 2.4, BODY)
    c.outline(OUT)
    c.ellipse(16, 8, 1.1, 4.4, PINK)
    c.ellipse(22, 8, 1.1, 4.4, PINK)
    c.ellipse(15, 17, 1.8, 1.2, BLUSH)
    _eye(c, 21, 15)
    c.set(25, 15, NOSE)
    c.set(24, 17, MOUTH)
    return c.to_sprite()


def build_happy():
    c = Canvas(36, 36)
    c.ellipse(9, 24, 3.6, 3.6, WHITE)     # tail
    c.ellipse(18, 26, 9, 8, BODY)         # body
    c.ellipse(18, 17, 8, 7, BODY)         # head (front-facing-ish)
    c.ellipse(12, 19, 2.6, 3.2, BODY)     # raised arms
    c.ellipse(24, 19, 2.6, 3.2, BODY)
    c.ellipse(13, 9, 2.4, 6.5, BODY)      # ears up
    c.ellipse(23, 9, 2.4, 6.5, BODY)
    c.outline(OUT)
    c.ellipse(13, 9, 1.1, 4.6, PINK)
    c.ellipse(23, 9, 1.1, 4.6, PINK)
    c.ellipse(12, 19, 2.0, 1.2, BLUSH)    # cheeks
    c.ellipse(24, 19, 2.0, 1.2, BLUSH)
    # closed happy eyes (^_^)
    for (ex, ey) in ((14, 16), (22, 16)):
        c.set(ex - 1, ey, EYE)
        c.set(ex, ey - 1, EYE)
        c.set(ex + 1, ey, EYE)
    # big smile
    for (sx, sy) in ((15, 20), (16, 21), (17, 21), (18, 21), (19, 21), (20, 20)):
        c.set(sx, sy, MOUTH)
    c.set(17, 19, NOSE)
    return c.to_sprite()


def build_title_bunny(carrot):
    """A big happy bunny holding a carrot -- the intro backdrop."""
    c = Canvas(120, 128)
    c.ellipse(44, 32, 9, 26, BODY)        # ears
    c.ellipse(76, 32, 9, 26, BODY)
    c.ellipse(60, 60, 34, 30, BODY)       # head
    c.ellipse(60, 100, 33, 26, BODY)      # body
    c.ellipse(40, 98, 9, 12, BODY)        # arms / paws
    c.ellipse(80, 98, 9, 12, BODY)
    c.outline(OUT)
    c.ellipse(44, 32, 4, 18, PINK)        # inner ears
    c.ellipse(76, 32, 4, 18, PINK)
    c.ellipse(40, 66, 8, 5, BLUSH)        # cheeks
    c.ellipse(80, 66, 8, 5, BLUSH)
    _arc(c, 47, 54, 5, 3.5, EYE, 2)       # happy smiling eyes
    _arc(c, 73, 54, 5, 3.5, EYE, 2)
    _arc(c, 60, 66, 13, 7, MOUTH, 2)      # big smile
    c.set(59, 60, NOSE)
    c.set(60, 60, NOSE)
    c.set(61, 60, NOSE)
    c.blit_sprite(carrot.scaled(2), 46, 70)   # carrot held up to munch
    return c.to_sprite()


def build_carrot():
    """A plump, leafy carrot pointing down -- the player's ammo."""
    c = Canvas(14, 22)
    c.ellipse(7, 5, 1.5, 4, GREEN)        # leaves
    c.ellipse(4, 6, 1.4, 3, GREEN)
    c.ellipse(10, 6, 1.4, 3, GREEN)
    c.ellipse(7, 10, 4, 3, CARROT_O)      # body, tapering to a tip
    c.ellipse(7, 13, 3.2, 3, CARROT_O)
    c.ellipse(7, 16, 2.2, 2.6, CARROT_O)
    c.ellipse(7, 18, 1.2, 1.9, CARROT_O)
    c.outline(OUT)
    c.ellipse(8.6, 13, 1.8, 4, CARROT_D)  # right-side shade
    c.ellipse(5.4, 11, 1.3, 3, CARROT_HI)  # left highlight
    c.set(6, 12, CARROT_D)                # ridge specks
    c.set(9, 14, CARROT_D)
    c.set(6, 16, CARROT_D)
    c.ellipse(7, 4, 0.8, 2, GREEN_D)      # leaf shading
    return c.to_sprite()


def build_bush():
    c = Canvas(42, 20)
    c.ellipse(10, 13, 8, 6, GREEN)
    c.ellipse(21, 11, 9, 7.5, GREEN)
    c.ellipse(32, 13, 8, 6, GREEN)
    c.ellipse(16, 15, 6, 5, GREEN)
    c.ellipse(27, 15, 6, 5, GREEN)
    c.outline(OUT_G)
    c.ellipse(20, 10, 4, 2.6, GREEN_D)    # highlights / texture
    c.ellipse(30, 12, 3, 2, GREEN_D)
    c.ellipse(11, 12, 3, 2, GREEN_D)
    return c.to_sprite()


# --------------------------------------------------------------------------
# Build the exported sprites once at import.  Bunnies/bushes can be further
# enlarged with config.BUNNY_SCALE (1 = native detailed art).
# --------------------------------------------------------------------------
_s = cfg.BUNNY_SCALE
BUNNY_IDLE = build_idle().scaled(_s)
BUNNY_HOP = build_hop().scaled(_s)
BUNNY_REAR = build_rear().scaled(_s)
BUNNY_HAPPY = build_happy().scaled(_s)
BUSH = build_bush().scaled(_s)
CARROT = build_carrot()
TITLE_BUNNY = build_title_bunny(CARROT).scaled(2)   # big intro backdrop

BUNNY_IDLE_L = BUNNY_IDLE.flipped_h()
BUNNY_HOP_L = BUNNY_HOP.flipped_h()
BUNNY_REAR_L = BUNNY_REAR.flipped_h()
BUNNY_HAPPY_L = BUNNY_HAPPY.flipped_h()
CARROT_L = CARROT.flipped_h()


# --------------------------------------------------------------------------
# Colour variants for the "advanced" bunnies (blue charges Rain, purple Sleep)
# --------------------------------------------------------------------------
def recolor(sprite, mapping):
    """Return a copy with palette colours remapped (old rgba -> new rgba)."""
    return Sprite(sprite.w, sprite.h, sprite.pw, sprite.ph,
                  [mapping.get(p, p) for p in sprite.pixels])


_BLUE_MAP = {BODY: (150, 196, 246, 255), SHADE: (104, 150, 208, 255)}
_PURPLE_MAP = {BODY: (198, 166, 236, 255), SHADE: (152, 120, 202, 255)}
_GOLD_MAP = {BODY: (247, 208, 72, 255), SHADE: (208, 162, 44, 255)}

_RAINBOW = [(232, 60, 60, 255), (255, 150, 40, 255), (250, 222, 60, 255),
            (70, 190, 90, 255), (70, 150, 240, 255), (170, 90, 210, 255)]


def rainbowize(sprite):
    """Recolour the body into horizontal rainbow bands (the extra-carrot bunny)."""
    band = 3 * _RES                       # ~3 logical rows per band
    out = []
    for i, p in enumerate(sprite.pixels):
        if p == BODY or p == SHADE:
            c = _RAINBOW[((i // sprite.pw) // band) % len(_RAINBOW)]
            if p == SHADE:
                c = (int(c[0] * 0.8), int(c[1] * 0.8), int(c[2] * 0.8), 255)
            out.append(c)
        else:
            out.append(p)
    return Sprite(sprite.w, sprite.h, sprite.pw, sprite.ph, out)


_POSES = {"idle": BUNNY_IDLE, "hop": BUNNY_HOP, "rear": BUNNY_REAR,
          "happy": BUNNY_HAPPY}


def _color_set(transform):
    s = {}
    for name, base in _POSES.items():
        spr = transform(base) if transform else base
        s[(name, True)] = spr
        s[(name, False)] = spr.flipped_h()
    return s


# color -> {(pose, facing_right): Sprite}
BUNNY_SETS = {
    "normal": _color_set(None),
    "blue": _color_set(lambda s: recolor(s, _BLUE_MAP)),
    "purple": _color_set(lambda s: recolor(s, _PURPLE_MAP)),
    "gold": _color_set(lambda s: recolor(s, _GOLD_MAP)),
    "rainbow": _color_set(rainbowize),
}


# --------------------------------------------------------------------------
# Cloud power-ups: the outline shows always; the INSIDE fills in when charged.
# --------------------------------------------------------------------------
def build_cloud(fill):
    c = Canvas(46, 26)
    c.ellipse(14, 16, 9, 7, fill)
    c.ellipse(26, 12, 11, 9, fill)
    c.ellipse(37, 16, 8, 7, fill)
    c.ellipse(20, 19, 7, 6, fill)
    c.ellipse(31, 19, 7, 6, fill)
    c.outline(OUT)
    return c.to_sprite()


def build_cloud_outline():
    filled = build_cloud(WHITE)
    # keep only the outline; clear the interior
    return Sprite(filled.w, filled.h, filled.pw, filled.ph,
                  [CLEAR if p == WHITE else p for p in filled.pixels])


CLOUD_OUTLINE = build_cloud_outline()
CLOUD_RAIN = build_cloud((168, 200, 240, 255))     # charged: interior light blue
CLOUD_SLEEP = build_cloud((184, 152, 226, 255))    # charged: interior purple
