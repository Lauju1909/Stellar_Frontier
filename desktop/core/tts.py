"""Cross-platform Desktop Screenreader & Speech bridge (Windows + Linux).

Follows AI Shared Brain best practices:
- Windows: prism.dll (explicit ctypes signatures, never calling is_speaking/get_volume)
  -> fallback to Tolk.dll -> accessible_output2 -> SAPI/silent.
- Linux: speech-dispatcher (spd-say / speechd) -> accessible_output2 -> espeak-ng/espeak.
- Strictly desktop only (no Android/TalkBack hacks).
"""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
import sys
import time
from typing import List, Optional


def _resource_dir() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return str(sys._MEIPASS)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class DesktopTTS:
    """Universal desktop screenreader / TTS output with graceful fallbacks."""

    def __init__(self, lang: str = "de", silent: bool = False) -> None:
        self.lang = lang
        self.silent = silent
        self.history: List[str] = []
        self._speech_end_time: float = 0.0
        self._backend_name: str = "none"

        # Prism handles
        self._prism = None
        self._prism_ctx = None
        self._prism_backend = None

        # Tolk handle
        self._tolk = None

        # accessible_output2 fallback
        self._ao2 = None

        # Linux CLI subprocess handle
        self._linux_cmd: Optional[str] = None
        self._linux_proc: Optional[subprocess.Popen] = None

        if not self.silent:
            self._init_backend()

    @property
    def backend_name(self) -> str:
        return self._backend_name

    def set_language(self, lang: str) -> None:
        self.lang = lang if lang in ("de", "en") else "de"

    def _init_backend(self) -> None:
        system = platform.system()
        base_dir = _resource_dir()

        if system == "Windows":
            if self._try_init_prism(base_dir):
                return
            if self._try_init_tolk(base_dir):
                return
            if self._try_init_ao2():
                return
        elif system == "Linux":
            if self._try_init_linux_tts():
                return
            if self._try_init_ao2():
                return
        else:
            self._try_init_ao2()

    def _try_init_prism(self, base_dir: str) -> bool:
        prism_path = os.path.join(base_dir, "prism.dll")
        if not os.path.exists(prism_path):
            return False
        try:
            lib = ctypes.CDLL(prism_path)
            # Explicit 64-bit pointer signatures (prevent segfaults on 64-bit Python)
            lib.prism_init.argtypes = [ctypes.c_void_p]
            lib.prism_init.restype = ctypes.c_void_p
            lib.prism_shutdown.argtypes = [ctypes.c_void_p]
            lib.prism_shutdown.restype = None

            lib.prism_registry_acquire_best.argtypes = [ctypes.c_void_p]
            lib.prism_registry_acquire_best.restype = ctypes.c_void_p
            lib.prism_backend_initialize.argtypes = [ctypes.c_void_p]
            lib.prism_backend_initialize.restype = ctypes.c_int
            lib.prism_backend_output.argtypes = [
                ctypes.c_void_p,
                ctypes.c_char_p,
                ctypes.c_bool,
            ]
            lib.prism_backend_output.restype = ctypes.c_int
            lib.prism_backend_stop.argtypes = [ctypes.c_void_p]
            lib.prism_backend_stop.restype = ctypes.c_int
            lib.prism_backend_free.argtypes = [ctypes.c_void_p]
            lib.prism_backend_free.restype = None

            ctx = lib.prism_init(None)
            if not ctx:
                return False
            backend = lib.prism_registry_acquire_best(ctx)
            if not backend:
                lib.prism_shutdown(ctx)
                return False
            lib.prism_backend_initialize(backend)
            self._prism = lib
            self._prism_ctx = ctx
            self._prism_backend = backend
            self._backend_name = "prism"
            return True
        except Exception:
            self._prism = None
            self._prism_ctx = None
            self._prism_backend = None
            return False

    def _try_init_tolk(self, base_dir: str) -> bool:
        tolk_path = os.path.join(base_dir, "Tolk.dll")
        if not os.path.exists(tolk_path):
            return False
        try:
            lib = ctypes.CDLL(tolk_path)
            lib.Tolk_Load.argtypes = []
            lib.Tolk_Load.restype = None
            lib.Tolk_Unload.argtypes = []
            lib.Tolk_Unload.restype = None
            lib.Tolk_TrySAPI.argtypes = [ctypes.c_bool]
            lib.Tolk_TrySAPI.restype = None
            lib.Tolk_Output.argtypes = [ctypes.c_wchar_p, ctypes.c_bool]
            lib.Tolk_Output.restype = ctypes.c_bool
            lib.Tolk_Silence.argtypes = []
            lib.Tolk_Silence.restype = ctypes.c_bool

            lib.Tolk_TrySAPI(True)
            lib.Tolk_Load()
            self._tolk = lib
            self._backend_name = "tolk"
            return True
        except Exception:
            self._tolk = None
            return False

    def _try_init_linux_tts(self) -> bool:
        for cmd in ("spd-say", "espeak-ng", "espeak"):
            path = shutil.which(cmd)
            if path:
                self._linux_cmd = path
                self._backend_name = cmd
                return True
        return False

    def _try_init_ao2(self) -> bool:
        try:
            from accessible_output2.outputs.auto import Auto

            self._ao2 = Auto()
            self._backend_name = "accessible_output2"
            return True
        except Exception:
            self._ao2 = None
            return False

    def speak(self, text: str, interrupt: bool = True) -> None:
        if not text:
            return
        self.history.append(text)
        words = max(1, len(text.split()))
        self._speech_end_time = time.monotonic() + 0.25 + words * 0.065

        if self.silent:
            return

        if self._prism and self._prism_backend:
            try:
                if interrupt:
                    self._prism.prism_backend_stop(self._prism_backend)
                self._prism.prism_backend_output(
                    self._prism_backend,
                    text.encode("utf-8"),
                    bool(interrupt),
                )
                return
            except Exception:
                pass

        if self._tolk:
            try:
                self._tolk.Tolk_Output(text, bool(interrupt))
                return
            except Exception:
                pass

        if self._linux_cmd:
            try:
                if interrupt and self._linux_proc and self._linux_proc.poll() is None:
                    self._linux_proc.terminate()
                base = os.path.basename(self._linux_cmd)
                if base == "spd-say":
                    args = [self._linux_cmd, "-l", self.lang]
                    if interrupt:
                        args.append("-C")
                    args.append(text)
                else:
                    args = [self._linux_cmd, "-v", self.lang, text]
                self._linux_proc = subprocess.Popen(
                    args,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except Exception:
                pass

        if self._ao2:
            try:
                self._ao2.output(text, interrupt=interrupt)
            except Exception:
                pass

    def stop(self) -> None:
        self._speech_end_time = 0.0
        if self.silent:
            return
        if self._prism and self._prism_backend:
            try:
                self._prism.prism_backend_stop(self._prism_backend)
            except Exception:
                pass
        elif self._tolk:
            try:
                self._tolk.Tolk_Silence()
            except Exception:
                pass
        elif self._linux_proc and self._linux_proc.poll() is None:
            try:
                self._linux_proc.terminate()
            except Exception:
                pass

    def is_speaking(self) -> bool:
        """Heuristic speech status (never calls unstable native is_speaking)."""
        return time.monotonic() < self._speech_end_time

    def shutdown(self) -> None:
        """Clean shutdown cascade: stop -> free -> shutdown."""
        self.stop()
        if self._prism:
            try:
                if self._prism_backend:
                    self._prism.prism_backend_free(self._prism_backend)
                    self._prism_backend = None
                if self._prism_ctx:
                    self._prism.prism_shutdown(self._prism_ctx)
                    self._prism_ctx = None
            except Exception:
                pass
            self._prism = None
        if self._tolk:
            try:
                self._tolk.Tolk_Unload()
            except Exception:
                pass
            self._tolk = None
