"""Procedural DSP Stereo Audio Engine for Stellar Frontier (Pygame + NumPy).

Synthesizes crisp, expressive sci-fi audio cues with zero external copyright
dependencies: warp jump, docking chime, stereo radar ping, target lock,
pulse laser, shield impact, explosion, fuel scoop hum, market & empire chimes.
"""

from __future__ import annotations

import math
from typing import Dict, Optional

import numpy as np


class SpaceAudioEngine:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._pygame = None
        self._sounds: Dict[str, object] = {}
        self._initialized = False
        if enabled:
            self._init()

    def _init(self) -> None:
        try:
            import pygame

            self._pygame = pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(24)
            self._initialized = True
            self._build_bank()
        except Exception:
            self._initialized = False

    def _synth(
        self,
        dur: float,
        f0: float,
        f1: Optional[float] = None,
        wave: str = "sine",
        vol: float = 0.28,
        noise: float = 0.0,
    ):
        sr = 44100
        n = max(1, int(sr * dur))
        t = np.linspace(0, dur, n, endpoint=False)
        freqs = np.linspace(f0, f1 if f1 is not None else f0, n)
        phase = 2.0 * np.pi * np.cumsum(freqs) / sr

        if wave == "saw":
            sig = 2.0 * (phase / (2 * np.pi) % 1.0) - 1.0
        elif wave == "triangle":
            sig = 2.0 * np.abs(2.0 * (phase / (2 * np.pi) % 1.0) - 1.0) - 1.0
        elif wave == "square":
            sig = np.sign(np.sin(phase))
        else:
            sig = np.sin(phase)

        if noise > 0:
            rng = np.random.default_rng(1234)
            sig = sig * (1.0 - noise) + rng.uniform(-1.0, 1.0, n) * noise

        env = np.ones(n)
        a = max(1, int(sr * min(0.012, dur * 0.15)))
        r = max(1, int(sr * min(0.06, dur * 0.35)))
        env[:a] = np.linspace(0, 1, a)
        env[-r:] = np.linspace(1, 0, r)

        mono = (sig * env * vol * 32767).astype(np.int16)
        return self._pygame.sndarray.make_sound(np.column_stack((mono, mono)))

    def _build_bank(self) -> None:
        if not self._initialized:
            return
        self._sounds = {
            "ui_move": self._synth(0.045, 680, 740, "sine", 0.20),
            "ui_select": self._synth(0.09, 880, 1320, "sine", 0.24),
            "ui_boundary": self._synth(0.11, 165, 115, "triangle", 0.28),
            "trade_buy": self._synth(0.12, 520, 780, "triangle", 0.26),
            "trade_sell": self._synth(0.16, 660, 1046, "sine", 0.28),
            "warp": self._synth(0.65, 140, 1180, "saw", 0.26, noise=0.35),
            "dock": self._synth(0.28, 440, 660, "sine", 0.26),
            "radar_ping": self._synth(0.10, 920, 880, "sine", 0.26),
            "lock_on": self._synth(0.12, 1320, 1760, "sine", 0.30),
            "laser": self._synth(0.16, 1480, 260, "saw", 0.28, noise=0.12),
            "hit_enemy": self._synth(0.18, 340, 120, "square", 0.26, noise=0.45),
            "hit_player": self._synth(0.24, 190, 70, "saw", 0.32, noise=0.50),
            "explosion": self._synth(0.55, 160, 38, "saw", 0.36, noise=0.72),
            "shield_boost": self._synth(0.28, 360, 920, "sine", 0.26),
            "scoop": self._synth(0.45, 180, 420, "triangle", 0.24, noise=0.30),
            "empire_coin": self._synth(0.22, 784, 1568, "sine", 0.28),
            "alert": self._synth(0.32, 620, 310, "square", 0.28),
            "missile": self._synth(0.34, 420, 140, "saw", 0.30, noise=0.55),
            "sonar_ping": self._synth(0.18, 1180, 1080, "sine", 0.28),
            "sonar_lock": self._synth(0.22, 1320, 1980, "sine", 0.32),
            "fanfare": self._synth(0.45, 523.25, 1046.5, "triangle", 0.30),
            "power_shift": self._synth(0.12, 320, 640, "triangle", 0.24),
        }

    def play(self, key: str, pan: float = 0.0, volume: float = 0.9) -> None:
        if not self._initialized or key not in self._sounds:
            return
        try:
            ch = self._pygame.mixer.find_channel(True)
            if ch:
                p = max(-1.0, min(1.0, pan))
                angle = (p + 1.0) * (math.pi / 4.0)
                ch.set_volume(math.cos(angle) * volume, math.sin(angle) * volume)
                ch.play(self._sounds[key])
        except Exception:
            pass

    def shutdown(self) -> None:
        if self._initialized and self._pygame:
            try:
                self._pygame.mixer.quit()
            except Exception:
                pass
            self._initialized = False
