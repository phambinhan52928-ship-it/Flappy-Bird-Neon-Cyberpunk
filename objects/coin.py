"""Collectible neon coins with one-shot collection and magnet movement."""

from __future__ import annotations

import math
import random

import pygame

import settings


class Coin:
    def __init__(self, x: float, y: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.phase = random.uniform(0.0, math.tau)
        self.collected = False
        self.magnetized = False

    @property
    def rect(self) -> pygame.Rect:
        radius = settings.COIN_RADIUS
        return pygame.Rect(
            round(self.x - radius),
            round(self.y - radius),
            radius * 2,
            radius * 2,
        )

    def update(self, delta_time: float, world_speed: float = settings.PIPE_SPEED) -> None:
        self.x -= world_speed * delta_time
        self.phase += delta_time * 5.0

    def attract_to(
        self,
        target: tuple[float, float],
        delta_time: float,
        radius: float = settings.MAGNET_RADIUS,
        speed: float = settings.MAGNET_SPEED,
    ) -> None:
        dx = target[0] - self.x
        dy = target[1] - self.y
        distance = math.hypot(dx, dy)
        self.magnetized = distance <= radius
        if self.magnetized and distance > 0:
            movement = min(distance, speed * delta_time)
            self.x += dx / distance * movement
            self.y += dy / distance * movement

    def collect(self) -> bool:
        if self.collected:
            return False
        self.collected = True
        return True

    def draw(self, surface: pygame.Surface) -> None:
        radius_x = max(3, round(settings.COIN_RADIUS * abs(math.cos(self.phase))))
        radius_y = settings.COIN_RADIUS
        center = (round(self.x), round(self.y))
        glow = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*settings.CYAN, 24), (20, 20), 18)
        pygame.draw.circle(glow, (*settings.MAGENTA, 24), (20, 20), 14)
        surface.blit(glow, (center[0] - 20, center[1] - 20))
        pygame.draw.ellipse(
            surface,
            settings.CYAN if self.magnetized else settings.MAGENTA,
            (center[0] - radius_x - 2, center[1] - radius_y - 2, radius_x * 2 + 4, radius_y * 2 + 4),
            2,
        )
        pygame.draw.ellipse(
            surface,
            (255, 220, 100),
            (center[0] - radius_x, center[1] - radius_y, radius_x * 2, radius_y * 2),
        )
        pygame.draw.line(
            surface,
            (255, 255, 225),
            (center[0], center[1] - radius_y + 4),
            (center[0], center[1] + radius_y - 4),
            2,
        )