import math
import random
from dataclasses import dataclass

import pygame


PIXEL_SIZE = 4
REPAIR_COST = {"materials": 12}
CARGO_MATERIALS = {"materials": 16}
CARGO_PROVISIONS = {"food": 10, "water": 10}
LANDING_EVENTS = {"meteor_cache", "orbital_cargo"}


@dataclass(frozen=True)
class ColonyEvent:
    title: str
    description: str
    duration: int
    color: tuple[int, int, int]


EVENTS = {
    "dust_storm": ColonyEvent("Пылевая буря", "Выпуск всех зданий −35%", 10000, (255, 184, 79)),
    "solar_surge": ColonyEvent("Солнечная вспышка", "Выработка солнечных панелей +60%", 8000, (121, 223, 255)),
    "meteor_cache": ColonyEvent("Метеоритный обломок", "Нажмите на обломок: +12 материалов", 12000, (255, 197, 103)),
    "factory_failure": ColonyEvent("Авария на фабрике", "Повреждённая фабрика остановилась", 15000, (255, 137, 91)),
    "orbital_cargo": ColonyEvent("Груз с орбиты", "Нажмите на капсулу и выберите груз", 18000, (136, 239, 183)),
}


class EventManager:
    def __init__(self, grid):
        self.grid = grid
        self.field_width = grid.width - grid.shop_width
        self.overlay = pygame.Surface((self.field_width, grid.height), pygame.SRCALPHA)
        width, height = self.overlay.get_size()
        self.pixels = pygame.Surface((width // PIXEL_SIZE, height // PIXEL_SIZE), pygame.SRCALPHA)
        self.meteor = self._meteor_sprite()
        self.cargo = self._cargo_sprite()
        self.banner = pygame.Rect(0, 54, 466, 84)
        self.banner.centerx = self.field_width // 2
        self.choice_buttons = (
            pygame.Rect(self.banner.x + 70, self.banner.y + 66, 181, 32),
            pygame.Rect(self.banner.x + 261, self.banner.y + 66, 189, 32),
        )
        particles = random.Random(17)
        self.dust = [
            (particles.randrange(self.pixels.get_width()), particles.randrange(self.pixels.get_height()),
             particles.randint(3, 12), particles.randint(46, 112))
            for _ in range(110)
        ]
        self.reset()

    def reset(self):
        self.active = None
        self.previous = None
        self.remaining = 0
        self.time_to_event = random.randint(28000, 40000)
        self._clear_targets()

    def _clear_targets(self):
        self.cache_cell = None
        self.failed_factory = None
        self.choice_open = False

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
        factories = [building for building in buildings if building.type == "factory"]
        choices = ["dust_storm", "solar_surge"]
        if free:
            choices.extend(("meteor_cache", "orbital_cargo"))
        if factories:
            choices.append("factory_failure")
        if self.previous in choices:
            choices.remove(self.previous)

        self.active = random.choice(choices)
        self.remaining = EVENTS[self.active].duration
        if self.active in LANDING_EVENTS:
            self.cache_cell = random.choice(free)
        elif self.active == "factory_failure":
            self.failed_factory = random.choice(factories)
            self.choice_open = True

    def _finish(self):
        self.previous = self.active
        self.active = None
        self._clear_targets()
        self.time_to_event = random.randint(35000, 55000)

    def interact_tile(self, cell, resources, toast):
        if self.cache_cell != cell:
            return False
        if self.active == "orbital_cargo":
            self.choice_open = True
        else:
            resources.add("materials", 12)
            self._finish()
            toast.show("Обломок собран: +12 материалов")
        return True

    def _banner_rect(self):
        box = self.banner.copy()
        if self.choice_open:
            box.height += 40
        return box

    def handle_click(self, pos, resources, toast):
        if not self.active or not self._banner_rect().collidepoint(pos):
            return False
        if not self.choice_open:
            return True

        first, second = self.choice_buttons
        if first.collidepoint(pos):
            if self.active == "factory_failure":
                if not resources.pay_cost(REPAIR_COST):
                    toast.show("Для ремонта нужно 12 материалов")
                    return True
                toast.show("Фабрика снова работает")
            else:
                resources.add_many(CARGO_MATERIALS)
                toast.show("Груз получен: +16 материалов")
            self._finish()
        elif second.collidepoint(pos):
            if self.active == "factory_failure":
                self.choice_open = False
            else:
                resources.add_many(CARGO_PROVISIONS)
                self._finish()
                toast.show("Груз получен: +10 еды и +10 воды")
        return True

    def output_factor(self, building):
        if building is self.failed_factory:
            return 0
        if self.active == "dust_storm":
            return .65
        if self.active == "solar_surge" and building.type == "solar_panel":
            return 1.6
        return 1

    def draw_world(self, screen, buildings):
        if not self.active:
            return
        event = EVENTS[self.active]
        seconds = (event.duration - self.remaining) / 1000
        self.pixels.fill((0, 0, 0, 0))
        if self.active == "dust_storm":
            self._draw_dust(seconds)
        elif self.active == "solar_surge":
            self._draw_surge(seconds, buildings)
        elif self.active == "factory_failure":
            self._draw_failure(seconds)
        else:
            self._draw_cache(seconds)

        pygame.transform.scale(self.pixels, self.overlay.get_size(), self.overlay)
        screen.blit(self.overlay, (0, 0))

    def _draw_dust(self, seconds):
        width, height = self.pixels.get_size()
        self.pixels.fill((103, 40, 35, 102))
        for index in range(6):
            lead = int((seconds * (51 + index * 5) + index * 110) % (width + 170))
            y = (index * 47 + int(seconds * 11)) % height
            x = lead - 110

            # Flat steps along the cloud edge match the terrain's chunky pixel sprites.
            wake = [(x - 50, y + 4), (x - 30, y + 4), (x - 30, y),
                    (x + 8, y), (x + 8, y - 5), (x + 25, y - 5),
                    (x + 25, y - 11), (x + 52, y - 11), (x + 52, y - 7),
                    (x + 67, y - 7), (x + 67, y + 1), (x + 86, y + 1),
                    (x + 86, y + 5), (x + 73, y + 5), (x + 73, y + 10),
                    (x + 41, y + 10), (x + 41, y + 14), (x - 10, y + 14),
                    (x - 10, y + 10), (x - 50, y + 10)]
            pygame.draw.polygon(self.pixels, (104, 43, 39, 156), wake)
            pygame.draw.polygon(self.pixels, (230, 102, 42, 176), [
                (x - 47, y + 4), (x + 8, y + 4), (x + 31, y - 4),
                (x + 49, y - 4), (x + 64, y + 1), (x + 80, y + 1),
                (x + 80, y + 5), (x + 26, y + 6), (x + 3, y + 8), (x - 47, y + 8),
            ])
            pygame.draw.rect(self.pixels, (255, 175, 80, 204), (x + 14, y + 1, 43, 2))
            pygame.draw.rect(self.pixels, (255, 213, 129, 167), (x - 20, y + 5, 25, 1))

        for x, y, size, speed in self.dust:
            px = int(x + seconds * speed) % width
            py = int(y + seconds * speed * .15) % height
            pygame.draw.line(self.pixels, (255, 174, 87, 171), (px, py), (px + size, py + size // 6))
            pygame.draw.rect(self.pixels, (255, 224, 160, 214), (px + size, py + size // 6, 2, 1))

    def _draw_surge(self, seconds, buildings):
        width, height = self.pixels.get_size()
        self.pixels.fill((24, 33, 79, 115))
        for index in range(3):
            y = int((seconds * (28 + index * 5) + index * 105) % (height + 80)) - 42
            ray = [(0, y + 33), (58, y + 22), (112, y + 20), (168, y + 6),
                   (230, y + 4), (width, y - 14)]
            pygame.draw.lines(self.pixels, (69, 93, 222, 145), False, ray, 10)
            pygame.draw.lines(self.pixels, (107, 202, 255, 180), False, ray, 4)
            pygame.draw.lines(self.pixels, (191, 242, 255, 182), False, ray)
        for x, y, size, speed in self.dust[::4]:
            px = int(x + seconds * speed / 4) % width
            py = int(y - seconds * 15) % height
            pygame.draw.rect(self.pixels, (115, 197, 255, 157), (px, py, 1, 2))
            if size >= 9:
                pygame.draw.rect(self.pixels, (227, 251, 255, 210), (px - 1, py, 3, 1))

        size = self.grid.cell_size // PIXEL_SIZE
        for building in buildings:
            if building.type != "solar_panel":
                continue
            cx = building.grid_x * size + size // 2
            cy = building.grid_y * size + size // 2
            radius = 13 + int(3 * math.sin(seconds * 5))
            arc = [(cx - radius - 2, cy + 6), (cx - radius, cy - 3),
                   (cx - 9, cy - 6), (cx - 6, cy - 14), (cx + 3, cy - radius - 2),
                   (cx + 8, cy - 9), (cx + radius, cy - 7), (cx + radius + 2, cy + 5),
                   (cx + 10, cy + 10), (cx + 3, cy + 15), (cx - 8, cy + 13),
                   (cx - radius - 2, cy + 6)]
            pygame.draw.lines(self.pixels, (58, 115, 249, 200), False, arc, 5)
            pygame.draw.lines(self.pixels, (114, 213, 255, 255), False, arc, 2)
            pygame.draw.lines(self.pixels, (237, 252, 255, 255), False, arc)

    @staticmethod
    def _meteor_sprite():
        sprite = pygame.Surface((29, 26), pygame.SRCALPHA)
        pygame.draw.polygon(sprite, (32, 20, 33), [
            (1, 18), (1, 14), (5, 14), (5, 8), (10, 8), (10, 4), (20, 4),
            (20, 7), (25, 7), (25, 11), (28, 11), (28, 21), (23, 21),
            (23, 24), (8, 24), (8, 21), (3, 21), (3, 18),
        ])
        pygame.draw.polygon(sprite, (109, 57, 57),
                            [(3, 17), (8, 10), (11, 6), (19, 6), (25, 12),
                             (26, 19), (21, 22), (10, 22)])
        pygame.draw.polygon(sprite, (172, 84, 50),
                            [(4, 16), (11, 8), (13, 6), (19, 7), (16, 11), (12, 12), (8, 19)])
        pygame.draw.polygon(sprite, (255, 134, 44),
                            [(6, 16), (14, 13), (18, 8), (21, 9), (19, 14),
                             (23, 17), (19, 20), (15, 17), (11, 20), (7, 19)])
        pygame.draw.polygon(sprite, (255, 217, 120), [(9, 17), (15, 14), (19, 9), (17, 15), (13, 18)])
        pygame.draw.rect(sprite, (255, 242, 177), (19, 18, 3, 1))
        return sprite

    def _draw_cache(self, seconds):
        x, y = self.cache_cell
        size = self.grid.cell_size // PIXEL_SIZE
        cx, cy = x * size + size // 2, y * size + size // 2
        pygame.draw.ellipse(self.pixels, (50, 25, 27, 204), (cx - 17, cy - 3, 35, 17))
        pulse = int(3 * math.sin(seconds * 5))
        radius = 15 + pulse
        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            corner = (cx + dx * radius, cy + dy * radius)
            pygame.draw.lines(self.pixels, (255, 216, 107, 234), False,
                              [(corner[0] - dx * 5, corner[1]), corner, (corner[0], corner[1] - dy * 5)], 2)

        orbital = self.active == "orbital_cargo"
        sprite = self.cargo if orbital else self.meteor
        if seconds < .55:
            flight = 1 - seconds / .55
            px, py = cx + int(76 * flight), cy - int(70 * flight)
            pygame.draw.polygon(self.pixels, (240, 82, 35, 205),
                                [(px - 8, py + 4), (px + 10, py - 18), (px + 38, py - 35),
                                 (px + 21, py - 9), (px + 8, py + 7)])
            pygame.draw.line(self.pixels, (255, 213, 111, 245), (px, py), (px + 25, py - 25), 4)
            self.pixels.blit(sprite, sprite.get_rect(center=(px, py)))
            return

        for index in range(8):
            age = (seconds * 1.15 + index / 8) % 1
            angle = index * 2.4
            px = cx + int(math.cos(angle) * (9 + age * 15))
            py = cy + int(math.sin(angle) * 10 - age * 21)
            pygame.draw.rect(self.pixels, (255, 166, 70, int(230 * (1 - age))), (px, py, 2, 2))
        self.pixels.blit(sprite, sprite.get_rect(center=(cx, cy)))
        arrow_y = cy - 23 + pulse
        pygame.draw.polygon(self.pixels, (51, 23, 22), [(cx - 7, arrow_y - 2), (cx + 7, arrow_y - 2),
                                                     (cx + 7, arrow_y + 3), (cx, arrow_y + 9),
                                                     (cx - 7, arrow_y + 3)])
        pygame.draw.polygon(self.pixels, (255, 223, 137),
                            [(cx - 5, arrow_y), (cx + 5, arrow_y), (cx, arrow_y + 6)])

    @staticmethod
    def _cargo_sprite():
        sprite = pygame.Surface((30, 26), pygame.SRCALPHA)
        pygame.draw.polygon(sprite, (29, 21, 35),
                            [(1, 16), (1, 12), (5, 12), (5, 7), (9, 7), (9, 4),
                             (21, 4), (21, 7), (25, 7), (25, 12), (29, 12), (29, 19),
                             (24, 19), (24, 23), (6, 23), (6, 19), (1, 19)])
        pygame.draw.polygon(sprite, (81, 111, 119),
                            [(3, 14), (8, 14), (8, 9), (11, 6), (19, 6), (22, 9),
                             (22, 14), (27, 14), (27, 17), (22, 17), (22, 21),
                             (8, 21), (8, 17), (3, 17)])
        pygame.draw.polygon(sprite, (211, 209, 192), [(9, 10), (12, 6), (19, 6), (21, 10), (21, 18), (9, 18)])
        pygame.draw.rect(sprite, (230, 110, 45), (9, 15, 12, 4))
        pygame.draw.rect(sprite, (34, 64, 71), (12, 9, 6, 4))
        pygame.draw.rect(sprite, (141, 247, 179), (13, 9, 4, 2))
        pygame.draw.rect(sprite, (245, 242, 219), (10, 11, 1, 4))
        return sprite

    def _draw_failure(self, seconds):
        size = self.grid.cell_size // PIXEL_SIZE
        cx = self.failed_factory.grid_x * size + size // 2
        cy = self.failed_factory.grid_y * size + size // 2
        for index in range(6):
            age = (seconds * .9 + index / 6) % 1
            px = cx + int(age * 17)
            py = cy - 6 - int(age * 35)
            radius = 3 + int(age * 8)
            smoke = [(px - radius, py), (px - radius, py - radius // 2),
                     (px - radius // 2, py - radius), (px + radius // 2, py - radius),
                     (px + radius, py - radius // 2), (px + radius, py + radius // 2),
                     (px - radius // 2, py + radius)]
            pygame.draw.polygon(self.pixels, (48, 29, 44, int(248 * (1 - age))), smoke)

        for index in range(8):
            age = (seconds * 1.8 + index / 8) % 1
            dx = index - 3
            px = cx + int(dx * age * 4)
            py = cy - int(16 * age * (1 - age) * 4)
            pygame.draw.line(self.pixels, (255, 154, 52, int(250 * (1 - age))),
                             (px, py), (px + dx, py - 3), 2)
        for direction in (-1, 1):
            side = cx + direction * 16
            pygame.draw.line(self.pixels, (255, 138, 73, 223), (side, cy + 15), (side - direction * 7, cy + 15), 2)
            pygame.draw.line(self.pixels, (255, 138, 73, 223), (side, cy + 15), (side, cy + 10), 2)

    def draw_banner(self, screen, font, title_font, resources):
        if not self.active:
            return
        event = EVENTS[self.active]
        box = self._banner_rect()
        x, y, width, height = box
        frame = [(x, y + 10), (x + 10, y), (x + width - 10, y), (x + width, y + 10),
                 (x + width, y + height - 10), (x + width - 10, y + height),
                 (x + 10, y + height), (x, y + height - 10)]
        pygame.draw.polygon(screen, (37, 19, 25), frame)
        pygame.draw.polygon(screen, event.color, frame, 3)
        pygame.draw.lines(screen, (104, 49, 35), False, [(x + 6, y + 17), (x + 6, y + height - 13),
                                                       (x + 13, y + height - 6), (x + width - 14, y + height - 6)], 2)
        pygame.draw.line(screen, (102, 58, 51), (x + 56, y + 13), (x + 56, y + 64), 2)

        icon_x, icon_y = x + 28, y + 35
        if self.active == "dust_storm":
            for dx, dy, length in [(-15, -12, 23), (-11, -2, 25), (-15, 8, 20)]:
                pygame.draw.rect(screen, event.color, (icon_x + dx, icon_y + dy, length, 4))
        elif self.active == "solar_surge":
            pygame.draw.polygon(screen, event.color, [(icon_x + 1, icon_y - 15), (icon_x + 13, icon_y - 15),
                                                     (icon_x + 4, icon_y - 2), (icon_x + 13, icon_y - 2),
                                                     (icon_x - 8, icon_y + 15), (icon_x - 4, icon_y + 1),
                                                     (icon_x - 12, icon_y + 1)])
        elif self.active == "factory_failure":
            pygame.draw.polygon(screen, event.color,
                                [(icon_x, icon_y - 15), (icon_x + 15, icon_y + 13), (icon_x - 15, icon_y + 13)])
            pygame.draw.rect(screen, (37, 19, 25), (icon_x - 2, icon_y - 5, 4, 10))
            pygame.draw.rect(screen, (37, 19, 25), (icon_x - 2, icon_y + 7, 4, 3))
        else:
            icon = self.cargo if self.active == "orbital_cargo" else self.meteor
            screen.blit(icon, icon.get_rect(center=(icon_x, icon_y)))

        title = title_font.render(event.title, True, event.color)
        detail = font.render(
            "Выберите один контейнер" if self.active == "orbital_cargo" and self.choice_open else event.description,
            True, (255, 237, 211)
        )
        timer = title_font.render(f"{math.ceil(self.remaining / 1000)} с", True, event.color)
        screen.blit(title, (x + 70, y + 9))
        screen.blit(detail, (x + 70, y + 38))
        screen.blit(timer, (box.right - timer.get_width() - 16, y + 9))
        track = pygame.Rect(x + 70, box.bottom - 15, width - 86, 6)
        pygame.draw.rect(screen, (102, 58, 51), track)
        progress = round(track.width * self.remaining / event.duration)
        pygame.draw.rect(screen, event.color, (track.x, track.y, progress, track.height))

        if self.choice_open:
            self._draw_choices(screen, font, event.color, resources)

    def _draw_choices(self, screen, font, accent, resources):
        failure = self.active == "factory_failure"
        labels = ("Ремонт · 12 мат.", "Переждать") if failure else ("+16 материалов", "+10 еды · +10 воды")
        for index, (rect, label) in enumerate(zip(self.choice_buttons, labels)):
            disabled = failure and index == 0 and not resources.can_afford_cost(REPAIR_COST)
            color = (156, 121, 111) if disabled else accent
            pygame.draw.rect(screen, (56, 31, 35), rect)
            pygame.draw.rect(screen, color, rect, 2)
            text = font.render(label, True, color)
            screen.blit(text, text.get_rect(center=rect.center))
