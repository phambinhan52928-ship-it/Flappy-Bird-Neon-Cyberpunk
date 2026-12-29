"""Procedurally drawn night-city background with smooth parallax layers."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

import settings


@dataclass(frozen=True)
class WorldDefinition:
    id: str
    name: str
    description: str
    coin_price: int
    required_score: int
    sky_top: tuple[int, int, int]
    sky_bottom: tuple[int, int, int]
    accent: tuple[int, int, int]


WORLD_CATALOG = {
    "neon_city": WorldDefinition(
        "neon_city",
        "Neon City",
        "Cyan / violet city",
        0,
        0,
        (8, 8, 23),
        (27, 12, 57),
        settings.CYAN,
    ),
    "galaxy": WorldDefinition(
        "galaxy",
        "Galaxy",
        "Stars / nebula",
        75,
        20,
        (5, 4, 24),
        (36, 13, 78),
        settings.PURPLE,
    ),
    "ice_world": WorldDefinition(
        "ice_world",
        "Ice World",
        "Frozen blue peaks",
        150,
        50,
        (5, 20, 42),
        (17, 58, 91),
        (116, 225, 255),
    ),
}


class NeonBackground:
    def __init__(self, world_id: str = "neon_city") -> None:
        self.width = settings.WINDOW_WIDTH
        self.height = settings.WINDOW_HEIGHT
        self.ground_y = settings.WINDOW_HEIGHT - settings.GROUND_HEIGHT
        self.time = 0.0
        self.set_world(world_id)

    def set_world(self, world_id: str) -> None:
        if world_id not in WORLD_CATALOG:
            raise ValueError(f"Unknown world: {world_id}")
        self.world_id = world_id
        self.stars = self._make_stars()
        self.sky = self._make_sky()
        self.nebula = self._make_nebula()
        self.cloud_layer = pygame.Surface(
            (self.width, self.height),
            pygame.SRCALPHA,
        )
        if world_id == "neon_city":
            self.far_city = self._make_city(27, (27, 23, 64), (89, 61, 160))
            self.near_city = self._make_city(94, (15, 19, 48), (0, 165, 190))
            self.ice_hills = None
            self.planets = None
        else:
            self.far_city = None
            self.near_city = None
            self.ice_hills = (
                self._make_ice_hills()
                if world_id == "ice_world"
                else None
            )
            self.planets = (
                self._make_planets()
                if world_id == "galaxy"
                else None
            )
        self.snow = self._make_snow() if world_id == "ice_world" else []

    def update(self, delta_time: float) -> None:
        self.time += delta_time

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.sky, (0, 0))
        self._draw_stars(surface)
        self._draw_nebula(surface)
        if self.world_id == "neon_city":
            self._draw_clouds(surface)
            self._draw_layer(surface, self.far_city, self.time * 10.0)
            self._draw_layer(surface, self.near_city, self.time * 22.0)
        elif self.world_id == "galaxy":
            surface.blit(self.planets, (0, 0))
        else:
            self._draw_layer(surface, self.ice_hills, self.time * 5.0)
            self._draw_snow(surface)

    def _make_stars(self) -> list[tuple[int, int, int, float]]:
        rng = random.Random(1837)
        return [
            (
                rng.randrange(self.width),
                rng.randrange(25, int(self.ground_y * 0.63)),
                rng.choice((1, 1, 1, 2)),
                rng.random() * math.tau,
            )
            for _ in range(160 if self.world_id == "galaxy" else 75)
        ]

    def _make_sky(self) -> pygame.Surface:
        sky = pygame.Surface((self.width, self.height))
        world = WORLD_CATALOG[self.world_id]
        top = world.sky_top
        bottom = world.sky_bottom
        for y in range(self.height):
            amount = y / max(1, self.height - 1)
            color = tuple(round(a + (b - a) * amount) for a, b in zip(top, bottom))
            pygame.draw.line(sky, color, (0, y), (self.width, y))
        return sky

    def _make_nebula(self) -> pygame.Surface:
        glow = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        color = WORLD_CATALOG[self.world_id].accent
        if self.world_id == "ice_world":
            pygame.draw.ellipse(
                glow,
                (*color, 24),
                (-80, 65, self.width + 140, 80),
            )
            pygame.draw.ellipse(
                glow,
                (*settings.CYAN, 12),
                (70, 155, self.width, 170),
            )
            return glow
        pygame.draw.ellipse(
            glow,
            (*color, 28),
            (self.width * 0.42, 105, self.width * 0.82, 190),
        )
        pygame.draw.ellipse(
            glow,
            (*settings.CYAN, 14),
            (-self.width * 0.45, 205, self.width * 0.95, 130),
        )
        return glow

    def _make_planets(self) -> pygame.Surface:
        planets = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        pygame.draw.circle(planets, (85, 42, 150, 45), (372, 168), 76)
        pygame.draw.circle(planets, (136, 73, 203, 210), (372, 168), 55)
        pygame.draw.circle(planets, (204, 148, 255, 115), (356, 150), 38)
        pygame.draw.ellipse(
            planets,
            (*settings.CYAN, 150),
            (302, 151, 140, 40),
            2,
        )
        pygame.draw.circle(planets, (*settings.MAGENTA, 95), (86, 214), 25)
        pygame.draw.circle(planets, (98, 46, 147, 220), (86, 214), 20)
        return planets

    def _make_ice_hills(self) -> pygame.Surface:
        hills = pygame.Surface((self.width * 2, self.height), pygame.SRCALPHA)
        rng = random.Random(420)
        for layer_index, (base_color, snow_color, height_range) in enumerate(
            (
                ((20, 65, 103, 210), (80, 157, 190, 220), (95, 205)),
                ((12, 43, 76, 245), (127, 207, 232, 235), (60, 145)),
            )
        ):
            x = 0
            while x < hills.get_width():
                peak_width = rng.randint(85, 170)
                peak_height = rng.randint(*height_range)
                base_y = self.ground_y + layer_index * 22
                peak_x = x + peak_width // 2
                points = [
                    (x, base_y),
                    (peak_x, base_y - peak_height),
                    (x + peak_width, base_y),
                ]
                pygame.draw.polygon(hills, base_color, points)
                snow_points = [
                    (peak_x, base_y - peak_height),
                    (peak_x - 17, base_y - peak_height + 34),
                    (peak_x, base_y - peak_height + 24),
                    (peak_x + 20, base_y - peak_height + 39),
                ]
                pygame.draw.polygon(hills, snow_color, snow_points)
                x += peak_width - 8
        return hills

    def _make_snow(self) -> list[tuple[int, int, int, float]]:
        rng = random.Random(912)
        return [
            (
                rng.randrange(self.width),
                rng.randrange(max(1, self.ground_y)),
                rng.choice((1, 1, 2, 3)),
                rng.uniform(12.0, 42.0),
            )
            for _ in range(65)
        ]

    def _draw_snow(self, surface: pygame.Surface) -> None:
        for index, (x, initial_y, radius, speed) in enumerate(self.snow):
            y = round((initial_y + self.time * speed) % self.ground_y)
            drift = round(math.sin(self.time * 0.7 + index) * 7)
            pygame.draw.circle(
                surface,
                (165, 223, 255),
                ((x + drift) % self.width, y),
                radius,
            )

    def _make_city(
        self,
        seed: int,
        building_color: tuple[int, int, int],
        window_color: tuple[int, int, int],
    ) -> pygame.Surface:
        layer = pygame.Surface((self.width * 2, self.height), pygame.SRCALPHA)
        rng = random.Random(seed)
        x = 0
        while x < layer.get_width():
            width = rng.randint(38, 84)
            height = rng.randint(95, 250)
            top = self.ground_y - height
            rect = pygame.Rect(x, top, width, height)
            pygame.draw.rect(layer, (*building_color, 238), rect)
            pygame.draw.line(
                layer,
                (*window_color, 135),
                (rect.left, rect.top),
                (rect.right, rect.top),
                2,
            )
            for window_y in range(top + 13, self.ground_y - 10, 19):
                for window_x in range(x + 8, x + width - 5, 14):
                    if rng.random() < 0.63:
                        color = window_color if rng.random() < 0.78 else settings.MAGENTA
                        pygame.draw.rect(
                            layer,
                            (*color, rng.randint(110, 220)),
                            (window_x, window_y, 4, 8),
                        )
            x += width + rng.randint(4, 12)
        return layer

    def _draw_stars(self, surface: pygame.Surface) -> None:
        for x, y, radius, phase in self.stars:
            brightness = 0.55 + 0.45 * math.sin(self.time * 1.8 + phase)
            color = (
                round(85 + 120 * brightness),
                round(140 + 100 * brightness),
                255,
            )
            pygame.draw.circle(surface, color, (x, y), radius)

    def _draw_nebula(self, surface: pygame.Surface) -> None:
        self.nebula.set_alpha(round(175 + 55 * math.sin(self.time * 0.35)))
        surface.blit(self.nebula, (0, 0))

    def _draw_clouds(self, surface: pygame.Surface) -> None:
        self.cloud_layer.fill((0, 0, 0, 0))
        for index in range(4):
            x = (index * 157 - self.time * (7 + index * 2)) % (self.width + 140) - 70
            y = 95 + index * 59
            color = (*settings.PURPLE, 17)
            pygame.draw.ellipse(self.cloud_layer, color, (round(x), y, 105, 18))
            pygame.draw.ellipse(
                self.cloud_layer,
                color,
                (round(x + 20), y - 7, 48, 25),
            )
        surface.blit(self.cloud_layer, (0, 0))

    def _draw_layer(
        self, surface: pygame.Surface, layer: pygame.Surface, distance: float
    ) -> None:
        offset = round(distance) % layer.get_width()
        surface.blit(layer, (-offset, 0))
        surface.blit(layer, (layer.get_width() - offset, 0))
