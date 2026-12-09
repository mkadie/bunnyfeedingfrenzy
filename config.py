"""
Bunny Feeding Frenzy -- ADVANCED configuration + derived helpers.

This module is the single thing the rest of the game imports (`import config as
cfg`).  It pulls in the everyday knobs from config_basic, then adds the deeper
tuning (screen geometry, movement feel, spawn pacing, scoring maths) and the
derived helper functions.

Units: distances in *game pixels* (the 320x240 logical screen), times in
seconds, speeds in pixels/second.  The desktop host letterbox-scales the 320x240
frame; the embedded LCD is native 320x240.
"""

from config_basic import *   # noqa: F401,F403  -- basic knobs become cfg.* too
import _compat

# Badgeware Tufty 2350: five buttons, no pointer or mic, native 320x240 art.
if _compat.IS_BADGE:
    MODE = "keys"            # A/C/UP/DOWN move the crosshair
    FIRE_MODE = "button"     # B (or a sip/puff from the cap) throws
    RES_SCALE = 1
    SOUND = False            # the badge has no speaker
    FULLSCREEN = False
    DIFFICULTY = 1           # Easy: aiming with buttons or tilt is harder than a mouse
    ADVANCED_BUNNIES = True  # blue/purple bunnies + cloud power-ups (owner, 2026-12-08)

# Aim modes that are slower than a pointer and get the eased pace below.
# "head" is the Sip-N-Puff cap's IMU pointing over I2C (badge only).
TILT_LIKE_MODES = ("tilt", "head")

# Badge: the aim mode while the Sip-N-Puff cap is connected, kept apart from MODE
# (the mode without it), so plugging the cap in aims by head unless the player picked
# something else while it was connected.  MODE is always the mode in effect; the
# badge backend calls set_cap_connected() as the cap comes and goes.
MODE_CAP = "head"
CAP_CONNECTED = False
# Likewise with a Qw/ST Pad and no cap: the Multi-Sensor Stick tilts the aim (TILT falls
# back to the keys when no stick answers).  set_pad_connected() switches it.
MODE_PAD = "tilt"
PAD_CONNECTED = False

# --------------------------------------------------------------------------
# Display / geometry (hardware-ish; rarely changed)
# --------------------------------------------------------------------------
SCREEN_W = 320
SCREEN_H = 240
SCALE = 3            # desktop windowed-mode zoom; embedded LCD ignores
FPS = 60

# Extra integer enlargement on top of the native 32x32 bunny/bush art.
BUNNY_SCALE = 1

# Fraction of screen height (from the bottom) that is "ground" -- the band the
# bunnies run in.
GROUND_FRACTION = 0.5

# Reserved strip at the very bottom where the player's carrot rests; bunnies
# stop at its top so they never vanish behind the launcher backdrop.
BOTTOM_MARGIN = 26

# --------------------------------------------------------------------------
# Bunny movement
# --------------------------------------------------------------------------
HOP_DISTANCE = 20                # px per hop
HOP_HEIGHT = 12                  # visual hop arc height (px)
HOP_PAUSE = 0.04                 # tiny settle between hops (s)

# NOTE: BUNNY_BASE_SPEED, BUNNY_SPEED_PER_LEVEL, DIR_CHANGE_CHANCE,
# BUNNIES_PER_LEVEL and LEVEL_TIME are all set by apply_difficulty() at the
# bottom of this file from the DIFFICULTY preset -- don't hand-set them here.
REAR_TIME = 0.40                 # rear-up time during a direction change (s)
VERTICAL_BIAS = 0.55             # how often a new heading includes vertical motion
EMERGE_TIME = 0.35               # time to pop out of the bush before hopping

# --------------------------------------------------------------------------
# Spawning / pacing
# --------------------------------------------------------------------------
MAX_CONCURRENT_CAP = 6           # hard cap on bunnies on screen at once
SPAWN_STAGGER = 1.5              # spacing multiplier for additional bunnies
RESPAWN_DELAY = 0.5              # quick refill after a slot frees on an empty field

# --------------------------------------------------------------------------
# Special bunnies + cloud power-ups
# --------------------------------------------------------------------------
# Power-ups (blue/purple bunnies and their clouds) only appear from this level.
POWERUP_MIN_LEVEL = 2
# Each new bunny (advanced mode, level >= POWERUP_MIN_LEVEL):
#   PURPLE_CHANCE to be purple (charges the Sleep cloud); else
#   BLUE_CHANCE to be blue (charges the Rain cloud); else
#   RAINBOW_CHANCE to be a rainbow "extra carrot" bunny (feeding = +1 life);
#   otherwise a normal bunny.
PURPLE_CHANCE = 0.10
BLUE_CHANCE = 0.10
RAINBOW_CHANCE = 0.05
RAINBOW_BONUS_LIVES = 1          # carrots (lives) gained for feeding a rainbow bunny
LIVES_MAX = 6                    # cap on lives (carrots fit across the top)
RAIN_TIME = 3.0                  # carrot-shower visual length after a rain cloud
SLEEP_TIME = 5.0                 # all bunnies frozen this long
# Activating a cloud spawns a GOLD bunny; feeding it doubles points for a while.
DOUBLE_POINTS_TIME = 10.0
DOUBLE_POINTS_MULT = 2

# --------------------------------------------------------------------------
# Carrot / throwing
# --------------------------------------------------------------------------
CARROT_FLIGHT_HOPS = 1.5         # flight time in bunny-hops
CARROT_HIT_RADIUS = 15           # px; landing within this of a bunny feeds it
CARROT_SPIN_RATE = 18.0          # visual flip rate while flying

# Fire-scheme tuning (see config_basic.FIRE_MODE)
DWELL_TIME = 0.6                 # seconds to hold still before a dwell-fire
DWELL_RADIUS = 8                 # px the aim may wander while dwelling
VOICE_THRESHOLD = 0.05           # mic RMS (0..1) that counts as "a sound"
# Ignore the mic for this long after the game plays a sound effect, so our own
# SFX (heard by the mic) don't fire a shot or drown out a real "Pew".  The
# one-carrot-in-flight rule means this never blocks a legit voice throw.
VOICE_SFX_SUPPRESS = 0.45        # seconds
AUTO_FIRE_INTERVAL = 0.25        # continuous-fire cadence (s); flight also paces it

# Tilt (IMU) aiming -- reads the device accelerometer (Android via plyer).
# On a machine with no sensor the tilt scheme just passes the pointer through.
TILT_SENSITIVITY = 26.0          # screen px per m/s^2 of tilt away from rest
TILT_DEADZONE = 0.6              # m/s^2 ignored around the rest orientation
# The phone is held in LANDSCAPE, so roll (left/right tilt) drives the cursor
# horizontally and pitch (forward/back tilt) drives it vertically.  Defaults:
# tilt right-side-down -> right, tilt forward (top down) -> up.  Flip if a feel
# is reversed.
TILT_INVERT_X = False            # flip horizontal (left/right)
TILT_INVERT_Y = False            # flip vertical (forward/back)
# The cap's HEAD aim has its own pair, so flipping one source never reverses the other
# (a flip set for the cap reversed the stick's TILT on the badge, 2026-12-08).
HEAD_INVERT_X = False
HEAD_INVERT_Y = False
# Low-pass smoothing for the reticle (0..1): fraction of the way it moves toward
# the raw target each frame.  Lower = smoother but laggier; 1.0 = no smoothing
# (raw, jittery).  Tames accelerometer noise.
TILT_SMOOTHING = 0.2

# Tilt aiming is slower/one-handed, so ease the pace in tilt MODE only: scale
# bunny speed and the max bunnies on screen (the latter floored at 1).
TILT_SPEED_FACTOR = 0.5          # bunny speed multiplier in tilt mode
TILT_BUNNY_FACTOR = 0.5          # on-screen bunny-count multiplier in tilt mode

# Control type (MODE = "mouse" vs "touch") nudges some timings.  The gap is
# small on desktop but matters a lot on the embedded touchscreen, where this is
# the main place to tune the feel.  Touch stretches the carrot flight slightly
# to give a less-precise tap more time to read.
TOUCH_TIMING_FACTOR = 1.2

# Handle real touchscreen finger events (FINGERDOWN/MOTION/UP) directly instead
# of relying on Windows' touch->mouse emulation.  A tap throws at the touched
# point, exactly like the embedded build.  Set False to fall back to mouse
# emulation if a device misbehaves.
TOUCH_FINGER_EVENTS = True

# --------------------------------------------------------------------------
# Feeding / float-away
# --------------------------------------------------------------------------
EAT_TIME = 0.45                  # munch animation duration (s)
FLOAT_SPEED = 150.0              # px/sec the happy bunny rises

# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------
SCORE_BASE = 10
SCORE_SPEED_BONUS = 0.6          # extra points per px/sec of bunny speed
MISS_PENALTY = 5                 # points lost for a wasted carrot (0 = off)
SCORE_MIN = 0


# --------------------------------------------------------------------------
# Derived helpers (kept as functions so tuning the values above is enough)
# --------------------------------------------------------------------------
def ground_top_y():
    """Y of the horizon line; ground is everything below it."""
    return int(SCREEN_H * (1.0 - GROUND_FRACTION))


def bunny_speed(level):
    """Path speed for a given 1-based level (slowed in assistive mode)."""
    s = BUNNY_BASE_SPEED + (level - 1) * BUNNY_SPEED_PER_LEVEL
    if ASSISTIVE_MODE:
        s /= ASSISTIVE_FACTOR
    if MODE in TILT_LIKE_MODES:
        s *= TILT_SPEED_FACTOR
    return s


def dir_change_chance():
    """Per-hop chance of a direction change (rarer in assistive mode)."""
    if ASSISTIVE_MODE:
        return DIR_CHANGE_CHANCE / ASSISTIVE_FACTOR
    return DIR_CHANGE_CHANCE


def level_advance_mode():
    """Effective level-advance mode; assistive mode forces simple 'count'."""
    return "count" if ASSISTIVE_MODE else LEVEL_ADVANCE_MODE


def close_enough(level):
    """Bonus px added to the carrot hit radius this level (shrinks to 0)."""
    return max(0, CLOSE_ENOUGH_START - (level - 1))


def hop_duration(level):
    """Seconds for one hop at the given level."""
    return HOP_DISTANCE / bunny_speed(level)


def cross_time(level):
    """Roughly how long a bunny takes to cross the screen at this level."""
    return SCREEN_W / bunny_speed(level)


def target_concurrent(level):
    """Max bunnies allowed on screen at this level (== level, capped).

    Halved (min 1) in tilt mode, where aiming is slower."""
    n = max(1, min(level, MAX_CONCURRENT_CAP))
    if MODE in TILT_LIKE_MODES:
        n = max(1, int(round(n * TILT_BUNNY_FACTOR)))
    return n


def stagger_interval(level):
    """Seconds between successive bunnies appearing while below the target."""
    return SPAWN_STAGGER * cross_time(level) / target_concurrent(level)


def control_timing_factor():
    """Timing nudge for the control type (touch is a touch more forgiving)."""
    return TOUCH_TIMING_FACTOR if MODE == "touch" else 1.0


def carrot_flight_time(level):
    """How long the thrown carrot stays in the air at this level."""
    return CARROT_FLIGHT_HOPS * hop_duration(level) * control_timing_factor()


def score_for(level):
    """Points awarded for feeding a bunny at this level."""
    return int(round(SCORE_BASE + bunny_speed(level) * SCORE_SPEED_BONUS))


# --------------------------------------------------------------------------
# Difficulty presets (1..5) + settings persistence
# --------------------------------------------------------------------------
DIFFICULTY_NAMES = {1: "Easy", 2: "Light", 3: "Medium", 4: "Tough", 5: "Hard"}

# Anchor presets at 1 (Easy / first iteration), 3 (Medium / current) and 5
# (Hard).  Hard advances levels ~50% faster (bunnies_per_level 3->2 and
# level_time 18->12 are both 1.5x quicker) and ramps speed harder.
_DIFF_ANCHORS = {
    1: {"base": 34.0, "per": 5.0,  "dir": 0.20, "bpl": 6.0, "ltime": 80.0},
    3: {"base": 46.0, "per": 7.0,  "dir": 0.30, "bpl": 5.0, "ltime": 60.0},
    5: {"base": 54.0, "per": 11.0, "dir": 0.40, "bpl": 3.0, "ltime": 40.0},
}


def difficulty_name(d=None):
    return DIFFICULTY_NAMES.get(int(d if d is not None else DIFFICULTY), "?")


def difficulty_params(d):
    """Interpolated preset for difficulty d (1..5); 2 and 4 sit midway."""
    d = max(1, min(5, d))
    if d <= 3:
        lo, hi, t = _DIFF_ANCHORS[1], _DIFF_ANCHORS[3], (d - 1) / 2.0
    else:
        lo, hi, t = _DIFF_ANCHORS[3], _DIFF_ANCHORS[5], (d - 3) / 2.0
    return {k: lo[k] + (hi[k] - lo[k]) * t for k in lo}


def apply_difficulty():
    """Push the current DIFFICULTY preset into the live tuning globals."""
    global BUNNY_BASE_SPEED, BUNNY_SPEED_PER_LEVEL, DIR_CHANGE_CHANCE
    global BUNNIES_PER_LEVEL, LEVEL_TIME
    p = difficulty_params(DIFFICULTY)
    BUNNY_BASE_SPEED = p["base"]
    BUNNY_SPEED_PER_LEVEL = p["per"]
    DIR_CHANGE_CHANCE = p["dir"]
    BUNNIES_PER_LEVEL = max(1, int(round(p["bpl"])))
    LEVEL_TIME = p["ltime"]


import json as _json   # noqa: E402

# Writable data dir: honour BFF_DATA_DIR (set by the Android launcher to the
# app's private storage); otherwise sit next to the source on desktop.
# (on the badge: /state/bunny_settings.json -- see _compat.data_path)
_SETTINGS_FILE = _compat.data_path("settings.json")
_SETTINGS_V = 2      # 2: the badge's advanced-bunnies default changed to on


def _load_settings():
    global DIFFICULTY, MODE, ADVANCED_BUNNIES, FIRE_MODE, RES_SCALE
    global TILT_INVERT_X, TILT_INVERT_Y, HEAD_INVERT_X, HEAD_INVERT_Y, MODE_CAP, MODE_PAD
    try:
        with open(_SETTINGS_FILE, "r") as f:
            s = _json.load(f)
        DIFFICULTY = max(1, min(5, int(s.get("difficulty", DIFFICULTY))))
        MODE = s.get("mode", MODE)
        MODE_CAP = s.get("mode_cap", MODE_CAP)
        MODE_PAD = s.get("mode_pad", MODE_PAD)
        # Settings saved before v2 on the badge get the new default (advanced on) once.
        if int(s.get("v", 1)) >= _SETTINGS_V or not _compat.IS_BADGE:
            ADVANCED_BUNNIES = bool(s.get("advanced_bunnies", ADVANCED_BUNNIES))
        FIRE_MODE = s.get("fire_mode", FIRE_MODE)
        RES_SCALE = max(1, min(2, int(s.get("res_scale", RES_SCALE))))
        TILT_INVERT_X = bool(s.get("tilt_invert_x", TILT_INVERT_X))
        TILT_INVERT_Y = bool(s.get("tilt_invert_y", TILT_INVERT_Y))
        # older files had one pair for both: the head keeps it until it is set apart
        HEAD_INVERT_X = bool(s.get("head_invert_x", TILT_INVERT_X))
        HEAD_INVERT_Y = bool(s.get("head_invert_y", TILT_INVERT_Y))
    except Exception:
        pass


def save_settings():
    try:
        with open(_SETTINGS_FILE, "w") as f:
            _json.dump({"v": _SETTINGS_V, "difficulty": DIFFICULTY, "mode": _MODE_NO_CAP,
                        "mode_cap": MODE_CAP, "mode_pad": MODE_PAD,
                        "advanced_bunnies": ADVANCED_BUNNIES,
                        "fire_mode": FIRE_MODE, "res_scale": RES_SCALE,
                        "tilt_invert_x": TILT_INVERT_X,
                        "tilt_invert_y": TILT_INVERT_Y,
                        "head_invert_x": HEAD_INVERT_X,
                        "head_invert_y": HEAD_INVERT_Y}, f)
    except Exception:
        pass


def set_resolution(n):
    """Persist the resolution / art-set choice (applies on next launch)."""
    global RES_SCALE
    RES_SCALE = max(1, min(2, int(n)))
    save_settings()


def set_difficulty(d):
    global DIFFICULTY
    DIFFICULTY = max(1, min(5, int(d)))
    apply_difficulty()
    save_settings()


def set_mode(m):
    """The player's aim choice: remembered for the case in effect (cap, pad, neither)."""
    global MODE, MODE_CAP, MODE_PAD, _MODE_NO_CAP
    MODE = m
    if CAP_CONNECTED:
        MODE_CAP = m
    elif PAD_CONNECTED:
        MODE_PAD = m
    else:
        _MODE_NO_CAP = m
    save_settings()


def _apply_input_mode():
    global MODE
    new = MODE_CAP if CAP_CONNECTED else MODE_PAD if PAD_CONNECTED else _MODE_NO_CAP
    changed = new != MODE
    MODE = new
    return changed


def set_cap_connected(on):
    """The cap came or went: put that case's aim mode in effect.  True if MODE changed."""
    global CAP_CONNECTED
    on = bool(on)
    if on == CAP_CONNECTED:
        return False
    CAP_CONNECTED = on
    return _apply_input_mode()


def set_pad_connected(on):
    """A Qw/ST Pad came or went (the cap, if connected, still wins).  True if MODE changed."""
    global PAD_CONNECTED
    on = bool(on)
    if on == PAD_CONNECTED:
        return False
    PAD_CONNECTED = on
    return _apply_input_mode()


def set_advanced_bunnies(on):
    global ADVANCED_BUNNIES
    ADVANCED_BUNNIES = bool(on)
    save_settings()


def set_fire_mode(m):
    global FIRE_MODE
    FIRE_MODE = m
    save_settings()


def aim_invert():
    """(flip x, flip y) of the aim in use: the HEAD pair in head mode, else the TILT pair."""
    if MODE == "head":
        return (HEAD_INVERT_X, HEAD_INVERT_Y)
    return (TILT_INVERT_X, TILT_INVERT_Y)


def toggle_tilt_invert(axis):
    """Flip the aim in use (head, or tilt) on one axis ("x" = left/right, "y" = up/down), saved."""
    global TILT_INVERT_X, TILT_INVERT_Y, HEAD_INVERT_X, HEAD_INVERT_Y
    if MODE == "head":
        if axis == "x":
            HEAD_INVERT_X = not HEAD_INVERT_X
        else:
            HEAD_INVERT_Y = not HEAD_INVERT_Y
    elif axis == "x":
        TILT_INVERT_X = not TILT_INVERT_X
    else:
        TILT_INVERT_Y = not TILT_INVERT_Y
    save_settings()


_load_settings()
_MODE_NO_CAP = MODE      # the saved "mode"; MODE switches to MODE_CAP while the cap is on
apply_difficulty()
