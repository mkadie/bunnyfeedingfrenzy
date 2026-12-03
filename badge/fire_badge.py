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
NACK per second, not one per frame.  The backend turns its presses into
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


def shared_i2c():
    global _I2C
    if _I2C is None:
        from machine import I2C, Pin
        _I2C = I2C(0, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=FREQ, timeout=TIMEOUT_US)
    return _I2C


class CapLink:
    SIP, PUFF, DOUBLE_SIP, DOUBLE_PUFF, SIP_HOLD, PUFF_HOLD = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20

    def __init__(self, addr=0x42):
        self.addr = addr
        self.snp = None
        self.last = None             # latest report dict, None while absent
        self._next_try = 0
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
                print("[bff] cap lost (errors %d, frozen %d)" % (self.snp.errors, self.snp.frozen))
            self._next_try = time.ticks_add(now, RETRY_MS)
        elif self.last is None:
            print("[bff] cap found at 0x%02X" % self.addr)
        self.last = r
        return r

    def recenter(self):
        if self.snp is not None and self.last is not None:
            self.snp.recenter()

    def close(self):
        pass
