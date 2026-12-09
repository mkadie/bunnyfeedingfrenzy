"""
The badge's I2C bus and the Sip-N-Puff cap link.

The Qw/ST port is I2C0 on GP4 (SDA) / GP5 (SCL), shared with the badge's RTC
(tufty2350 board/pins.csv).  The cap and the Multi-Sensor Stick both hang on
it.  100 kHz because the head-to-badge cable is long; a 50 ms timeout because
the cap's Pico clock-stretches while it builds the report, and because an
unpowered cap must never stall the game.

CapLink polls the cap's 8-byte report once per frame through the SipNPuff
driver (SipNPuff/host/micropython/sipnpuff_badge.py, copied in at deploy).
While the cap is absent it retries once a second, so a missing cap costs one
NACK per second, not one per frame.  A cap that is there misses the odd read
(measured 2026-12-03: about one in 80 polls, while the Pico is busy with its
sensors, screen or log line), so it counts as lost only after LOST_AFTER
failed reads in a row.  A missed read loses no press: the Pico keeps presses
latched until a read completes.  The backend turns its presses into
clicks: sip or puff = B, double puff = pause (and the picker keys during name
entry).  Throwing therefore follows the FIRE setting like B does.
"""

import time

_I2C = None
SDA_PIN = 4
SCL_PIN = 5
FREQ = 100_000
TIMEOUT_US = 50_000
RETRY_MS = 1000
LOST_AFTER = 8       # consecutive failed reads (~0.2 s at 40 fps) before the cap counts as lost


def shared_i2c():
    global _I2C
    if _I2C is None:
        from machine import I2C, Pin
        _I2C = I2C(0, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=FREQ, timeout=TIMEOUT_US)
    return _I2C


def make_pad():
    """The Qw/ST Pad driver (qwstpad_badge.py, copied in from Badgeware_Tufty/badge_apps/lib
    at deploy) on the shared bus, or None without it."""
    try:
        from qwstpad_badge import Pad
        return Pad(shared_i2c())
    except Exception as e:           # noqa: BLE001
        print("[bff] pad off: %s" % e)
        return None


class CapLink:
    SIP, PUFF, DOUBLE_SIP, DOUBLE_PUFF, SIP_HOLD, PUFF_HOLD = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20

    def __init__(self, addr=None):   # None: the driver searches 0x64-0x67, then 0x42
        self.addr = addr
        self.snp = None
        self.last = None             # latest report dict, None while absent
        self._next_try = 0
        self._misses = 0             # consecutive failed reads while alive
        try:
            from sipnpuff_badge import SipNPuff
            self.snp = SipNPuff(shared_i2c(), addr)
        except Exception as e:       # noqa: BLE001
            print("[bff] cap link off: %s" % e)

    @property
    def alive(self):
        return self.last is not None

    def poll(self):
        if self.snp is None:
            return None
        now = time.ticks_ms()
        if self.last is None and time.ticks_diff(now, self._next_try) < 0:
            return None
        r = self.snp.poll()
        if r is None:
            if self.last is not None:
                self._misses += 1
                if self._misses < LOST_AFTER:
                    return None      # a missed read: no new presses this frame, still connected
                print("[bff] cap lost (errors %d, frozen %d)" % (self.snp.errors, self.snp.frozen))
            self._next_try = time.ticks_add(now, RETRY_MS)
        elif self.last is None:
            print("[bff] cap found at 0x%02X" % self.snp.addr)
        self._misses = 0
        self.last = r
        return r

    def recenter(self):
        if self.snp is not None and self.last is not None:
            self.snp.recenter()

    def close(self):
        pass
