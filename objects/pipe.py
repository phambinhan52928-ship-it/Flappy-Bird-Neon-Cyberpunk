"""A pair of vertically separated pipes."""

from __future__ import annotations

import random

import pygame

import settings


class PipePair:
    def __init__(self, x: float, gap_center: int | None = None) -> None:
        self.x = float(x)
        playable_bottom = settings.WINDOW_HEIGHT - settings.GROUND_HEIGHT
        minimum_center = settings.PIPE_EDGE_PADDING + settings.PIPE_GAP // 2
        maximum_center = playable_bottom - settings.PIPE_EDGE_PADDING - settings.PIPE_GAP // 2
        self.gap_center = gap_center or random.randint(minimum_center, maximum_center)
        self.passed = False
        self._surface_cache: dict[int, pygame.Surface] = {}

    @property
    def top_rect(self) -> pygame.Rect:
        top_height = self.gap_center - settings.PIPE_GAP // 2
        return pygame.Rect(round(self.x), 0, settings.PIPE_WIDTH, top_height)

    @property
    def bottom_rect(self) -> pygame.Rect:
        bottom_y = self.gap_center + settings.PIPE_GAP // 2
        bottom_height = (
            settings.WINDOW_HEIGHT - settings.GROUND_HEIGHT - bottom_y
        )
        return pygame.Rect(round(self.x), bottom_y, settings.PIPE_WIDTH, bottom_height)

    def update(self, delta_time: float) -> None:
        self.x -= settings.PIPE_SPEED * delta_time

    def collides_with(self, rect: pygame.Rect) -> bool:
        return rect.colliderect(self.top_rect) or rect.colliderect(self.bottom_rect)

    def is_offscreen(self) -> bool:
        return self.x + settings.PIPE_WIDTH < 0

    def draw(self, surface: pygame.Surface) -> None:
        for rect in (self.top_rect, self.bottom_rect):
            pipe_surface = self._surface_cache.get(rect.height)
            if pipe_surface is None:
                pipe_surface = self._make_pipe_surface(rect.height)
                self._surface_cache[rect.height] = pipe_surface
            surface.blit(pipe_surface, (rect.x - 12, rect.y - 12))

    @staticmethod
    def _make_pipe_surface(height: int) -> pygame.Surface:
        pipe_surface = pygame.Surface(
            (settings.PIPE_WIDTH + 24, height + 24),
            pygame.SRCALPHA,
        )
        body = pygame.Rect(12, 12, settings.PIPE_WIDTH, height)
        pygame.draw.rect(
            pipe_surface,
            (*settings.CYAN, 18),
            body.inflate(14, 14),
            10,
            border_radius=8,
        )
        pygame.draw.rect(
            pipe_surface,
            (*settings.MAGENTA, 24),
            body.inflate(8, 8),
            4,
            border_radius=5,
        )
        pygame.draw.rect(pipe_surface, settings.PIPE_COLOR, body, border_radius=3)
        pygame.draw.rect(pipe_surface, settings.CYAN, body, 2, border_radius=3)
        inset = body.inflate(-10, 0)
        if inset.height > 28:
            pygame.draw.line(
                pipe_surface,
                (53, 78, 118),
                (inset.left, inset.top + 14),
                (inset.right, inset.top + 14),
                2,
            )
            pygame.draw.line(
                pipe_surface,
                (53, 78, 118),
                (inset.left, inset.bottom - 14),
                (inset.right, inset.bottom - 14),
                2,
            )
        return pipe_surface