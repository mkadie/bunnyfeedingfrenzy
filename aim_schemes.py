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

    def __init__(self, w, h, sensitivity, deadzone, invert_x=False,
                 invert_y=False, smoothing=1.0):
        self.w = w
        self.h = h
        self.sens = sensitivity
        self.dz = deadzone
        self.sx = -1.0 if invert_x else 1.0
        self.sy = -1.0 if invert_y else 1.0
        self.smooth = min(1.0, max(0.01, smoothing))   # low-pass (1.0 = off)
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
        # Phone is held in LANDSCAPE, so the device accelerometer axes are
        # rotated 90 deg vs the screen: device X (ax) = pitch (forward/back) ->
        # screen VERTICAL; device Y (ay) = roll (left/right) -> screen
        # HORIZONTAL.  (Mapping ax->x / ay->y directly is what made forward tilt
        # move the cursor sideways.)
        d_roll = ay - self.zero[1]      # left/right tilt -> horizontal
        d_pitch = ax - self.zero[0]     # forward/back tilt -> vertical
        if abs(d_roll) < self.dz:
            d_roll = 0.0
        if abs(d_pitch) < self.dz:
            d_pitch = 0.0
        target_x = self.cx + d_roll * self.sens * self.sx
        target_y = self.cy + d_pitch * self.sens * self.sy
        # Low-pass toward the target to damp accelerometer jitter.
        self.x += (target_x - self.x) * self.smooth
        self.y += (target_y - self.y) * self.smooth
        self.x = min(self.w - 1, max(0, self.x))
        self.y = min(self.h - 1, max(0, self.y))
        return (int(self.x), int(self.y))

    def close(self):
        try:
            if self.accel is not None:
                self.accel.disable()
        except Exception:
            pass


def make_aim_scheme(mode, w, h, sensitivity, deadzone, invert_x=False,
                    invert_y=False, smoothing=1.0):
    if mode == "tilt":
        return TiltAim(w, h, sensitivity, deadzone, invert_x, invert_y, smoothing)
    return PointerAim()
