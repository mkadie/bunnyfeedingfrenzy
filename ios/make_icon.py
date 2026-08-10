"""Generate a 1024x1024, NO-ALPHA iOS app icon from the game's own art.

Renders pixelart.TITLE_BUNNY (the happy bunny holding a carrot) onto a sky +
grass-hill background, nearest-neighbour upscaled so the pixel art stays crisp.
Output is a flat RGB PNG (no alpha channel -- alpha is an App Store rejection).

    .venv/bin/python ios/make_icon.py            # writes ios/AppIcon-1024.png
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame  # noqa: E402
pygame.init()
import pixelart as art  # noqa: E402

SIZE = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AppIcon-1024.png")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def sprite_surface(spr):
    """Build an SRCALPHA surface from a pixelart Sprite (flat (r,g,b,a) list)."""
    s = pygame.Surface((spr.pw, spr.ph), pygame.SRCALPHA)
    px = spr.pixels
    for y in range(spr.ph):
        row = y * spr.pw
        for x in range(spr.pw):
            s.set_at((x, y), px[row + x])
    return s


def main():
    icon = pygame.Surface((SIZE, SIZE))          # no SRCALPHA -> flat RGB out

    # Sky: vertical gradient, light blue -> a touch deeper.
    top, bot = (176, 220, 250), (120, 188, 238)
    for y in range(SIZE):
        icon.fill(lerp(top, bot, y / SIZE), (0, y, SIZE, 1))

    # Grass: a big rounded hill across the bottom.
    grass = (104, 186, 92)
    grass_d = (70, 146, 70)
    hill_h = int(SIZE * 0.42)
    pygame.draw.ellipse(icon, grass_d, (-SIZE * 0.25, SIZE - hill_h - 14,
                                        SIZE * 1.5, hill_h + 220))
    pygame.draw.ellipse(icon, grass, (-SIZE * 0.25, SIZE - hill_h,
                                      SIZE * 1.5, hill_h + 220))

    # Bunny: nearest-neighbour scale to ~76% of the icon height, centred, feet
    # a little into the grass.
    spr = art.TITLE_BUNNY
    bs = sprite_surface(spr)
    target_h = int(SIZE * 0.76)
    scale = target_h / spr.ph
    target_w = int(spr.pw * scale)
    bs = pygame.transform.scale(bs, (target_w, target_h))   # non-smoothing
    bx = (SIZE - target_w) // 2
    by = int(SIZE * 0.13)
    icon.blit(bs, (bx, by))

    pygame.image.save(icon, OUT)
    print("wrote", OUT, icon.get_size(), "alpha=", icon.get_alpha())


if __name__ == "__main__":
    main()
