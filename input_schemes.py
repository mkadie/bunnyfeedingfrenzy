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

    def suppress(self, seconds):
        """Briefly ignore input -- used by the backend to mute the mic while a
        sound effect plays (voice scheme only; no-op for the rest)."""
        pass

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
    """Make any sound (say "Pew!") to fire -- mic loudness over a threshold.
    On brand for 'Giving everyone a voice'.  Aims at the current pointer.

    Two mic backends, tried in order:
      * sounddevice -- desktop (float32 samples in -1..1)
      * audiostream -- Android (int16 PCM; normalised to -1..1)
    Both feed a shared loudness (0..1) compared against the threshold.  With no
    mic backend, falls back to firing on a tap/click."""
    name = "voice"

    def __init__(self, threshold, rate=16000, block=512):
        super().__init__()
        self.threshold = max(1e-4, threshold)
        self.armed = True
        self.level = 0.0
        self._shared = [0.0]
        self._suppress_t = 0.0    # ignore the mic while our own SFX plays
        self._stream = None       # sounddevice (desktop)
        self._mic = None          # audiostream (Android)
        self.backend = None
        if self._init_sounddevice(rate, block):
            self.backend = "sounddevice"
        elif self._init_audiostream(rate):
            self.backend = "audiostream"
        self.available = self.backend is not None
        if not self.available:
            print("[voice fire] no mic backend; firing on tap instead. "
                  "(desktop: pip install sounddevice; Android: add audiostream)")
        else:
            print("[voice fire] mic backend: %s" % self.backend)

    def _init_sounddevice(self, rate, block):
        try:
            import sounddevice as sd
            import numpy as np

            def _cb(indata, frames, time_info, status):
                self._shared[0] = float(np.sqrt(np.mean(indata[:, 0] ** 2)))

            self._stream = sd.InputStream(channels=1, samplerate=rate,
                                          blocksize=block, dtype="float32",
                                          callback=_cb)
            self._stream.start()
            return True
        except Exception:
            return False

    def _init_audiostream(self, rate):
        try:
            from audiostream import get_input
            import numpy as np

            def _cb(buf):
                try:
                    data = np.frombuffer(buf, dtype=np.int16)
                    if data.size:
                        rms = float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))
                        self._shared[0] = rms / 32768.0
                except Exception:
                    pass

            # buffersize must be >= AudioRecord's min for this rate or
            # check_configuration() rejects it; it's also the chunk size poll()
            # reads, so a bare default (-1) breaks reads.  4096 is safe at 16 kHz.
            self._mic = get_input(callback=_cb, source="default", channels=1,
                                  rate=rate, encoding=16, buffersize=4096)
            self._mic.start()
            return True
        except Exception as e:
            print("[voice fire] audiostream unavailable (%s)" % e)
            return False

    def process(self, events, pointer, dt):
        if not self.available:
            return [(e[1], e[2]) for e in events if e[0] == "down"]
        if self._mic is not None:        # audiostream must be pumped every frame
            try:                         # to drain the mic ring buffer and fire
                self._mic.poll()         # the callback (else it just overflows)
            except Exception:
                pass
        self.level = self._shared[0]
        self.charge = min(1.0, self.level / self.threshold)
        # While a game sound effect is playing, the mic mostly hears *us*, so
        # don't fire on it -- but stay armed so a real "Pew" right after works.
        if self._suppress_t > 0:
            self._suppress_t = max(0.0, self._suppress_t - dt)
            self.armed = True
            self.charge = 0.0
            return []
        if self.armed and self.level >= self.threshold:
            self.armed = False
            return [pointer]
        if self.level < self.threshold * 0.5:
            self.armed = True        # hysteresis: re-arm once it goes quiet
        return []

    def suppress(self, seconds):
        self._suppress_t = max(self._suppress_t, seconds)

    def close(self):
        for obj in (self._stream, self._mic):
            if obj is not None:
                try:
                    obj.stop()
                except Exception:
                    pass
        if self._stream is not None:
            try:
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
