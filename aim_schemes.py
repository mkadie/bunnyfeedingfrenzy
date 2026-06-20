"""
Aim schemes -- how the aim point (crosshair) moves, decoupled from firing.

`MODE` picks one.  The game just reads the backend's pointer; the backend lets
the active aim scheme drive it each frame:

* PointerAim -- the OS pointer (mouse / touch).  The default.
* TiltAim    -- the device accelerometer (Android via plyer); tilt the phone to
                move the reticle.  On a machine with no sensor it passes the
                pointer straight through, so "tilt mode" is still playable (and
                testable) on the desktop.

Fire, in tilt mode, comes from the "voice" (say "Pew") or "continuous" (autofire)
fire schemes -- see input_schemes.py.
"""


class AimScheme:
    name = "pointer"

    def update(self, dt, pointer):
        """Return the new aim point given the raw pointer."""
        return pointer

    def recenter(self, x, y):
        pass

    def close(self):
        pass


class PointerAim(AimScheme):
    """Aim follows the mouse/touch pointer (no transformation)."""
    name = "pointer"


class TiltAim(AimScheme):
    """Aim from the accelerometer: tilt away from the rest orientation moves the
    reticle.  Recentre re-captures 'level' as the centre."""
    name = "tilt"

    def __init__(self, w, h, sensitivity, deadzone, invert_y=False):
        self.w = w
        self.h = h
        self.sens = sensitivity
        self.dz = deadzone
        self.sy = -1.0 if invert_y else 1.0
        self.cx = w // 2
        self.cy = h // 2
        self.x = float(self.cx)
        self.y = float(self.cy)
        self.zero = None           # rest reference, captured on first reading
        self.accel = None
        try:
            from plyer import accelerometer
            accelerometer.enable()
            self.accel = accelerometer
        except Exception:
            self.accel = None      # desktop / no sensor -> passthrough

    def recenter(self, x, y):
        self.cx, self.cy = x, y
        self.x, self.y = float(x), float(y)
        self.zero = None           # current orientation becomes the new centre

    def update(self, dt, pointer):
        if self.accel is None:
            return pointer          # no sensor: behave like the pointer
        try:
            ax, ay = self.accel.acceleration[:2]
            if ax is None:
                return (int(self.x), int(self.y))
        except Exception:
            return (int(self.x), int(self.y))
        if self.zero is None:
            self.zero = (ax, ay)
        dx = ax - self.zero[0]
        dy = ay - self.zero[1]
        if abs(dx) < self.dz:
            dx = 0.0
        if abs(dy) < self.dz:
            dy = 0.0
        self.x = min(self.w - 1, max(0, self.cx + dx * self.sens))
        self.y = min(self.h - 1, max(0, self.cy + dy * self.sens * self.sy))
        return (int(self.x), int(self.y))

    def close(self):
        try:
            if self.accel is not None:
                self.accel.disable()
        except Exception:
            pass


def make_aim_scheme(mode, w, h, sensitivity, deadzone, invert_y=False):
    if mode == "tilt":
        return TiltAim(w, h, sensitivity, deadzone, invert_y)
    return PointerAim()
