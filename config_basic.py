"""
Bunny Feeding Frenzy -- BASIC configuration.

The everyday knobs a parent / teacher / player is likely to change.  The deeper
tuning (movement feel, spawn pacing, scoring maths, screen geometry) lives in
config.py, which imports everything here on top of itself.  Either way the game
reads it all as `import config as cfg`.
"""

# --------------------------------------------------------------------------
# Input mode
# --------------------------------------------------------------------------
# How the player aims and fires.
#   "mouse"     -- desktop mouse
#   "touch"     -- touchscreen: TAP THROWS a carrot at the touched point
#                  (no drag/lift), whatever FIRE_MODE is set to (Android)
#   "tilt"      -- tilt-to-aim via accelerometer (Android/Stim); fire with the
#                  "Pew" voice mode or autofire.  Passes through to the pointer
#                  on machines without a sensor.
#   "assistive" -- assistive-switch / adaptive controller   (planned)
# Default control scheme (Android ships touch; switch to tilt/voice in Settings).
MODE = "touch"

# How firing (throwing the carrot) is triggered.  Aiming is always the pointer.
#   "click"  -- click / tap to throw (desktop default)
#   "tap"    -- same as click (the touchscreen model)
#   "button" -- any (non-space) key / hardware button fires  (Stim model)
#   "dwell"  -- hold the aim still briefly to fire  (switch-free / eye-gaze)
#   "voice"  -- make ANY sound to fire (mic loudness)  -- "give everyone a voice"
#   "continuous" -- auto-throws on a timer; the player only aims (no trigger),
#                   for limited controllers / single-switch users
# These are accessibility-first and work great with tilt aiming.
FIRE_MODE = "click"

# --------------------------------------------------------------------------
# Presentation
# --------------------------------------------------------------------------
FULLSCREEN = True            # start filling the monitor (F11 toggles); LCD ignores
SOUND = True                 # master sound on/off

# What the in-game HELP button (title + pause screens) opens when blank:
#   * Desktop / embedded -> the in-game picture-per-page HELP screen (a browser
#     would open behind the full-screen game).
#   * Android -> the bundled docs/help.html in an in-app WebView (with a CLOSE
#     button), since a browser can't read the app's private files.
# Set a URL here (e.g. "https://tssfaa.com/bunny/help.html") to open a hosted
# page in the system browser instead (any platform).
HELP_URL = ""

# Graphics resolution / detail set (takes effect on restart):
#   1 = 320x240 (embedded native -- default)
#   2 = 640x480 (distribution build with a higher-detail 2x art set)
# Also selectable on the in-game Settings screen.
# Android distribution default: 640x480.
RES_SCALE = 2

# Special "advanced" bunnies (blue/purple) + their cloud power-ups (Rain/Sleep).
# Off by default; toggle on the in-game Settings screen.
ADVANCED_BUNNIES = False

# --------------------------------------------------------------------------
# Difficulty
# --------------------------------------------------------------------------
# 1..5, set in the in-game Settings screen:
#   1 Easy   (the gentle first iteration)
#   3 Medium (the current feel)
#   5 Hard   (levels advance ~50% faster; faster, twitchier bunnies)
#   2 and 4 interpolate evenly between those.
# This drives bunny speed, the per-level ramp, direction-change chance,
# bunnies-per-level and level time (see config.apply_difficulty()).
DIFFICULTY = 3

START_LIVES = 3

# How a level is cleared (independent of difficulty):
#   "count"  -- feed BUNNIES_PER_LEVEL bunnies
#   "timer"  -- survive LEVEL_TIME seconds
#   "first"  -- whichever happens first (default)
LEVEL_ADVANCE_MODE = "first"

# After losing a life the field is cleared and bunnies pause this long before
# they start reappearing -- a breather to regroup.  Settable.
REPRIEVE_PAUSE = 2.0

# How many bushes the bunnies pop out of, spread across the horizon.
NUM_BUSHES = 4

# --------------------------------------------------------------------------
# Accessibility
# --------------------------------------------------------------------------
# Assistive-device training: slower + easier by ASSISTIVE_FACTOR, and levels
# advance by simple bunny count (no timer pressure).
ASSISTIVE_MODE = False
ASSISTIVE_FACTOR = 2.0

# "Close enough" feeding aid: extra px on the carrot's hit radius so a near miss
# still feeds.  Starts this wide and shrinks by 1 each level to 0 (0 = off).
CLOSE_ENOUGH_START = 0

# --------------------------------------------------------------------------
# High score table
# --------------------------------------------------------------------------
HIGHSCORE_COUNT = 5          # names on the table (e.g. 5 or 10)
HIGHSCORE_NAME_LEN = 5       # characters per name
