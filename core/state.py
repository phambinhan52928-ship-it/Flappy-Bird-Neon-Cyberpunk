"""Game states used to coordinate input and rendering."""

from enum import Enum, auto


class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    SHOP = auto()
    CHARACTER_SELECT = auto()
    WORLD_SELECT = auto()
    ACHIEVEMENTS = auto()
    STATISTICS = auto()
    SETTINGS = auto()
    RESET_CONFIRM = auto()