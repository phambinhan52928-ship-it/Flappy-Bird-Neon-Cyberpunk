"""Collectible power-up capsules."""

from __future__ import annotations

from enum import Enum
import math

import pygame

import settings


class PowerUpType(str, Enum):
    SHIELD = "shield"
    MAGNET = "magnet"
    SLOW_MOTION = "slow_motion"
    DOUBLE_SCORE = "double_score"


POWERUP_DURATIONS = {
    PowerUpType.MAGNET.value: 7.0,
    PowerUpType.SLOW_MOTION.value: 5.0,
    PowerUpType.DOUBLE_SCORE.value: 8.0,
}

POWERUP_LABELS = {
    PowerUpType.SHIELD.value: "S",
    PowerUpType.MAGNET.value: "M",
    PowerUpType.SLOW_MOTION.value: "T",
    PowerUpType.DOUBLE_SCORE.value: "2X",
}

POWERUP_COLORS = {
    PowerUpType.SHIELD.value: settings.CYAN,
    PowerUpType.MAGNET.value: settings.MAGENTA,
    PowerUpType.SLOW_MOTION.value: settings.PURPLE,
    PowerUpType.DOUBLE_SCORE.value: (255, 190, 65),
}


class PowerUp:
    def __init__(self, x: float, y: float, powerup_type: PowerUpType | str) -> None:
        self.x = float(x)
        self.y = float(y)
        self.type = PowerUpType(powerup_type)
        self.phase = 0.0
        self.collected = False

    @property
    def rect(self) -> pygame.Rect:
        radius = settings.POWERUP_RADIUS
        return pygame.Rect(
            round(self.x - radius),
            round(self.y - radius),
            radius * 2,
            radius * 2,
        )

    def update(self, delta_time: float, world_speed: float = settings.PIPE_SPEED) -> None:
        self.x -= world_speed * delta_time
        self.phase += delta_time * 4.0

    def collect(self) -> bool:
        if self.collected:
            return False
        self.collected = True
        return True

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        name = self.type.value
        color = POWERUP_COLORS[name]
        radius = settings.POWERUP_RADIUS + round(math.sin(self.phase) * 1.5)
        center = (round(self.x), round(self.y))
        glow = pygame.Surface((54, 54), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*color, 24), (27, 27), 25)
        pygame.draw.circle(glow, (*color, 50), (27, 27), 20)
        surface.blit(glow, (center[0] - 27, center[1] - 27))

        pygame.draw.circle(surface, (13, 16, 43), center, radius)
        pygame.draw.circle(surface, color, center, radius, 2)
        pygame.draw.circle(surface, (*color,), center, radius - 5, 1)
        label = font.render(POWERUP_LABELS[name], True, color)
        surface.blit(label, label.get_rect(center=center))