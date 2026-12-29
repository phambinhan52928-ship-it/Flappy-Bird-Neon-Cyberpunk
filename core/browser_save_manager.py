"""Persistent browser save adapter using localStorage."""

import json
import logging
import platform
from copy import deepcopy
from datetime import datetime
from typing import Any

from core.save_manager import (
    DEFAULT_DATA,
    normalize_loaded_data,
    prepare_save_payload,
)


LOGGER = logging.getLogger(__name__)
SAVE_KEY = "flappy_bird_v2_save_v2"


class BrowserSaveManager:
    """SaveManager-compatible adapter backed by browser localStorage."""

    def __init__(self, key: str = SAVE_KEY) -> None:
        self.key = key
        self._storage = platform.window.localStorage

    def load(self) -> dict[str, Any]:
        raw = self._storage.getItem(self.key)
        if raw is None:
            defaults = deepcopy(DEFAULT_DATA)
            self.save(defaults)
            return defaults
        try:
            loaded = json.loads(str(raw))
        except (TypeError, json.JSONDecodeError) as error:
            LOGGER.warning("Could not read browser save: %s", error)
            self._preserve_unreadable(str(raw))
            return deepcopy(DEFAULT_DATA)
        if not isinstance(loaded, dict):
            LOGGER.warning("Browser save must contain a JSON object")
            self._preserve_unreadable(str(raw))
            return deepcopy(DEFAULT_DATA)
        return normalize_loaded_data(loaded, f"localStorage key {self.key}")

    def save(self, data: dict[str, Any]) -> None:
        existing: dict[str, Any] = {}
        raw = self._storage.getItem(self.key)
        if raw is not None:
            try:
                loaded = json.loads(str(raw))
                if isinstance(loaded, dict):
                    existing = loaded
                else:
                    self._preserve_unreadable(str(raw))
            except (TypeError, json.JSONDecodeError):
                self._preserve_unreadable(str(raw))
        payload = prepare_save_payload(data, existing)
        self._storage.setItem(self.key, json.dumps(payload, indent=2))

    def reset(self) -> dict[str, Any]:
        raw = self._storage.getItem(self.key)
        if raw is not None:
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup_key = f"{self.key}.reset-{timestamp}.bak"
            self._storage.setItem(backup_key, str(raw))
            LOGGER.info("Backed up browser save at key %s", backup_key)
        defaults = deepcopy(DEFAULT_DATA)
        self._storage.setItem(self.key, json.dumps(defaults, indent=2))
        return defaults

    def _preserve_unreadable(self, raw: str) -> None:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup_key = f"{self.key}.corrupt-{timestamp}.bak"
        self._storage.setItem(backup_key, raw)
        LOGGER.warning("Preserved unreadable browser save at key %s", backup_key)
