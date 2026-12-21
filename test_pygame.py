import pygame


def main():
    """Open a blank window to check the local Pygame display."""
    pygame.display.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Pygame display check")
    clock = pygame.time.Clock()

    while True:
        if pygame.event.get(pygame.QUIT):
            return
        screen.fill((30, 30, 30))
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    try:
        main()
    finally:
        pygame.quit()
