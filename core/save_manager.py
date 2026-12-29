"""Defensive JSON save manager for player progress and settings."""

import json
import logging
import math
import os
import shutil
import tempfile
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any


LOGGER = logging.getLogger(__name__)
DEFAULT_DATA: dict[str, Any] = {
    "version": 2,
    "best_score": 0,
    "total_coins": 0,
    "total_games": 0,
    "total_pipes_passed": 0,
    "total_coins_collected": 0,
    "owned_skins": ["default"],
    "selected_skin": "default",
    "unlocked_worlds": ["neon_city"],
    "selected_world": "neon_city",
    "achievements": {},
    "settings": {
        "show_fps": False,
        "audio_enabled": True,
        "audio_volume": 0.6,
    },
}


def normalize_loaded_data(loaded: dict[str, Any], source_name: str) -> dict[str, Any]:
    """Normalize a loaded JSON object to the current save schema."""
    data = deepcopy(DEFAULT_DATA)
    data.update(loaded)
    if "best_score" not in loaded:
        for legacy_key in ("high_score", "highscore", "record"):
            if legacy_key in loaded:
                data["best_score"] = loaded[legacy_key]
                break
    if "total_coins" not in loaded and "coins" in loaded:
        data["total_coins"] = loaded["coins"]
    if "unlocked_worlds" not in loaded:
        legacy_worlds = loaded.get("worlds")
        if isinstance(legacy_worlds, list):
            data["unlocked_worlds"] = legacy_worlds
    if "achievements" not in loaded and isinstance(
        loaded.get("achievement_progress"), dict
    ):
        data["achievements"] = loaded["achievement_progress"]

    try:
        data["best_score"] = max(0, int(data["best_score"]))
    except (TypeError, ValueError, OverflowError):
        LOGGER.warning("Invalid best score in %s; using zero", source_name)
        data["best_score"] = 0
    try:
        data["total_coins"] = max(0, int(data["total_coins"]))
    except (TypeError, ValueError, OverflowError):
        LOGGER.warning("Invalid coin balance in %s; using zero", source_name)
        data["total_coins"] = 0

    for field in ("total_games", "total_pipes_passed", "total_coins_collected"):
        try:
            data[field] = max(0, int(data[field]))
        except (TypeError, ValueError, OverflowError):
            LOGGER.warning("Invalid %s in %s; using zero", field, source_name)
            data[field] = 0

    owned_skins = data.get("owned_skins")
    if not isinstance(owned_skins, list):
        LOGGER.warning("Invalid owned skins in %s; using defaults", source_name)
        owned_skins = ["default"]
    data["owned_skins"] = list(dict.fromkeys(
        skin for skin in owned_skins if isinstance(skin, str)
    ))
    if "default" not in data["owned_skins"]:
        data["owned_skins"].insert(0, "default")
    if data.get("selected_skin") not in data["owned_skins"]:
        data["selected_skin"] = "default"

    unlocked_worlds = data.get("unlocked_worlds")
    if not isinstance(unlocked_worlds, list):
        LOGGER.warning("Invalid unlocked worlds in %s; using defaults", source_name)
        unlocked_worlds = ["neon_city"]
    data["unlocked_worlds"] = list(dict.fromkeys(
        world for world in unlocked_worlds if isinstance(world, str)
    ))
    if "neon_city" not in data["unlocked_worlds"]:
        data["unlocked_worlds"].insert(0, "neon_city")
    if data.get("selected_world") not in data["unlocked_worlds"]:
        data["selected_world"] = "neon_city"

    if not isinstance(data.get("achievements"), dict):
        LOGGER.warning("Invalid achievements in %s; using defaults", source_name)
        data["achievements"] = {}
    if not isinstance(data.get("settings"), dict):
        LOGGER.warning("Invalid settings in %s; using defaults", source_name)
        data["settings"] = deepcopy(DEFAULT_DATA["settings"])
    else:
        normalized_settings = deepcopy(DEFAULT_DATA["settings"])
        normalized_settings.update(data["settings"])
        normalized_settings["show_fps"] = (
            normalized_settings["show_fps"]
            if isinstance(normalized_settings["show_fps"], bool)
            else DEFAULT_DATA["settings"]["show_fps"]
        )
        normalized_settings["audio_enabled"] = (
            normalized_settings["audio_enabled"]
            if isinstance(normalized_settings["audio_enabled"], bool)
            else DEFAULT_DATA["settings"]["audio_enabled"]
        )
        try:
            audio_volume = float(normalized_settings["audio_volume"])
        except (TypeError, ValueError, OverflowError):
            audio_volume = DEFAULT_DATA["settings"]["audio_volume"]
        if not math.isfinite(audio_volume):
            audio_volume = DEFAULT_DATA["settings"]["audio_volume"]
        normalized_settings["audio_volume"] = max(
            0.0,
            min(1.0, audio_volume),
        )
        data["settings"] = normalized_settings
    data["version"] = 2
    return data


def prepare_save_payload(
    data: dict[str, Any],
    existing: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Merge and validate a save payload."""
    payload = deepcopy(DEFAULT_DATA)
    payload.update(existing or {})
    payload.update(data)
    payload["version"] = 2
    try:
        payload["best_score"] = max(0, int(payload.get("best_score", 0)))
        payload["total_coins"] = max(0, int(payload.get("total_coins", 0)))
        for field in ("total_games", "total_pipes_passed", "total_coins_collected"):
            payload[field] = max(0, int(payload.get(field, 0)))
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("save counters must be non-negative integers") from error

    if not isinstance(payload.get("owned_skins"), list):
        raise ValueError("owned_skins must be a list")
    if not isinstance(payload.get("unlocked_worlds"), list):
        raise ValueError("unlocked_worlds must be a list")
    if not isinstance(payload.get("achievements"), dict):
        raise ValueError("achievements must be an object")
    if not isinstance(payload.get("settings"), dict):
        raise ValueError("settings must be an object")
    return payload


class SaveManager:
    """Loads and saves game data without discarding unknown existing fields."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            defaults = deepcopy(DEFAULT_DATA)
            self.save(defaults)
            return defaults

        try:
            with self.path.open("r", encoding="utf-8") as save_file:
                loaded = json.load(save_file)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            LOGGER.warning("Could not read save file %s: %s", self.path, error)
            return deepcopy(DEFAULT_DATA)

        if not isinstance(loaded, dict):
            LOGGER.warning("Save file %s must contain a JSON object", self.path)
            return deepcopy(DEFAULT_DATA)

        return normalize_loaded_data(loaded, str(self.path))

    def save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existing: dict[str, Any] = {}
        if self.path.exists():
            try:
                with self.path.open("r", encoding="utf-8") as save_file:
                    loaded = json.load(save_file)
                if isinstance(loaded, dict):
                    existing = loaded
                else:
                    self._preserve_unreadable_file()
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                self._preserve_unreadable_file()

        payload = prepare_save_payload(data, existing)
        self._atomic_write(payload)

    def reset(self) -> dict[str, Any]:
        """Back up the current save and replace it with a fresh schema."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = self.path.with_name(
                f"{self.path.name}.reset-{timestamp}.bak"
            )
            shutil.copy2(self.path, backup)
            LOGGER.info("Backed up player save before reset: %s", backup)
        defaults = deepcopy(DEFAULT_DATA)
        self._atomic_write(defaults)
        return defaults

    def _atomic_write(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as save_file:
                temporary_path = save_file.name
                json.dump(payload, save_file, indent=2)
                save_file.write("\n")
            os.replace(temporary_path, self.path)
        finally:
            if temporary_path and os.path.exists(temporary_path):
                os.unlink(temporary_path)

    def _preserve_unreadable_file(self) -> None:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup_path = self.path.with_name(
            f"{self.path.name}.corrupt-{timestamp}.bak"
        )
        shutil.copy2(self.path, backup_path)
        LOGGER.warning("Preserved unreadable save file at %s", backup_path)