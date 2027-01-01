"""Main game loop and coordination of gameplay modules."""

from __future__ import annotations

import logging
import random
import sys
from pathlib import Path
from typing import Any

import pygame

import settings
from core.browser_save_manager import BrowserSaveManager
from core.save_manager import SaveManager
from core.state import GameState
from objects.bird import Bird, SKINS
from objects.coin import Coin
from objects.pipe import PipePair
from objects.powerup import POWERUP_DURATIONS, PowerUp, PowerUpType
from systems.achievements import Achievement, AchievementSystem
from systems.audio import AudioSystem
from systems.background import WORLD_CATALOG, NeonBackground
from systems.particles import ParticleSystem
from systems.shop import Shop
from ui.hud import HUD
from ui.menu import Menu


LOGGER = logging.getLogger(__name__)


def _web_log(message: str) -> None:
    if sys.platform == "emscripten":
        import platform as browser_platform

        browser_platform.window.console.log(message)
    else:
        print(message, flush=True)


class Game:
    def __init__(self, save_path: str | Path | None = None) -> None:
        _web_log("FLAPPY_PYGAME_INIT_BEFORE")
        if sys.platform == "emscripten":
            pygame.display.init()
            pygame.font.init()
            pygame.event.init()
        else:
            pygame.init()
        _web_log("FLAPPY_PYGAME_INIT_AFTER")
        display_flags = (
            0 if sys.platform == "emscripten" else pygame.RESIZABLE
        )
        _web_log("FLAPPY_DISPLAY_SET_MODE_BEFORE")
        self.display = pygame.display.set_mode(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            display_flags,
        )
        _web_log("FLAPPY_DISPLAY_SET_MODE_AFTER")
        self.screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        self._viewport_scale = 1.0
        self._viewport_offset = (0, 0)
        self._touch_suppression_until = 0
        self._update_viewport()
        pygame.display.set_caption(settings.WINDOW_TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = GameState.MENU
        self.particles = ParticleSystem()
        self.transition_alpha = 220
        self.trail_timer = 0.0
        if sys.platform == "emscripten":
            self.save_manager = BrowserSaveManager()
        else:
            resolved_save_path = (
                Path(save_path)
                if save_path is not None
                else Path(__file__).resolve().parents[1] / "data" / "save.json"
            )
            self.save_manager = SaveManager(resolved_save_path)
        self.save_data = self.save_manager.load()
        self.best_score = int(self.save_data["best_score"])
        self.total_coins = int(self.save_data.get("total_coins", 0))
        self.total_games = int(self.save_data.get("total_games", 0))
        self.total_pipes_passed = int(
            self.save_data.get("total_pipes_passed", 0)
        )
        self.total_coins_collected = int(
            self.save_data.get("total_coins_collected", 0)
        )
        self.owned_skins = self._normalize_owned_skins(
            self.save_data.get("owned_skins")
        )
        selected_skin = self.save_data.get("selected_skin", "default")
        self.selected_skin = (
            selected_skin if selected_skin in self.owned_skins else "default"
        )
        self.unlocked_worlds = self._normalize_unlocked_worlds(
            self.save_data.get("unlocked_worlds")
        )
        selected_world = self.save_data.get("selected_world", "neon_city")
        self.selected_world = (
            selected_world
            if selected_world in self.unlocked_worlds
            else "neon_city"
        )
        settings_value = self.save_data.get("settings", {})
        self.settings_data = (
            settings_value.copy() if isinstance(settings_value, dict) else {}
        )
        self.show_fps = bool(self.settings_data.get("show_fps", False))
        _web_log("FLAPPY_AUDIO_SYSTEM_BEFORE")
        self.audio = AudioSystem(
            self.settings_data.get("audio_enabled", True),
            self.settings_data.get("audio_volume", AudioSystem.DEFAULT_VOLUME),
        )
        _web_log("FLAPPY_AUDIO_SYSTEM_AFTER")
        self.audio_enabled = self.audio.enabled
        self.audio_volume = self.audio.volume
        self._mobile_browser = False
        if sys.platform == "emscripten":
            import platform as browser_platform

            self._mobile_browser = bool(
                browser_platform.window.navigator.maxTouchPoints > 0
            )
        self.particles.set_quality(
            max_particles=220 if self._mobile_browser else 420,
            burst_multiplier=0.55 if self._mobile_browser else 1.0,
        )
        self.background = NeonBackground(self.selected_world)
        self.achievement_system = AchievementSystem()
        self.shop = Shop()
        self.achievement_queue: list[Achievement] = []
        self.achievement_notice: Achievement | None = None
        self.achievement_notice_timer = 0.0
        self.skin_feedback = ""
        self.skin_feedback_timer = 0.0
        self.score = 0
        self.run_coins = 0
        self.run_pipes_passed = 0
        self.run_finalized = True
        self.bird = Bird(self.selected_skin)
        self.pipes: list[PipePair] = []
        self.coins: list[Coin] = []
        self.powerups: list[PowerUp] = []
        self.active_effects: dict[str, float] = {}
        self.shield_active = False
        self.shield_grace_timer = 0.0
        self.powerup_spawn_timer = 0.0
        self.spawn_timer = 0.0
        self.title_font = self._make_font(44, bold=True)
        self.font = self._make_font(25, bold=True)
        self.small_font = self._make_font(18)
        self.menu = Menu(self.title_font, self.font, self.small_font)
        self.hud = HUD(self.font, self.small_font)
        self._transition_surface = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        self._slow_overlay = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        self._slow_overlay.fill((32, 54, 140, 24))
        migrated_data, newly_unlocked = self.achievement_system.evaluate(
            self.save_data
        )
        if migrated_data != self.save_data:
            self._write_save_data(migrated_data, retain_on_failure=True)
            self._queue_achievement_notifications(newly_unlocked)

    def step(self) -> None:
        delta_time = min(self.clock.tick(settings.FPS) / 1000.0, 0.05)
        self._handle_events()
        self._update_visuals(delta_time)
        if self.state == GameState.PLAYING:
            self._update(delta_time)
        self._draw()

    def shutdown(self) -> None:
        if sys.platform != "emscripten":
            pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type in (
                pygame.KEYDOWN,
                pygame.MOUSEBUTTONDOWN,
                pygame.FINGERDOWN,
            ):
                self.audio.unlock()

            if event.type == pygame.QUIT:
                if not self.run_finalized:
                    self._finish_run()
                self.running = False
                continue

            if event.type in (
                pygame.WINDOWFOCUSLOST,
                pygame.WINDOWMINIMIZED,
            ):
                self._handle_visibility_lost()
                continue
            if event.type in (
                pygame.WINDOWFOCUSGAINED,
                pygame.WINDOWRESTORED,
            ):
                self._handle_visibility_gained()
                continue
            if event.type in (pygame.VIDEORESIZE, pygame.WINDOWRESIZED):
                self._resize_display(event)
                continue
            if event.type == pygame.FINGERDOWN:
                self._touch_suppression_until = pygame.time.get_ticks() + 400
                event = self._touch_to_mouse_event(event, pygame.MOUSEBUTTONDOWN)
            elif event.type == pygame.FINGERUP:
                event = self._touch_to_mouse_event(event, pygame.MOUSEBUTTONUP)
            elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                if (
                    event.button == 1
                    and pygame.time.get_ticks() < self._touch_suppression_until
                ):
                    continue

            action = self.menu.handle_event(event, self.state)
            if action:
                if action != "pressed":
                    self._perform_menu_action(action)
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == GameState.PLAYING:
                        self._change_state(GameState.PAUSED)
                    elif self.state == GameState.PAUSED:
                        self._change_state(GameState.PLAYING)
                    elif self.state not in (
                        GameState.MENU,
                        GameState.GAME_OVER,
                        GameState.PLAYING,
                    ):
                        self._change_state(GameState.MENU)
                elif event.key in (pygame.K_SPACE, pygame.K_UP):
                    self._handle_flap_input()
                elif event.key == pygame.K_RETURN and self.state in (
                    GameState.MENU,
                    GameState.GAME_OVER,
                ):
                    self._start_game()
                elif event.key == pygame.K_m and self.state in (
                    GameState.PAUSED,
                    GameState.GAME_OVER,
                ):
                    self._change_state(GameState.MENU)
                elif event.key == pygame.K_r and self.state in (
                    GameState.PAUSED,
                    GameState.GAME_OVER,
                ):
                    self._start_game()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_flap_input()

    def _handle_flap_input(self) -> None:
        if self.state == GameState.MENU:
            self._start_game()
        elif self.state == GameState.PLAYING:
            self.bird.flap()
            self.audio.play("flap")
        elif self.state == GameState.GAME_OVER:
            self._start_game()

    def _touch_to_mouse_event(
        self,
        event: pygame.event.Event,
        event_type: int,
    ) -> pygame.event.Event:
        display_size = self.display.get_size()
        window_position = (
            round(event.x * display_size[0]),
            round(event.y * display_size[1]),
        )
        logical_position = self._display_to_logical(window_position)
        return pygame.event.Event(
            event_type,
            {"button": 1, "pos": logical_position},
        )

    def _display_to_logical(
        self,
        position: tuple[int, int],
    ) -> tuple[int, int]:
        x = (position[0] - self._viewport_offset[0]) / self._viewport_scale
        y = (position[1] - self._viewport_offset[1]) / self._viewport_scale
        return (
            max(0, min(settings.WINDOW_WIDTH, round(x))),
            max(0, min(settings.WINDOW_HEIGHT, round(y))),
        )

    def _update_viewport(self) -> None:
        display_size = self.display.get_size()
        self._viewport_scale = min(
            display_size[0] / settings.WINDOW_WIDTH,
            display_size[1] / settings.WINDOW_HEIGHT,
        )
        scaled_size = (
            round(settings.WINDOW_WIDTH * self._viewport_scale),
            round(settings.WINDOW_HEIGHT * self._viewport_scale),
        )
        self._viewport_offset = (
            (display_size[0] - scaled_size[0]) // 2,
            (display_size[1] - scaled_size[1]) // 2,
        )

    def _resize_display(self, event: pygame.event.Event) -> None:
        size = getattr(event, "size", None)
        if size is None:
            x = getattr(event, "x", None)
            y = getattr(event, "y", None)
            if x is not None and y is not None:
                size = (x, y)
            else:
                size = (
                    getattr(event, "w", settings.WINDOW_WIDTH),
                    getattr(event, "h", settings.WINDOW_HEIGHT),
                )
        try:
            display_flags = (
                0 if sys.platform == "emscripten" else pygame.RESIZABLE
            )
            self.display = pygame.display.set_mode(size, display_flags)
        except pygame.error as error:
            LOGGER.warning("Could not resize display: %s", error)
            return
        self._update_viewport()

    def _handle_visibility_lost(self) -> None:
        self.audio.pause()
        if self.state == GameState.PLAYING:
            self._change_state(GameState.PAUSED)

    def _handle_visibility_gained(self) -> None:
        self.audio.resume()

    def _present(self) -> None:
        self.display.fill((0, 0, 0))
        scaled_size = (
            round(settings.WINDOW_WIDTH * self._viewport_scale),
            round(settings.WINDOW_HEIGHT * self._viewport_scale),
        )
        scaled = pygame.transform.scale(self.screen, scaled_size)
        self.display.blit(scaled, self._viewport_offset)
        pygame.display.flip()

    def _perform_menu_action(self, action: str) -> None:
        if action == "play":
            self._start_game()
        elif action == "resume":
            self._change_state(GameState.PLAYING)
        elif action == "restart":
            self._start_game()
        elif action == "menu":
            if not self.run_finalized:
                if not self._finish_run():
                    return
            self._change_state(GameState.MENU)
        elif action == "back":
            self._change_state(GameState.MENU)
        elif action.startswith("screen:"):
            self._open_screen(action.split(":", 1)[1])
        elif action.startswith("shop:"):
            self._shop_skin(action.split(":", 1)[1])
        elif action.startswith("character:"):
            self._select_character(action.split(":", 1)[1])
        elif action.startswith("world:"):
            self._select_or_unlock_world(action.split(":", 1)[1])
        elif action == "setting:show_fps":
            self._toggle_show_fps()
        elif action == "setting:audio":
            self._toggle_audio()
        elif action == "setting:volume_down":
            self._adjust_audio_volume(-0.1)
        elif action == "setting:volume_up":
            self._adjust_audio_volume(0.1)
        elif action == "reset:confirm":
            self._change_state(GameState.RESET_CONFIRM)
        elif action == "reset:cancel":
            self._change_state(GameState.SETTINGS)
        elif action == "reset:apply":
            self._reset_player_data()

    def _start_game(self) -> None:
        if not self.run_finalized:
            if not self._finish_run():
                return
        self.bird = Bird(self.selected_skin)
        self.background.set_world(self.selected_world)
        self.pipes.clear()
        self.coins.clear()
        self.powerups.clear()
        self.particles.clear()
        self.score = 0
        self.run_coins = 0
        self.run_pipes_passed = 0
        self.run_finalized = False
        self.spawn_timer = 0.0
        self.powerup_spawn_timer = 2.0
        self.active_effects.clear()
        self.shield_active = False
        self.shield_grace_timer = 0.0
        self.trail_timer = 0.0
        self.total_games += 1
        updated = self.save_data.copy()
        updated["total_games"] = self.total_games
        updated, newly_unlocked = self.achievement_system.evaluate(updated)
        self._write_save_data(updated, retain_on_failure=True)
        self._queue_achievement_notifications(newly_unlocked)
        self._change_state(GameState.PLAYING)

    @staticmethod
    def _normalize_owned_skins(value: object) -> list[str]:
        if not isinstance(value, list):
            return ["default"]
        owned = list(dict.fromkeys(
            skin for skin in value
            if isinstance(skin, str) and skin in SKINS
        ))
        if "default" not in owned:
            owned.insert(0, "default")
        return owned

    @staticmethod
    def _normalize_unlocked_worlds(value: object) -> list[str]:
        if not isinstance(value, list):
            return ["neon_city"]
        unlocked = list(dict.fromkeys(
            world for world in value
            if isinstance(world, str) and world in WORLD_CATALOG
        ))
        if "neon_city" not in unlocked:
            unlocked.insert(0, "neon_city")
        return unlocked

    def _open_screen(self, screen_name: str) -> None:
        screens = {
            "shop": GameState.SHOP,
            "characters": GameState.CHARACTER_SELECT,
            "worlds": GameState.WORLD_SELECT,
            "achievements": GameState.ACHIEVEMENTS,
            "statistics": GameState.STATISTICS,
            "settings": GameState.SETTINGS,
        }
        if screen_name not in screens:
            raise ValueError(f"Unknown menu screen: {screen_name}")
        self._change_state(screens[screen_name])

    def _shop_skin(self, skin_id: str) -> None:
        if skin_id in self.owned_skins:
            if self.selected_skin == skin_id:
                self._set_skin_feedback("ALREADY EQUIPPED")
                return
            updated = self.save_data.copy()
            updated["selected_skin"] = skin_id
            if self._write_save_data(updated):
                self._set_skin_feedback("SKIN EQUIPPED")
            return

        result = self.shop.purchase(skin_id, self.total_coins, self.owned_skins)
        if not result.success:
            self._set_skin_feedback(result.message.upper())
            return
        updated = self.save_data.copy()
        updated["total_coins"] = result.balance
        updated["owned_skins"] = list(result.owned_skins)
        updated["selected_skin"] = skin_id
        if self._write_save_data(updated):
            self._set_skin_feedback("SKIN PURCHASED & EQUIPPED")

    def _select_character(self, skin_id: str) -> None:
        if skin_id not in self.owned_skins:
            self._set_skin_feedback("UNLOCK THIS SKIN IN SHOP")
            return
        if skin_id == self.selected_skin:
            self._set_skin_feedback("ALREADY EQUIPPED")
            return
        updated = self.save_data.copy()
        updated["selected_skin"] = skin_id
        if self._write_save_data(updated):
            self._set_skin_feedback("CHARACTER SELECTED")

    def _select_or_unlock_world(self, world_id: str) -> None:
        if world_id not in WORLD_CATALOG:
            raise ValueError(f"Unknown world: {world_id}")
        if world_id in self.unlocked_worlds:
            if world_id == self.selected_world:
                self._set_skin_feedback("WORLD ALREADY SELECTED")
                return
            updated = self.save_data.copy()
            updated["selected_world"] = world_id
            if self._write_save_data(updated):
                self._set_skin_feedback("WORLD SELECTED")
            return

        world = WORLD_CATALOG[world_id]
        if self.best_score >= world.required_score:
            new_balance = self.total_coins
        elif self.total_coins >= world.coin_price:
            new_balance = self.total_coins - world.coin_price
        else:
            self._set_skin_feedback(
                f"NEED {world.coin_price} COINS OR SCORE {world.required_score}"
            )
            return

        updated = self.save_data.copy()
        updated["total_coins"] = new_balance
        updated["unlocked_worlds"] = [*self.unlocked_worlds, world_id]
        updated["selected_world"] = world_id
        if self._write_save_data(updated):
            self._set_skin_feedback("WORLD UNLOCKED")

    def _toggle_show_fps(self) -> None:
        updated = self.save_data.copy()
        settings_value = updated.get("settings", {})
        current_settings = (
            settings_value.copy() if isinstance(settings_value, dict) else {}
        )
        current_settings["show_fps"] = not self.show_fps
        updated["settings"] = current_settings
        if self._write_save_data(updated):
            self._set_skin_feedback(
                f"FPS DISPLAY {'ON' if self.show_fps else 'OFF'}"
            )

    def _toggle_audio(self) -> None:
        updated = self.save_data.copy()
        settings_value = updated.get("settings", {})
        current_settings = (
            settings_value.copy() if isinstance(settings_value, dict) else {}
        )
        current_settings["audio_enabled"] = not self.audio_enabled
        updated["settings"] = current_settings
        if self._write_save_data(updated):
            self._set_skin_feedback(
                f"SOUND {'ON' if self.audio_enabled else 'OFF'}"
            )

    def _adjust_audio_volume(self, amount: float) -> None:
        volume = round(max(0.0, min(1.0, self.audio_volume + amount)), 2)
        updated = self.save_data.copy()
        settings_value = updated.get("settings", {})
        current_settings = (
            settings_value.copy() if isinstance(settings_value, dict) else {}
        )
        current_settings["audio_volume"] = volume
        updated["settings"] = current_settings
        if self._write_save_data(updated):
            self._set_skin_feedback(f"VOLUME {round(self.audio_volume * 100)}%")

    def _reset_player_data(self) -> None:
        try:
            self.save_data = self.save_manager.reset()
        except OSError as error:
            LOGGER.error("Could not reset player data: %s", error)
            self._set_skin_feedback("RESET FAILED")
            self._change_state(GameState.SETTINGS)
            return

        self.best_score = 0
        self.total_coins = 0
        self.total_games = 0
        self.total_pipes_passed = 0
        self.total_coins_collected = 0
        self.owned_skins = ["default"]
        self.selected_skin = "default"
        self.unlocked_worlds = ["neon_city"]
        self.selected_world = "neon_city"
        self.settings_data = {
            "show_fps": False,
            "audio_enabled": True,
            "audio_volume": AudioSystem.DEFAULT_VOLUME,
        }
        self.show_fps = False
        self.audio_enabled = True
        self.audio_volume = AudioSystem.DEFAULT_VOLUME
        self.audio.set_enabled(self.audio_enabled)
        self.audio.set_volume(self.audio_volume)
        self.bird = Bird("default")
        self.background.set_world("neon_city")
        self.pipes.clear()
        self.coins.clear()
        self.powerups.clear()
        self.particles.clear()
        self.active_effects.clear()
        self.shield_active = False
        self.shield_grace_timer = 0.0
        self.spawn_timer = 0.0
        self.powerup_spawn_timer = 0.0
        self.trail_timer = 0.0
        self.achievement_queue.clear()
        self.achievement_notice = None
        self.score = 0
        self.run_coins = 0
        self.run_pipes_passed = 0
        self.run_finalized = True
        self._set_skin_feedback("PLAYER DATA RESET")
        self._change_state(GameState.MENU)

    def _set_skin_feedback(self, message: str) -> None:
        self.skin_feedback = message
        self.skin_feedback_timer = 2.0

    def _write_save_data(
        self,
        updated: dict[str, Any],
        retain_on_failure: bool = False,
    ) -> bool:
        try:
            self.save_manager.save(updated)
        except (OSError, ValueError, TypeError) as error:
            LOGGER.error("Could not save player progress: %s", error)
            self._set_skin_feedback("SAVE FAILED")
            if retain_on_failure:
                self._apply_runtime_save(updated)
            return False

        self._apply_runtime_save(updated)
        return True

    def _apply_runtime_save(self, updated: dict[str, Any]) -> None:
        old_skin = self.selected_skin
        old_world = self.selected_world
        self.save_data = updated
        self.best_score = int(updated.get("best_score", self.best_score))
        self.total_coins = int(updated.get("total_coins", self.total_coins))
        self.total_games = int(updated.get("total_games", self.total_games))
        self.total_pipes_passed = int(
            updated.get("total_pipes_passed", self.total_pipes_passed)
        )
        self.total_coins_collected = int(
            updated.get("total_coins_collected", self.total_coins_collected)
        )
        self.owned_skins = self._normalize_owned_skins(
            updated.get("owned_skins")
        )
        selected = updated.get("selected_skin", "default")
        self.selected_skin = (
            selected if isinstance(selected, str) and selected in self.owned_skins
            else "default"
        )
        unlocked = self._normalize_unlocked_worlds(
            updated.get("unlocked_worlds")
        )
        self.unlocked_worlds = unlocked
        selected_world = updated.get("selected_world", "neon_city")
        self.selected_world = (
            selected_world
            if isinstance(selected_world, str) and selected_world in unlocked
            else "neon_city"
        )
        settings_value = updated.get("settings", {})
        self.settings_data = (
            settings_value.copy() if isinstance(settings_value, dict) else {}
        )
        self.show_fps = bool(self.settings_data.get("show_fps", False))
        self.audio_enabled = bool(self.settings_data.get("audio_enabled", True))
        self.audio_volume = AudioSystem._normalize_volume(
            self.settings_data.get("audio_volume", AudioSystem.DEFAULT_VOLUME)
        )
        self.audio.set_enabled(self.audio_enabled)
        self.audio.set_volume(self.audio_volume)
        if old_skin != self.selected_skin:
            self.bird.set_skin(self.selected_skin)
        if old_world != self.selected_world:
            self.background.set_world(self.selected_world)

    def _queue_achievement_notifications(
        self,
        achievements: list[Achievement],
    ) -> None:
        if not achievements:
            return
        self.achievement_queue.extend(achievements)
        self.particles.burst(
            (settings.WINDOW_WIDTH / 2, 190),
            min(48, 16 * len(achievements)),
            colors=(settings.CYAN, settings.MAGENTA, (255, 215, 65)),
            speed=(35.0, 150.0),
            lifetime=(0.3, 0.9),
            size=(2, 5),
        )
        if self.achievement_notice is None:
            self._show_next_achievement_notice()

    def _show_next_achievement_notice(self) -> None:
        self.achievement_notice = (
            self.achievement_queue.pop(0)
            if self.achievement_queue
            else None
        )
        self.achievement_notice_timer = (
            4.0 if self.achievement_notice is not None else 0.0
        )

    def _change_state(self, state: GameState) -> None:
        self.state = state
        self.transition_alpha = 170

    def _update_visuals(self, delta_time: float) -> None:
        self.background.update(delta_time)
        self.particles.update(delta_time)
        self.hud.update(delta_time)
        self.transition_alpha = max(0, self.transition_alpha - round(520 * delta_time))

        if self.state == GameState.PLAYING:
            self.trail_timer += delta_time
            while self.trail_timer >= 0.035:
                self.trail_timer -= 0.035
                self.particles.trail(
                    (self.bird.x - 15, self.bird.y + 2),
                    color=self.bird.trail_color,
                )
        elif self.skin_feedback_timer > 0:
            self.skin_feedback_timer = max(
                0.0,
                self.skin_feedback_timer - delta_time,
            )
            if self.skin_feedback_timer == 0:
                self.skin_feedback = ""
        if self.achievement_notice is not None:
            self.achievement_notice_timer -= delta_time
            if self.achievement_notice_timer <= 0:
                self._show_next_achievement_notice()

    def _update(self, delta_time: float) -> None:
        self._update_powerup_timers(delta_time)
        difficulty_multiplier = min(1.0 + self.score * 0.015, 1.3)
        world_delta = delta_time * difficulty_multiplier
        if PowerUpType.SLOW_MOTION.value in self.active_effects:
            world_delta *= settings.POWERUP_SLOW_FACTOR

        self.bird.update(delta_time)
        self.powerup_spawn_timer = max(
            0.0,
            self.powerup_spawn_timer - delta_time,
        )
        self.spawn_timer += world_delta
        if self.spawn_timer >= settings.PIPE_SPAWN_INTERVAL:
            self.spawn_timer -= settings.PIPE_SPAWN_INTERVAL
            pipe = PipePair(settings.WINDOW_WIDTH)
            self.pipes.append(pipe)
            self._spawn_pipe_collectible(pipe)

        for pipe in self.pipes:
            pipe.update(world_delta)
            if not pipe.passed and pipe.x + settings.PIPE_WIDTH < self.bird.rect.left:
                pipe.passed = True
                multiplier = (
                    2
                    if PowerUpType.DOUBLE_SCORE.value in self.active_effects
                    else 1
                )
                self.score += multiplier
                self.audio.play("score")
                self.run_pipes_passed += 1
                self.particles.burst(
                    (pipe.x + settings.PIPE_WIDTH, self.bird.y),
                    18,
                    colors=(settings.CYAN, settings.MAGENTA, settings.PURPLE),
                    speed=(35.0, 125.0),
                    lifetime=(0.2, 0.55),
                    size=(2, 4),
                )
                self.hud.trigger_score_flash()
        for coin in self.coins:
            coin.update(world_delta)
            if PowerUpType.MAGNET.value in self.active_effects:
                coin.attract_to(
                    (self.bird.x, self.bird.y),
                    world_delta,
                )
            if self.bird.rect.colliderect(coin.rect) and coin.collect():
                self.run_coins += 1
                self.audio.play("coin")
                self.particles.burst(
                    (coin.x, coin.y),
                    16,
                    colors=(settings.CYAN, settings.MAGENTA, (255, 220, 100)),
                    speed=(35.0, 115.0),
                    lifetime=(0.2, 0.55),
                    size=(2, 4),
                )
                self.hud.trigger_score_flash()

        for powerup in self.powerups:
            powerup.update(world_delta)
            can_collect = (
                powerup.type.value not in self.active_effects
                and not (
                    powerup.type == PowerUpType.SHIELD and self.shield_active
                )
            )
            if can_collect and self.bird.rect.colliderect(powerup.rect):
                if powerup.collect():
                    self._activate_powerup(powerup)

        self.coins = [
            coin for coin in self.coins
            if not coin.collected and coin.x + settings.COIN_RADIUS > 0
        ]
        self.powerups = [
            item for item in self.powerups
            if not item.collected and item.x + settings.POWERUP_RADIUS > 0
        ]
        self.pipes = [pipe for pipe in self.pipes if not pipe.is_offscreen()]

        ground_top = settings.WINDOW_HEIGHT - settings.GROUND_HEIGHT
        hit_obstacle = any(
            pipe.collides_with(self.bird.rect) for pipe in self.pipes
        )
        hit_boundary = self.bird.rect.top < 0 or self.bird.rect.bottom >= ground_top
        if hit_obstacle or hit_boundary:
            if self.shield_grace_timer > 0:
                return
            if self.shield_active:
                self.shield_active = False
                self.shield_grace_timer = 0.55
                self.audio.play("collision")
                self.particles.burst(
                    self.bird.rect.center,
                    32,
                    colors=(settings.CYAN, (190, 250, 255), settings.PURPLE),
                    speed=(55.0, 195.0),
                    lifetime=(0.25, 0.7),
                    size=(2, 5),
                )
                self.hud.trigger_score_flash()
                return
            self._end_game()

    def _spawn_pipe_collectible(self, pipe: PipePair) -> None:
        safe_offset = random.randint(-22, 22)
        item_x = pipe.x + settings.PIPE_WIDTH + 44
        item_y = pipe.gap_center + safe_offset
        available_types = [
            powerup_type
            for powerup_type in PowerUpType
            if (
                powerup_type != PowerUpType.SHIELD
                or not self.shield_active
            )
            and powerup_type.value not in self.active_effects
        ]
        if (
            self.powerup_spawn_timer == 0
            and not self.powerups
            and available_types
            and random.random() < 0.28
        ):
            self.powerups.append(
                PowerUp(item_x, item_y, random.choice(available_types))
            )
            self.powerup_spawn_timer = random.uniform(8.0, 12.0)
            return
        if random.random() < settings.COIN_SPAWN_CHANCE:
            self.coins.append(Coin(item_x, item_y))

    def _update_powerup_timers(self, delta_time: float) -> None:
        expired: list[str] = []
        for effect, remaining in self.active_effects.items():
            remaining -= delta_time
            if remaining <= 0:
                expired.append(effect)
            else:
                self.active_effects[effect] = remaining
        for effect in expired:
            del self.active_effects[effect]
        self.shield_grace_timer = max(
            0.0,
            self.shield_grace_timer - delta_time,
        )

    def _activate_powerup(self, powerup: PowerUp) -> None:
        powerup_type = powerup.type.value
        self.audio.play("powerup")
        if powerup.type == PowerUpType.SHIELD:
            self.shield_active = True
        else:
            self.active_effects[powerup_type] = POWERUP_DURATIONS[powerup_type]
        self.particles.burst(
            (powerup.x, powerup.y),
            22,
            colors=(settings.CYAN, settings.MAGENTA, settings.PURPLE),
            speed=(35.0, 145.0),
            lifetime=(0.25, 0.7),
            size=(2, 5),
        )

    def _draw_powerup_effects(self) -> None:
        center = self.bird.rect.center
        if self.shield_active:
            pulse = 3 + round(2 * abs(pygame.time.get_ticks() % 600 - 300) / 300)
            pygame.draw.circle(
                self.screen,
                (*settings.CYAN, 100),
                center,
                settings.BIRD_WIDTH // 2 + 11 + pulse,
                2,
            )
            pygame.draw.circle(
                self.screen,
                settings.CYAN,
                center,
                settings.BIRD_WIDTH // 2 + 8,
                1,
            )
        if PowerUpType.MAGNET.value in self.active_effects:
            pygame.draw.circle(
                self.screen,
                settings.MAGENTA,
                center,
                round(settings.MAGNET_RADIUS),
                1,
            )

    def _finish_run(self) -> bool:
        if self.run_finalized:
            return True

        new_balance = self.total_coins + self.run_coins
        new_best = max(self.best_score, self.score)
        updated = self.save_data.copy()
        updated["total_coins"] = new_balance
        updated["best_score"] = new_best
        updated["total_coins_collected"] = (
            self.total_coins_collected + self.run_coins
        )
        updated["total_pipes_passed"] = (
            self.total_pipes_passed + self.run_pipes_passed
        )
        updated, newly_unlocked = self.achievement_system.evaluate(updated)
        if updated == self.save_data:
            self.run_finalized = True
            return True
        if not self._write_save_data(updated):
            self._set_skin_feedback("PROGRESS NOT SAVED")
            return False
        self.run_finalized = True
        self._queue_achievement_notifications(newly_unlocked)
        return True

    def _end_game(self) -> None:
        if self.state == GameState.GAME_OVER:
            return
        self.particles.burst(
            self.bird.rect.center,
            48,
            colors=(settings.CYAN, settings.MAGENTA, settings.PURPLE),
            speed=(65.0, 230.0),
            lifetime=(0.35, 0.9),
            size=(2, 6),
        )
        self.audio.play("collision")
        self._finish_run()
        self._change_state(GameState.GAME_OVER)

    def _draw(self) -> None:
        self.background.draw(self.screen)
        if PowerUpType.SLOW_MOTION.value in self.active_effects:
            self.screen.blit(self._slow_overlay, (0, 0))
        for pipe in self.pipes:
            pipe.draw(self.screen)
        for coin in self.coins:
            coin.draw(self.screen)
        for powerup in self.powerups:
            powerup.draw(self.screen, self.small_font)
        self._draw_ground()
        self.particles.draw(self.screen)
        self.bird.draw(self.screen)
        self._draw_powerup_effects()

        if self.state == GameState.PLAYING:
            self.hud.draw(
                self.screen,
                self.score,
                self.best_score,
                run_coins=self.run_coins,
                total_coins=self.total_coins,
                active_effects=self.active_effects,
                shield_active=self.shield_active,
            )
        else:
            mouse_position = self._display_to_logical(pygame.mouse.get_pos())
            self.menu.draw(
                self.screen,
                self.state,
                self.score,
                self.best_score,
                mouse_position,
                run_coins=self.run_coins,
                player_data=self.save_data,
                selected_skin=self.selected_skin,
                selected_world=self.selected_world,
                feedback=self.skin_feedback,
            )
        if self.show_fps:
            fps_text = self.small_font.render(
                f"FPS {self.clock.get_fps():.0f}",
                True,
                settings.CYAN,
            )
            self.screen.blit(
                fps_text,
                fps_text.get_rect(
                    bottomright=(settings.WINDOW_WIDTH - 10, settings.WINDOW_HEIGHT - 8)
                ),
            )
        if self.achievement_notice is not None:
            self._draw_achievement_notice()
        if self.transition_alpha > 0:
            self._transition_surface.fill(
                (0, 0, 0, min(255, self.transition_alpha))
            )
            self.screen.blit(self._transition_surface, (0, 0))
        self._present()

    def _draw_achievement_notice(self) -> None:
        if self.achievement_notice is None:
            return
        panel = pygame.Rect(20, settings.WINDOW_HEIGHT - 66, settings.WINDOW_WIDTH - 40, 50)
        pygame.draw.rect(self.screen, (12, 15, 42), panel, border_radius=10)
        pygame.draw.rect(self.screen, settings.CYAN, panel, 1, border_radius=10)
        title = self.small_font.render(
            f"ACHIEVEMENT UNLOCKED: {self.achievement_notice.title}",
            True,
            settings.CYAN,
        )
        reward = self.small_font.render(
            f"+{self.achievement_notice.reward} COINS",
            True,
            (255, 215, 65),
        )
        self.screen.blit(title, title.get_rect(center=(panel.centerx, panel.top + 16)))
        self.screen.blit(
            reward,
            reward.get_rect(center=(panel.centerx, panel.top + 36)),
        )

    def _draw_ground(self) -> None:
        ground_y = settings.WINDOW_HEIGHT - settings.GROUND_HEIGHT
        pygame.draw.rect(
            self.screen,
            settings.GROUND_COLOR,
            (0, ground_y, settings.WINDOW_WIDTH, settings.GROUND_HEIGHT),
        )
        pygame.draw.line(
            self.screen,
            settings.CYAN,
            (0, ground_y),
            (settings.WINDOW_WIDTH, ground_y),
            2,
        )
        pygame.draw.line(
            self.screen,
            (56, 22, 94),
            (0, ground_y + 5),
            (settings.WINDOW_WIDTH, ground_y + 5),
            2,
        )
        for x in range(-20, settings.WINDOW_WIDTH + 30, 40):
            pygame.draw.line(
                self.screen,
                (30, 28, 67),
                (x, ground_y + 12),
                (x - 24, settings.WINDOW_HEIGHT),
                1,
            )
        for y in range(ground_y + 24, settings.WINDOW_HEIGHT, 22):
            pygame.draw.line(
                self.screen,
                (25, 24, 58),
                (0, y),
                (settings.WINDOW_WIDTH, y),
                1,
            )

    @staticmethod
    def _make_font(size: int, bold: bool = False) -> pygame.font.Font:
        font_path = pygame.font.match_font("bahnschrift", bold=bold)
        if font_path is None:
            font_path = pygame.font.match_font("consolas", bold=bold)
        return pygame.font.Font(font_path, size)