# game.py
import pygame
import os
import json

from core.game_state import GameState
from event_manager import EventManager
from core.resource_manager import ResourceManager
from core.save_manager import SaveManager

from worlds.grid import Grid
from worlds.building_manager import BuildingManager

from ui.shop import Shop
from toast import ToastManager
from quest_manager import QuestManager



class Game:
    def __init__(self, screen, width, height):
        self.screen = screen
        self.width = width
        self.height = height

        # при гибели
        # кнопка рестарта при гибели
        restart_path = "assets/ui/btn_new_game.png"  # или твой путь
        self.restart_img = pygame.image.load(restart_path).convert_alpha()

        # hover‑версия (если хочешь подсветку)
        self.restart_img_hover = self.restart_img.copy()
        glow = pygame.Surface(self.restart_img_hover.get_size(), pygame.SRCALPHA)
        glow.fill((255, 255, 255, 60))
        self.restart_img_hover.blit(glow, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        # позиция кнопки
        self.restart_btn_rect = self.restart_img.get_rect(
            center=(self.width // 2, self.height // 2 + 80)
        )

        self.restart_hover = False

        # ---- базовые параметры ----
        self.shop_width = 320
        self.cell_size = 128

        # ---- фон ----
        bg_path = os.path.join("assets", "backgrounds", "background_mars.png")
        self.background = pygame.image.load(bg_path).convert()
        self.background = pygame.transform.scale(self.background, (self.width, self.height))

        # ---- шрифты ----
        self.font = pygame.font.SysFont("arial", 20)
        self.hint_font = pygame.font.SysFont("arial", 24, bold=True)
        self.quest_font = pygame.font.SysFont("arial", 22, bold=True)
        # ---- кнопка выхода в главное меню ----
        exit_path = os.path.join("assets", "ui", "exit_button.png")
        self.exit_img = pygame.image.load(exit_path).convert_alpha()

        # создаём слегка подсвеченную версию для hover
        self.exit_img_hover = self.exit_img.copy()
        glow = pygame.Surface(self.exit_img_hover.get_size(), pygame.SRCALPHA)
        glow.fill((255, 255, 255, 60))
        self.exit_img_hover.blit(glow, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        self.exit_rect = self.exit_img.get_rect()
        # поставь куда удобно, это пример — над игровым полем слева от магазина
        self.exit_rect.topleft = (self.width - self.shop_width - self.exit_rect.width - 20, 20)
        self.exit_hover = False

        # ---- баланс ----
        self.balance = self.load_balance()

        # ---- core ----
        self.state = GameState()
        self.resources = ResourceManager(self.balance)

        # ---- мир ----
        self.grid = Grid(self.width, self.height, self.cell_size, self.shop_width)
        self.events = EventManager(self.grid)
        self.buildings = BuildingManager(self.balance, self.cell_size)
        self.save_manager = SaveManager(self.balance, self.grid)

        # ---- UI ----
        btn_img = self._load_button_image(os.path.join("assets", "ui", "btn_shop.png"))
        self.shop = Shop(
            balance=self.balance,
            building_manager=self.buildings,
            resource_manager=self.resources,
            panel_width=self.shop_width,
            screen_width=self.width,
            btn_image=btn_img
        )
        self.shop.layout_buttons()

        self.toast = ToastManager(self.font)
        self.click_particles = []

        self.setup_quests()
        self.first_goal_target = self.resources.get("materials") + 5

        # окно апгрейда
        self.upgrade_window_open = False
        self.upgrade_target = None
        self.upgrade_rect = pygame.Rect(self.width // 2 - 200, self.height // 2 - 150, 400, 300)
        self.upgrade_btn = pygame.Rect(self.upgrade_rect.x + 100, self.upgrade_rect.y + 180, 200, 50)

    # ---------- загрузчики ----------
    def _draw_upgrade_window(self):
        if not self.upgrade_window_open or not self.upgrade_target:
            return

        b = self.upgrade_target

        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        pygame.draw.rect(self.screen, (40, 40, 60), self.upgrade_rect, border_radius=10)
        pygame.draw.rect(self.screen, (255, 255, 255), self.upgrade_rect, 2, border_radius=10)

        x, y, w, h = self.upgrade_rect

        cfg = self.buildings.get_building_cfg(b)
        title = self.font.render(f"Улучшение: {cfg['name']}", True, (255, 220, 120))
        self.screen.blit(title, (x + 20, y + 20))

        lvl_text = self.font.render(f"Уровень: {b.level}", True, (255, 255, 255))
        self.screen.blit(lvl_text, (x + 20, y + 70))

        cost = self.buildings.get_upgrade_cost(b)
        resource_names = {resource["id"]: resource["name"] for resource in self.balance["resources"]}
        cost_str = ", ".join(f"{resource_names[rid]}: {val}" for rid, val in cost.items())
        can_upgrade = cfg.get("level_multiplier", 1) > 1
        details = f"Стоимость: {cost_str}" if can_upgrade else "Улучшение недоступно"
        cost_text = self.font.render(details, True, (200, 200, 120))
        self.screen.blit(cost_text, (x + 20, y + 110))

        if not can_upgrade:
            return
        color = (80, 120, 80) if self.resources.can_afford_cost(cost) else (85, 85, 95)
        pygame.draw.rect(self.screen, color, self.upgrade_btn, border_radius=8)
        pygame.draw.rect(self.screen, (255, 255, 255), self.upgrade_btn, 2, border_radius=8)

        btn_text = self.font.render("Улучшить", True, (255, 255, 255))
        self.screen.blit(btn_text, (self.upgrade_btn.x + 40, self.upgrade_btn.y + 10))

    def load_balance(self):
        with open("balance.json", encoding="utf-8") as file:
            return json.load(file)

    def _load_button_image(self, path):
        try:
            if path and os.path.exists(path):
                img = pygame.image.load(path).convert_alpha()
                return img
        except Exception as e:
            print("Ошибка загрузки кнопки магазина:", path, e)
        surf = pygame.Surface((260, 64), pygame.SRCALPHA)
        surf.fill((40, 40, 60, 220))
        pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), 2)
        return surf

    # ---------- квесты ----------

    def setup_quests(self):
        self.quests = QuestManager(self.quest_font)
        self.quests.add_quest(
            "collect_5_materials",
            "Добудьте 5 материалов, кликая по земле",
            lambda: not self.state.first_goal
        )
        self.quests.add_quest(
            "build_solar",
            "Постройте солнечную панель",
            lambda: any(b.type == "solar_panel" for b in self.buildings.buildings)
        )

    # ============================================================
    # Обработка событий
    # ============================================================
    def handle_event(self, event):
        if self.state.state == "dead":
            if event.type == pygame.MOUSEMOTION:
                self.restart_hover = self.restart_btn_rect.collidepoint(event.pos)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.restart_btn_rect.collidepoint(event.pos):
                    self.reset_game()
            return

        if event.type == pygame.MOUSEMOTION:
            self.grid.update_hover(event.pos)
            self.shop.handle_mouse_motion(event.pos)
            self.exit_hover = self.exit_rect.collidepoint(event.pos)
            return

        cancel = (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                  or event.type == pygame.MOUSEBUTTONDOWN and event.button == 3)
        if cancel:
            self.state.selected_building_type = None
            self.upgrade_window_open = False
            return

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return

        if self.upgrade_window_open:
            if self.upgrade_btn.collidepoint(event.pos):
                self._try_upgrade_current()
                self.upgrade_window_open = False
            elif not self.upgrade_rect.collidepoint(event.pos):
                self.upgrade_window_open = False
            return

        if self.exit_rect.collidepoint(event.pos):
            return "exit_to_menu"

        if self.events.handle_click(event.pos, self.resources, self.toast):
            return

        mx, my = event.pos
        if mx >= self.width - self.shop_width:
            self.shop.click(event.pos, self.state, self.toast)
            return

        self.grid.update_hover(event.pos)
        gx, gy = self.grid.hover_cell
        btype = self.state.selected_building_type
        if btype:
            if not self._can_place(gx, gy):
                self.toast.show("Выберите свободную клетку", 1200)
                return
            if self.shop.purchase(btype, self.toast):
                self.buildings.place_building(gx, gy, btype)
                self.state.selected_building_type = None
            return

        if self.events.interact_tile((gx, gy), self.resources, self.toast):
            return

        for building in self.buildings.buildings:
            if (building.grid_x, building.grid_y) == (gx, gy):
                self.upgrade_target = building
                self.upgrade_window_open = True
                return

        gain = self.balance["click"]["materials_gain"]
        self.resources.add("materials", gain)
        self.click_particles.append({"x": mx, "y": my, "text": f"+{gain}", "life": 600})
        if self.state.first_goal and self.resources.get("materials") >= self.first_goal_target:
            self.state.first_goal = False
            self.state.show_hint = False
            self.toast.show("Вы добыли первые материалы!", 2500)

    def _can_place(self, gx, gy):
        return ((gx, gy) != self.events.cache_cell
                and self.buildings.can_place(gx, gy, self.grid.cols, self.grid.rows))

    # ============================================================
    # Обновление
    # ============================================================
    def update(self, dt):
        if not self.state.is_playing():
            return

        self.quests.update()
        self.toast.update(dt)
        self.shop.update(dt)
        self.buildings.update_animations(dt)

        # частицы
        for p in self.click_particles:
            p["y"] -= 0.05 * dt
            p["life"] -= dt
        self.click_particles = [p for p in self.click_particles if p["life"] > 0]

        # потребление глобальное (еда/вода населением)
        self.state.consumption_timer += dt
        if self.state.consumption_timer >= self.state.consumption_interval:
            self.state.consumption_timer -= self.state.consumption_interval
            pop = self.resources.get("population")
            for resource in ("food", "water"):
                self.resources.set(resource, max(0, self.resources.get(resource) - 0.5 * pop))

            if self.resources.get("food") <= 0 or self.resources.get("water") <= 0:
                self.resources.add("population", -1)
                if self.resources.get("population") < 0:
                    self.resources.set("population", 0)
                self.toast.show("Люди умирают от голода или жажды...", 3000)
                if self.resources.get("population") <= 0:
                    self.state.set_dead()
                    return

        # производство от зданий
        self.buildings.produce_all(self.resources, dt, self.events.output_factor)
        self.events.update(dt, self.buildings.buildings)

    # ============================================================
    # Отрисовка
    # ============================================================
    def draw(self):
        self.screen.blit(self.background, (0, 0))

        self.grid.draw(self.screen)
        self.buildings.draw(self.screen)
        self.events.draw_world(self.screen, self.buildings.buildings)
        self._draw_click_particles()
        self._draw_ui()
        # кнопка выхода
        exit_image = self.exit_img_hover if self.exit_hover else self.exit_img
        self.screen.blit(exit_image, self.exit_rect.topleft)

        self.quests.draw(self.screen)
        self.events.draw_banner(self.screen, self.font, self.quest_font, self.resources)
        self.toast.draw(self.screen, self.width, self.height)

        if self.state.selected_building_type:
            can_place = self._can_place(*self.grid.hover_cell)
            self.grid.draw_hover(self.screen, can_place)

        if self.upgrade_window_open:
            self._draw_upgrade_window()

        if self.state.state == "dead":
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))

            # текст
            txt = self.font.render("Колония погибла...", True, (255, 80, 80))
            self.screen.blit(txt, (self.width // 2 - txt.get_width() // 2, self.height // 2 - 40))

            # кнопка рестарта
            if self.restart_hover:
                self.screen.blit(self.restart_img_hover, self.restart_btn_rect.topleft)
            else:
                self.screen.blit(self.restart_img, self.restart_btn_rect.topleft)


    def _draw_click_particles(self):
        for p in self.click_particles:
            alpha = max(0, min(255, int(p["life"] / 600 * 255)))
            surf = self.font.render(p["text"], True, (255, 255, 255))
            surf.set_alpha(alpha)
            self.screen.blit(surf, (p["x"], p["y"]))

    def _draw_ui(self):
        # ресурсы сверху
        self.resources.draw_top_center(self.screen, self.font, self.width)

        # подсказка в начале
        if self.state.show_hint:
            hint = self.hint_font.render("Кликай по земле, чтобы добыть материалы!", True, (255, 220, 120))
            self.screen.blit(hint, (self.width // 2 - hint.get_width() // 2, self.height - 60))

        # магазин
        self.shop.draw(self.screen, self.font, self.buildings)

    # ---------- апгрейд ----------

    def _try_upgrade_current(self):
        if self.buildings.get_building_cfg(self.upgrade_target).get("level_multiplier", 1) <= 1:
            return
        cost = self.buildings.get_upgrade_cost(self.upgrade_target)
        if not self.resources.can_afford_cost(cost):
            self.toast.show("Недостаточно ресурсов для улучшения!", 2000)
            return
        self.resources.pay_cost(cost)
        self.buildings.upgrade_building(self.upgrade_target)
        self.toast.show("Здание улучшено!", 2000)
    # ---------- сохранения ----------

    def save_game(self):
        data = {
            "resources": self.resources.values,
            "buildings": self.buildings.to_save_data(),
            "state": {
                "first_goal": self.state.first_goal,
                "show_hint": self.state.show_hint,
            }
        }
        if self.save_manager.save(data):
            return True
        self.toast.show("Не удалось сохранить игру", 2500)
        return False

    def load_game(self, data):
        self.resources.values.update(data["resources"])
        self.buildings.load_from_save_data(data["buildings"])
        self.shop.refresh_prices()
        state_data = data.get("state", {})
        self.state.first_goal = state_data.get("first_goal", True)
        self.state.show_hint = state_data.get("show_hint", True)
        if self.resources.get("population") <= 0:
            self.state.set_dead()

    def reset_game(self):
        self.state.reset()
        self.events.reset()
        self.resources.values = {resource["id"]: resource["initial"] for resource in self.balance["resources"]}
        self.buildings.buildings.clear()
        self.shop.refresh_prices()
        self.shop.shop_flash_time = 0
        self.shop.hover_key = None
        self.setup_quests()
        self.toast.toasts.clear()
        self.click_particles.clear()
        self.restart_hover = False
        self.upgrade_window_open = False
        self.upgrade_target = None
