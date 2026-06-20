"""
Bunny Feeding Frenzy -- desktop entry point.

    python main.py

The game loop here is intentionally tiny: create a backend, build the Game,
then pump input -> update -> draw -> present.  The embedded RP2350 port reuses
game.py / entities.py / pixelart.py / config.py unchanged and only swaps the
backend and this loop.
"""

from backend import PygameBackend
from game import Game


def main():
    be = PygameBackend()
    game = Game(be)
    running = True
    try:
        while running:
            dt = be.tick()
            events = be.poll()
            for ev in events:
                if ev[0] == "quit":
                    running = False
            game.update(dt, events)
            game.draw()
            be.present()
            if game.quit_requested:    # Esc from the title screen
                running = False
    finally:
        be.quit()


if __name__ == "__main__":
    main()
