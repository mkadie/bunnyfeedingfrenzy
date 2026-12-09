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

The stick may lie flat on the brim or stand in the stick bay on the badge, face toward
the eye.  stick_tilt.py (copied in from Badgeware_Tufty/badge_apps/lib at deploy) turns
either into the flat-mount axes below, from the first reading's "up": TiltAim sees the
same roll / pitch either way.

Measured on the badge 2026-12-03 (firmware bw-1.29.0, stick held flat as it then sat):
address 0x6A on I2C0 (GP4/GP5; the port is live once `badgeware` is imported),
+-2 g at ~16400 LSB/g (1.04 g at rest).  Held level x~+800 y~0 z~+17200;
left tilt y=+14800, right tilt y=-14000, forward (nose down) x=+14700.  So
device Y is roll and X is pitch, as TiltAim assumes, but +Y is LEFT: the reader
negates Y so tilting left moves the crosshair left.  Forward tilt moves it down.
If the stick is mounted the other way round, flip STICK_SIGN_Y / STICK_SIGN_X.
"""

import config
from aim_schemes import TiltAim
from fire_badge import shared_i2c

G = 9.80665
LSB_PER_G = 16384.0          # +-2 g full scale
SWAP_AXES = False            # True: device X drives the crosshair horizontally
STICK_SIGN_X = 1             # forward (nose down) = +X = crosshair down: as measured
STICK_SIGN_Y = -1            # left tilt = +Y on the stick, so negate (measured)


class _StickAccel:
    """plyer-style `.acceleration` (m/s^2) from the Multi-Sensor Stick, in flat-mount axes."""

    def __init__(self):
        self.imu = None
        self._frame = None          # "up" from the first reading (stick_tilt.frame)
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
        try:
            import stick_tilt
        except ImportError:          # older deploy without it: flat mount as measured
            return (ax * k * STICK_SIGN_X, ay * k * STICK_SIGN_Y, az * k)
        g = (ax / LSB_PER_G, ay / LSB_PER_G, az / LSB_PER_G)
        if self._frame is None:
            self._frame = stick_tilt.frame(g)
        roll, fwd, up = stick_tilt.project(g, self._frame)   # roll is already right-positive
        # TiltAim: ay = roll (negated stick Y, as STICK_SIGN_Y did), ax = forward
        return (fwd * G * STICK_SIGN_X, roll * G * -STICK_SIGN_Y, up * G)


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
        sx = -1.0 if config.HEAD_INVERT_X else 1.0      # settings: AIM FLIP (head pair)
        sy = -1.0 if config.HEAD_INVERT_Y else 1.0
        tx = self.cx + sx * r["x"] * (self.w / 2.0) / 32767.0
        ty = self.cy + sy * r["y"] * (self.h / 2.0) / 32767.0
        self.x += (tx - self.x) * self.smooth
        self.y += (ty - self.y) * self.smooth
        self.x = min(self.w - 1.0, max(0.0, self.x))
        self.y = min(self.h - 1.0, max(0.0, self.y))
        return (int(self.x), int(self.y))

    def close(self):
        pass
