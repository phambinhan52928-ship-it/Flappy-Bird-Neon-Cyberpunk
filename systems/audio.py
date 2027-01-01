"""Procedurally generated sound effects with safe mixer fallback."""

from __future__ import annotations

from array import array
from io import BytesIO
import logging
import math
import sys
from struct import pack

import pygame


LOGGER = logging.getLogger(__name__)


def _web_log(message: str) -> None:
    if sys.platform == "emscripten":
        import platform as browser_platform

        browser_platform.window.console.log(message)
    else:
        print(message, flush=True)


class AudioSystem:
    DEFAULT_VOLUME = 0.6
    SAMPLE_RATE = 22050
    TONES = {
        "flap": (520.0, 0.055),
        "score": (880.0, 0.09),
        "coin": (1180.0, 0.11),
        "powerup": (690.0, 0.16),
        "collision": (165.0, 0.22),
    }

    def __init__(self, enabled: bool = True, volume: float = DEFAULT_VOLUME) -> None:
        _web_log("FLAPPY_AUDIO_INIT_BEFORE")
        self.enabled = bool(enabled)
        self.volume = self._normalize_volume(volume)
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.available = False
        self._initialized = False
        self._browser_pending = sys.platform == "emscripten"
        if not self._browser_pending:
            self._initialize()
        _web_log("FLAPPY_AUDIO_INIT_AFTER")

    def _initialize(self) -> None:
        if self._initialized:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(
                    frequency=self.SAMPLE_RATE,
                    size=-16,
                    channels=1,
                    buffer=512,
                )
            self.sounds = {
                name: pygame.mixer.Sound(
                    file=BytesIO(self._tone_wav(frequency, duration))
                )
                for name, (frequency, duration) in self.TONES.items()
            }
        except pygame.error as error:
            self.sounds.clear()
            LOGGER.warning("Audio unavailable; continuing without sound: %s", error)
            return

        self.available = True
        self._initialized = True
        self._apply_volume()

    @staticmethod
    def _normalize_volume(volume: float) -> float:
        try:
            value = float(volume)
        except (TypeError, ValueError, OverflowError):
            return AudioSystem.DEFAULT_VOLUME
        if not math.isfinite(value):
            return AudioSystem.DEFAULT_VOLUME
        return max(0.0, min(1.0, value))

    @classmethod
    def _tone_wav(cls, frequency: float, duration: float) -> bytes:
        sample_count = round(cls.SAMPLE_RATE * duration)
        samples = array("h")
        for index in range(sample_count):
            fade_in = min(1.0, index / (cls.SAMPLE_RATE * 0.008))
            fade_out = min(
                1.0,
                (sample_count - index) / (cls.SAMPLE_RATE * 0.035),
            )
            envelope = min(fade_in, fade_out)
            amplitude = math.sin(math.tau * frequency * index / cls.SAMPLE_RATE)
            samples.append(round(amplitude * envelope * 12000))
        data = samples.tobytes()
        header = pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF",
            36 + len(data),
            b"WAVE",
            b"fmt ",
            16,
            1,
            1,
            cls.SAMPLE_RATE,
            cls.SAMPLE_RATE * 2,
            2,
            16,
            b"data",
            len(data),
        )
        return header + data

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)

    def set_volume(self, volume: float) -> None:
        self.volume = self._normalize_volume(volume)
        self._apply_volume()

    def unlock(self) -> None:
        _web_log("FLAPPY_AUDIO_UNLOCK_BEFORE")
        if self._browser_pending and not self._initialized:
            self._initialize()
        _web_log("FLAPPY_AUDIO_UNLOCK_AFTER")

    def pause(self) -> None:
        if not self._initialized:
            return
        try:
            pygame.mixer.pause()
        except pygame.error as error:
            LOGGER.warning("Could not pause audio: %s", error)

    def resume(self) -> None:
        if not self._initialized:
            return
        try:
            pygame.mixer.unpause()
        except pygame.error as error:
            LOGGER.warning("Could not resume audio: %s", error)

    def play(self, effect: str) -> None:
        if not self.enabled or not self.available or not self._initialized:
            return
        sound = self.sounds.get(effect)
        if sound is None:
            return
        try:
            sound.play()
        except pygame.error as error:
            LOGGER.warning("Could not play %s sound: %s", effect, error)
            self.available = False

    def _apply_volume(self) -> None:
        try:
            for sound in self.sounds.values():
                sound.set_volume(self.volume)
        except pygame.error as error:
            LOGGER.warning("Could not update audio volume: %s", error)
            self.available = False
