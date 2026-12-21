from pathlib import Path

import pygame

from game import Game
from settings import FPS, WINDOW_HEIGHT, WINDOW_WIDTH
from ui.menu import MainMenu


def play_music(filename):
    if pygame.mixer.get_init():
        pygame.mixer.music.load(Path("assets/sounds") / filename)
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)


def main():
    pygame.init()
    width, height = WINDOW_WIDTH, WINDOW_HEIGHT
    desktop_width, desktop_height = pygame.display.get_desktop_sizes()[0]
    scale = min(1, (desktop_width - 32) / width, (desktop_height - 80) / height)
    window = pygame.display.set_mode((int(width * scale), int(height * scale)))
    screen = window if window.get_size() == (width, height) else pygame.Surface((width, height))
    pygame.display.set_caption("Martian Colony")
    clock = pygame.time.Clock()

    menu = MainMenu(screen, width, height)
    game = Game(screen, width, height)
    saved_game = game.save_manager.load()
    in_game = False
    play_music("bg_music.mp3")

    while True:
        dt = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if in_game:
                    game.save_game()
                return

            if screen is not window and event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                x, y = event.pos
                event.pos = (x * width // window.get_width(), y * height // window.get_height())

            if in_game:
                if game.handle_event(event) == "exit_to_menu" and game.save_game():
                    saved_game = game.save_manager.load()
                    in_game = False
                    play_music("bg_music.mp3")
            else:
                result = menu.handle_event(event, has_save=saved_game is not None)
                if result in ("start", "restart", "continue"):
                    game.reset_game()
                    if result == "continue":
                        game.load_game(saved_game)
                    in_game = True
                    play_music("game_music.mp3")

        if in_game:
            game.update(dt)
            game.draw()
        else:
            menu.update(dt)
            menu.draw(has_save=saved_game is not None)

        if screen is not window:
            pygame.transform.smoothscale(screen, window.get_size(), window)
        pygame.display.flip()


if __name__ == "__main__":
    try:
        main()
    finally:
        pygame.quit()
