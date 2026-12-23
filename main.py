"""Rebound entry point: initializes Pygame, handles resizing/fullscreen, and runs the loop."""

import pygame

from config import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    FPS,
    MAX_DT,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    WINDOW_TITLE,
)
from core import GameState


def main() -> None:
    """Initialize Pygame and run the resizable main event, update, and render loop."""
    pygame.init()
    screen = pygame.display.set_mode((DEFAULT_WIDTH, DEFAULT_HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption(WINDOW_TITLE)
    clock = pygame.time.Clock()

    game = GameState(win_w=DEFAULT_WIDTH, win_h=DEFAULT_HEIGHT)
    is_fullscreen = False
    windowed_size: tuple[int, int] = (DEFAULT_WIDTH, DEFAULT_HEIGHT)
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, MAX_DT)
        resized_this_frame = False

        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                is_fullscreen = not is_fullscreen
                if is_fullscreen:
                    windowed_size = screen.get_size()
                    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                else:
                    screen = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
                game.resize(*screen.get_size())
                resized_this_frame = True
                continue

            if event.type == pygame.VIDEORESIZE and not is_fullscreen:
                new_w = max(MIN_WINDOW_WIDTH, event.w)
                new_h = max(MIN_WINDOW_HEIGHT, event.h)
                if new_w != event.w or new_h != event.h:
                    screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
                else:
                    screen = pygame.display.get_surface()
                windowed_size = (new_w, new_h)
                game.resize(new_w, new_h)
                resized_this_frame = True
                continue

            if not game.handle_event(event):
                running = False

        if not running:
            break

        # Safety catch for OS maximize / restore events that skip VIDEORESIZE
        cur_w, cur_h = screen.get_size()
        if cur_w != game.win_w or cur_h != game.win_h:
            game.resize(cur_w, cur_h)
            resized_this_frame = True

        if resized_this_frame:
            dt = 0.0

        keys = pygame.key.get_pressed()
        game.update(dt, keys)
        game.render(screen)
        pygame.display.flip()

    game.audio.stop_music()
    pygame.quit()


if __name__ == "__main__":
    main()
