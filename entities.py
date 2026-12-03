"""
Game entities: Bunny (state machine), Carrot, Bush.

Pure logic + plain pixel positions; nothing here imports pygame.  Drawing is
done by the Game using the backend, reading each entity's pose.
"""

import math
import random

import config as cfg
import pixelart as art

BUNNY_W = art.BUNNY_IDLE.w   # 16
BUNNY_H = art.BUNNY_IDLE.h   # 16


def _unit(hx, vy):
    m = math.sqrt(hx * hx + vy * vy)
    if m == 0:
        return (0.0, 0.0)
    return (hx / m, vy / m)


def _band():
    """(y_min, y_max) for the bunny's top-left within the ground strip.

    The lower bound keeps the bunny's feet at the top of the launcher strip so
    bunnies never disappear behind the carrot backdrop at the bottom.
    """
    top = cfg.ground_top_y() - 4
    bottom = cfg.SCREEN_H - cfg.BOTTOM_MARGIN - BUNNY_H
    return top, bottom


class Bunny:
    # states
    EMERGING, HOPPING, REARING, EATING, FLOATING, GONE = range(6)

    def __init__(self, bush_x, bush_y, level, color="normal"):
        self.level = level
        self.color = color          # "normal" | "blue" | "purple"
        self.frozen = False         # set by the Sleep cloud
        self.speed = cfg.bunny_speed(level)
        self.hop_dur = cfg.hop_duration(level)

        y_min, y_max = _band()
        self.x = float(bush_x - BUNNY_W // 2)
        self.y = float(y_min)
        self.bush_y = float(bush_y)

        # Always head toward the far horizontal side.
        self.far_dir = 1 if self.x < cfg.SCREEN_W / 2 else -1
        self.facing = self.far_dir
        self.heading = (self.far_dir, 0)

        self.state = self.EMERGING
        self.phase = "air"          # sub-phase of HOPPING: "air" | "rest"
        self.t = 0.0
        self.arc = 0.0              # current hop arc lift (px, positive = up)
        self.hop_start = (self.x, self.y)
        self.hop_target = (self.x, self.y)
        self.outcome = None         # set to "escaped" or "fed" when GONE

    # -- queries -----------------------------------------------------------
    def center(self):
        return (self.x + BUNNY_W / 2, self.y - self.arc + BUNNY_H / 2)

    def feedable(self):
        return self.state in (self.EMERGING, self.HOPPING, self.REARING)

    # -- transitions -------------------------------------------------------
    def feed(self):
        """Carrot hit: munch, then float away.  Returns points scored."""
        self.state = self.EATING
        self.t = 0.0
        self.arc = 0.0
        return cfg.score_for(self.level)

    def _start_hop(self):
        ux, uy = _unit(*self.heading)
        y_min, y_max = _band()
        self.hop_start = (self.x, self.y)
        tx = self.x + cfg.HOP_DISTANCE * ux
        ty = min(max(self.y + cfg.HOP_DISTANCE * uy, y_min), y_max)
        self.hop_target = (tx, ty)
        self.facing = self.far_dir if self.heading[0] != 0 else self.facing
        self.phase = "air"
        self.t = 0.0

    def _pick_heading(self):
        hx = self.far_dir
        y_min, y_max = _band()
        if random.random() < cfg.VERTICAL_BIAS:
            vy = random.choice((-1, 1))
        else:
            vy = 0
        # Don't drive into the band edges.
        if self.y <= y_min + 1:
            vy = 1
        elif self.y >= y_max - 1:
            vy = -1
        self.heading = (hx, vy)

    # -- per-frame update --------------------------------------------------
    def update(self, dt):
        if self.state == self.EMERGING:
            self.t += dt
            f = min(1.0, self.t / cfg.EMERGE_TIME)
            # Rise up out of the bush with a little pop.
            self.arc = math.sin(f * math.pi) * 4
            if f >= 1.0:
                self.arc = 0.0
                self._pick_heading()
                self._start_hop()
                self.state = self.HOPPING

        elif self.state == self.HOPPING:
            self._update_hopping(dt)

        elif self.state == self.REARING:
            self.t += dt
            if self.t >= cfg.REAR_TIME:
                self._pick_heading()
                self._start_hop()
                self.state = self.HOPPING

        elif self.state == self.EATING:
            self.t += dt
            if self.t >= cfg.EAT_TIME:
                self.state = self.FLOATING
                self.t = 0.0

        elif self.state == self.FLOATING:
            self.y -= cfg.FLOAT_SPEED * dt
            if self.y < -BUNNY_H:
                self.state = self.GONE
                self.outcome = "fed"

    def _update_hopping(self, dt):
        self.t += dt
        if self.phase == "air":
            f = min(1.0, self.t / self.hop_dur)
            sx, sy = self.hop_start
            tx, ty = self.hop_target
            self.x = sx + (tx - sx) * f
            self.y = sy + (ty - sy) * f
            self.arc = cfg.HOP_HEIGHT * 4 * f * (1 - f)   # parabola
            if f >= 1.0:
                self.x, self.y = tx, ty
                self.arc = 0.0
                # Off the far edge?  That's an escape.
                if (self.far_dir > 0 and self.x > cfg.SCREEN_W) or \
                   (self.far_dir < 0 and self.x < -BUNNY_W):
                    self.state = self.GONE
                    self.outcome = "escaped"
                    return
                # Maybe rear up and change direction.
                if random.random() < cfg.dir_change_chance():
                    self.state = self.REARING
                    self.t = 0.0
                else:
                    self.phase = "rest"
                    self.t = 0.0
        else:  # "rest" -- brief settle between hops
            if self.t >= cfg.HOP_PAUSE:
                self._start_hop()

    # -- drawing helpers ---------------------------------------------------
    def sprite(self):
        right = self.facing > 0
        if self.state == self.REARING:
            pose = "rear"
        elif self.state == self.FLOATING:
            pose = "happy"
        elif self.state == self.HOPPING and self.phase == "air" and self.arc > 1:
            pose = "hop"
        else:
            pose = "idle"
        return art.BUNNY_SETS[self.color][(pose, right)]

    def draw_pos(self):
        return (int(round(self.x)), int(round(self.y - self.arc)))


class Carrot:
    """A thrown carrot arcing from the launcher to the aim point."""

    def __init__(self, start, target, flight_time):
        self.x0, self.y0 = start
        self.x1, self.y1 = target
        self.dur = max(0.001, flight_time)
        self.t = 0.0
        self.x, self.y = start
        self.done = False

    def update(self, dt):
        self.t += dt
        f = min(1.0, self.t / self.dur)
        self.x = self.x0 + (self.x1 - self.x0) * f
        # A gentle lob on top of the straight line.
        lob = math.sin(f * math.pi) * 22
        self.y = self.y0 + (self.y1 - self.y0) * f - lob
        if self.t >= self.dur:
            self.done = True

    def landing(self):
        return (self.x1, self.y1)

    def sprite(self):
        spin = int(self.t * cfg.CARROT_SPIN_RATE) % 2
        return art.CARROT if spin == 0 else art.CARROT_L

    def draw_pos(self):
        return (int(round(self.x - art.CARROT.w / 2)),
                int(round(self.y - art.CARROT.h / 2)))


class Bush:
    def __init__(self, x):
        self.cx = x
        self.w = art.BUSH.w
        self.h = art.BUSH.h
        # Base of the bush sits on the horizon line.
        self.x = x - self.w // 2
        self.y = cfg.ground_top_y() - self.h + 3

    def center_top(self):
        return (self.cx, self.y)
