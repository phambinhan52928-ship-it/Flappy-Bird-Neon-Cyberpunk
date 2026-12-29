"""Reusable mouse button for the simple game menus."""

from __future__ import annotations

import pygame

import settings


class Button:
    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        action: str,
        font: pygame.font.Font,
    ) -> None:
        self.rect = rect
        self.label = label
        self.action = action
        self.font = font
        self.pressed = False
        self.click_feedback_until = 0
        self._glow_surface = pygame.Surface(
            (rect.width + 20, rect.height + 20),
            pygame.SRCALPHA,
        )

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pressed = self.rect.collidepoint(event.pos)
            if self.pressed:
                return "pressed"
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = False
            if was_pressed and self.rect.collidepoint(event.pos):
                self.click_feedback_until = pygame.time.get_ticks() + 180
                return self.action
        return None

    def draw(self, surface: pygame.Surface, mouse_position: tuple[int, int]) -> None:
        hovered = self.rect.collidepoint(mouse_position)
        feedback = pygame.time.get_ticks() < self.click_feedback_until
        accent = settings.MAGENTA if feedback else settings.CYAN
        glow_surface = self._glow_surface
        glow_surface.fill((0, 0, 0, 0))
        glow_rect = self.rect.move(10 - self.rect.x, 10 - self.rect.y)
        glow_alpha = 42 if hovered or feedback else 15
        pygame.draw.rect(
            glow_surface,
            (*accent, glow_alpha),
            glow_rect.inflate(10, 10),
            6,
            border_radius=12,
        )
        surface.blit(glow_surface, (self.rect.x - 10, self.rect.y - 10))

        button_rect = self.rect.move(0, 2 if self.pressed else 0)
        fill = (23, 35, 67) if hovered else settings.PANEL_COLOR
        pygame.draw.rect(surface, fill, button_rect, border_radius=8)
        pygame.draw.rect(surface, accent, button_rect, 2, border_radius=8)
        pygame.draw.line(
            surface,
            (*accent,),
            (button_rect.left + 15, button_rect.top + 6),
            (button_rect.right - 15, button_rect.top + 6),
            1,
        )
        text = self.font.render(self.label.upper(), True, settings.TEXT_COLOR)
        max_text_width = button_rect.width - 16
        if text.get_width() > max_text_width:
            scaled_height = max(
                1,
                round(text.get_height() * max_text_width / text.get_width()),
            )
            text = pygame.transform.smoothscale(
                text,
                (max_text_width, scaled_height),
            )
        surface.blit(text, text.get_rect(center=button_rect.center))