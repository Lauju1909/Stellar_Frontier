"""Automatic OS system language detection (Windows & Linux) -> 'de' or 'en'."""

from __future__ import annotations

import ctypes
import locale
import os
import platform
from typing import Optional


def detect_system_language(
    override_env: Optional[str] = None,
    override_win_lang_id: Optional[int] = None,
) -> str:
    """Detect whether the operating system UI language is German ('de') or English ('en').

    - Windows: uses kernel32.GetUserDefaultUILanguage() (primary language ID 0x07 == German).
    - Linux / macOS: checks LC_ALL, LC_MESSAGES, LANG, and locale.getlocale().
    - Any German locale (de, de_DE, de_AT, de_CH, de-DE, ...) returns 'de'; everything else returns 'en'.
    """
    if override_win_lang_id is not None:
        return "de" if (override_win_lang_id & 0x3FF) == 0x07 else "en"

    if override_env is not None:
        return "de" if override_env.strip().lower().startswith("de") else "en"

    # 1. Windows native UI language API (most reliable on Windows 10/11)
    if platform.system() == "Windows":
        try:
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            # Primary language identifier is lowest 10 bits; LANG_GERMAN == 0x07
            return "de" if (int(lang_id) & 0x3FF) == 0x07 else "en"
        except Exception:
            pass

    # 2. POSIX environment variables (Linux / macOS / WSL)
    for var in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        val = os.environ.get(var, "").strip().lower()
        if val and val not in ("c", "posix"):
            first = val.split(":")[0]
            return "de" if first.startswith("de") else "en"

    # 3. Python locale fallback
    try:
        loc, _ = locale.getlocale()
        if loc:
            return "de" if loc.lower().startswith("de") else "en"
    except Exception:
        pass

    return "en"


def resolve_language(pref: Optional[str]) -> str:
    """Resolve user preference ('auto', 'de', 'en', or None) to active language code."""
    if pref in ("de", "en"):
        return pref
    return detect_system_language()