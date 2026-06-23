#!/usr/bin/env python3
"""Stage and capture clean, caption-matching screenshots for the in-game HELP
screen.  Basic mode (no power-up clouds), rendered at RES_SCALE=4 (1280x960) to
match the other screenshots.

    python screenshots/make_help_shots.py
"""
import os
import sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
import config as cfg
cfg.ADVANCED_BUNNIES = False        # no SLEEP/RAIN power-up clouds
cfg.RES_SCALE = 4                   # crisp 1280x960 captures

import backend, game                                    # noqa: E402
from entities import Bunny, Carrot, _band               # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
be = backend.PygameBackend()
g = game.Game(be)
ymin, ymax = _band()
gy = (ymin + ymax) // 2


def bunny(x, state=Bunny.HOPPING, arc=0, facing=1, color="normal", y=None):
    b = Bunny(int(x), int(cfg.ground_top_y()), 1, color)
    b.x = float(x)
    b.y = float(y if y is not None else gy)
    b.state = state
    b.arc = arc
    b.facing = facing
    b.far_dir = facing
    b.phase = "air"
    return b


def reset():
    g.start()
    g.phase = game.PLAYING
    g.lives = cfg.START_LIVES
    g.score = 120
    g.carrot = None
    g.reprieve = g.start_grace = g.sleep_timer = g.rain_timer = 0
    g.double_timer = g.sleep_flash = 0


def save(name):
    g.draw()
    pygame.image.save(be.frame, os.path.join(HERE, name + ".png"))
    print("saved", name)


# 1) THE FIELD -- bunnies hopping across the field
reset()
g.bunnies = [bunny(70, arc=12, facing=1),
             bunny(150, arc=0, facing=1),
             bunny(238, arc=7, facing=-1)]
save("help_field")

# 2) THROW A CARROT -- a carrot arcing toward a bunny ahead of it
reset()
g.bunnies = [bunny(232, arc=9, facing=-1)]
c = Carrot((cfg.SCREEN_W // 2, cfg.SCREEN_H - 10), (222, gy), 0.8)
c.update(0.45)                      # freeze it mid-flight
g.carrot = c
save("help_throw")

# 3) FED & HAPPY -- a fed bunny floating up, smiling
reset()
g.bunnies = [bunny(150, state=Bunny.FLOATING, facing=1, y=46),
             bunny(80, arc=5, facing=1)]
save("help_happy")

# 4) LIVES -- a bunny about to escape at the far edge; fewer carrots left
reset()
g.lives = 2
g.bunnies = [bunny(cfg.SCREEN_W - 26, arc=8, facing=1)]
save("help_lives")

be.quit()
print("done")
