"""
Thin platform backend: display, input, audio, timing.

The game logic talks ONLY to a Backend instance, never to pygame directly.
To port to CircuitPython on the RP2350 you implement the same handful of
methods against displayio + audiopwmio and the rest of the game is unchanged.

Coordinates passed in are always in the 320x200 logical space.
"""

import os
import sys
from abc import ABC, abstractmethod

import config
import input_schemes
import aim_schemes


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
    def set_pointer(self, x, y): ... # recentre the aim point (accessibility)
    @abstractmethod
    def set_text_input(self, active): ...  # show/hide the soft keyboard (Android)
    @abstractmethod
    def open_url(self, url): ...      # open a URL/file in the system browser
    @abstractmethod
    def fire_charge(self): ...       # 0..1 dwell/voice charge for the HUD
    @abstractmethod
    def rebuild_fire_scheme(self): ...   # re-read config.FIRE_MODE at runtime
    @abstractmethod
    def rebuild_aim_scheme(self): ...    # re-read config.MODE at runtime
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
    def image(self, path, x, y, w, h): ...   # blit an image file to a logical rect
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

    # Concrete default: open a local help page in the system browser.  Platforms
    # where a browser can't read app-private files (Android) override this.
    def open_help_file(self, path):
        self.open_url("file://" + path)


# Built once, lazily, on Android (re-defining PythonJavaClass types per call can
# crash jnius).  Shows the help WebView in a dialog with an overlaid CLOSE button.
_HELP_RUNNABLE_CLS = None


def _android_help_runnable_cls():
    global _HELP_RUNNABLE_CLS
    if _HELP_RUNNABLE_CLS is not None:
        return _HELP_RUNNABLE_CLS
    from jnius import autoclass, cast, PythonJavaClass, java_method

    class _CloseListener(PythonJavaClass):
        __javainterfaces__ = ["android/view/View$OnClickListener"]

        def __init__(self, dlg):
            super().__init__()
            self._dlg = dlg

        @java_method("(Landroid/view/View;)V")
        def onClick(self, view):
            try:
                self._dlg.dismiss()
            except Exception as e:
                print("[help] close error: %r" % e)

    class _ShowHelp(PythonJavaClass):
        __javainterfaces__ = ["java/lang/Runnable"]

        def __init__(self, activity, html, refs):
            super().__init__()
            self._activity = activity
            self._html = html
            self._refs = refs

        @java_method("()V")
        def run(self):
            # Exceptions must NOT cross back into JNI (that crashes the app),
            # so everything is guarded.  Show the WebView first (the proven
            # part), then best-effort add the CLOSE button.
            try:
                WebView = autoclass("android.webkit.WebView")
                Dialog = autoclass("android.app.Dialog")
                Window = autoclass("android.view.Window")
                LP = autoclass("android.view.ViewGroup$LayoutParams")
                wv = WebView(self._activity)
                wv.getSettings().setBuiltInZoomControls(True)
                wv.getSettings().setDisplayZoomControls(False)
                wv.loadDataWithBaseURL(None, self._html, "text/html", "utf-8", None)
                dlg = Dialog(self._activity)
                dlg.requestWindowFeature(Window.FEATURE_NO_TITLE)
                dlg.setContentView(wv)
                w = dlg.getWindow()
                if w is not None:
                    w.setLayout(LP.MATCH_PARENT, LP.MATCH_PARENT)
                dlg.show()
                self._refs["dlg"] = dlg
            except Exception as e:
                print("[help] webview error: %r" % e)
                return
            try:
                Button = autoclass("android.widget.Button")
                Gravity = autoclass("android.view.Gravity")
                String = autoclass("java.lang.String")
                LP = autoclass("android.view.ViewGroup$LayoutParams")
                FLP = autoclass("android.widget.FrameLayout$LayoutParams")
                btn = Button(self._activity)
                btn.setText(cast("java.lang.CharSequence", String("X   CLOSE")))
                btn.setTextSize(22.0)
                closer = _CloseListener(dlg)
                btn.setOnClickListener(closer)
                blp = FLP(LP.WRAP_CONTENT, LP.WRAP_CONTENT)
                blp.gravity = Gravity.TOP | Gravity.RIGHT
                dlg.addContentView(btn, blp)
                self._refs["closer"] = closer
            except Exception as e:   # help still shows; close via system Back
                print("[help] close-button error: %r" % e)

    _HELP_RUNNABLE_CLS = _ShowHelp
    return _HELP_RUNNABLE_CLS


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
        # Render at RES_SCALE x the logical 320x240 (1 = native, 2 = 640x480 with
        # the higher-detail art set).  Game logic stays in logical coords; every
        # draw primitive multiplies by self.res.
        self.res = max(1, int(config.RES_SCALE))
        self.frame_w = config.SCREEN_W * self.res
        self.frame_h = config.SCREEN_H * self.res
        self.fullscreen = config.FULLSCREEN
        self._make_window()
        # Draw to the (320x240 * res) frame, then letterbox-scale to the window.
        self.frame = pygame.Surface((self.frame_w, self.frame_h))
        self.clock = pygame.time.Clock()
        pygame.mouse.set_visible(False)   # we draw our own crosshair
        pygame.event.set_grab(True)       # confine cursor; edge-clicks stay in-game
        self._android = "ANDROID_ARGUMENT" in os.environ
        # Any touchscreen target (Android or iOS): SDL synthesizes unreliable
        # mouse events from touches (e.g. a stray (0,0) down that misroutes
        # taps), so we drive input from FINGER events and ignore the mouse.
        self._touch = self._android or sys.platform == "ios"
        self._mouse = (config.SCREEN_W // 2, config.SCREEN_H - 8)
        # Soft-keyboard (text-input) state. Off until name entry asks for it, so
        # the Android keyboard never pops up during play.
        self._text_input = False
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass
        self._fonts = {}                  # (size, bold) -> Font
        self._no_sysfont = False          # set once SysFont fails (iOS sandbox)
        self._surf_cache = {}             # (id(sprite), flip) -> Surface
        self._img_cache = {}              # (path, w, h) -> scaled Surface (or None)
        # Sound synthesis needs numpy.  If it's absent (e.g. a touch-only iOS
        # build that skips the numpy recipe) fall back to silence rather than
        # crash -- the game plays fine without audio.
        self._sounds = {}
        if self._audio:
            try:
                self._sounds = _build_sounds(pygame)
            except Exception as e:
                print("[audio] sound synthesis unavailable (%s); running silent" % e)
                self._audio = False
        self._music_ch = None
        self._dt = 0.0
        self._fire = input_schemes.make_fire_scheme(
            config.FIRE_MODE, config.DWELL_TIME, config.DWELL_RADIUS,
            config.VOICE_THRESHOLD, config.AUTO_FIRE_INTERVAL)
        self._aim = aim_schemes.make_aim_scheme(
            config.MODE, config.SCREEN_W, config.SCREEN_H,
            config.TILT_SENSITIVITY, config.TILT_DEADZONE,
            config.TILT_INVERT_X, config.TILT_INVERT_Y, config.TILT_SMOOTHING)

    def _make_window(self):
        pg = self.pygame
        if self.fullscreen:
            self.win = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        else:
            zoom = max(1, round(960 / self.frame_w))   # ~960px-wide window
            self.win = pg.display.set_mode((self.frame_w * zoom, self.frame_h * zoom))
        ww, wh = self.win.get_size()
        # Letterbox the frame into the window, centred.
        self.disp = min(ww / self.frame_w, wh / self.frame_h)   # frame px -> window
        self.scale = self.disp * self.res                       # logical -> window
        self.out_w = int(self.frame_w * self.disp)
        self.out_h = int(self.frame_h * self.disp)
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

    def rebuild_aim_scheme(self):
        """Recreate the aim scheme after config.MODE changes at runtime."""
        try:
            self._aim.close()
        except Exception:
            pass
        self._aim = aim_schemes.make_aim_scheme(
            config.MODE, config.SCREEN_W, config.SCREEN_H,
            config.TILT_SENSITIVITY, config.TILT_DEADZONE,
            config.TILT_INVERT_X, config.TILT_INVERT_Y, config.TILT_SMOOTHING)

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
        scheme_events = []        # what the FIRE_MODE scheme sees (keys/mouse,
                                  # NOT touch -- touch taps fire directly below)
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
                elif (not self._text_input and ev.unicode
                      and len(ev.unicode) == 1 and ev.unicode.isprintable()):
                    # Physical-key text. When the soft keyboard is active we take
                    # characters from TEXTINPUT instead (below) to avoid doubling.
                    char_ev = ("char", ev.unicode.upper())
                    events.append(char_ev)
                    scheme_events.append(char_ev)     # ButtonFire fires on a key
            elif ev.type == self.pygame.TEXTINPUT and self._text_input:
                # Soft-keyboard text (Android) during name entry.
                for c in ev.text:
                    if c.isprintable():
                        events.append(("char", c.upper()))
            elif ev.type == self.pygame.MOUSEMOTION and not self._touch:
                self._mouse = self._to_logical(ev.pos)
                events.append(("move",) + self._mouse)
            elif (ev.type == self.pygame.MOUSEBUTTONDOWN and ev.button == 1
                  and not self._touch):
                # On touch targets we use FINGER events; synthesized mouse
                # events there are unreliable (e.g. a stray (0,0) down), so skip.
                self._mouse = self._to_logical(ev.pos)
                down_ev = ("down",) + self._mouse
                events.append(down_ev)
                scheme_events.append(down_ev)         # ClickFire fires on a click
            elif ev.type == self.pygame.FINGERDOWN:
                # A screen touch is ALWAYS tap-to-throw at the touched point,
                # whatever FIRE_MODE is set to -- fire directly here rather than
                # routing the touch through the fire scheme (no drag/lift).  The
                # "down" still goes out so on-screen buttons respond to taps.
                # Tilt mode is the exception: it aims by sensor and fires via its
                # own voice/autofire scheme, so a stray touch must not throw.
                self._mouse = self._to_logical(self._finger_pos(ev))
                events.append(("move",) + self._mouse)
                events.append(("down",) + self._mouse)
                if self._aim.name != "tilt":
                    events.append(("fire",) + self._mouse)
            elif ev.type == self.pygame.FINGERMOTION:
                self._mouse = self._to_logical(self._finger_pos(ev))
                events.append(("move",) + self._mouse)
        # Active aim scheme drives the aim point (pointer passthrough, or tilt).
        self._mouse = self._aim.update(self._dt, self._mouse)
        # Active fire scheme turns key/mouse input + the aim point into fires
        # (touch taps already fired above, so they're excluded here).
        for (fx, fy) in self._fire.process(scheme_events, self._mouse, self._dt):
            events.append(("fire", int(fx), int(fy)))
        return events

    def fire_charge(self):
        """0..1 charge of the active fire scheme (dwell ring / voice meter)."""
        return self._fire.charge

    def pointer(self):
        return self._mouse

    def set_pointer(self, x, y):
        """Move the aim point (and warp the real cursor) to a logical position."""
        x = max(0, min(config.SCREEN_W - 1, int(x)))
        y = max(0, min(config.SCREEN_H - 1, int(y)))
        self._mouse = (x, y)
        self._aim.recenter(x, y)      # tilt: this orientation becomes centre
        try:
            self.pygame.mouse.set_pos(self.off_x + int(x * self.scale),
                                      self.off_y + int(y * self.scale))
        except Exception:
            pass

    def open_url(self, url):
        """Open a URL (or file://) in the system browser.  On Android, Python's
        webbrowser doesn't work under python-for-android, so fire an ACTION_VIEW
        intent via pyjnius instead."""
        if "ANDROID_ARGUMENT" in os.environ:
            try:
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                PythonActivity.mActivity.startActivity(intent)
            except Exception as e:
                print("[open_url] android open failed (%s): %s" % (url, e))
            return
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception as e:
            print("[open_url] failed (%s): %s" % (url, e))

    def open_help_file(self, path):
        """Show the local help page.  On Android a browser can't read the app's
        private files, so render the (self-contained) HTML in an in-app WebView;
        on desktop just open it in the system browser."""
        if "ANDROID_ARGUMENT" in os.environ:
            try:
                print("[help] opening in-app WebView: %s" % path)
                self._android_help_webview(path)
                return
            except Exception as e:
                print("[help] webview failed: %s" % e)
        self.open_url("file://" + path)

    def _android_help_webview(self, path):
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
        from jnius import autoclass
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        ShowHelp = _android_help_runnable_cls()
        self._help_refs = {}                # keep the dialog/listener alive
        self._help_runnable = ShowHelp(activity, html, self._help_refs)
        activity.runOnUiThread(self._help_runnable)

    def set_text_input(self, active):
        """Show/hide the on-screen keyboard for name entry.  On Android this
        pops the soft keyboard and routes typing through TEXTINPUT events; on
        desktop it just toggles which events feed `char` (physical key vs
        TEXTINPUT) and is otherwise a no-op."""
        active = bool(active)
        self._text_input = active
        try:
            if active:
                self.pygame.key.start_text_input()
            else:
                self.pygame.key.stop_text_input()
        except Exception:
            pass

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
        r = self.res
        self.frame.fill(color, (int(x * r), int(y * r), int(w * r), int(h * r)))

    def fill_rect_alpha(self, x, y, w, h, color, alpha):
        r = self.res
        s = self.pygame.Surface((int(w * r), int(h * r)), self.pygame.SRCALPHA)
        s.fill((color[0], color[1], color[2], alpha))
        self.frame.blit(s, (int(x * r), int(y * r)))

    def _surface_for(self, sprite, flip):
        key = (id(sprite), flip)
        surf = self._surf_cache.get(key)
        if surf is None:
            surf = self.pygame.Surface((sprite.pw, sprite.ph), self.pygame.SRCALPHA)
            px = sprite.pixels
            i = 0
            for yy in range(sprite.ph):
                for xx in range(sprite.pw):
                    r, g, b, a = px[i]
                    if a:
                        surf.set_at((xx, yy), (r, g, b, a))
                    i += 1
            if flip:
                surf = self.pygame.transform.flip(surf, True, False)
            self._surf_cache[key] = surf
        return surf

    def blit(self, sprite, x, y, flip=False):
        r = self.res
        self.frame.blit(self._surface_for(sprite, flip), (int(x * r), int(y * r)))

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
            if not self._no_sysfont:
                try:
                    f = self.pygame.font.SysFont("consolas", size, bold=bold)
                except Exception:
                    # iOS (and other sandboxes): SysFont shells out to fontconfig
                    # via subprocess to enumerate fonts, which isn't allowed/present.
                    # Fall back to pygame's bundled default font for good.
                    self._no_sysfont = True
            if f is None:
                f = self.pygame.font.Font(None, int(size))
                f.set_bold(bool(bold))
            self._fonts[key] = f
        return f

    def text(self, s, x, y, color=(255, 255, 255), center=False, big=False,
             size=None, bold=False):
        if size is None:
            size = 16 if big else 8
        if big:
            bold = True
        r = self.res
        # Render the font at res x size for crisp high-res text; place in frame px.
        img = self._font(int(size * r), bold).render(s, False, color)
        px = int(x * r)
        if center:
            px -= img.get_width() // 2
        self.frame.blit(img, (px, int(y * r)))

    def text_width(self, s, size=8, bold=False):
        # Logical width (game lays out in logical coords).
        return self._font(size, bold).size(s)[0]

    def clip(self, rect):
        """Restrict drawing to logical rect (x, y, w, h), or None to clear."""
        if rect is None:
            self.frame.set_clip(None)
        else:
            r = self.res
            self.frame.set_clip((int(rect[0] * r), int(rect[1] * r),
                                 int(rect[2] * r), int(rect[3] * r)))

    def image(self, path, x, y, w, h):
        """Blit an image file scaled to logical rect (x, y, w, h).  Cached by
        (path, scaled size).  Returns False if it can't be loaded (e.g. the
        screenshots aren't bundled), so callers can fall back to text."""
        r = self.res
        key = (path, int(w * r), int(h * r))
        if key not in self._img_cache:
            try:
                raw = self.pygame.image.load(path)
                self._img_cache[key] = self.pygame.transform.smoothscale(
                    raw, (int(w * r), int(h * r)))
            except Exception as e:
                print("[image] load failed %s: %s" % (path, e))
                self._img_cache[key] = None
        surf = self._img_cache[key]
        if surf is None:
            return False
        self.frame.blit(surf, (int(x * r), int(y * r)))
        return True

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
            # Mute voice firing briefly so the mic doesn't hear this effect and
            # fire a shot (or mask a real "Pew").
            self._fire.suppress(config.VOICE_SFX_SUPPRESS)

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
        self._aim.close()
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
