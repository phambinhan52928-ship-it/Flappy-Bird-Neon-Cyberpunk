"""Achievement progress, unlocks, and one-time rewards."""

from copy import deepcopy
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Achievement:
    id: str
    title: str
    description: str
    metric: str
    target: int
    reward: int


ACHIEVEMENTS = (
    Achievement("first_flight", "First Flight", "Start your first flight.", "total_games", 1, 10),
    Achievement("score_10", "Score 10", "Reach a best score of 10.", "best_score", 10, 15),
    Achievement("score_50", "Score 50", "Reach a best score of 50.", "best_score", 50, 50),
    Achievement("collector", "Collector", "Collect 50 coins in total.", "total_coins_collected", 50, 25),
    Achievement("survivor", "Survivor", "Pass 100 pipes in total.", "total_pipes_passed", 100, 40),
    Achievement("rich_bird", "Rich Bird", "Have 100 coins in your wallet.", "total_coins", 100, 30),
)


class AchievementSystem:
    def evaluate(
        self, data: dict[str, Any]
    ) -> tuple[dict[str, Any], list[Achievement]]:
        updated = deepcopy(data)
        raw_progress = updated.get("achievements", {})
        progress = raw_progress if isinstance(raw_progress, dict) else {}
        states: dict[str, dict[str, Any]] = {}
        newly_unlocked: list[Achievement] = []

        for achievement in ACHIEVEMENTS:
            previous = progress.get(achievement.id, {})
            if not isinstance(previous, dict):
                previous = {}
            try:
                previous_progress = max(0, int(previous.get("progress", 0)))
            except (TypeError, ValueError, OverflowError):
                previous_progress = 0

            try:
                measured = max(0, int(updated.get(achievement.metric, 0)))
            except (TypeError, ValueError, OverflowError):
                measured = 0
            current_progress = min(
                achievement.target,
                max(previous_progress, measured),
            )
            was_unlocked = bool(previous.get("unlocked", False))
            claimed = bool(previous.get("claimed", False))
            unlocked = was_unlocked or current_progress >= achievement.target

            if unlocked and not claimed:
                newly_unlocked.append(achievement)
                updated["total_coins"] = max(
                    0,
                    int(updated.get("total_coins", 0)),
                ) + achievement.reward
                claimed = True

            states[achievement.id] = {
                "progress": current_progress,
                "unlocked": unlocked,
                "claimed": claimed,
            }

        updated["achievements"] = states
        return updated, newly_unlocked

    @staticmethod
    def count_unlocked(data: dict[str, Any]) -> int:
        progress = data.get("achievements", {})
        if not isinstance(progress, dict):
            return 0
        return sum(
            1
            for achievement in ACHIEVEMENTS
            if isinstance(progress.get(achievement.id), dict)
            and bool(progress[achievement.id].get("unlocked", False))
        )
