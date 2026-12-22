"""Rebound entry point: initializes Pygame and runs the main game loop."""

import pygame

from config import FPS, MAX_DT, WINDOW_HEIGHT, WINDOW_TITLE, WINDOW_WIDTH
from core import GameState


def main() -> None:
    """Initialize Pygame and run the main event, update, and render loop."""
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption(WINDOW_TITLE)
    clock = pygame.time.Clock()

    game = GameState()
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, MAX_DT)

        for event in pygame.event.get():
            if not game.handle_event(event):
                running = False

        if not running:
            break

        keys = pygame.key.get_pressed()
        game.update(dt, keys)
        game.render(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
