import math
import random
from dataclasses import dataclass

import pygame


@dataclass(frozen=True)
class ColonyEvent:
    title: str
    description: str
    duration: int
    color: tuple[int, int, int]


EVENTS = {
    "dust_storm": ColonyEvent("Пылевая буря", "Выпуск всех зданий −35%", 10000, (255, 173, 92)),
    "solar_surge": ColonyEvent("Солнечная вспышка", "Выработка солнечных панелей +60%", 8000, (131, 231, 255)),
    "meteor_cache": ColonyEvent("Метеоритный обломок", "Нажмите на обломок: +12 материалов", 12000, (157, 255, 192)),
}


class EventManager:
    def __init__(self, grid):
        self.grid = grid
        self.field_width = grid.width - grid.shop_width
        self.overlay = pygame.Surface((self.field_width, grid.height), pygame.SRCALPHA)
        particles = random.Random(17)
        self.dust = [
            (particles.randrange(self.field_width), particles.randrange(grid.height),
             particles.randint(2, 8), particles.randint(140, 440))
            for _ in range(180)
        ]
        self.reset()

    def reset(self):
        self.active = None
        self.previous = None
        self.remaining = 0
        self.time_to_event = random.randint(28000, 40000)
        self.cache_cell = None

    def update(self, dt, buildings):
        if self.active:
            self.remaining -= dt
            if self.remaining <= 0:
                self._finish()
            return

        # Give the player time to place a first building before starting the clock.
        if not buildings:
            return

        self.time_to_event -= dt
        if self.time_to_event > 0:
            return

        occupied = {(building.grid_x, building.grid_y) for building in buildings}
        free = [
            (x, y) for y in range(2, self.grid.rows - 1) for x in range(1, self.grid.cols - 1)
            if (x, y) not in occupied
        ]
        choices = [key for key in EVENTS if key != self.previous and (key != "meteor_cache" or free)]
        self.active = random.choice(choices)
        self.remaining = EVENTS[self.active].duration
        if self.active == "meteor_cache":
            self.cache_cell = random.choice(free)

    def _finish(self):
        self.previous = self.active
        self.active = None
        self.cache_cell = None
        self.time_to_event = random.randint(35000, 55000)

    def claim_cache(self, cell, resources):
        if self.cache_cell != cell:
            return False
        resources.add("materials", 12)
        self._finish()
        return True

    def output_factor(self, building_type):
        if self.active == "dust_storm":
            return .65
        if self.active == "solar_surge" and building_type == "solar_panel":
            return 1.6
        return 1

    def draw_world(self, screen, buildings):
        if not self.active:
            return
        event = EVENTS[self.active]
        seconds = (event.duration - self.remaining) / 1000
        self.overlay.fill((0, 0, 0, 0))
        if self.active == "dust_storm":
            self._draw_dust(seconds, event.color)
        elif self.active == "solar_surge":
            self._draw_surge(seconds, event.color, buildings)
        else:
            self._draw_cache(seconds, event.color)
        screen.blit(self.overlay, (0, 0))

    def _draw_dust(self, seconds, color):
        width, height = self.overlay.get_size()
        self.overlay.fill((128, 61, 31, 78))
        for x, y, size, speed in self.dust:
            px = int(x + seconds * speed) % width
            py = int(y + seconds * speed / 10) % height
            start = (px, py)
            end = (px + 4 * size, py + size // 2)
            pygame.draw.line(self.overlay, (*color, 105), start, end, 2)
            pygame.draw.rect(self.overlay, (255, 226, 176, 156), (px, py, size, 2))

    def _draw_surge(self, seconds, color, buildings):
        width, height = self.overlay.get_size()
        self.overlay.fill((34, 44, 112, 38))
        for index in range(5):
            y = int((seconds * 90 + index * 260) % (height + 180)) - 170
            pygame.draw.polygon(self.overlay, (*color, 22), [(0, y), (width, y - 112),
                                                             (width, y - 52), (0, y + 60)])
            pygame.draw.line(self.overlay, (*color, 60), (0, y + 30), (width, y - 82), 2)
        size = self.grid.cell_size
        radius = int(size * (.30 + .14 * (seconds % 1)))
        for building in buildings:
            if building.type == "solar_panel":
                center = (building.grid_x * size + size // 2, building.grid_y * size + size // 2)
                pygame.draw.circle(self.overlay, (*color, 150), center, radius, 3)
                pygame.draw.circle(self.overlay, (*color, 65), center, radius + 12, 2)

    def _draw_cache(self, seconds, color):
        x, y = self.cache_cell
        size = self.grid.cell_size
        cx, cy = x * size + size // 2, y * size + size // 2
        pulse = int(6 * math.sin(seconds * 5))
        pygame.draw.ellipse(self.overlay, (52, 36, 44, 180), (cx - 44, cy - 16, 88, 48))
        pygame.draw.circle(self.overlay, (*color, 110), (cx, cy), 44 + pulse, 3)
        pygame.draw.polygon(self.overlay, (29, 58, 68, 255),
                            [(cx - 30, cy + 14), (cx - 22, cy - 15), (cx - 4, cy - 28),
                             (cx + 19, cy - 20), (cx + 30, cy + 9), (cx + 13, cy + 21)])
        pygame.draw.polygon(self.overlay, (*color, 255),
                            [(cx - 17, cy + 4), (cx - 8, cy - 15), (cx + 13, cy - 19),
                             (cx + 21, cy - 4), (cx + 2, cy + 10)])
        pygame.draw.rect(self.overlay, (235, 255, 231, 255), (cx + 1, cy - 14, 10, 4))
        pygame.draw.lines(self.overlay, (*color, 240), False,
                          [(cx - 8, cy - 59 + pulse), (cx, cy - 51 + pulse), (cx + 8, cy - 59 + pulse)], 3)

    def draw_banner(self, screen, font, title_font):
        if not self.active:
            return
        event = EVENTS[self.active]
        box = pygame.Rect(0, 58, 410, 74)
        box.centerx = self.field_width // 2
        pygame.draw.rect(screen, (32, 22, 33), box, border_radius=9)
        pygame.draw.rect(screen, event.color, box, width=2, border_radius=9)

        title = title_font.render(event.title, True, event.color)
        detail = font.render(event.description, True, (248, 242, 231))
        timer = font.render(f"{math.ceil(self.remaining / 1000)} с", True, event.color)
        screen.blit(title, (box.x + 15, box.y + 7))
        screen.blit(detail, (box.x + 15, box.y + 34))
        screen.blit(timer, (box.right - timer.get_width() - 15, box.y + 10))
        progress = round((box.width - 30) * self.remaining / event.duration)
        pygame.draw.rect(screen, event.color, (box.x + 15, box.bottom - 10, progress, 3), border_radius=2)
