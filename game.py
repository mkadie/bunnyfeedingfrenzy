"""
Bunny Feeding Frenzy -- game state machine and rendering.

Owns the rules: spawning bunnies from the bushes (up to `level` at once),
throwing the carrot, feeding / escaping, scoring, levels (cleared by count
and/or a countdown timer), lives, and the title / game-over screens.  Talks to
the world only through a Backend.
"""

import math
import random

import _compat
import config as cfg
import pixelart as art
import highscores
import sponsors
from entities import Bunny, Carrot, Bush, BUNNY_W, BUNNY_H

GAMEOVER_LOCK_TIME = 5.0      # min seconds on the end screen before a new game

# Background colours
SKY = (150, 205, 235)
SKY_LOW = (190, 225, 245)
GROUND = (110, 175, 75)
GROUND_DK = (90, 150, 60)
GROUND_GOLD = (224, 188, 70)      # grass during double points
GROUND_GOLD_DK = (196, 158, 48)
DIRT = (150, 120, 80)
LAUNCH_BG = (92, 148, 62)   # single clean strip the player's carrot rests on

# R.O.A.R. brand palette (from the flyer)
MAGENTA = (230, 18, 122)
INK = (25, 25, 30)
RAINBOW = [(228, 3, 3), (255, 140, 0), (255, 237, 0),
           (0, 145, 70), (0, 90, 220), (118, 20, 140)]

# Game phases
(TITLE, PLAYING, PAUSED, CONFIRM_QUIT, ENTER_NAME, GAMEOVER, CONFIG,
 CREDITS, HELP) = range(9)

# In-game HELP screen (desktop / embedded): a picture-per-page slideshow that
# advances on click/puff, with an X close button.  Each entry is
# (screenshot filename, heading, [explanation lines, ~38 chars max]).  Android
# shows the illustrated docs/help.html WebView instead.
HELP_PAGES = [
    ("1_title.png", "WELCOME", [
        "Throw carrots to feed hungry bunnies",
        "before they hop off the screen.",
    ]),
    ("help_field.png", "THE FIELD", [
        "Bunnies pop out and cross the field.",
        "Feed them before they escape!",
    ]),
    ("help_throw.png", "THROW A CARROT", [
        "Aim AHEAD of a hopping bunny -",
        "carrots arc as they fly, so lead it.",
    ]),
    ("help_happy.png", "FED & HAPPY", [
        "A fed bunny munches the carrot and",
        "floats up happy. You score points!",
    ]),
    ("help_lives.png", "LIVES", [
        "The carrots (top-right) are your lives.",
        "A bunny that escapes costs you one.",
    ]),
    ("5_end.png", "GAME OVER", [
        "Lose all 3 carrots and it's game over.",
        "Beat a top score? Enter your initials!",
    ]),
    ("7_settings.png", "HOW YOU PLAY", [
        "In SETTINGS pick your control:",
        "Mouse, Touch, or Tilt + \"Pew\".",
    ]),
]

# Clickable rects (x, y, w, h), logical pixels.
BTN_MENU = (2, 2, 18, 14)        # top-left: back to start (with confirm)
BTN_PAUSE = (22, 2, 18, 14)      # top-left: pause
BTN_QUIT = (170, 122, 58, 20)    # on the PAUSED overlay (right)
BTN_PHELP = (92, 122, 58, 20)    # HELP, on the PAUSED overlay (left)
BTN_YES = (92, 116, 60, 22)      # on the CONFIRM_QUIT overlay
BTN_NO = (168, 116, 60, 22)
BTN_SAVE = (90, 98, 140, 22)     # on the ENTER_NAME overlay (inactive until typed)
# TITLE screen: the big START button plus a row of three below it.  (HELP is a
# labelled row button, not a tiny corner "?" -- corners are hard to hit and sit
# in the phone's edge-gesture zone.)
BTN_START = (85, 98, 150, 18)
BTN_SETTINGS = (10, 120, 70, 18)
BTN_CREDITS = (86, 120, 70, 18)
BTN_HELP = (162, 120, 70, 18)
BTN_TQUIT = (238, 120, 72, 18)       # QUIT on the title: leaves the game

# Touch targets are small on a phone.  Two aids:
#  * _tap() adds this much slop (logical px) on every side of a button.
#  * busy screens use _nearest() instead -- a tap picks the closest button, so
#    there are no dead zones or overlaps (best for assistive/imprecise input).
TAP_SLOP = 16
BTN_RETURN = (10, 6, 74, 18)         # on the CREDITS page
BTN_HELPX = (286, 4, 28, 22)         # "X" close button on the HELP screen (top-right)
# CONFIG screen
DIFF_CELL_W, DIFF_CELL_H, DIFF_CELL_Y, DIFF_GAP = 34, 16, 39, 4
BTN_MOUSE = (59, 79, 62, 16)
BTN_TOUCH = (129, 79, 62, 16)
BTN_TILT = (199, 79, 62, 16)
AIM_RECTS = (BTN_MOUSE, BTN_TOUCH, BTN_TILT)
BTN_ADV_ON = (78, 109, 72, 16)
BTN_ADV_OFF = (170, 109, 72, 16)
BTN_BACK = (128, 191, 64, 20)
# FIRE selector: label -> FIRE_MODE value
FIRE_OPTIONS = [("TAP", "click"), ("HOLD", "dwell"),
                ("VOICE", "voice"), ("AUTO", "continuous")]
# CONTROL selector: label -> MODE value, one per BTN_MOUSE/TOUCH/TILT slot.
AIM_OPTIONS = [("MOUSE", "mouse"), ("TOUCH", "touch"), ("TILT", "tilt")]
# Words that name the input device.  A backend may replace any of these with a
# HINTS dict (the badge says "B" where the desktop says "click").
HINTS = {
    "title1": "Aim with the mouse, click to throw a carrot.",
    "start": "CLICK TO START",
    "again": "CLICK TO PLAY AGAIN",
    "resume": "Tap anywhere or press SPACE to resume",
    "quitmenu": "(Esc also opens the quit menu)",
    "yes": "YES (Y)",
    "no": "NO (N)",
    "name": "Type your initials on the keyboard  -  ENTER also saves",
    "help_more": "Click / puff for more  >",
    "help_close": "Click / puff to CLOSE",
}
FIRE_BTN_Y, FIRE_BTN_W, FIRE_BTN_H, FIRE_BTN_GAP = 139, 60, 16, 5
# RESOLUTION selector
BTN_RES1 = (78, 169, 72, 16)
BTN_RES2 = (170, 169, 72, 16)
# Cloud weapons (x, y, w, h) -- sleep on the left, rain on the right
SLEEP_CLOUD = (16, 22, 46, 26)
RAIN_CLOUD = (320 - 16 - 46, 22, 46, 26)


def _centre(r):
    return (r[0] + r[2] // 2, r[1] + r[3] // 2)


class Game:
    def __init__(self, backend):
        self.be = backend
        self.bushes = self._make_bushes()
        self.tables = highscores.load()
        self.name_buf = ""
        self.quit_requested = False    # set when the player exits from the title
        self.help_page = 0             # current page on the in-game HELP screen
        self.help_return_phase = TITLE # where to go when HELP is closed
        self._link_rect = None         # clickable TSSFAA.com link (set while drawn)
        self.sponsors = sponsors.load()
        self.scroll_t = 0.0            # ever-advancing clock for marquees/credits
        # Per-platform wording / choices (see HINTS, AIM_OPTIONS, FIRE_OPTIONS).
        self.hints = dict(HINTS)
        self.hints.update(getattr(backend, "HINTS", {}))
        self._base_hints = self.hints
        self._hint_extra = None        # backend.live_hints(): words for a plugged-in pad
        if hasattr(backend, "set_menu_source"):
            backend.set_menu_source(self)   # the badge steps a pad between menu buttons
        self.aim_options = getattr(backend, "AIM_OPTIONS", AIM_OPTIONS)
        self.fire_options = getattr(backend, "FIRE_OPTIONS", FIRE_OPTIONS)
        self.show_resolution = getattr(backend, "SHOW_RESOLUTION", True)
        # Aim-flip toggles share the resolution row, so only where that row is free.
        self.show_aim_flip = (getattr(backend, "SHOW_AIM_FLIP", False)
                              and not self.show_resolution)
        self.reset()

    # -- setup -------------------------------------------------------------
    def _make_bushes(self):
        n = max(1, cfg.NUM_BUSHES)
        margin = 30
        span = cfg.SCREEN_W - 2 * margin
        bushes = []
        for i in range(n):
            x = margin + (span * (i + 0.5) / n)
            bushes.append(Bush(int(x)))
        return bushes

    def reset(self):
        self._new_game()
        self.phase = TITLE

    def start(self):
        self._new_game()
        self.phase = PLAYING
        self.start_grace = 0.2        # swallow the fire from the starting click
        self._center_aim()
        self.be.play("start")

    def _center_aim(self):
        """Reset the aim point to the middle of the bunny area (accessibility)."""
        top = cfg.ground_top_y() - 4
        bottom = cfg.SCREEN_H - cfg.BOTTOM_MARGIN - BUNNY_H
        self.be.set_pointer(cfg.SCREEN_W // 2, (top + bottom) // 2 + BUNNY_H // 2)

    def _new_game(self):
        self.score = 0
        self.lives = cfg.START_LIVES
        self.level = 1
        self.fed = 0                  # total fed (for the game-over stats)
        self.level_fed = 0            # fed during the current level
        # Which high-score table this run belongs to (locked in at game start).
        self.run_difficulty = cfg.DIFFICULTY
        self.run_advanced = bool(cfg.ADVANCED_BUNNIES)
        self.level_time_left = cfg.LEVEL_TIME
        self.bunnies = []
        self.carrot = None
        self.spawn_timer = 0.6        # short lead-in before the first bunny
        self.flash = 0.0              # brief screen feedback timer
        self.reprieve = 0.0           # breather after a life lost (field cleared)
        # Cloud power-ups
        self.rain_ready = False       # charged by feeding a blue bunny
        self.sleep_ready = False      # charged by feeding a purple bunny
        self.rain_timer = 0.0         # rain-of-carrots active countdown
        self.sleep_timer = 0.0        # bunnies-frozen countdown
        self.sleep_flash = 0.0        # purple screen-flash countdown
        self.double_timer = 0.0       # double-points countdown (gold bunny)
        self.double_mult = 1          # current points multiplier (stacks via gold)
        self.start_grace = 0.0        # brief no-fire window after (re)entering play
        self.gameover_lock = 0.0      # min time on the end screen before restart
        self.be.stop_music()

    # -- main update -------------------------------------------------------
    def update(self, dt, events):
        for ev in events:
            self._handle_event(ev)

        self.scroll_t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)
        if self.sleep_flash > 0:
            self.sleep_flash = max(0.0, self.sleep_flash - dt)
        if self.gameover_lock > 0:
            self.gameover_lock = max(0.0, self.gameover_lock - dt)

        if self.phase != PLAYING:     # TITLE / PAUSED / CONFIRM_QUIT / etc freeze
            return

        if self.start_grace > 0:               # no-fire window after entering play
            self.start_grace = max(0.0, self.start_grace - dt)

        frozen = self.sleep_timer > 0          # Sleep cloud: bunnies frozen
        if frozen:
            self.sleep_timer = max(0.0, self.sleep_timer - dt)

        if self.rain_timer > 0:                # carrot shower: feed everything
            self.rain_timer = max(0.0, self.rain_timer - dt)
            # Feed any feedable bunny each frame, so bunnies that pop out DURING
            # the shower get fed too (not just the ones present when it started).
            for b in self.bunnies:
                if b.feedable():
                    self._feed(b)

        if self.double_timer > 0:              # gold bunny: (stacking) double points
            self.double_timer = max(0.0, self.double_timer - dt)
            if self.double_timer == 0:
                self.double_mult = 1
                self.be.stop_music()

        if self.reprieve > 0:
            # Post-life breather: field is clear, hold spawns and the level timer.
            self.reprieve -= dt
            if self.reprieve <= 0:
                self.reprieve = 0.0
                self.spawn_timer = 0.0   # bring the next bunny on promptly
        elif not frozen:
            self.level_time_left -= dt
            self._update_spawning(dt)

        # Bunnies (frozen ones skip movement; eating/floating still animate).
        for b in self.bunnies:
            if frozen and b.state in (Bunny.EMERGING, Bunny.HOPPING, Bunny.REARING):
                continue
            prev = b.state
            b.update(dt)
            if prev == Bunny.EATING and b.state == Bunny.FLOATING:
                self.be.play("happy")
        gone = [b for b in self.bunnies if b.state == Bunny.GONE]
        for b in gone:
            self.bunnies.remove(b)
        for b in gone:
            if b.outcome == "escaped" and self.phase == PLAYING:
                self._on_life_lost()

        # Carrot.
        if self.carrot is not None:
            self.carrot.update(dt)
            if self.carrot.done:
                self._resolve_carrot()
                self.carrot = None

        if self.reprieve == 0 and not frozen:
            self._maybe_level_up()

    # -- input routing -----------------------------------------------------
    def _handle_event(self, ev):
        kind = ev[0]
        if kind == "down":
            self._on_click(ev[1], ev[2])
        elif kind == "fire":
            self._on_fire(ev[1], ev[2])
        elif kind == "escape":
            self._on_escape_key()
        elif self.phase == CONFIRM_QUIT:
            if kind == "char" and ev[1] == "Y":
                self._goto_title()
            elif kind == "char" and ev[1] == "N":
                self.phase = PLAYING
        elif self.phase == ENTER_NAME:
            self._on_name_key(ev)
        elif kind == "char" and ev[1] == " " and self.phase in (PLAYING, PAUSED):
            self._toggle_pause()

    def _on_escape_key(self):
        if self.phase == TITLE:
            self.quit_requested = True
        elif self.phase in (PLAYING, PAUSED):
            self.phase = CONFIRM_QUIT
        elif self.phase == CONFIRM_QUIT:
            self.phase = PLAYING           # Esc cancels the prompt
        elif self.phase == HELP:
            self.phase = self.help_return_phase
        elif self.phase in (ENTER_NAME, GAMEOVER, CONFIG, CREDITS):
            self._goto_title()

    def _toggle_pause(self):
        if self.phase == PLAYING:
            self.phase = PAUSED
        elif self.phase == PAUSED:
            self._resume_playing()

    def _resume_playing(self):
        """Enter PLAYING with a brief grace so the triggering click/tap doesn't
        also throw a carrot."""
        self.phase = PLAYING
        self.start_grace = 0.2

    def _goto_title(self):
        self.name_buf = ""
        self.be.set_text_input(False)      # ensure the soft keyboard is hidden
        self.phase = TITLE

    def _open_help(self):
        """Show how-to-play.  On Android the illustrated docs/help.html pops up
        in an in-app WebView (it comes to the front).  On desktop/embedded a
        browser tab would open BEHIND the full-screen game, so show the in-game
        HELP screen instead -- it's always on top and needs no browser."""
        if _compat.is_android():
            if cfg.HELP_URL:
                self.be.open_url(cfg.HELP_URL)
            else:
                self.be.open_help_file(_compat.bundled_path("docs", "help.html"))
            return
        self.help_return_phase = self.phase    # title or pause -- return there
        self.help_page = 0
        self.phase = HELP

    @staticmethod
    def _in(rect, x, y):
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    @staticmethod
    def _tap(rect, x, y):
        """Like _in, but with TAP_SLOP padding so menu buttons are easy to hit
        on a touch screen (and for assistive devices)."""
        rx, ry, rw, rh = rect
        return (rx - TAP_SLOP <= x <= rx + rw + TAP_SLOP and
                ry - TAP_SLOP <= y <= ry + rh + TAP_SLOP)

    @staticmethod
    def _nearest(buttons, x, y, max_dist=None):
        """Activate the button whose centre is closest to the tap.  This splits
        the screen into nearest-button regions (no dead zones, no overlap), so
        an imprecise tap still hits the intended button.  `buttons` is a list of
        (rect, callback).  With max_dist set, taps farther than that from every
        button do nothing (returns False)."""
        best, best_d = None, None
        for rect, cb in buttons:
            rx, ry, rw, rh = rect
            dx = x - (rx + rw / 2.0)
            dy = y - (ry + rh / 2.0)
            d = dx * dx + dy * dy
            if best_d is None or d < best_d:
                best, best_d = cb, d
        if best is not None and (max_dist is None or best_d <= max_dist * max_dist):
            best()
            return True
        return False

    # -- small click actions (named so button tables stay readable) --------
    def _goto_config(self):
        self.phase = CONFIG

    def _goto_credits(self):
        self.phase = CREDITS

    def _quit_from_title(self):
        self.quit_requested = True       # the main loop exits (badge: back to the menu)

    def _goto_confirm_quit(self):
        self.phase = CONFIRM_QUIT

    def _set_aim(self, mode):
        cfg.set_mode(mode)
        self.be.rebuild_aim_scheme()

    def _flip_aim(self, axis):
        cfg.toggle_tilt_invert(axis)
        self.be.rebuild_aim_scheme()     # tilt reads the invert flags when built

    def _set_fire(self, mode):
        cfg.set_fire_mode(mode)
        self.be.rebuild_fire_scheme()

    def _config_buttons(self):
        """(rect, action) for every Settings-screen button, for _nearest()."""
        b = [(self._diff_cell(i), lambda i=i: cfg.set_difficulty(i + 1))
             for i in range(5)]
        b += [(self._fire_btn(i), lambda m=mode: self._set_fire(m))
              for i, (_, mode) in enumerate(self.fire_options)]
        b += [(rect, lambda m=mode: self._set_aim(m))
              for rect, (_, mode) in zip(AIM_RECTS, self.aim_options)]
        b += [(BTN_ADV_ON, lambda: cfg.set_advanced_bunnies(True)),
              (BTN_ADV_OFF, lambda: cfg.set_advanced_bunnies(False))]
        if self.show_resolution:
            b += [(BTN_RES1, lambda: cfg.set_resolution(1)),
                  (BTN_RES2, lambda: cfg.set_resolution(2))]
        elif self.show_aim_flip:
            b += [(BTN_RES1, lambda: self._flip_aim("x")),
                  (BTN_RES2, lambda: self._flip_aim("y"))]
        b += [(BTN_BACK, self._goto_title)]
        return b

    def _on_click(self, x, y):
        # The TSSFAA.com credit link (shown on title / game-over / name-entry).
        if self.phase == HELP:
            if self._tap(BTN_HELPX, x, y):     # X in the corner closes
                self.phase = self.help_return_phase
                return
            # Any other click/puff advances; past the last page closes back.
            self.help_page += 1
            if self.help_page >= len(HELP_PAGES):
                self.phase = self.help_return_phase
            return
        if self._link_rect is not None and self._in(self._link_rect, x, y):
            self.be.open_url("https://tssfaa.com")
            return
        if self.phase == TITLE:
            # Nearest-button: a tap anywhere picks the closest of these.
            self._nearest([(BTN_START, self.start),
                           (BTN_SETTINGS, self._goto_config),
                           (BTN_CREDITS, self._goto_credits),
                           (BTN_HELP, self._open_help),
                           (BTN_TQUIT, self._quit_from_title)], x, y)
            return
        if self.phase == CREDITS:
            if self._tap(BTN_RETURN, x, y):
                self.phase = TITLE
            return
        if self.phase == GAMEOVER:
            if self.gameover_lock <= 0:        # locked for the first few seconds
                self.start()
            return
        if self.phase == CONFIG:
            self._nearest(self._config_buttons(), x, y)
            return
        if self.phase == ENTER_NAME:
            # Only the SAVE button records, and only once a name is entered --
            # so a stray click can never skip the entry with an empty name.
            if self.name_buf and self._tap(BTN_SAVE, x, y):
                self._submit_name()
            return
        if self.phase == CONFIRM_QUIT:
            if self._tap(BTN_YES, x, y):
                self._goto_title()
            elif self._tap(BTN_NO, x, y):
                self._resume_playing()
            return
        if self.phase == PAUSED:
            # HELP/QUIT if the tap is near one; otherwise resume.
            if not self._nearest([(BTN_PHELP, self._open_help),
                                  (BTN_QUIT, self._goto_confirm_quit)],
                                 x, y, max_dist=70):
                self._resume_playing()
            return
        # PLAYING -- a raw click only works the HUD buttons; the actual throw
        # arrives as a ("fire", ...) event from the active fire scheme.
        if self._tap(BTN_PAUSE, x, y):
            self._toggle_pause()
        elif self._tap(BTN_MENU, x, y):
            self.phase = CONFIRM_QUIT

    def _on_fire(self, x, y):
        """Throw a carrot toward (x, y) -- driven by the FIRE_MODE scheme."""
        if self.phase != PLAYING or self.reprieve > 0 or self.start_grace > 0:
            return
        if self._tap(BTN_PAUSE, x, y) or self._tap(BTN_MENU, x, y):
            return                         # don't throw when aiming at a button
        # Pressing a charged cloud triggers its power-up instead of throwing.
        # (Guarded against re-firing while the effect is still running.)
        if self._powerups_active():
            if self.rain_ready and self.rain_timer <= 0 and self._in(RAIN_CLOUD, x, y):
                self._activate_rain()
                return
            if self.sleep_ready and self.sleep_timer <= 0 and self._in(SLEEP_CLOUD, x, y):
                self._activate_sleep()
                return
        if self.carrot is None:            # one carrot in flight at a time
            launch = (cfg.SCREEN_W / 2, cfg.SCREEN_H - 3)
            self.carrot = Carrot(launch, (x, y), cfg.carrot_flight_time(self.level))
            self.be.play("throw")

    def _activate_rain(self):
        self.rain_ready = False
        self.rain_timer = cfg.RAIN_TIME
        # While rain_timer is active, update() feeds every feedable bunny each
        # frame -- including ones that emerge mid-shower.  Events are handled
        # before that block, so bunnies present now are fed this same frame.
        self.be.play("happy")

    def _activate_sleep(self):
        self.sleep_ready = False
        self.sleep_timer = cfg.SLEEP_TIME
        self.sleep_flash = 0.6             # two purple pulses
        self.be.play("level")

    # -- name entry --------------------------------------------------------
    def _on_name_key(self, ev):
        if ev[0] == "char":
            ch = ev[1]
            if ch in highscores.VALID_CHARS and len(self.name_buf) < cfg.HIGHSCORE_NAME_LEN:
                self.name_buf += ch
        elif ev[0] == "back":
            self.name_buf = self.name_buf[:-1]
        elif ev[0] == "enter":
            if self.name_buf:                 # ignore Enter on an empty name
                self._submit_name()

    def _current_table(self):
        return highscores.get(self.tables, self.run_difficulty, self.run_advanced)

    def _submit_name(self):
        table = highscores.insert(self._current_table(), self.name_buf, self.score)
        highscores.put(self.tables, self.run_difficulty, self.run_advanced, table)
        highscores.save(self.tables)
        self.name_buf = ""
        self.be.set_text_input(False)      # hide the soft keyboard
        self._show_gameover()

    def _show_gameover(self):
        self.phase = GAMEOVER
        self.gameover_lock = GAMEOVER_LOCK_TIME

    # -- spawning ----------------------------------------------------------
    def _occupied(self):
        """Bunnies actively on the field (a fed/floating one frees its slot)."""
        return sum(1 for b in self.bunnies if b.feedable())

    def _update_spawning(self, dt):
        if self._occupied() < cfg.target_concurrent(self.level):
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                bush = random.choice(self.bushes)
                self.bunnies.append(
                    Bunny(bush.cx, bush.y, self.level, self._roll_color()))
                self.spawn_timer = cfg.stagger_interval(self.level)

    def _powerups_active(self):
        return cfg.ADVANCED_BUNNIES and self.level >= cfg.POWERUP_MIN_LEVEL

    def _roll_color(self):
        if not self._powerups_active():
            return "normal"
        # Decide whether to make a coloured bunny; if its cloud is already full,
        # it becomes GOLD instead (feeding gold = double points, which stacks).
        if random.random() < cfg.PURPLE_CHANCE:
            return "gold" if self.sleep_ready else "purple"
        if random.random() < cfg.BLUE_CHANCE:
            return "gold" if self.rain_ready else "blue"
        if random.random() < cfg.RAINBOW_CHANCE:
            return "rainbow"
        return "normal"

    def _free_slot_soon(self):
        """A slot opened up (feed/escape).  Only short-circuit the spawn timer
        when the field is now EMPTY -- if other bunnies are still around, let
        the normal stagger timer run out before the next one appears."""
        if self._occupied() == 0:
            self.spawn_timer = min(self.spawn_timer, cfg.RESPAWN_DELAY)

    # -- carrot / feeding --------------------------------------------------
    def _resolve_carrot(self):
        lx, ly = self.carrot.landing()
        # "Close enough" aid widens the hit radius, shrinking each level to 0.
        r = cfg.CARROT_HIT_RADIUS + cfg.close_enough(self.level)
        target, best = None, r * r
        for b in self.bunnies:
            if not b.feedable():
                continue
            bx, by = b.center()
            d = (lx - bx) ** 2 + (ly - by) ** 2
            if d <= best:
                best, target = d, b
        if target is not None:
            self._feed(target)
        else:
            # Wasted carrot.
            self.be.play("miss")
            if cfg.MISS_PENALTY:
                self.score = max(cfg.SCORE_MIN, self.score - cfg.MISS_PENALTY)

    def _feed(self, bunny):
        pts = bunny.feed()
        if self.double_timer > 0:
            pts *= self.double_mult
        self.score += pts
        self.fed += 1
        self.level_fed += 1
        # Special bunnies: blue/purple charge clouds, rainbow grants a life,
        # gold turns on (stacking) double points.
        if cfg.ADVANCED_BUNNIES:
            if bunny.color == "blue":
                self.rain_ready = True
            elif bunny.color == "purple":
                self.sleep_ready = True
            elif bunny.color == "rainbow":
                self.lives = min(cfg.LIVES_MAX, self.lives + cfg.RAINBOW_BONUS_LIVES)
            elif bunny.color == "gold":
                # Stack: another gold while active multiplies the multiplier.
                self.double_mult = (self.double_mult * cfg.DOUBLE_POINTS_MULT
                                    if self.double_timer > 0 else cfg.DOUBLE_POINTS_MULT)
                self.double_timer = cfg.DOUBLE_POINTS_TIME
                self.be.play_music()
        self.be.play("eat")
        self._free_slot_soon()

    def _on_life_lost(self):
        self.lives -= 1
        self.flash = 0.25
        if self.lives <= 0:
            self._end_game()
        else:
            self.be.play("escape")
            # Clear the field and give the player a breather before bunnies return.
            self.bunnies = []
            self.carrot = None
            self.reprieve = cfg.REPRIEVE_PAUSE
            self._center_aim()        # return the aim to centre for the restart

    def _end_game(self):
        # Cancel any active power-up (and its looping music) on game over.
        self.be.stop_music()
        self.double_timer = 0.0
        self.double_mult = 1
        self.rain_timer = 0.0
        self.sleep_timer = 0.0
        self.sleep_flash = 0.0
        self.be.play("gameover")
        if highscores.qualifies(self._current_table(), self.score):
            self.name_buf = ""
            self.phase = ENTER_NAME
            self.be.set_text_input(True)   # pop the soft keyboard (Android)
        else:
            self._show_gameover()

    # -- levels ------------------------------------------------------------
    def _maybe_level_up(self):
        mode = cfg.level_advance_mode()
        by_count = self.level_fed >= cfg.BUNNIES_PER_LEVEL
        by_timer = self.level_time_left <= 0
        if mode == "count":
            advance = by_count
        elif mode == "timer":
            advance = by_timer
        else:  # "first"
            advance = by_count or by_timer
        if advance:
            self.level += 1
            self.level_fed = 0
            self.level_time_left = cfg.LEVEL_TIME
            self.be.play("level")
            self.flash = 0.25

    # -- rendering ---------------------------------------------------------
    # -- menu buttons for a direction pad (the badge backend asks) ------------
    def menu_key(self):
        """The menu screen showing (its phase), or None while playing or typing a name."""
        if self.phase in (TITLE, CONFIG, PAUSED, CONFIRM_QUIT, CREDITS, HELP, GAMEOVER):
            return self.phase
        return None

    def menu_targets(self):
        """(x, y) points a direction pad steps between on this screen; the first is
        where the pointer lands when the screen opens.  A click there does what the
        button does (the screens pick the nearest button)."""
        p = self.phase
        if p == PAUSED:       # above the buttons, out of their reach: a click resumes
            return [(cfg.SCREEN_W // 2, 60)] + [_centre(r) for r in self._menu_rects()]
        if p == HELP:         # anywhere but the X turns the page; the X closes
            return [(cfg.SCREEN_W // 2, cfg.SCREEN_H // 2)] + [_centre(r) for r in self._menu_rects()]
        return [_centre(r) for r in self._menu_rects()]

    def _menu_rects(self):
        p = self.phase
        if p == TITLE:
            return [BTN_START, BTN_SETTINGS, BTN_CREDITS, BTN_HELP, BTN_TQUIT]
        if p == CONFIG:
            return [BTN_BACK] + [r for r, _ in self._config_buttons() if r != BTN_BACK]
        if p == PAUSED:
            return [BTN_PHELP, BTN_QUIT]
        if p == CONFIRM_QUIT:
            return [BTN_YES, BTN_NO]
        if p == CREDITS:
            return [BTN_RETURN]
        if p == HELP:
            return [BTN_HELPX]
        if p == GAMEOVER:
            return [(cfg.SCREEN_W // 2 - 75, 204, 150, 18)]
        return []

    def _draw_menu_focus(self):
        """A frame round the button the pad has picked (the crosshair is easy to miss)."""
        focus = getattr(self.be, "menu_focus", None)
        pt = focus() if focus is not None else None
        if pt is None:
            return
        for r in self._menu_rects():
            if _centre(r) == pt:
                x, y, w, h = r
                c = (255, 226, 96)
                self.be.fill_rect(x - 3, y - 3, w + 6, 2, c)
                self.be.fill_rect(x - 3, y + h + 1, w + 6, 2, c)
                self.be.fill_rect(x - 3, y - 3, 2, h + 6, c)
                self.be.fill_rect(x + w + 1, y - 3, 2, h + 6, c)
                return

    def draw(self):
        self._link_rect = None        # re-set each frame only while the credit shows
        live = getattr(self.be, "live_hints", None)
        if live is not None:
            extra = live()
            if extra is not self._hint_extra:
                self._hint_extra = extra
                self.hints = dict(self._base_hints)
                if extra:
                    self.hints.update(extra)
        self._draw_background()
        for bush in self.bushes:
            self.be.blit(art.BUSH, bush.x, bush.y)
        if self._powerups_active() and self.phase in (PLAYING, PAUSED, CONFIRM_QUIT):
            self._draw_clouds()

        # Draw back-to-front so nearer (lower) bunnies overlap correctly.
        for b in sorted(self.bunnies, key=lambda b: b.y):
            bx, by = b.draw_pos()
            self.be.blit(b.sprite(), bx, by)
            # Carrot poking out while eating, near the mouth.
            if b.state == Bunny.EATING:
                if b.facing > 0:
                    mouth_x = bx + int(BUNNY_W * 0.62)
                else:
                    mouth_x = bx + int(BUNNY_W * 0.38) - art.CARROT.w
                self.be.blit(art.CARROT, mouth_x, by + int(BUNNY_H * 0.34))

        if self.carrot is not None:
            cx, cy = self.carrot.draw_pos()
            self.be.blit(self.carrot.sprite(), cx, cy)

        if self.rain_timer > 0:
            self._draw_rain()

        self._draw_launcher()
        if self.phase in (PLAYING, PAUSED, CONFIRM_QUIT):
            self._draw_hud()
            if self.phase == PLAYING and self.double_timer > 0:
                self._shadow_text("x%d POINTS!" % self.double_mult,
                                  cfg.SCREEN_W // 2, 40, size=16, color=(255, 226, 96))
            if self.phase == PLAYING and self.reprieve > 0:
                self._draw_ready()
        if self.phase == TITLE:
            self._draw_title()
        elif self.phase == CREDITS:
            self._draw_credits_page()
        elif self.phase == HELP:
            self._draw_help()
        elif self.phase == CONFIG:
            self._draw_config()
        elif self.phase == PAUSED:
            self._draw_pause()
        elif self.phase == CONFIRM_QUIT:
            self._draw_confirm()
        elif self.phase == ENTER_NAME:
            self._draw_enter_name()
        elif self.phase == GAMEOVER:
            self._draw_gameover()

        # Sleep cloud: a faint freeze tint plus a twin purple pulse on activation.
        if self.phase == PLAYING and self.sleep_timer > 0:
            self.be.fill_rect_alpha(0, 0, cfg.SCREEN_W, cfg.SCREEN_H,
                                    (120, 70, 180), 36)
        if self.phase == PLAYING and self.sleep_flash > 0:
            if (0.6 - self.sleep_flash) % 0.3 < 0.15:
                self.be.fill_rect_alpha(0, 0, cfg.SCREEN_W, cfg.SCREEN_H,
                                        (150, 60, 200), 150)

        self._draw_menu_focus()
        # Crosshair last, on top, with a dwell/voice charge ring when relevant.
        px, py = self.be.pointer()
        if self.phase == PLAYING:
            charge = self.be.fire_charge()
            if charge > 0:
                self._charge_ring(px, py, charge)
        self.be.crosshair(px, py)

    def _draw_clouds(self):
        rx, ry, rw, _ = RAIN_CLOUD
        ready = self.rain_ready and self.rain_timer <= 0
        self.be.blit(art.CLOUD_RAIN if self.rain_ready else art.CLOUD_OUTLINE, rx, ry)
        self.be.text("RAIN", rx + rw // 2, ry + 27,
                     (40, 90, 210) if self.rain_ready else (110, 120, 140),
                     center=True, size=8, bold=self.rain_ready)
        if ready:
            self.be.text("TAP!", rx + rw // 2, ry - 9, (255, 226, 96),
                         center=True, size=8, bold=True)
        sx, sy, sw, _ = SLEEP_CLOUD
        sready = self.sleep_ready and self.sleep_timer <= 0
        self.be.blit(art.CLOUD_SLEEP if self.sleep_ready else art.CLOUD_OUTLINE, sx, sy)
        self.be.text("SLEEP", sx + sw // 2, sy + 27,
                     MAGENTA if self.sleep_ready else (110, 120, 140),
                     center=True, size=8, bold=self.sleep_ready)
        if sready:
            self.be.text("TAP!", sx + sw // 2, sy - 9, (255, 226, 96),
                         center=True, size=8, bold=True)

    def _draw_rain(self):
        elapsed = cfg.RAIN_TIME - self.rain_timer
        for i in range(10):
            x = (i * 31 + 13) % cfg.SCREEN_W
            y = int((elapsed * 280 + i * 47) % (cfg.SCREEN_H + 30)) - 24
            self.be.blit(art.CARROT, x, y)

    def _charge_ring(self, x, y, frac):
        n, r = 12, 10
        for i in range(int(round(min(1.0, frac) * n))):
            a = -math.pi / 2 + 2 * math.pi * i / n
            self.be.fill_rect(x + int(round(math.cos(a) * r)) - 1,
                              y + int(round(math.sin(a) * r)) - 1, 2, 2,
                              (255, 230, 120))

    def _draw_background(self):
        horizon = cfg.ground_top_y()
        # Sky gradient (two bands keep it cheap for the LCD).
        self.be.fill_rect(0, 0, cfg.SCREEN_W, horizon // 2, SKY)
        self.be.fill_rect(0, horizon // 2, cfg.SCREEN_W, horizon - horizon // 2, SKY_LOW)
        # Ground -- turns gold while double points is active.
        gold = self.double_timer > 0
        grass = GROUND_GOLD if gold else GROUND
        grass_dk = GROUND_GOLD_DK if gold else GROUND_DK
        self.be.fill_rect(0, horizon, cfg.SCREEN_W, cfg.SCREEN_H - horizon, grass)
        self.be.fill_rect(0, horizon, cfg.SCREEN_W, 2, grass_dk)
        # A few darker grass streaks for texture.
        for i in range(0, cfg.SCREEN_W, 24):
            self.be.fill_rect(i + (i // 24 % 2) * 6, horizon + 10, 3, 1, grass_dk)
        if self.flash > 0:
            # subtle full-frame tint on level-up / life loss
            pass

    def _draw_launcher(self):
        # The player's carrot, held centre-bottom, ready to throw.  It sits on a
        # single clean colour strip (the reserved bottom margin) rather than a
        # textured patch; bunnies stop at the top of this strip.
        strip_h = cfg.BOTTOM_MARGIN
        self.be.fill_rect(0, cfg.SCREEN_H - strip_h, cfg.SCREEN_W, strip_h, LAUNCH_BG)
        x = cfg.SCREEN_W // 2 - art.CARROT.w // 2
        y = cfg.SCREEN_H - art.CARROT.h - 2
        self.be.blit(art.CARROT, x, y)

    def _draw_hud(self):
        # Top-left control buttons.
        self._icon_button(BTN_MENU, "menu")
        self._icon_button(BTN_PAUSE, "pause")
        self.be.text("SCORE %d" % self.score, 44, 2, (30, 30, 40))
        self.be.text("LV %d" % self.level, cfg.SCREEN_W // 2 - 12, 2, (30, 30, 40))
        # Lives as little carrots, top-right.
        for i in range(self.lives):
            self.be.blit(art.CARROT, cfg.SCREEN_W - 14 - i * 12, 1)
        # Level countdown bar (only when the timer can end the level).
        if cfg.level_advance_mode() in ("timer", "first"):
            self._draw_timer_bar()

    def _draw_timer_bar(self):
        frac = max(0.0, min(1.0, self.level_time_left / cfg.LEVEL_TIME))
        bw, bh = 60, 3
        bx = cfg.SCREEN_W // 2 - bw // 2
        by = 12
        self.be.fill_rect(bx - 1, by - 1, bw + 2, bh + 2, (40, 45, 55))
        col = (120, 220, 120) if frac > 0.3 else (235, 120, 90)
        self.be.fill_rect(bx, by, int(bw * frac), bh, col)

    def _icon_button(self, rect, kind):
        rx, ry, rw, rh = rect
        self.be.fill_rect(rx, ry, rw, rh, (58, 68, 90))
        self.be.fill_rect(rx + 1, ry + 1, rw - 2, rh - 2, (232, 236, 246))
        ink = (58, 68, 90)
        if kind == "pause":
            self.be.fill_rect(rx + 5, ry + 3, 3, rh - 6, ink)
            self.be.fill_rect(rx + rw - 8, ry + 3, 3, rh - 6, ink)
        elif kind == "menu":            # hamburger = back to start
            for k in range(3):
                self.be.fill_rect(rx + 4, ry + 3 + k * 3, rw - 8, 2, ink)

    def _rect_button(self, rect, label, color):
        rx, ry, rw, rh = rect
        self.be.fill_rect(rx, ry, rw, rh, color)
        self.be.text(label, rx + rw // 2, ry + (rh - 9) // 2, (255, 255, 255),
                     center=True, size=10, bold=True)

    def _draw_ready(self):
        cx = cfg.SCREEN_W // 2
        self.be.fill_rect_alpha(0, 52, cfg.SCREEN_W, 28, (10, 12, 24), 120)
        self._shadow_text("GET READY!", cx, 58, size=18, color=(255, 235, 120))

    def _draw_pause(self):
        cx = cfg.SCREEN_W // 2
        self.be.fill_rect_alpha(0, 0, cfg.SCREEN_W, cfg.SCREEN_H, (10, 14, 28), 150)
        self.be.text("PAUSED", cx, 60, (255, 255, 255), center=True, size=24, bold=True)
        self.be.text(self.hints["resume"], cx, 96,
                     (225, 228, 235), center=True, size=9)
        self._rect_button(BTN_PHELP, "HELP", (60, 120, 180))
        self._rect_button(BTN_QUIT, "QUIT", MAGENTA)
        self.be.text(self.hints["quitmenu"], cx, 150,
                     (175, 180, 195), center=True, size=8)

    def _draw_confirm(self):
        cx = cfg.SCREEN_W // 2
        self.be.fill_rect_alpha(0, 0, cfg.SCREEN_W, cfg.SCREEN_H, (10, 14, 28), 165)
        self.be.text("QUIT TO MENU?", cx, 56, (255, 120, 120),
                     center=True, size=20, bold=True)
        self.be.text("Return to the start screen?", cx, 90,
                     (228, 228, 235), center=True, size=10)
        self._rect_button(BTN_YES, self.hints["yes"], (70, 165, 95))
        self._rect_button(BTN_NO, self.hints["no"], MAGENTA)

    @staticmethod
    def _diff_cell(i):
        total = 5 * DIFF_CELL_W + 4 * DIFF_GAP
        sx = (cfg.SCREEN_W - total) // 2
        return (sx + i * (DIFF_CELL_W + DIFF_GAP), DIFF_CELL_Y, DIFF_CELL_W, DIFF_CELL_H)

    def _fire_btn(self, i):
        n = len(self.fire_options)
        total = n * FIRE_BTN_W + (n - 1) * FIRE_BTN_GAP
        sx = (cfg.SCREEN_W - total) // 2
        return (sx + i * (FIRE_BTN_W + FIRE_BTN_GAP), FIRE_BTN_Y, FIRE_BTN_W, FIRE_BTN_H)

    def _draw_config(self):
        self._panel(10, 214)
        cx = cfg.SCREEN_W // 2
        off = (66, 76, 98)
        self.be.text("SETTINGS", cx, 12, (255, 255, 255), center=True, size=16, bold=True)

        self.be.text("DIFFICULTY", cx, 28, MAGENTA, center=True, size=8, bold=True)
        for i in range(5):
            rx, ry, rw, rh = self._diff_cell(i)
            sel = (i + 1) == cfg.DIFFICULTY
            self.be.fill_rect(rx, ry, rw, rh, MAGENTA if sel else off)
            self.be.text(str(i + 1), rx + rw // 2, ry + rh // 2 - 6,
                         (255, 255, 255), center=True, size=11, bold=True)
        self.be.text("%d - %s  (higher = faster bunnies & levels)"
                     % (cfg.DIFFICULTY, cfg.difficulty_name().upper()),
                     cx, 57, (255, 226, 96), center=True, size=8, bold=True)

        self.be.text("CONTROL  (aim)", cx, 69, MAGENTA, center=True, size=8, bold=True)
        for rect, (label, mode) in zip(AIM_RECTS, self.aim_options):
            self._rect_button(rect, label, MAGENTA if cfg.MODE == mode else off)

        self.be.text("ADVANCED BUNNIES  (blue/purple + cloud power-ups)", cx, 99,
                     MAGENTA, center=True, size=8, bold=True)
        self._rect_button(BTN_ADV_ON, "ON", MAGENTA if cfg.ADVANCED_BUNNIES else off)
        self._rect_button(BTN_ADV_OFF, "OFF", off if cfg.ADVANCED_BUNNIES else MAGENTA)

        self.be.text("FIRE  (how the carrot is thrown)", cx, 129,
                     MAGENTA, center=True, size=8, bold=True)
        for i, (label, mode) in enumerate(self.fire_options):
            self._rect_button(self._fire_btn(i), label,
                              MAGENTA if cfg.FIRE_MODE == mode else off)

        if self.show_resolution:
            self.be.text("RESOLUTION  (restart to apply)", cx, 159,
                         MAGENTA, center=True, size=8, bold=True)
            self._rect_button(BTN_RES1, "320x240", MAGENTA if cfg.RES_SCALE == 1 else off)
            self._rect_button(BTN_RES2, "640x480", MAGENTA if cfg.RES_SCALE == 2 else off)
        elif self.show_aim_flip:
            fx, fy = cfg.aim_invert()
            self.be.text("AIM FLIP  (%s aim; lit = flipped)" % ("head" if cfg.MODE == "head" else "tilt"),
                         cx, 159, MAGENTA, center=True, size=8, bold=True)
            self._rect_button(BTN_RES1, "FLIP L/R", MAGENTA if fx else off)
            self._rect_button(BTN_RES2, "FLIP U/D", MAGENTA if fy else off)

        self._rect_button(BTN_BACK, "BACK", (70, 165, 95))

    def _draw_title(self):
        cx = cfg.SCREEN_W // 2
        # Full-screen happy bunny-with-carrot backdrop, then a dimming overlay.
        b = art.TITLE_BUNNY
        self.be.blit(b, (cfg.SCREEN_W - b.w) // 2, cfg.SCREEN_H - b.h)
        self.be.fill_rect_alpha(0, 0, cfg.SCREEN_W, cfg.SCREEN_H, (18, 22, 38), 140)

        self.be.text("BUNNY FEEDING", cx, 10, (255, 255, 255),
                     center=True, size=18, bold=True)
        self.be.text("FRENZY", cx, 30, (255, 226, 96), center=True, size=18, bold=True)
        self._shadow_text(self.hints["title1"], cx, 58, size=9)
        self._shadow_text("Feed the bunnies before they escape!", cx, 70, size=9)
        if cfg.ASSISTIVE_MODE:
            self._shadow_text("ASSIST MODE ON", cx, 86, size=9, color=(150, 240, 170))
        self._button(self.hints["start"], cx, 98)
        self._rect_button(BTN_SETTINGS, "SETTINGS", (66, 86, 120))
        self._rect_button(BTN_CREDITS, "CREDITS", (120, 70, 110))
        self._rect_button(BTN_HELP, "HELP", (60, 120, 180))   # opens the how-to-play page
        self._rect_button(BTN_TQUIT, "QUIT", (160, 60, 60))
        # Slightly darken behind the credit so it stays legible over the bunny.
        self.be.fill_rect_alpha(0, 144, cfg.SCREEN_W, 68, (8, 10, 22), 120)
        self._draw_credit(cx, 150)

    def _draw_enter_name(self):
        self._panel(18, 222)
        cx = cfg.SCREEN_W // 2
        self.be.text("NEW HIGH SCORE!", cx, 30, MAGENTA, center=True, size=18, bold=True)
        self.be.text("Score: %d" % self.score, cx, 54, (240, 240, 240),
                     center=True, size=11)
        # Initial slots: filled chars + underscores, next slot highlighted.
        n = cfg.HIGHSCORE_NAME_LEN
        slot_w = 22
        sx = cx - n * slot_w // 2
        for i in range(n):
            ch = self.name_buf[i] if i < len(self.name_buf) else "_"
            col = (255, 255, 255) if i < len(self.name_buf) else (120, 130, 150)
            if i == len(self.name_buf):
                col = (255, 220, 120)
            self.be.text(ch, sx + i * slot_w + slot_w // 2, 74,
                         col, center=True, size=24, bold=True)
        # SAVE button: inactive (grey) until at least one character is typed.
        active = len(self.name_buf) > 0
        self._rect_button(BTN_SAVE, "SAVE SCORE" if active else "TYPE A NAME FIRST",
                          MAGENTA if active else (84, 90, 104))
        self.be.text(self.hints["name"], cx,
                     126, (200, 204, 212), center=True, size=8)
        self._draw_credit(cx, 150)

    def _draw_gameover(self):
        self._panel(14, 226)
        cx = cfg.SCREEN_W // 2
        self.be.text("GAME OVER", cx, 18, (255, 120, 120), center=True, size=20, bold=True)
        self.be.text("Score %d   Fed %d" % (self.score, self.fed), cx, 42,
                     (235, 235, 240), center=True, size=11)
        self._draw_scores(cx, 58)
        # Scrolling thank-you + donor marquee.
        self._draw_marquee(138, sponsors.marquee_text(self.sponsors), 18, 302)
        self._draw_credit(cx, 150)
        # New game is locked for the first GAMEOVER_LOCK_TIME seconds.
        if self.gameover_lock > 0:
            self._rect_button((cx - 75, 204, 150, 18),
                              "PLEASE WAIT  %d" % int(math.ceil(self.gameover_lock)),
                              (70, 78, 96))
        else:
            self._button(self.hints["again"], cx, 204)

    def _draw_marquee(self, y, text, x0, x1):
        """A horizontal news-ticker line scrolling right-to-left within [x0,x1]."""
        w = x1 - x0
        self.be.fill_rect(x0, y - 1, w, 11, (26, 36, 56))
        self.be.clip((x0, y - 1, w, 11))
        tw = max(1, self.be.text_width(text, 8, True))
        off = (self.scroll_t * 45) % tw
        base = int(x0 + w - off)
        for k in range(w // tw + 3):
            self.be.text(text, base + k * tw, y, (255, 226, 120), size=8, bold=True)
        self.be.clip(None)

    def _draw_help(self):
        self._panel(0, cfg.SCREEN_H)
        cx = cfg.SCREEN_W // 2
        page = max(0, min(self.help_page, len(HELP_PAGES) - 1))
        img_name, heading, lines = HELP_PAGES[page]
        self.be.text(heading, cx, 8, MAGENTA, center=True, size=12, bold=True)

        # One screenshot per page (4:3), centred under the heading.
        iw, ih = 180, 135
        ix, iy = cx - iw // 2, 26
        path = _compat.bundled_path("screenshots", img_name)
        self.be.image(path, ix, iy, iw, ih)     # ok if missing -- text still informs

        y = iy + ih + 9
        for ln in lines:
            self.be.text(ln, cx, y, (235, 235, 240), center=True, size=10)
            y += 15
        self.be.text("PAGE %d OF %d" % (page + 1, len(HELP_PAGES)), cx, 205,
                     (150, 170, 200), center=True, size=9, bold=True)
        last = page >= len(HELP_PAGES) - 1
        hint = self.hints["help_close"] if last else self.hints["help_more"]
        self.be.text(hint, cx, 221, (255, 226, 96), center=True, size=10, bold=True)
        self._rect_button(BTN_HELPX, "X", (200, 70, 70))

    def _draw_credits_page(self):
        self._panel(0, cfg.SCREEN_H)
        cx = cfg.SCREEN_W // 2
        self._rect_button(BTN_RETURN, "RETURN", (70, 165, 95))
        self.be.text("CREDITS", cx, 8, (255, 255, 255), center=True, size=14, bold=True)
        # Slowly scrolling sponsor list, clipped below the title bar.
        top, bottom = 28, cfg.SCREEN_H
        rows = sponsors.credit_lines(self.sponsors)
        line_h = 13
        content = len(rows) * line_h + 60
        self.be.clip((0, top, cfg.SCREEN_W, bottom - top))
        y0 = bottom - int((self.scroll_t * 18) % (content + (bottom - top)))
        for i, (kind, txt) in enumerate(rows):
            y = y0 + i * line_h
            if kind == "title":
                self.be.text(txt, cx, y, (255, 226, 96), center=True, size=16, bold=True)
            elif kind == "tier":
                self.be.text(txt, cx, y, MAGENTA, center=True, size=11, bold=True)
            elif kind == "name":
                self.be.text(txt, cx, y, (235, 235, 240), center=True, size=10)
            elif kind == "donate":
                self.be.text(txt, cx, y, (255, 226, 96), center=True, size=11, bold=True)
        self.be.text("TSSFAA.com  -  Giving everyone a voice.",
                     cx, y0 + len(rows) * line_h + 24, (120, 200, 255),
                     center=True, size=9, bold=True)
        self.be.clip(None)

    def _draw_scores(self, cx, y):
        self.be.text("HIGH SCORES", cx, y, MAGENTA, center=True, size=11, bold=True)
        mode = "ADVANCED" if self.run_advanced else "CLASSIC"
        self.be.text("%s  -  %s" % (cfg.difficulty_name(self.run_difficulty).upper(),
                                    mode), cx, y + 11, (255, 226, 96),
                     center=True, size=8, bold=True)
        table = self._current_table()
        col_l = cx - 56
        col_r = cx + 56
        for i in range(cfg.HIGHSCORE_COUNT):
            ry = y + 23 + i * 10
            if i < len(table):
                name, sc = table[i]
            else:
                name, sc = "---", 0
            self.be.text("%d. %s" % (i + 1, name), col_l, ry, (235, 235, 240), size=9)
            self.be.text("%d" % sc, col_r, ry, (255, 226, 96), size=9)

    def _draw_credit(self, cx, y):
        # R.O.A.R. credit in the flyer's style: rainbow stripe, big brand,
        # magenta tagline, web address.
        sw = 9
        sx = cx - len(RAINBOW) * sw // 2
        for i, c in enumerate(RAINBOW):
            self.be.fill_rect(sx + i * sw, y, sw, 3, c)
        self.be.text("BROUGHT TO YOU BY R.O.A.R.", cx, y + 7, (255, 255, 255),
                     center=True, size=12, bold=True)
        self.be.text("Giving everyone a voice.", cx, y + 21, MAGENTA,
                     center=True, size=11, bold=True)
        # TSSFAA.com -- an underlined, clickable link (opens the site).
        ly = y + 35
        lw = self.be.text_width("TSSFAA.com", 12, True)
        lx = cx - lw // 2
        link_col = (120, 200, 255)
        self.be.text("TSSFAA.com", cx, ly, link_col, center=True, size=12, bold=True)
        self.be.fill_rect(lx, ly + 13, lw, 1, link_col)        # underline
        self._link_rect = (lx - 2, ly - 1, lw + 4, 16)         # clickable hit box

    def _button(self, label, cx, y):
        """A magenta R.O.A.R.-style call-to-action button."""
        w, h = 150, 18
        self.be.fill_rect(cx - w // 2, y, w, h, MAGENTA)
        self.be.text(label, cx, y + 4, (255, 255, 255), center=True, size=11, bold=True)

    def _shadow_text(self, s, cx, y, size=9, color=(245, 245, 245)):
        """Centered text with a 1px shadow for legibility over the backdrop."""
        self.be.text(s, cx + 1, y + 1, (10, 10, 20), center=True, size=size)
        self.be.text(s, cx, y, color, center=True, size=size)

    def _panel(self, top, bottom):
        # darkening overlay box behind menu text
        self.be.fill_rect(12, top, cfg.SCREEN_W - 24, bottom - top, (30, 40, 60))
        self.be.fill_rect(14, top + 2, cfg.SCREEN_W - 28, bottom - top - 4, (46, 60, 86))
