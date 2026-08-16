"""Generate App Store screenshots (landscape) from the game's rendered scenes.

The game is 4:3, so it FILLS the 4:3 iPad and gets framed sky bars on the wider
iPhone.  Sources are the 1280x960 scene PNGs in this folder.

    SDL_VIDEODRIVER=dummy .venv/bin/python screenshots/make_appstore_shots.py

Output -> screenshots/appstore/<device>_<n>.png at exact App Store pixel sizes:
    iPhone 6.5"  2688 x 1242   (1242x2688 portrait rotated to landscape)
    iPad 13"     2732 x 2048   (2048x2732 portrait rotated to landscape)
"""
import os
import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "appstore")
SCENES = ["1_title.png", "2_play_action.png", "4_floating.png", "6_feed_and_throw.png"]
SIZES = {"iphone6.5in": (2688, 1242), "ipad13in": (2732, 2048)}


def _gradient(surf, top, bot):
    w, h = surf.get_size()
    for y in range(h):
        t = y / h
        surf.fill(tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)),
                  (0, y, w, 1))


def main():
    os.makedirs(OUT, exist_ok=True)
    pygame.init()
    pygame.display.set_mode((64, 64))              # needed for image ops headless
    for dev, (W, H) in SIZES.items():
        for n, scene in enumerate(SCENES, 1):
            img = pygame.image.load(os.path.join(HERE, scene))
            iw, ih = img.get_size()
            s = min(W / iw, H / ih)                 # fit, preserve 4:3
            nw, nh = round(iw * s), round(ih * s)
            scaled = pygame.transform.smoothscale(img, (nw, nh))
            canvas = pygame.Surface((W, H))         # no alpha -> flat RGB
            _gradient(canvas, (150, 205, 242), (120, 180, 224))   # sky frame
            canvas.blit(scaled, ((W - nw) // 2, (H - nh) // 2))
            out = os.path.join(OUT, "%s_%d.png" % (dev, n))
            pygame.image.save(canvas, out)
            print("wrote", out, "%dx%d" % (W, H))


if __name__ == "__main__":
    main()
