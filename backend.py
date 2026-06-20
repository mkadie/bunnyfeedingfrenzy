"""
Thin platform backend: display, input, audio, timing.

The game logic talks ONLY to a Backend instance, never to pygame directly.
To port to CircuitPython on the RP2350 you implement the same handful of
methods against displayio + audiopwmio and the rest of the game is unchanged.

Coordinates passed in are always in the 320x200 logical space.
"""

import os
from abc import ABC, abstractmethod

import config
import input_schemes


# Event tuples returned by poll():
#   ("quit",)
#   ("down", x, y)   -- pointer/click pressed at logical (x, y)
#   ("move", x, y)


class Backend(ABC):
    @abstractmethod
    def ticks_ms(self): ...
    @abstractmethod
    def poll(self): ...
    @abstractmethod
    def pointer(self): ...           # current (x, y) in logical coords
    @abstractmethod
    def set_pointer(self, x, y): ... # move the aim point to logical (x, y)
    @abstractmethod
    def fire_charge(self): ...       # 0..1 dwell/voice charge for the HUD
    @abstractmethod
    def rebuild_fire_scheme(self): ...   # re-read config.FIRE_MODE at runtime
    @abstractmethod
    def clear(self, color): ...
    @abstractmethod
    def fill_rect(self, x, y, w, h, color): ...
    @abstractmethod
    def fill_rect_alpha(self, x, y, w, h, color, alpha): ...
    @abstractmethod
    def blit(self, sprite, x, y, flip=False): ...
    @abstractmethod
    def crosshair(self, x, y): ...
    @abstractmethod
    def text(self, s, x, y, color=(255, 255, 255), center=False): ...
    @abstractmethod
    def text_width(self, s, size=8, bold=False): ...
    @abstractmethod
    def clip(self, rect): ...         # restrict drawing to a rect (or None)
    @abstractmethod
    def present(self): ...
    @abstractmethod
    def play(self, name): ...
    @abstractmethod
    def play_music(self): ...
    @abstractmethod
    def stop_music(self): ...


# ==========================================================================
# Desktop implementation (pygame-ce)
# ==========================================================================
class PygameBackend(Backend):
    def __init__(self):
        import pygame
        self.pygame = pygame
        # Drive a touchscreen via real finger events, not synthesized mouse
        # clicks -- avoids duplicate events and matches the embedded handler.
        # Must be set before pygame.init() reads SDL hints.
        if config.TOUCH_FINGER_EVENTS:
            os.environ["SDL_HINT_TOUCH_MOUSE_EVENTS"] = "0"
        # Request mono audio (matches the embedded single-PWM speaker) BEFORE
        # pygame.init(), which is what actually starts the mixer.
        try:
            pygame.mixer.pre_init(22050, -16, 1, 512)
        except pygame.error:
            pass
        pygame.init()
        self._audio = pygame.mixer.get_init() is not None

        pygame.display.set_caption("Bunny Feeding Frenzy")
        self.fullscreen = config.FULLSCREEN
        self._make_window()
        # We draw everything to a 320x240 surface, then letterbox-scale it once
        # per frame to whatever the real window/monitor size is.
        self.frame = pygame.Surface((config.SCREEN_W, config.SCREEN_H))
        self.clock = pygame.time.Clock()
        pygame.mouse.set_visible(False)   # we draw our own crosshair
        pygame.event.set_grab(True)       # confine cursor; edge-clicks stay in-game
        self._mouse = (config.SCREEN_W // 2, config.SCREEN_H - 8)
        self._fonts = {}                  # (size, bold) -> Font
        self._surf_cache = {}             # (id(sprite), flip) -> Surface
        self._sounds = _build_sounds(pygame) if self._audio else {}
        self._music_ch = None
        self._dt = 0.0
        self._fire = input_schemes.make_fire_scheme(
            config.FIRE_MODE, config.DWELL_TIME, config.DWELL_RADIUS,
            config.VOICE_THRESHOLD, config.AUTO_FIRE_INTERVAL)

    def _make_window(self):
        pg = self.pygame
        if self.fullscreen:
            self.win = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        else:
            self.win = pg.display.set_mode(
                (config.SCREEN_W * config.SCALE, config.SCREEN_H * config.SCALE))
        ww, wh = self.win.get_size()
        # Letterbox: largest scale that fits, centred.
        self.scale = min(ww / config.SCREEN_W, wh / config.SCREEN_H)
        self.out_w = int(config.SCREEN_W * self.scale)
        self.out_h = int(config.SCREEN_H * self.scale)
        self.off_x = (ww - self.out_w) // 2
        self.off_y = (wh - self.out_h) // 2

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._make_window()

    def rebuild_fire_scheme(self):
        """Recreate the fire scheme after config.FIRE_MODE changes at runtime."""
        try:
            self._fire.close()
        except Exception:
            pass
        self._fire = input_schemes.make_fire_scheme(
            config.FIRE_MODE, config.DWELL_TIME, config.DWELL_RADIUS,
            config.VOICE_THRESHOLD, config.AUTO_FIRE_INTERVAL)

    # -- timing ------------------------------------------------------------
    def tick(self):
        """Advance the clock; return dt in seconds (capped for stability)."""
        ms = self.clock.tick(config.FPS)
        self._dt = min(ms / 1000.0, 0.05)
        return self._dt

    def ticks_ms(self):
        return self.pygame.time.get_ticks()

    # -- input -------------------------------------------------------------
    def poll(self):
        events = []
        for ev in self.pygame.event.get():
            if ev.type == self.pygame.QUIT:
                events.append(("quit",))
            elif ev.type == self.pygame.KEYDOWN:
                pg = self.pygame
                if ev.key == pg.K_ESCAPE:
                    events.append(("escape",))
                elif ev.key == pg.K_F11:
                    self.toggle_fullscreen()
                elif ev.key in (pg.K_RETURN, pg.K_KP_ENTER):
                    events.append(("enter",))
                elif ev.key == pg.K_BACKSPACE:
                    events.append(("back",))
                elif ev.unicode and len(ev.unicode) == 1 and ev.unicode.isprintable():
                    events.append(("char", ev.unicode.upper()))
            elif ev.type == self.pygame.MOUSEMOTION:
                self._mouse = self._to_logical(ev.pos)
                events.append(("move",) + self._mouse)
            elif ev.type == self.pygame.MOUSEBUTTONDOWN and ev.button == 1:
                self._mouse = self._to_logical(ev.pos)
                events.append(("down",) + self._mouse)
            elif ev.type == self.pygame.FINGERDOWN:
                self._mouse = self._to_logical(self._finger_pos(ev))
                events.append(("move",) + self._mouse)
                events.append(("down",) + self._mouse)   # tap = throw at this point
            elif ev.type == self.pygame.FINGERMOTION:
                self._mouse = self._to_logical(self._finger_pos(ev))
                events.append(("move",) + self._mouse)
        # Active fire scheme turns raw input + the aim point into fire events.
        for (fx, fy) in self._fire.process(events, self._mouse, self._dt):
            events.append(("fire", int(fx), int(fy)))
        return events

    def fire_charge(self):
        """0..1 charge of the active fire scheme (dwell ring / voice meter)."""
        return self._fire.charge

    def pointer(self):
        return self._mouse

    def set_pointer(self, x, y):
        """Warp the aim point to logical (x, y) and move the real OS cursor to
        match, so the crosshair starts there on (re)start."""
        x = max(0, min(config.SCREEN_W - 1, int(x)))
        y = max(0, min(config.SCREEN_H - 1, int(y)))
        self._mouse = (x, y)
        win_x = int(x * self.scale + self.off_x)
        win_y = int(y * self.scale + self.off_y)
        self.pygame.mouse.set_pos((win_x, win_y))

    def _finger_pos(self, ev):
        # Finger events report normalized (0..1) window coords.
        ww, wh = self.win.get_size()
        return (ev.x * ww, ev.y * wh)

    def _to_logical(self, pos):
        x = (pos[0] - self.off_x) / self.scale
        y = (pos[1] - self.off_y) / self.scale
        x = max(0, min(config.SCREEN_W - 1, x))
        y = max(0, min(config.SCREEN_H - 1, y))
        return (int(x), int(y))

    # -- drawing -----------------------------------------------------------
    def clear(self, color):
        self.frame.fill(color)

    def fill_rect(self, x, y, w, h, color):
        self.frame.fill(color, (int(x), int(y), int(w), int(h)))

    def fill_rect_alpha(self, x, y, w, h, color, alpha):
        s = self.pygame.Surface((int(w), int(h)), self.pygame.SRCALPHA)
        s.fill((color[0], color[1], color[2], alpha))
        self.frame.blit(s, (int(x), int(y)))

    def _surface_for(self, sprite, flip):
        key = (id(sprite), flip)
        surf = self._surf_cache.get(key)
        if surf is None:
            surf = self.pygame.Surface((sprite.w, sprite.h), self.pygame.SRCALPHA)
            px = sprite.pixels
            i = 0
            for yy in range(sprite.h):
                for xx in range(sprite.w):
                    r, g, b, a = px[i]
                    if a:
                        surf.set_at((xx, yy), (r, g, b, a))
                    i += 1
            if flip:
                surf = self.pygame.transform.flip(surf, True, False)
            self._surf_cache[key] = surf
        return surf

    def blit(self, sprite, x, y, flip=False):
        self.frame.blit(self._surface_for(sprite, flip), (int(x), int(y)))

    def crosshair(self, x, y):
        c = (255, 80, 80)
        x, y = int(x), int(y)
        self.fill_rect(x - 4, y, 3, 1, c)
        self.fill_rect(x + 2, y, 3, 1, c)
        self.fill_rect(x, y - 4, 1, 3, c)
        self.fill_rect(x, y + 2, 1, 3, c)

    def _font(self, size, bold):
        key = (size, bold)
        f = self._fonts.get(key)
        if f is None:
            f = self.pygame.font.SysFont("consolas", size, bold=bold)
            self._fonts[key] = f
        return f

    def text(self, s, x, y, color=(255, 255, 255), center=False, big=False,
             size=None, bold=False):
        if size is None:
            size = 16 if big else 8
        if big:
            bold = True
        img = self._font(size, bold).render(s, False, color)
        if center:
            x -= img.get_width() // 2
        self.frame.blit(img, (int(x), int(y)))

    def text_width(self, s, size=8, bold=False):
        return self._font(size, bold).size(s)[0]

    def clip(self, rect):
        """Restrict drawing to rect (x, y, w, h), or None to clear."""
        self.frame.set_clip(rect)

    def present(self):
        self.win.fill((0, 0, 0))
        scaled = self.pygame.transform.scale(self.frame, (self.out_w, self.out_h))
        self.win.blit(scaled, (self.off_x, self.off_y))
        self.pygame.display.flip()

    # -- audio -------------------------------------------------------------
    def play(self, name):
        if not config.SOUND:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            snd.play()

    def play_music(self):
        self.stop_music()
        if not config.SOUND:
            return
        m = self._sounds.get("music")
        if m is not None:
            self._music_ch = m.play(loops=-1)

    def stop_music(self):
        if self._music_ch is not None:
            self._music_ch.stop()
            self._music_ch = None

    def quit(self):
        self.stop_music()
        self._fire.close()
        self.pygame.quit()


# --------------------------------------------------------------------------
# Simple chiptune sound synthesis (square waves, mono int16).
# numpy is available on desktop; the embedded port would ship short WAVs.
# --------------------------------------------------------------------------
def _build_sounds(pygame):
    import numpy as np

    rate = 22050

    def tone(freqs, dur, vol=0.35, duty=0.5):
        """A square-wave tone (or glissando over a list of freqs)."""
        n = int(rate * dur)
        t = np.arange(n)
        if not isinstance(freqs, (list, tuple)):
            freqs = [freqs]
        # Build an instantaneous-frequency ramp across the segment list.
        seg = max(1, n // len(freqs))
        wave = np.zeros(n)
        phase = 0.0
        for i in range(n):
            f = freqs[min(i // seg, len(freqs) - 1)]
            phase += f / rate
            wave[i] = 1.0 if (phase % 1.0) < duty else -1.0
        # Quick attack / decay envelope to kill clicks.
        env = np.ones(n)
        a = max(1, int(0.01 * rate))
        env[:a] = np.linspace(0, 1, a)
        env[-a:] = np.linspace(1, 0, a)
        return wave * env * vol

    def seq(parts):
        return np.concatenate(parts) if parts else np.zeros(1)

    # The mixer may end up stereo even though we asked for mono; match its
    # channel count so make_sound accepts the array either way.
    channels = pygame.mixer.get_init()[2] if pygame.mixer.get_init() else 1

    def make(samples):
        s = np.clip(samples, -1, 1)
        data = (s * 32767).astype(np.int16)
        if channels == 2:
            data = np.repeat(data[:, None], 2, axis=1)
        return pygame.sndarray.make_sound(data)

    C5, E5, G5, C6 = 523, 659, 784, 1047
    G4, C4 = 392, 262

    sounds = {
        "throw":   make(tone([260, 520, 760], 0.12, duty=0.35)),
        "miss":    make(tone([180, 120], 0.10, vol=0.28, duty=0.5)),
        "eat":     make(seq([tone(C5, 0.07), tone(E5, 0.09)])),
        "happy":   make(seq([tone(C5, 0.07), tone(E5, 0.07), tone(G5, 0.12)])),
        "escape":  make(tone([G4, C4], 0.28, duty=0.5)),
        "level":   make(seq([tone(C5, 0.06), tone(E5, 0.06),
                             tone(G5, 0.06), tone(C6, 0.16)])),
        "start":   make(tone([400, 700], 0.12)),
        "gameover": make(seq([tone(G4, 0.18), tone(E5 - 200, 0.18),
                              tone(C4, 0.45)])),
    }
    # Upbeat looping ditty for the double-points bonus.
    A5 = 880
    _melody = [C5, E5, G5, C6, A5, G5, E5, G5]
    sounds["music"] = make(seq([tone(f, 0.16, vol=0.22, duty=0.4) for f in _melody]))
    return sounds
