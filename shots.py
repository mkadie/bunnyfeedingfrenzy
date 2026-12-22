"""Stage a static gameplay scene on a Game instance, for screenshots.

Used on iOS by setting the BFF_SHOT env var (main.py freezes the scene so a
simulator screenshot captures it); the same scenes desktop `make_help_shots.py`
stages, so store screenshots match the in-game HELP art.  Harmless in normal
play -- nothing here runs unless a caller invokes stage().
"""
import config as cfg
import game as _game
from entities import Bunny, Carrot, _band


def _gy():
    ymin, ymax = _band()
    return (ymin + ymax) // 2


def _bunny(x, state=Bunny.HOPPING, arc=0, facing=1, color="normal", y=None):
    b = Bunny(int(x), int(cfg.ground_top_y()), 1, color)
    b.x = float(x)
    b.y = float(y if y is not None else _gy())
    b.state = state
    b.arc = arc
    b.facing = facing
    b.far_dir = facing
    b.phase = "air"
    return b


def _reset(g):
    g.start()
    g.phase = _game.PLAYING
    g.lives = cfg.START_LIVES
    g.score = 120
    g.carrot = None
    g.reprieve = g.start_grace = g.sleep_timer = g.rain_timer = 0
    g.double_timer = g.sleep_flash = 0


def stage(g, name):
    """Put game `g` into a frozen gameplay scene named `name`."""
    cfg.ADVANCED_BUNNIES = False        # clean basic mode (no cloud power-ups)
    gy = _gy()
    _reset(g)
    if name == "field":                 # bunnies hopping across the field
        g.bunnies = [_bunny(70, arc=12, facing=1),
                     _bunny(150, arc=0, facing=1),
                     _bunny(238, arc=7, facing=-1)]
    elif name == "throw":               # a carrot arcing toward a bunny
        g.bunnies = [_bunny(232, arc=9, facing=-1)]
        c = Carrot((cfg.SCREEN_W // 2, cfg.SCREEN_H - 10), (222, gy), 0.8)
        c.update(0.45)                  # freeze mid-flight
        g.carrot = c
    elif name == "happy":               # a fed bunny floating up, smiling
        g.bunnies = [_bunny(150, state=Bunny.FLOATING, facing=1, y=46),
                     _bunny(80, arc=5, facing=1)]
    elif name == "lives":               # a bunny about to escape, fewer lives
        g.lives = 2
        g.bunnies = [_bunny(cfg.SCREEN_W - 26, arc=8, facing=1)]
    elif name == "title":               # start / title screen
        g.phase = _game.TITLE
    elif name == "end":                 # game-over screen
        g.phase = _game.GAMEOVER
        g.score = 1850
        g.fed = 42
        g.gameover_lock = 0             # show "play again", not "please wait"
    elif name == "help":                # in-game HELP screen (a picture page)
        g.help_page = 1
        g.help_return_phase = _game.TITLE
        g.phase = _game.HELP
