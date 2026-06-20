"""
Fire schemes -- how a "throw" is triggered, decoupled from aiming.

The game only ever needs two things from the world: an *aim point* (the pointer)
and a *fire* signal.  A FireScheme turns raw desktop input (mouse / keyboard /
microphone) into a list of fire points each frame, so swapping how you fire is a
backend concern, not a game-logic one.  This is the desktop seam; the RP2350 /
phone ports provide their own schemes (any-button, touch-tap, tilt+tap,
voice...) behind the same tiny interface.

`charge` is a 0..1 value the HUD can draw (e.g. the dwell ring filling up, or a
voice loudness meter).
"""

import math   # noqa: F401  (handy for future schemes)


class FireScheme:
    name = "base"

    def __init__(self):
        self.charge = 0.0

    def process(self, events, pointer, dt):
        """Return a list of (x, y) points to fire at this frame."""
        return []

    def close(self):
        pass


class ClickFire(FireScheme):
    """Mouse click / touch tap: fire at the pressed point."""
    name = "click"

    def process(self, events, pointer, dt):
        return [(e[1], e[2]) for e in events if e[0] == "down"]


class AutoFire(FireScheme):
    """Continuous fire: throws on a timer at the current aim point, with no
    activation at all -- for users who can aim but can't reliably trigger a
    throw (limited controllers, single-switch, etc.).  One carrot flies at a
    time, so the effective rate self-paces to the carrot's flight."""
    name = "continuous"

    def __init__(self, interval):
        super().__init__()
        self.interval = max(0.0, interval)
        self.t = 0.0

    def process(self, events, pointer, dt):
        self.t += dt
        if self.t >= self.interval:
            self.t = 0.0
            return [pointer]
        return []


class ButtonFire(FireScheme):
    """Any (non-space) key or click fires at the current aim point -- mirrors
    'fire on any hardware button' on the Stim device."""
    name = "button"

    def process(self, events, pointer, dt):
        fires = []
        for e in events:
            if e[0] == "down":
                fires.append((e[1], e[2]))
            elif e[0] == "char" and e[1] != " ":   # space stays reserved for pause
                fires.append(pointer)
        return fires


class DwellFire(FireScheme):
    """Hold the aim point still for `dwell_time` seconds to fire.  Re-arms once
    the pointer moves away -- the classic switch-free / eye-gaze pattern."""
    name = "dwell"

    def __init__(self, dwell_time, radius):
        super().__init__()
        self.dwell_time = max(0.05, dwell_time)
        self.radius = radius
        self.anchor = None
        self.held = 0.0
        self.armed = True

    def process(self, events, pointer, dt):
        px, py = pointer
        if self.anchor is None:
            self.anchor = (px, py)
        ax, ay = self.anchor
        if (px - ax) ** 2 + (py - ay) ** 2 <= self.radius ** 2:
            if self.armed:
                self.held += dt
        else:
            self.anchor = (px, py)   # moved -> recentre and re-arm
            self.held = 0.0
            self.armed = True
        self.charge = min(1.0, self.held / self.dwell_time) if self.armed else 0.0
        if self.armed and self.held >= self.dwell_time:
            self.held = 0.0
            self.armed = False       # disarm until the pointer moves away
            self.charge = 0.0
            return [(px, py)]
        return []


class VoiceFire(FireScheme):
    """Make any sound to fire (mic loudness over a threshold) -- on brand for
    'Giving everyone a voice'.  Aims at the current pointer.  Falls back to
    click firing if no microphone / sounddevice is available."""
    name = "voice"

    def __init__(self, threshold, rate=16000, block=512):
        super().__init__()
        self.threshold = max(1e-4, threshold)
        self.armed = True
        self.level = 0.0
        self._stream = None
        self.available = False
        try:
            import sounddevice as sd
            import numpy as np
            self._np = np
            self._shared = [0.0]

            def _cb(indata, frames, time_info, status):
                self._shared[0] = float(np.sqrt(np.mean(indata[:, 0] ** 2)))

            self._stream = sd.InputStream(channels=1, samplerate=rate,
                                          blocksize=block, dtype="float32",
                                          callback=_cb)
            self._stream.start()
            self.available = True
        except Exception as e:   # no mic, no sounddevice, etc.
            print("[voice fire] mic unavailable (%s); using click as fallback. "
                  "Run `pip install sounddevice` for voice firing." % e)

    def process(self, events, pointer, dt):
        if not self.available:
            return [(e[1], e[2]) for e in events if e[0] == "down"]
        self.level = self._shared[0]
        self.charge = min(1.0, self.level / self.threshold)
        if self.armed and self.level >= self.threshold:
            self.armed = False
            return [pointer]
        if self.level < self.threshold * 0.5:
            self.armed = True        # hysteresis: re-arm once it goes quiet
        return []

    def close(self):
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass


def make_fire_scheme(mode, dwell_time, dwell_radius, voice_threshold, auto_interval):
    """Factory keyed off config.FIRE_MODE."""
    if mode in ("continuous", "auto"):
        return AutoFire(auto_interval)
    if mode == "dwell":
        return DwellFire(dwell_time, dwell_radius)
    if mode == "voice":
        return VoiceFire(voice_threshold)
    if mode == "button":
        return ButtonFire()
    return ClickFire()   # "click" / "tap" / anything else
