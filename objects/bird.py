"""Player bird with unchanged physics and a procedural neon appearance."""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

import settings


@dataclass(frozen=True)
class SkinStyle:
    display_name: str
    price: int
    body: tuple[int, int, int]
    wing: tuple[int, int, int]
    accent: tuple[int, int, int]
    trail: tuple[int, int, int]
    galaxy: bool = False


SKINS = {
    "default": SkinStyle(
        "Default Bird",
        0,
        (255, 215, 65),
        (255, 153, 48),
        (255, 94, 65),
        (255, 201, 60),
    ),
    "cyber": SkinStyle(
        "Cyber Bird",
        30,
        (0, 226, 238),
        (130, 62, 227),
        (255, 0, 229),
        settings.CYAN,
    ),
    "fire": SkinStyle(
        "Fire Bird",
        45,
        (255, 91, 38),
        (227, 41, 54),
        (255, 188, 63),
        (255, 87, 42),
    ),
    "galaxy": SkinStyle(
        "Galaxy Bird",
        70,
        (136, 73, 235),
        (56, 35, 122),
        (0, 245, 255),
        settings.PURPLE,
        galaxy=True,
    ),
}


class Bird:
    def __init__(self, skin_id: str = "default") -> None:
        self.x = float(settings.BIRD_X)
        self.y = settings.WINDOW_HEIGHT * 0.45
        self.velocity_y = 0.0
        self.rect = pygame.Rect(0, 0, settings.BIRD_WIDTH, settings.BIRD_HEIGHT)
        self.animation_time = 0.0
        self.wing_pulse = 0.0
        self.skin_id = "default"
        self.set_skin(skin_id)
        self._sync_rect()

    @property
    def trail_color(self) -> tuple[int, int, int]:
        return SKINS[self.skin_id].trail

    def set_skin(self, skin_id: str) -> None:
        if skin_id not in SKINS:
            raise ValueError(f"Unknown bird skin: {skin_id}")
        self.skin_id = skin_id

    def flap(self) -> None:
        self.velocity_y = settings.FLAP_VELOCITY
        self.wing_pulse = 1.0

    def update(self, delta_time: float) -> None:
        self.velocity_y += settings.GRAVITY * delta_time
        self.y += self.velocity_y * delta_time
        self.animation_time += delta_time
        self.wing_pulse = max(0.0, self.wing_pulse - delta_time * 4.0)
        self._sync_rect()

    def draw(
        self,
        surface: pygame.Surface,
        center_override: tuple[int, int] | None = None,
    ) -> None:
        sprite = pygame.Surface((84, 72), pygame.SRCALPHA)
        style = SKINS[self.skin_id]
        center = (42, 36)
        for radius, color, alpha in (
            (30, style.wing, 15),
            (25, style.trail, 25),
            (19, style.trail, 28),
        ):
            pygame.draw.circle(sprite, (*color, alpha), center, radius)

        body = pygame.Rect(20, 21, 43, 30)
        shadow = tuple(channel // 3 for channel in style.body)
        highlight = tuple(min(255, channel + 65) for channel in style.body)
        pygame.draw.ellipse(sprite, shadow, body.inflate(4, 4))
        pygame.draw.ellipse(sprite, style.body, body)
        pygame.draw.ellipse(sprite, highlight, body.inflate(-8, -8))
        pygame.draw.arc(
            sprite,
            style.accent,
            body.inflate(6, 6),
            math.pi * 0.12,
            math.pi * 0.88,
            2,
        )

        wing_lift = math.sin(self.animation_time * 15.0) * 5.0 + self.wing_pulse * 8.0
        wing = [
            (31, 37),
            (17, round(34 - wing_lift)),
            (24, round(47 - wing_lift * 0.35)),
            (38, 45),
        ]
        pygame.draw.polygon(sprite, style.wing, wing)
        pygame.draw.lines(sprite, style.accent, False, wing, 2)

        pygame.draw.circle(sprite, (255, 255, 255), (52, 30), 5)
        pygame.draw.circle(sprite, (8, 8, 23), (54, 30), 2)
        pygame.draw.polygon(
            sprite,
            style.accent,
            [
                (61, 38),
                (76, 43),
                (61, 47),
            ],
        )
        pygame.draw.line(sprite, (255, 255, 255), (27, 26), (39, 23), 2)
        if style.galaxy:
            for star_x, star_y in ((30, 30), (40, 43), (46, 26), (34, 49)):
                pygame.draw.circle(sprite, (255, 255, 255), (star_x, star_y), 1)

        angle = max(-20.0, min(30.0, -self.velocity_y * 0.035))
        rotated = pygame.transform.rotate(sprite, angle)
        center = center_override or self.rect.center
        surface.blit(rotated, rotated.get_rect(center=center))

    def _sync_rect(self) -> None:
        self.rect.center = (round(self.x), round(self.y))