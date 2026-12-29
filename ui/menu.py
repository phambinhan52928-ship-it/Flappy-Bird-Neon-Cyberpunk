"""Start, pause, and game-over screens."""

from __future__ import annotations

import pygame
from typing import Any

import settings
from core.state import GameState
from objects.bird import Bird, SKINS
from systems.achievements import ACHIEVEMENTS, AchievementSystem
from systems.background import WORLD_CATALOG
from ui.buttons import Button


class Menu:
    def __init__(
        self,
        title_font: pygame.font.Font,
        button_font: pygame.font.Font,
        small_font: pygame.font.Font | None = None,
    ) -> None:
        self.title_font = title_font
        self.button_font = button_font
        self.small_font = small_font or button_font
        center_x = settings.WINDOW_WIDTH // 2
        self._overlay = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        self._buttons = {
            GameState.MENU: [
                Button(
                    pygame.Rect(center_x - 130, 163, 260, 56),
                    "Play",
                    "play",
                    button_font,
                ),
                Button(pygame.Rect(49, 224, 178, 52), "Shop", "screen:shop", button_font),
                Button(pygame.Rect(253, 224, 178, 52), "Characters", "screen:characters", button_font),
                Button(pygame.Rect(49, 280, 178, 52), "Worlds", "screen:worlds", button_font),
                Button(pygame.Rect(253, 280, 178, 52), "Achievements", "screen:achievements", button_font),
                Button(pygame.Rect(49, 336, 178, 52), "Statistics", "screen:statistics", button_font),
                Button(pygame.Rect(253, 336, 178, 52), "Settings", "screen:settings", button_font),
            ],
            GameState.PAUSED: [
                Button(pygame.Rect(center_x - 108, 310, 216, 56), "Resume", "resume", button_font),
                Button(pygame.Rect(center_x - 108, 372, 216, 56), "Restart", "restart", button_font),
                Button(pygame.Rect(center_x - 108, 434, 216, 56), "Main Menu", "menu", button_font),
            ],
            GameState.GAME_OVER: [
                Button(pygame.Rect(center_x - 108, 405, 216, 56), "Play Again", "restart", button_font),
                Button(pygame.Rect(center_x - 108, 467, 216, 56), "Main Menu", "menu", button_font),
            ],
            GameState.SHOP: [
                Button(pygame.Rect(320, 147 + index * 84, 112, 52), "Buy", f"shop:{skin_id}", small_font or button_font)
                for index, skin_id in enumerate(SKINS)
            ] + [
                Button(pygame.Rect(center_x - 100, 528, 200, 52), "Back", "back", button_font)
            ],
            GameState.CHARACTER_SELECT: [
                Button(pygame.Rect(320, 147 + index * 84, 112, 52), "Select", f"character:{skin_id}", small_font or button_font)
                for index, skin_id in enumerate(SKINS)
            ] + [
                Button(pygame.Rect(center_x - 100, 528, 200, 52), "Back", "back", button_font)
            ],
            GameState.WORLD_SELECT: [
                Button(pygame.Rect(330, 167 + index * 112, 102, 52), "Select", f"world:{world_id}", small_font or button_font)
                for index, world_id in enumerate(WORLD_CATALOG)
            ] + [
                Button(pygame.Rect(center_x - 100, 528, 200, 52), "Back", "back", button_font)
            ],
            GameState.ACHIEVEMENTS: [
                Button(pygame.Rect(center_x - 100, 528, 200, 52), "Back", "back", button_font)
            ],
            GameState.STATISTICS: [
                Button(pygame.Rect(center_x - 100, 528, 200, 52), "Back", "back", button_font)
            ],
            GameState.SETTINGS: [
                Button(pygame.Rect(center_x - 132, 194, 264, 52), "Show FPS", "setting:show_fps", button_font),
                Button(pygame.Rect(center_x - 132, 250, 264, 52), "Sound", "setting:audio", button_font),
                Button(pygame.Rect(center_x - 110, 309, 64, 56), "-", "setting:volume_down", button_font),
                Button(pygame.Rect(center_x + 46, 309, 64, 56), "+", "setting:volume_up", button_font),
                Button(pygame.Rect(center_x - 132, 388, 264, 52), "Reset Data", "reset:confirm", button_font),
                Button(pygame.Rect(center_x - 100, 528, 200, 52), "Back", "back", button_font),
            ],
            GameState.RESET_CONFIRM: [
                Button(pygame.Rect(center_x - 126, 330, 118, 52), "Cancel", "reset:cancel", button_font),
                Button(pygame.Rect(center_x + 8, 330, 118, 52), "Reset", "reset:apply", button_font),
            ],
        }

    def handle_event(
        self, event: pygame.event.Event, state: GameState
    ) -> str | None:
        for button in self._buttons.get(state, []):
            action = button.handle_event(event)
            if action is not None:
                return action
        return None

    def draw(
        self,
        surface: pygame.Surface,
        state: GameState,
        score: int,
        best_score: int,
        mouse_position: tuple[int, int],
        run_coins: int = 0,
        player_data: dict[str, Any] | None = None,
        selected_skin: str = "default",
        selected_world: str = "neon_city",
        feedback: str = "",
    ) -> None:
        data = player_data or {}
        self._draw_panel(surface)
        if state == GameState.MENU:
            self._draw_main(surface, data, selected_skin, selected_world)
        elif state == GameState.GAME_OVER:
            self._draw_game_over(surface, score, best_score, run_coins)
        elif state == GameState.PAUSED:
            self._draw_centered(surface, "GAME PAUSED", 286, self.button_font, settings.CYAN)
        elif state == GameState.SHOP:
            self._draw_skin_catalog(surface, data, selected_skin, shop=True)
        elif state == GameState.CHARACTER_SELECT:
            self._draw_skin_catalog(surface, data, selected_skin, shop=False)
        elif state == GameState.WORLD_SELECT:
            self._draw_worlds(surface, data, selected_world, best_score)
        elif state == GameState.ACHIEVEMENTS:
            self._draw_achievements(surface, data)
        elif state == GameState.STATISTICS:
            self._draw_statistics(surface, data, best_score)
        elif state == GameState.SETTINGS:
            self._draw_settings(surface, data)
        elif state == GameState.RESET_CONFIRM:
            self._draw_reset_confirmation(surface)

        message = feedback
        if message and state == GameState.GAME_OVER:
            self._draw_centered(
                surface,
                message,
                386,
                self.small_font,
                settings.MAGENTA,
            )
        if message and state in (
            GameState.SHOP,
            GameState.CHARACTER_SELECT,
            GameState.WORLD_SELECT,
            GameState.SETTINGS,
        ):
            self._draw_centered(
                surface,
                message,
                510,
                self.small_font,
                settings.MAGENTA,
            )
        for button in self._buttons.get(state, []):
            button.draw(surface, mouse_position)

    def _draw_panel(self, surface: pygame.Surface) -> None:
        self._overlay.fill((*settings.OVERLAY_COLOR, 190))
        surface.blit(self._overlay, (0, 0))
        panel = pygame.Rect(26, 54, settings.WINDOW_WIDTH - 52, 516)
        pygame.draw.rect(surface, (13, 14, 38), panel, border_radius=16)
        pygame.draw.rect(surface, settings.PURPLE, panel, 1, border_radius=16)
        pygame.draw.line(
            surface,
            settings.CYAN,
            (panel.left + 24, panel.top + 2),
            (panel.right - 24, panel.top + 2),
            2,
        )

    def _draw_main(
        self,
        surface: pygame.Surface,
        data: dict[str, Any],
        selected_skin: str,
        selected_world: str,
    ) -> None:
        self._draw_centered(surface, "FLAPPY BIRD V2", 99, self.title_font)
        self._draw_centered(
            surface,
            "NEON CYBERPUNK // NIGHT FLIGHT",
            138,
            self.small_font,
            settings.CYAN,
        )
        balance = int(data.get("total_coins", 0))
        skin_name = SKINS.get(selected_skin, SKINS["default"]).display_name
        world_name = WORLD_CATALOG.get(
            selected_world,
            WORLD_CATALOG["neon_city"],
        ).name.upper()
        self._draw_centered(
            surface,
            f"{skin_name.upper()}  //  {world_name}",
            414,
            self.small_font,
        )
        self._draw_centered(
            surface,
            f"WALLET  {balance} COINS",
            444,
            self.button_font,
            (255, 215, 65),
        )
        self._draw_centered(surface, "SPACE / MOUSE TO FLY", 490, self.small_font)

    def _draw_game_over(
        self,
        surface: pygame.Surface,
        score: int,
        best_score: int,
        run_coins: int,
    ) -> None:
        self._draw_centered(surface, "FLIGHT ENDED", 199, self.title_font)
        self._draw_centered(surface, f"SCORE  {score}", 268, self.button_font, settings.CYAN)
        self._draw_centered(
            surface,
            f"BEST  {best_score}",
            311,
            self.button_font,
            settings.MAGENTA,
        )
        self._draw_centered(
            surface,
            f"COINS EARNED  +{run_coins}",
            354,
            self.button_font,
            (255, 215, 65),
        )

    def _draw_skin_catalog(
        self,
        surface: pygame.Surface,
        data: dict[str, Any],
        selected_skin: str,
        shop: bool,
    ) -> None:
        owned_value = data.get("owned_skins", ["default"])
        owned = set(owned_value) if isinstance(owned_value, list) else {"default"}
        balance = int(data.get("total_coins", 0))
        title = "SKIN SHOP" if shop else "CHARACTER SELECT"
        self._draw_centered(surface, title, 103, self.title_font)
        self._draw_centered(
            surface,
            f"WALLET  {balance} COINS",
            130,
            self.small_font,
            (255, 215, 65),
        )

        buttons = self._buttons[
            GameState.SHOP if shop else GameState.CHARACTER_SELECT
        ]
        for index, (skin_id, style) in enumerate(SKINS.items()):
            row = pygame.Rect(38, 143 + index * 84, settings.WINDOW_WIDTH - 76, 72)
            self._draw_card(surface, row)
            Bird(skin_id).draw(surface, (84, row.centery))
            self._draw_text(surface, style.display_name, (126, row.top + 12), self.button_font)
            price_text = (
                f"PRICE  {style.price} COINS"
                if style.price
                else "FREE"
            )
            if not shop and skin_id not in owned:
                price_text = "LOCKED // VISIT SHOP"
            self._draw_text(
                surface,
                price_text,
                (126, row.top + 42),
                self.small_font,
                settings.CYAN if shop or skin_id in owned else settings.MAGENTA,
            )
            button = buttons[index]
            is_owned = skin_id in owned
            is_selected = skin_id == selected_skin
            if shop:
                button.label = (
                    "EQUIPPED"
                    if is_selected
                    else "SELECT"
                    if is_owned
                    else f"BUY {style.price}"
                )
            else:
                button.label = (
                    "EQUIPPED"
                    if is_selected
                    else "SELECT"
                    if is_owned
                    else "LOCKED"
                )

    def _draw_worlds(
        self,
        surface: pygame.Surface,
        data: dict[str, Any],
        selected_world: str,
        best_score: int,
    ) -> None:
        self._draw_centered(surface, "WORLD SELECT", 108, self.title_font)
        unlocked_value = data.get("unlocked_worlds", ["neon_city"])
        unlocked = set(unlocked_value) if isinstance(unlocked_value, list) else {"neon_city"}
        balance = int(data.get("total_coins", 0))
        buttons = self._buttons[GameState.WORLD_SELECT]
        for index, (world_id, world) in enumerate(WORLD_CATALOG.items()):
            row = pygame.Rect(34, 157 + index * 112, settings.WINDOW_WIDTH - 68, 96)
            self._draw_card(surface, row)
            preview = pygame.Rect(row.left + 12, row.top + 14, 104, 68)
            self._draw_world_preview(surface, preview, world_id)
            text_x = row.left + 128
            self._draw_text(surface, world.name.upper(), (text_x, row.top + 9), self.button_font)
            self._draw_text(
                surface,
                world.description,
                (text_x, row.top + 38),
                self.small_font,
            )
            is_unlocked = world_id in unlocked
            requirement = (
                "UNLOCKED"
                if is_unlocked
                else f"{world.required_score} SCORE / {world.coin_price} COINS"
            )
            self._draw_text(
                surface,
                "SELECTED" if world_id == selected_world else requirement,
                (text_x, row.top + 66),
                self.small_font,
                settings.CYAN if is_unlocked else settings.MAGENTA,
            )
            button = buttons[index]
            button.label = (
                "CURRENT"
                if world_id == selected_world
                else "SELECT"
                if is_unlocked
                else "UNLOCK"
                if best_score >= world.required_score or balance >= world.coin_price
                else "LOCKED"
            )

    def _draw_world_preview(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        world_id: str,
    ) -> None:
        world = WORLD_CATALOG[world_id]
        pygame.draw.rect(surface, world.sky_top, rect, border_radius=6)
        if world_id == "neon_city":
            for index, width in enumerate((16, 20, 13, 18)):
                height = 20 + (index * 13) % 35
                building = pygame.Rect(
                    rect.left + index * 23,
                    rect.bottom - height,
                    width,
                    height,
                )
                pygame.draw.rect(surface, (20, 26, 57), building)
                pygame.draw.line(
                    surface,
                    settings.CYAN,
                    (building.left, building.top),
                    (building.right, building.top),
                    1,
                )
        elif world_id == "galaxy":
            for x, y, radius in ((20, 18, 1), (73, 27, 2), (52, 14, 1), (86, 54, 1)):
                pygame.draw.circle(surface, (220, 230, 255), (rect.left + x, rect.top + y), radius)
            pygame.draw.circle(
                surface,
                settings.PURPLE,
                (rect.left + 73, rect.top + 42),
                17,
            )
            pygame.draw.ellipse(
                surface,
                settings.CYAN,
                (rect.left + 53, rect.top + 37, 40, 12),
                1,
            )
        else:
            pygame.draw.polygon(
                surface,
                (34, 92, 130),
                [
                    (rect.left, rect.bottom),
                    (rect.left + 36, rect.top + 12),
                    (rect.left + 67, rect.bottom),
                ],
            )
            pygame.draw.polygon(
                surface,
                (68, 151, 190),
                [
                    (rect.left + 42, rect.bottom),
                    (rect.left + 78, rect.top + 4),
                    (rect.right, rect.bottom),
                ],
            )
            pygame.draw.line(
                surface,
                (220, 248, 255),
                (rect.left + 36, rect.top + 12),
                (rect.left + 48, rect.top + 21),
                3,
            )

    def _draw_achievements(
        self,
        surface: pygame.Surface,
        data: dict[str, Any],
    ) -> None:
        self._draw_centered(surface, "ACHIEVEMENTS", 105, self.title_font)
        states = data.get("achievements", {})
        if not isinstance(states, dict):
            states = {}
        for index, achievement in enumerate(ACHIEVEMENTS):
            row = pygame.Rect(34, 137 + index * 61, settings.WINDOW_WIDTH - 68, 54)
            self._draw_card(surface, row)
            state = states.get(achievement.id, {})
            if not isinstance(state, dict):
                state = {}
            try:
                progress = min(achievement.target, max(0, int(state.get("progress", 0))))
            except (TypeError, ValueError, OverflowError):
                progress = 0
            unlocked = bool(state.get("unlocked", False))
            icon_center = (row.left + 24, row.centery)
            pygame.draw.circle(
                surface,
                settings.CYAN if unlocked else settings.PURPLE,
                icon_center,
                13,
                2,
            )
            pygame.draw.circle(surface, settings.MAGENTA, icon_center, 4)
            self._draw_text(
                surface,
                achievement.title,
                (row.left + 48, row.top + 4),
                self.small_font,
                settings.CYAN if unlocked else settings.TEXT_COLOR,
            )
            self._draw_text(
                surface,
                achievement.description,
                (row.left + 48, row.top + 27),
                self.small_font,
            )
            progress_label = "DONE" if unlocked else f"{progress}/{achievement.target}"
            self._draw_text(
                surface,
                f"+{achievement.reward}  {progress_label}",
                (row.right - 112, row.centery - 8),
                self.small_font,
                (255, 215, 65) if unlocked else settings.MAGENTA,
            )

    def _draw_statistics(
        self,
        surface: pygame.Surface,
        data: dict[str, Any],
        best_score: int,
    ) -> None:
        self._draw_centered(surface, "PILOT STATISTICS", 106, self.title_font)
        values = (
            ("BEST SCORE", best_score),
            ("TOTAL GAMES", data.get("total_games", 0)),
            ("COINS COLLECTED", data.get("total_coins_collected", 0)),
            ("PIPES PASSED", data.get("total_pipes_passed", 0)),
            ("ACHIEVEMENTS", AchievementSystem.count_unlocked(data)),
            ("SKINS OWNED", len(data.get("owned_skins", ["default"]))),
            ("WORLDS UNLOCKED", len(data.get("unlocked_worlds", ["neon_city"]))),
        )
        for index, (label, value) in enumerate(values):
            column = index % 2
            row_index = index // 2
            card = pygame.Rect(42 + column * 202, 151 + row_index * 86, 190, 72)
            self._draw_card(surface, card)
            label_text = self.small_font.render(label, True, settings.CYAN)
            surface.blit(
                label_text,
                label_text.get_rect(center=(card.centerx, card.top + 22)),
            )
            value_text = self.button_font.render(
                str(value),
                True,
                settings.TEXT_COLOR,
            )
            surface.blit(
                value_text,
                value_text.get_rect(center=(card.centerx, card.top + 51)),
            )

    def _draw_settings(self, surface: pygame.Surface, data: dict[str, Any]) -> None:
        self._draw_centered(surface, "SETTINGS", 112, self.title_font)
        settings_data = data.get("settings", {})
        if not isinstance(settings_data, dict):
            settings_data = {}
        show_fps = bool(settings_data.get("show_fps", False))
        audio_enabled = bool(settings_data.get("audio_enabled", True))
        try:
            audio_volume = max(
                0.0,
                min(1.0, float(settings_data.get("audio_volume", 0.6))),
            )
        except (TypeError, ValueError, OverflowError):
            audio_volume = 0.6
        self._draw_centered(
            surface,
            "Controls: SPACE / UP or mouse click",
            164,
            self.small_font,
        )
        self._buttons[GameState.SETTINGS][0].label = (
            f"SHOW FPS: {'ON' if show_fps else 'OFF'}"
        )
        self._buttons[GameState.SETTINGS][1].label = (
            f"SOUND: {'ON' if audio_enabled else 'OFF'}"
        )
        self._draw_centered(
            surface,
            f"VOLUME {round(audio_volume * 100)}%",
            362,
            self.small_font,
            settings.CYAN,
        )
        self._draw_centered(
            surface,
            "Reset permanently clears current progress.",
            456,
            self.small_font,
            settings.MAGENTA,
        )

    def _draw_reset_confirmation(self, surface: pygame.Surface) -> None:
        self._draw_centered(surface, "RESET PLAYER DATA?", 220, self.title_font)
        self._draw_centered(surface, "A backup copy will be kept.", 276, self.button_font, settings.MAGENTA)

    def _draw_card(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        pygame.draw.rect(surface, (16, 18, 47), rect, border_radius=9)
        pygame.draw.rect(surface, (75, 58, 130), rect, 1, border_radius=9)

    @staticmethod
    def _draw_text(
        surface: pygame.Surface,
        text: str,
        position: tuple[int, int],
        font: pygame.font.Font,
        color: tuple[int, int, int] = settings.TEXT_COLOR,
    ) -> None:
        rendered = font.render(text, True, color)
        surface.blit(rendered, position)

    @staticmethod
    def _draw_centered(
        surface: pygame.Surface,
        text: str,
        y: int,
        font: pygame.font.Font,
        color: tuple[int, int, int] = settings.TEXT_COLOR,
    ) -> None:
        shadow = font.render(text, True, settings.PURPLE)
        rendered = font.render(text, True, color)
        rect = rendered.get_rect(center=(settings.WINDOW_WIDTH // 2, y))
        surface.blit(
            shadow,
            rect.move(0, 2),
        )
        surface.blit(rendered, rect)