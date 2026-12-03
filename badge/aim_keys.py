"""
KeyAim: move the crosshair with the badge's direction buttons.

A = left, C = right, UP / DOWN = up / down (handoff section 3).  Holding a
button accelerates from a fine-aim crawl to a fast sweep, so one tap nudges a
pixel or two and a long hold crosses the screen in about a second.  The
pointer is clamped to the screen.

`held(name)` is a callable taking a button name ("BUTTON_A", ...) and
returning True while it is down, so the maths runs anywhere (tests included).
"""

SPEED_MIN = 40.0      # px/s when a button is first pressed
SPEED_MAX = 320.0     # px/s after RAMP_TIME of holding
RAMP_TIME = 0.6       # s from SPEED_MIN to SPEED_MAX


class KeyAim:
    name = "keys"

    def __init__(self, w, h, held):
        self.w = w
        self.h = h
        self.held = held
        self.t_hold = 0.0
        self.x = None
        self.y = None

    def recenter(self, x, y):
        self.x, self.y = float(x), float(y)
        self.t_hold = 0.0

    def speed(self):
        f = min(1.0, self.t_hold / RAMP_TIME)
        return SPEED_MIN + (SPEED_MAX - SPEED_MIN) * f * f

    def update(self, dt, pointer, frozen=False):
        if self.x is None or abs(self.x - pointer[0]) >= 1 or abs(self.y - pointer[1]) >= 1:
            # someone else moved the pointer (another scheme, set_pointer)
            self.x, self.y = float(pointer[0]), float(pointer[1])
        dx = (1 if self.held("BUTTON_C") else 0) - (1 if self.held("BUTTON_A") else 0)
        dy = (1 if self.held("BUTTON_DOWN") else 0) - (1 if self.held("BUTTON_UP") else 0)
        if frozen or (dx == 0 and dy == 0):
            self.t_hold = 0.0
            return (int(self.x), int(self.y))
        self.t_hold += dt
        step = self.speed() * dt
        if dx and dy:
            step *= 0.7071
        self.x = min(self.w - 1.0, max(0.0, self.x + dx * step))
        self.y = min(self.h - 1.0, max(0.0, self.y + dy * step))
        return (int(self.x), int(self.y))

    def close(self):
        pass
