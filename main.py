"""Minimal runnable Step 1 entry point: core loop, 2P input, physics, and HUD."""

import pygame

from config import (
    COLOR_BG,
    COLOR_NET,
    COLOR_P1,
    COLOR_P1_CORE,
    COLOR_P2,
    COLOR_P2_CORE,
    COLOR_TEXT_DIM,
    FPS,
    MAX_DT,
    NET_DASH_GAP,
    NET_DASH_HEIGHT,
    NET_WIDTH,
    PADDLE_HEIGHT,
    PADDLE_MARGIN,
    PADDLE_WIDTH,
    WIN_SCORE,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)
from entities import Ball, Paddle


def draw_center_net(surface: pygame.Surface) -> None:
    """Draw a crisp dashed neon center line."""
    x = (WINDOW_WIDTH - NET_WIDTH) // 2
    step = NET_DASH_HEIGHT + NET_DASH_GAP
    for y in range(10, WINDOW_HEIGHT - 10, step):
        pygame.draw.rect(surface, COLOR_NET, (x, y, NET_WIDTH, NET_DASH_HEIGHT), border_radius=2)


def main() -> None:
    """Initialize Pygame and run the Step 1 2P playable loop."""
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption(WINDOW_TITLE)
    clock = pygame.time.Clock()

    score_font = pygame.font.SysFont("consolas", 44, bold=True)
    info_font = pygame.font.SysFont("consolas", 18)

    paddle_start_y = (WINDOW_HEIGHT - PADDLE_HEIGHT) / 2.0
    left_paddle = Paddle(
        x=float(PADDLE_MARGIN),
        y=paddle_start_y,
        width=PADDLE_WIDTH,
        height=PADDLE_HEIGHT,
        color=COLOR_P1,
        core_color=COLOR_P1_CORE,
        side="left",
    )
    right_paddle = Paddle(
        x=float(WINDOW_WIDTH - PADDLE_MARGIN - PADDLE_WIDTH),
        y=paddle_start_y,
        width=PADDLE_WIDTH,
        height=PADDLE_HEIGHT,
        color=COLOR_P2,
        core_color=COLOR_P2_CORE,
        side="right",
    )
    ball = Ball()

    p1_score = 0
    p2_score = 0
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, MAX_DT)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    p1_score = 0
                    p2_score = 0
                    left_paddle.reset()
                    right_paddle.reset()
                    ball.reset()

        # Smooth continuous dual-player keyboard input
        keys = pygame.key.get_pressed()
        p1_dir = float(keys[pygame.K_s] - keys[pygame.K_w])
        p2_dir = float(keys[pygame.K_DOWN] - keys[pygame.K_UP])

        left_paddle.move(p1_dir, dt)
        right_paddle.move(p2_dir, dt)

        update_result = ball.update(dt, left_paddle, right_paddle)
        if update_result.scorer == "p1":
            p1_score += 1
            if p1_score >= WIN_SCORE:
                p1_score = 0
                p2_score = 0
            ball.reset(serve_direction=1)  # Serve toward player who conceded
        elif update_result.scorer == "p2":
            p2_score += 1
            if p2_score >= WIN_SCORE:
                p1_score = 0
                p2_score = 0
            ball.reset(serve_direction=-1)

        # Render frame
        screen.fill(COLOR_BG)
        draw_center_net(screen)
        left_paddle.draw(screen)
        right_paddle.draw(screen)
        ball.draw(screen)

        # Minimal Step 1 HUD
        p1_surf = score_font.render(str(p1_score), True, COLOR_P1)
        p2_surf = score_font.render(str(p2_score), True, COLOR_P2)
        screen.blit(p1_surf, (WINDOW_WIDTH // 2 - 70 - p1_surf.get_width(), 20))
        screen.blit(p2_surf, (WINDOW_WIDTH // 2 + 70, 20))

        rally_text = f"RALLY: {ball.rally_count}  |  SPEED: {int(ball.speed)} px/s  |  [R] Reset  [ESC] Quit"
        rally_surf = info_font.render(rally_text, True, COLOR_TEXT_DIM)
        screen.blit(rally_surf, (WINDOW_WIDTH // 2 - rally_surf.get_width() // 2, WINDOW_HEIGHT - 28))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
