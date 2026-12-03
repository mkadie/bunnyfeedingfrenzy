"""
Tilt aim for the badge, two sources:

* ImuTiltAim -- the LSM6DS3 on Pimoroni's Multi-Sensor Stick, plugged into the
  badge's Qw/ST port (clipped to the cap brim).  Same maths as the desktop
  TiltAim (zero capture, deadzone, sensitivity, low-pass, invert flags); only
  the accelerometer source differs.
* CapHeadAim -- the Sip-N-Puff cap's own head pointing (its BNO08x yaw/pitch),
  read from the 8-byte I2C report in absolute mode: X/Y of +-32767 span
  +-i2c_target_xy_range_deg around the cap's zero pose.

update() returns None while the source has no data (no stick, cap absent), and
the backend falls back to the keys for that frame.

UNVERIFIED until run on the badge: the stick's address (0x6A, from the
firmware's lsm6ds3.py), its full-scale range (taken as +-2 g, 16384 LSB/g) and
which accelerometer axes are roll / pitch once it sits on the cap brim.  Flip
config.TILT_INVERT_X / _Y, or swap SWAP_AXES, after trying it.
"""

import config
from aim_schemes import TiltAim
from fire_badge import shared_i2c

G = 9.80665
LSB_PER_G = 16384.0          # +-2 g full scale
SWAP_AXES = False            # True: device X drives the crosshair horizontally


class _StickAccel:
    """plyer-style `.acceleration` (m/s^2) from the Multi-Sensor Stick."""

    def __init__(self):
        self.imu = None
        try:
            from lsm6ds3 import LSM6DS3, NORMAL_MODE_104HZ
            self.imu = LSM6DS3(shared_i2c(), mode=NORMAL_MODE_104HZ)
        except Exception as e:      # noqa: BLE001 -- no stick plugged in
            print("[bff] no Multi-Sensor Stick: %s" % e)

    @property
    def acceleration(self):
        if self.imu is None:
            return (None, None, None)
        try:
            ax, ay, az = self.imu.get_readings()[:3]
        except OSError:
            return (None, None, None)
        k = G / LSB_PER_G
        if SWAP_AXES:
            ax, ay = ay, ax
        return (ax * k, ay * k, az * k)


class ImuTiltAim(TiltAim):
    name = "tilt"

    def __init__(self, w, h):
        TiltAim.__init__(self, w, h, config.TILT_SENSITIVITY, config.TILT_DEADZONE,
                         config.TILT_INVERT_X, config.TILT_INVERT_Y,
                         config.TILT_SMOOTHING)
        self.accel = _StickAccel()
        if self.accel.imu is None:
            self.accel = None

    def update(self, dt, pointer):
        if self.accel is None:          # no stick: the keys aim instead
            return None
        return TiltAim.update(self, dt, pointer)


class CapHeadAim:
    """Crosshair from the cap's absolute head pose (centre = zero pose)."""
    name = "head"

    def __init__(self, w, h, cap, smoothing=0.5):
        self.w = w
        self.h = h
        self.cap = cap
        self.cx = w // 2
        self.cy = h // 2
        self.smooth = smoothing
        self.x = float(self.cx)
        self.y = float(self.cy)

    def recenter(self, x, y):
        self.cx, self.cy = x, y
        self.x, self.y = float(x), float(y)

    def update(self, dt, pointer):
        r = self.cap.last
        if r is None or not r["xy_valid"] or r["relative"]:
            return None
        tx = self.cx + r["x"] * (self.w / 2.0) / 32767.0
        ty = self.cy + r["y"] * (self.h / 2.0) / 32767.0
        self.x += (tx - self.x) * self.smooth
        self.y += (ty - self.y) * self.smooth
        self.x = min(self.w - 1.0, max(0.0, self.x))
        self.y = min(self.h - 1.0, max(0.0, self.y))
        return (int(self.x), int(self.y))

    def close(self):
        pass
