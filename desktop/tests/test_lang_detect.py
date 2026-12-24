"""Unit tests for automatic Windows/Linux system language detection."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.lang_detect import detect_system_language, resolve_language


def test_windows_lang_ids():
    assert detect_system_language(override_win_lang_id=0x0407) == "de"  # de-DE
    assert detect_system_language(override_win_lang_id=0x0807) == "de"  # de-CH
    assert detect_system_language(override_win_lang_id=0x0C07) == "de"  # de-AT
    assert detect_system_language(override_win_lang_id=0x0409) == "en"  # en-US
    assert detect_system_language(override_win_lang_id=0x0809) == "en"  # en-GB
    assert detect_system_language(override_win_lang_id=0x040C) == "en"  # fr-FR -> fallback en


def test_posix_env_locales():
    assert detect_system_language(override_env="de_DE.UTF-8") == "de"
    assert detect_system_language(override_env="de-AT") == "de"
    assert detect_system_language(override_env="en_US.UTF-8") == "en"
    assert detect_system_language(override_env="es_ES.UTF-8") == "en"


def test_resolve_language_manual_and_auto():
    assert resolve_language("de") == "de"
    assert resolve_language("en") == "en"
    assert resolve_language("auto") in ("de", "en")
    assert resolve_language(None) in ("de", "en")