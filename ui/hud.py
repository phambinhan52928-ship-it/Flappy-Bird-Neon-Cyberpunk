"""Gameplay score and high-score display."""

from __future__ import annotations

import pygame

import settings


class HUD:
    def __init__(self, font: pygame.font.Font, small_font: pygame.font.Font) -> None:
        self.font = font
        self.small_font = small_font
        self.score_flash = 0.0

    def update(self, delta_time: float) -> None:
        self.score_flash = max(0.0, self.score_flash - delta_time)

    def trigger_score_flash(self) -> None:
        self.score_flash = 0.4

    def draw(
        self,
        surface: pygame.Surface,
        score: int,
        best_score: int,
        run_coins: int = 0,
        total_coins: int = 0,
        active_effects: dict[str, float] | None = None,
        shield_active: bool = False,
    ) -> None:
        bank_text = self.small_font.render(f"BANK {total_coins}", True, settings.CYAN)
        run_text = self.small_font.render(f"RUN +{run_coins}", True, (255, 215, 65))
        surface.blit(bank_text, (12, 14))
        surface.blit(run_text, run_text.get_rect(topright=(settings.WINDOW_WIDTH - 12, 14)))

        panel = pygame.Rect(settings.WINDOW_WIDTH // 2 - 60, 16, 120, 74)
        pygame.draw.rect(surface, (10, 12, 34), panel, border_radius=14)
        pygame.draw.rect(surface, (*settings.CYAN, 150), panel, 1, border_radius=14)
        pygame.draw.line(
            surface,
            settings.MAGENTA,
            (panel.left + 18, panel.top + 2),
            (panel.right - 18, panel.top + 2),
            2,
        )
        score_color = settings.CYAN if self.score_flash > 0 else settings.TEXT_COLOR
        score_text = self.font.render(f"{score:03d}", True, score_color)
        surface.blit(
            score_text,
            score_text.get_rect(center=(settings.WINDOW_WIDTH // 2, 51)),
        )
        best_text = self.small_font.render(
            f"BEST {best_score:03d}", True, settings.MAGENTA
        )
        surface.blit(
            best_text,
            best_text.get_rect(center=(settings.WINDOW_WIDTH // 2, 76)),
        )
        statuses: list[tuple[str, tuple[int, int, int]]] = []
        if shield_active:
            statuses.append(("SHIELD", settings.CYAN))
        for effect, remaining in (active_effects or {}).items():
            label = {
                "magnet": "MAGNET",
                "slow_motion": "SLOW",
                "double_score": "2X SCORE",
            }.get(effect, effect.upper())
            color = settings.MAGENTA if effect == "slow_motion" else settings.CYAN
            statuses.append((f"{label} {remaining:.1f}s", color))
        if statuses:
            chip_gap = 8
            chip_height = 28
            rows: list[list[tuple[str, tuple[int, int, int]]]] = [[]]
            row_widths = [0]
            max_width = settings.WINDOW_WIDTH - 24
            for label, color in statuses:
                text_width = self.small_font.size(label)[0]
                chip_width = text_width + 20
                if (
                    rows[-1]
                    and row_widths[-1] + chip_gap + chip_width > max_width
                ):
                    rows.append([])
                    row_widths.append(0)
                if rows[-1]:
                    row_widths[-1] += chip_gap
                rows[-1].append((label, color))
                row_widths[-1] += chip_width

            for row_index, row in enumerate(rows):
                y = 101 + row_index * (chip_height + 5)
                x = (settings.WINDOW_WIDTH - row_widths[row_index]) // 2
                for label, color in row:
                    text = self.small_font.render(label, True, color)
                    chip = pygame.Rect(
                        x,
                        y,
                        text.get_width() + 20,
                        chip_height,
                    )
                    pygame.draw.rect(surface, (10, 12, 34), chip, border_radius=8)
                    pygame.draw.rect(surface, settings.PURPLE, chip, 1, border_radius=8)
                    surface.blit(text, text.get_rect(center=chip.center))
                    x = chip.right + chip_gap