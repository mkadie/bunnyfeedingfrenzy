"""
BadgewareBackend: the game's Backend over the Pimoroni Badgeware API
(Tufty 2350, MicroPython).

Only uses names the Badgeware firmware puts in builtins (screen, badge, color,
rect, image, font, BUTTON_*, HIRES, VSYNC) -- see pimoroni/badgeware-docs
api/badge.md and api/image.md, and tufty2350 modules/common/badgeware.

Controls (handoff section 3):
  A / C / UP / DOWN   move the crosshair, hold to accelerate (KEYS aim)
  B                   click: throws in play, presses the nearest menu button
  A + C together      pause / resume
  UP + DOWN together  recentre the aim (tilt / head: this pose is the centre)
  HOME                back to the launcher (handled by the firmware)
  Sip-N-Puff cap      sip or puff = B, double puff = pause (when connected)
  Qw/ST Pad           either direction pad (D-pad, or X/B/Y/A by position) = the
                      arrows (L+R pause, U+D recentre); + or - = B (throw);
                      - held 1.5 s = recentre the tilt (no + and - chord here).
                      With a pad and no cap the aim defaults to TILT (the stick).
                      On the menu screens the directions step between buttons,
                      + picks, a short - goes back (on the title: leave the game).
Name entry is a letter picker: UP/DOWN change the letter, C adds a letter,
A removes one, B saves.  On the cap: sip = next letter, puff = next slot,
double sip = remove, double puff = save.
"""

import time

import config
import input_schemes
from aim_keys import KeyAim
from aim_imu import ImuTiltAim, CapHeadAim
from fire_badge import CapLink, make_pad

# badge, screen, color, rect, image, font, BUTTON_*, HIRES / LORES / VSYNC are
# Badgeware builtins, used as bare names the way the stock apps do (MicroPython
# resolves overridden builtins by name, not as attributes of `builtins`).

_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "

# Qw/ST Pad button -> badge button.  The face buttons are a second direction pad
# read by position (X top, B bottom, Y left, A right).
PAD_BUTTONS = {"U": "BUTTON_UP", "X": "BUTTON_UP", "D": "BUTTON_DOWN", "B": "BUTTON_DOWN",
               "L": "BUTTON_A", "Y": "BUTTON_A", "R": "BUTTON_C", "A": "BUTTON_C",
               "+": "BUTTON_B", "-": "BUTTON_B"}
PAD_RECAL_MS = 1500     # - held alone: recentre
# + and - are both throws here, so holding both is no HOME chord (it reset mid-game).

# Pixel ROM fonts to choose from for each requested text size (whatever the
# installed firmware actually has; missing names are skipped).
_FONT_CANDIDATES = ("nope", "sins", "smart", "ziplock", "absolute", "compass",
                    "winds", "fear")


class BadgewareBackend:
    HINTS = {
        "title1": "Aim with A C UP DOWN, B throws a carrot.",
        "start": "PRESS B TO START",
        "again": "PRESS B TO PLAY AGAIN",
        "resume": "B or A+C to resume",
        "quitmenu": "(HOME leaves the game)",
        "yes": "YES",
        "no": "NO",
        "name": "UP/DOWN letter  C next  A back  B save",
        "help_more": "B / puff for more  >",
        "help_close": "B / puff to CLOSE",
    }
    # Words while a Qw/ST Pad is plugged in (live_hints).  + clicks and throws; on the
    # menu screens a short - goes back (on the title: back to the badge menu).
    PAD_HINTS = {
        "title1": "Tilt aims, + or - throws a carrot.",
        "start": "B OR + TO START",
        "again": "B OR + TO PLAY AGAIN",
        "resume": "B or + resumes,  - quits",
        "quitmenu": "(- on the title goes back to the badge menu)",
        "name": "UP/DOWN letter  R next  L back  + save",
        "help_more": "+ for more  >",
        "help_close": "+ to CLOSE",
    }
    AIM_OPTIONS = [("KEYS", "keys"), ("TILT", "tilt"), ("HEAD", "head")]
    FIRE_OPTIONS = [("B/PUFF", "button"), ("HOLD", "dwell"), ("AUTO", "continuous")]
    SHOW_RESOLUTION = False
    SHOW_AIM_FLIP = True        # FLIP L/R, FLIP U/D on the settings screen

    def __init__(self, lores=False, vsync=True, show_fps=False):
        self.badge = badge          # noqa: F821 -- Badgeware builtin
        self._btn = {"BUTTON_A": BUTTON_A, "BUTTON_B": BUTTON_B,      # noqa: F821
                     "BUTTON_C": BUTTON_C, "BUTTON_UP": BUTTON_UP,    # noqa: F821
                     "BUTTON_DOWN": BUTTON_DOWN}                      # noqa: F821
        mode = LORES if lores else HIRES                              # noqa: F821
        if vsync:
            mode |= VSYNC                                             # noqa: F821
        self.badge.mode(mode)
        # badge.mode() replaces the `screen` builtin with a new image of the new
        # size (measured on firmware bw-1.29.0), so read it only after the switch.
        self.screen = screen        # noqa: F821
        self.badge.default_clear = None      # the game paints every pixel
        self.W = config.SCREEN_W
        self.H = config.SCREEN_H
        # 160x120 mode: draw the 320x240 game into an off-screen image and
        # scale it down at present() (handoff section 9 fallback).
        self._lores = lores
        if lores:
            self.target = image(self.W, self.H)
        else:
            self.target = self.screen
        self._full = rect(0, 0, self.W, self.H)
        self._colors = {}
        self._fonts = {}
        self._font_list = self._discover_fonts()
        self._sheet = image.load(_sheet_path())
        self._rects = {}
        self._img_key = None
        self._img = None
        self._mouse = (self.W // 2, 107)     # on the title's START button
        self._dt = 0.0
        self._last_ms = time.ticks_ms()
        self._show_fps = show_fps
        self._frames = 0
        self._fps_t0 = self._last_ms
        self.fps = 0.0
        self._pending = []
        self._picker = False
        self._name = ""
        self._rep_t = 0.0
        self._chord = False
        self.cap = CapLink()
        self.pad = make_pad()
        self._pad_now = set()        # badge buttons the pad holds this frame
        self._pad_prev = set()
        self._pad_block = None       # pad buttons held at launch: ignored until let go
        self._minus_since = None
        self._minus_menu = False     # that - went down on a menu screen
        self._recal_done = False
        self._menu = None            # the game: menu_key() / menu_targets() (set_menu_source)
        self._menu_key = None
        self._menu_on = False
        self._keys = KeyAim(self.W, self.H, self.held)
        self._aim = None
        self._fire = None
        self.rebuild_aim_scheme()
        self.rebuild_fire_scheme()

    # -- schemes -----------------------------------------------------------
    def rebuild_fire_scheme(self):
        self._fire = input_schemes.make_fire_scheme(
            config.FIRE_MODE, config.DWELL_TIME, config.DWELL_RADIUS,
            config.VOICE_THRESHOLD, config.AUTO_FIRE_INTERVAL)

    def rebuild_aim_scheme(self):
        if self._aim is not None and self._aim is not self._keys:
            self._aim.close()
        if config.MODE == "tilt":
            self._aim = ImuTiltAim(self.W, self.H)
        elif config.MODE == "head":
            self._aim = CapHeadAim(self.W, self.H, self.cap)
        else:
            self._aim = self._keys

    # -- timing ------------------------------------------------------------
    def tick(self):
        now = time.ticks_ms()
        ms = time.ticks_diff(now, self._last_ms)
        self._last_ms = now
        self._dt = min(max(ms, 0) / 1000.0, 0.05)
        self._frames += 1
        span = time.ticks_diff(now, self._fps_t0)
        if span >= 5000:
            self.fps = self._frames * 1000.0 / span
            print("[bff] %.1f fps" % self.fps)
            self._frames = 0
            self._fps_t0 = now
        return self._dt

    def ticks_ms(self):
        return time.ticks_ms()

    # -- buttons -----------------------------------------------------------
    def held(self, button):
        return self.badge.held(self._btn[button]) or button in self._pad_now

    def _pressed(self, button):
        return self.badge.pressed(self._btn[button]) or \
            (button in self._pad_now and button not in self._pad_prev)

    def set_menu_source(self, game):
        """The game tells which menu screen shows and where its buttons are."""
        self._menu = game

    def live_hints(self):
        """PAD_HINTS while a pad is plugged in (the game re-reads its words when this changes)."""
        return self.PAD_HINTS if self._pad_alive() else None

    def menu_focus(self):
        """The pointer while the pad steps through a menu (the game frames that button)."""
        return self._mouse if self._menu_on else None

    def _pad_alive(self):
        return self.pad is not None and self.pad.alive

    def _menu_nav(self):
        """True on a menu screen with a pad and no cap: the directions step between the
        buttons and tilt rests.  A newly opened screen (or a pad plugged in on one) puts the
        pointer on its first button."""
        if self._menu is None or self._picker:
            return False
        key = self._menu.menu_key()
        on = key is not None and self._pad_alive() and not self.cap.alive
        if on and (key != self._menu_key or not self._menu_on):
            pts = self._menu.menu_targets()
            if pts:
                self._mouse = pts[0]
        self._menu_key, self._menu_on = key, on
        return on

    def _menu_step(self, dx, dy):
        """Pointer to the next menu button in direction (dx, dy): up/down go to the nearest
        row that way (then the button most in line), left/right stay in the row if they can."""
        x0, y0 = self._mouse
        cands = []
        for (x, y) in self._menu.menu_targets():
            ax, ay = x - x0, y - y0
            along = ax * dx + ay * dy
            if along > 2:
                cands.append((along, abs(ay) if dx else abs(ax), (x, y)))
        if not cands:
            return
        if dx:
            row = [c for c in cands if c[1] <= 8]
            pick = min(row or cands, key=lambda c: c[0] + 2 * c[1])
        else:
            near = min(c[0] for c in cands)
            pick = min([c for c in cands if c[0] <= near + 6], key=lambda c: c[1])
        self._mouse = pick[2]

    def _poll_pad(self, menu=False, events=None):
        """Read the Qw/ST Pad once per frame: buttons, then the - hold (recentre).  On a menu
        screen - is no click: let go quickly, it goes back (an "escape")."""
        self._pad_prev = self._pad_now
        names = self.pad.poll() if self.pad is not None else None
        if names is None:
            self._pad_now = set()
            self._pad_block = None
            self._minus_since = None
            return
        if self._pad_block is None:
            self._pad_block = set(names)
        self._pad_block &= names
        live = names - self._pad_block
        self._pad_now = set(PAD_BUTTONS[n] for n in live if not (menu and n == "-"))
        now = time.ticks_ms()
        plus, minus = "+" in live, "-" in live
        if minus and not plus:
            if self._minus_since is None:
                self._minus_since = now
                self._minus_menu = menu
            elif not self._recal_done and time.ticks_diff(now, self._minus_since) >= PAD_RECAL_MS:
                print("[bff] - held: recentred")
                self.recenter()
                self._recal_done = True
        else:
            if (not minus and self._minus_since is not None and not self._recal_done
                    and self._minus_menu and menu and events is not None):
                events.append(("escape",))
            self._minus_since = None
            self._recal_done = False

    # -- input -------------------------------------------------------------
    def poll(self):
        events = self._pending
        self._pending = []
        dt = self._dt
        cap = self.cap.poll()          # None when no cap is answering
        cap_pressed = cap["pressed"] if cap else 0
        menu = self._menu_nav()
        self._poll_pad(menu, events)
        changed = config.set_cap_connected(self.cap.alive)   # cap on: aim by head (unless changed)
        if config.set_pad_connected(self.pad is not None and self.pad.alive):   # pad on: by tilt
            changed = True
        if changed:
            self.rebuild_aim_scheme()

        if self._picker:
            self._poll_picker(events, cap_pressed, dt)
            return events

        a, c = self.held("BUTTON_A"), self.held("BUTTON_C")
        up, dn = self.held("BUTTON_UP"), self.held("BUTTON_DOWN")
        scheme_events = []
        if a and c:
            if not self._chord and (self._pressed("BUTTON_A") or self._pressed("BUTTON_C")):
                events.append(("char", " "))          # pause / resume
            self._chord = True
        elif up and dn:
            if not self._chord and (self._pressed("BUTTON_UP") or self._pressed("BUTTON_DOWN")):
                self.recenter()
            self._chord = True
        elif not (a or c or up or dn):
            self._chord = False

        click = self._pressed("BUTTON_B")
        if cap_pressed & (CapLink.SIP | CapLink.PUFF | CapLink.DOUBLE_SIP):
            click = True
        if cap_pressed & CapLink.DOUBLE_PUFF:
            events.append(("char", " "))
        if click:
            ev = ("down",) + self._mouse
            events.append(ev)
            scheme_events.append(ev)

        # Aim: on a menu screen with the pad, the directions step between buttons;
        # else the chosen scheme, or the keys while it has no data (no stick, cap
        # absent) and while a chord is held.
        pos = None
        if menu:
            for name, d in (("BUTTON_UP", (0, -1)), ("BUTTON_DOWN", (0, 1)),
                            ("BUTTON_A", (-1, 0)), ("BUTTON_C", (1, 0))):
                if self._pressed(name):
                    self._menu_step(*d)
            pos = self._mouse
        elif self._aim is not self._keys and not self._chord:
            pos = self._aim.update(dt, self._mouse)
        if pos is None:
            pos = self._keys.update(dt, self._mouse, frozen=self._chord)
        self._mouse = (int(pos[0]), int(pos[1]))

        for (fx, fy) in self._fire.process(scheme_events, self._mouse, dt):
            events.append(("fire", int(fx), int(fy)))
        return events

    def _poll_picker(self, events, cap_pressed, dt):
        n = config.HIGHSCORE_NAME_LEN
        step = 0
        if self._pressed("BUTTON_UP") or cap_pressed & CapLink.SIP:
            step, self._rep_t = 1, 0.4
        elif self._pressed("BUTTON_DOWN"):
            step, self._rep_t = -1, 0.4
        elif self.held("BUTTON_UP") or self.held("BUTTON_DOWN"):
            self._rep_t -= dt
            if self._rep_t <= 0:
                self._rep_t = 0.12
                step = 1 if self.held("BUTTON_UP") else -1
        if step and self._name:
            i = (_LETTERS.find(self._name[-1]) + step) % len(_LETTERS)
            self._name = self._name[:-1] + _LETTERS[i]
            events.append(("back",))
            events.append(("char", _LETTERS[i]))
        if (self._pressed("BUTTON_C") or cap_pressed & CapLink.PUFF) and len(self._name) < n:
            self._name += "A"
            events.append(("char", "A"))
        if (self._pressed("BUTTON_A") or cap_pressed & CapLink.DOUBLE_SIP) and len(self._name) > 1:
            self._name = self._name[:-1]
            events.append(("back",))
        if self._pressed("BUTTON_B") or cap_pressed & CapLink.DOUBLE_PUFF:
            events.append(("enter",))

    def recenter(self):
        """UP+DOWN: the current pose becomes the centre of the play area."""
        self.set_pointer(self.W // 2, (config.ground_top_y() + self.H - config.BOTTOM_MARGIN) // 2)
        self.cap.recenter()

    def pointer(self):
        return self._mouse

    def set_pointer(self, x, y):
        x = max(0, min(self.W - 1, int(x)))
        y = max(0, min(self.H - 1, int(y)))
        self._mouse = (x, y)
        self._aim.recenter(x, y)

    def set_text_input(self, active):
        """Name entry opens/closes: run the letter picker instead of aiming."""
        active = bool(active)
        if active and not self._picker:
            self._name = "A"
            self._pending.append(("char", "A"))
        self._picker = active

    def open_url(self, url):
        pass                                   # no browser on the badge

    def open_help_file(self, path):
        pass

    def fire_charge(self):
        return self._fire.charge

    # -- drawing -----------------------------------------------------------
    def _color(self, c, alpha=255):
        key = (c[0], c[1], c[2], alpha)
        col = self._colors.get(key)
        if col is None:
            if alpha >= 255:
                col = color.rgb(c[0], c[1], c[2])
            else:
                col = color.rgb(c[0], c[1], c[2], alpha)
            self._colors[key] = col
        return col

    def clear(self, color):
        t = self.target
        t.pen = self._color(color)
        t.clear()

    def fill_rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        t = self.target
        t.pen = self._color(color)
        t.rectangle(int(x), int(y), int(w), int(h))

    def fill_rect_alpha(self, x, y, w, h, color, alpha):
        if w <= 0 or h <= 0:
            return
        t = self.target
        t.pen = self._color(color, alpha)
        t.rectangle(int(x), int(y), int(w), int(h))

    def _src_rect(self, sprite):
        r = self._rects.get(sprite.name)
        if r is None:
            r = rect(sprite.x, sprite.y, sprite.w // sprite.scale, sprite.h // sprite.scale)
            self._rects[sprite.name] = r
        return r

    def blit(self, sprite, x, y, flip=False):
        x, y = int(x), int(y)
        w, h = sprite.w, sprite.h
        if flip:                       # negative width flips horizontally
            self.target.blit(self._sheet, self._src_rect(sprite), rect(x + w, y, -w, h))
        else:
            self.target.blit(self._sheet, self._src_rect(sprite), rect(x, y, w, h))

    def crosshair(self, x, y):
        c = (255, 80, 80)
        x, y = int(x), int(y)
        self.fill_rect(x - 4, y, 3, 1, c)
        self.fill_rect(x + 2, y, 3, 1, c)
        self.fill_rect(x, y - 4, 1, 3, c)
        self.fill_rect(x, y + 2, 1, 3, c)

    def _discover_fonts(self):
        found = []
        for name in _FONT_CANDIDATES:
            try:
                f = getattr(font, name)
            except AttributeError:
                continue
            h = getattr(f, "height", 0)
            if not h:
                self.target.font = f
                try:
                    h = int(self.target.measure_text("Ag")[1])
                except Exception:
                    h = 8
            found.append((h, f))
        found.sort(key=lambda t: t[0])
        return found

    def _font(self, size, bold):
        """(font, scale) whose glyph height is nearest the requested size."""
        key = int(size)
        hit = self._fonts.get(key)
        if hit is None:
            best = None
            for h, f in self._font_list:
                for scale in (1, 2, 3):
                    d = abs(h * scale - key)
                    if best is None or d < best[0] or (d == best[0] and scale < best[2]):
                        best = (d, f, scale)
            hit = (best[1], best[2]) if best else (font.sins, 1)
            self._fonts[key] = hit
        return hit

    def text(self, s, x, y, color=(255, 255, 255), center=False, big=False,
             size=None, bold=False):
        if size is None:
            size = 16 if big else 8
        f, scale = self._font(size, bold)
        t = self.target
        t.font = f
        x = int(x)
        if center:
            x -= int(t.measure_text(s, scale)[0]) // 2
        t.pen = self._color(color)
        t.text(s, x, int(y), scale)

    def text_width(self, s, size=8, bold=False):
        f, scale = self._font(size, bold)
        self.target.font = f
        return int(self.target.measure_text(s, scale)[0])

    def clip(self, r):
        if r is None:
            self.target.clip = self._full
        else:
            self.target.clip = rect(int(r[0]), int(r[1]), int(r[2]), int(r[3]))

    def image(self, path, x, y, w, h):
        """Blit a picture file into a rect; keeps only the latest one loaded."""
        key = (path, int(w), int(h))
        if key != self._img_key:
            self._img = None
            self._img_key = key
            try:
                self._img = image.load(path, int(w), int(h))
            except Exception as e:      # noqa: BLE001 -- missing file is fine
                print("[bff] image %s: %s" % (path, e))
        if self._img is None:
            return False
        self.target.blit(self._img, int(x), int(y))
        return True

    def present(self):
        if self._show_fps:
            self.fill_rect(self.W - 34, self.H - 10, 34, 10, (0, 0, 0))
            self.text("%d" % int(self.fps), self.W - 32, self.H - 10, (255, 255, 0), size=8)
        if self._lores:
            self.screen.blit(self.target, rect(0, 0, self.screen.width, self.screen.height))
        self.badge.update()

    # -- audio: the badge has no speaker -----------------------------------
    def play(self, name):
        pass

    def play_music(self):
        pass

    def stop_music(self):
        pass

    def quit(self):
        self.cap.close()


def _sheet_path():
    import pixelart
    return pixelart.SHEET
