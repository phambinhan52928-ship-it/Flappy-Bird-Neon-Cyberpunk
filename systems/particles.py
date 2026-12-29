"""Bounded neon particle effects for trails, scoring, and impacts."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

import settings


@dataclass
class Particle:
    x: float
    y: float
    velocity_x: float
    velocity_y: float
    color: tuple[int, int, int]
    size: int
    lifetime: float
    remaining: float


class ParticleSystem:
    MAX_PARTICLES = 420

    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.MAX_PARTICLES = 420
        self._burst_multiplier = 1.0
        self._surface = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )

    def burst(
        self,
        position: tuple[float, float],
        count: int,
        colors: tuple[tuple[int, int, int], ...] = (settings.CYAN, settings.MAGENTA),
        speed: tuple[float, float] = (50.0, 180.0),
        lifetime: tuple[float, float] = (0.25, 0.65),
        size: tuple[int, int] = (2, 5),
    ) -> None:
        adjusted_count = round(count * self._burst_multiplier)
        for _ in range(adjusted_count):
            angle = random.uniform(0.0, 6.283185307179586)
            velocity = random.uniform(*speed)
            life = random.uniform(*lifetime)
            self.particles.append(
                Particle(
                    position[0],
                    position[1],
                    velocity * pygame.math.Vector2(1, 0).rotate_rad(angle).x,
                    velocity * pygame.math.Vector2(1, 0).rotate_rad(angle).y,
                    random.choice(colors),
                    random.randint(*size),
                    life,
                    life,
                )
            )
        self._trim()

    def trail(
        self,
        position: tuple[float, float],
        color: tuple[int, int, int] | None = None,
    ) -> None:
        life = random.uniform(0.18, 0.34)
        self.particles.append(
            Particle(
                position[0],
                position[1],
                random.uniform(-65.0, -20.0),
                random.uniform(-28.0, 28.0),
                color
                or random.choice(
                    (settings.CYAN, settings.MAGENTA, settings.PURPLE)
                ),
                random.randint(2, 4),
                life,
                life,
            )
        )
        self._trim()

    def update(self, delta_time: float) -> None:
        alive: list[Particle] = []
        for particle in self.particles:
            particle.remaining -= delta_time
            if particle.remaining <= 0:
                continue
            particle.x += particle.velocity_x * delta_time
            particle.y += particle.velocity_y * delta_time
            particle.velocity_y += 35.0 * delta_time
            alive.append(particle)
        self.particles = alive

    def draw(self, surface: pygame.Surface) -> None:
        self._surface.fill((0, 0, 0, 0))
        for particle in self.particles:
            progress = particle.remaining / particle.lifetime
            alpha = max(0, min(220, round(progress * 220)))
            center = (round(particle.x), round(particle.y))
            pygame.draw.circle(
                self._surface,
                (*particle.color, alpha // 3),
                center,
                particle.size + 3,
            )
            pygame.draw.circle(
                self._surface,
                (*particle.color, alpha),
                center,
                particle.size,
            )
        surface.blit(self._surface, (0, 0))

    def clear(self) -> None:
        self.particles.clear()

    def set_quality(
        self,
        max_particles: int,
        burst_multiplier: float,
    ) -> None:
        self.MAX_PARTICLES = max(1, max_particles)
        self._burst_multiplier = max(0.1, min(1.0, burst_multiplier))
        self._trim()

    def _trim(self) -> None:
        overflow = len(self.particles) - self.MAX_PARTICLES
        if overflow > 0:
            del self.particles[:overflow]