"""Unit tests for the cross-platform GitHub Releases Auto-Updater."""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.updater import parse_version, select_platform_asset, verify_sha256


def test_parse_version():
    assert parse_version("v1.2.3") == (1, 2, 3)
    assert parse_version("1.2.4") > parse_version("v1.2.3")
    assert parse_version("v2.0.0") > parse_version("1.9.9")


def test_select_platform_asset():
    assets = [
        {"name": "App_v1.0.1_Windows.exe", "browser_download_url": "https://ex/win.exe"},
        {"name": "App_v1.0.1_Linux", "browser_download_url": "https://ex/linux"},
        {"name": "App_v1.0.1_Android.apk", "browser_download_url": "https://ex/app.apk"},
        {"name": "SHA256SUMS.txt", "browser_download_url": "https://ex/SHA256SUMS.txt"},
    ]
    w_url, w_name, sum_url = select_platform_asset(assets, system_name="Windows")
    assert w_url == "https://ex/win.exe" and w_name.endswith(".exe")
    assert sum_url == "https://ex/SHA256SUMS.txt"

    l_url, l_name, _ = select_platform_asset(assets, system_name="Linux")
    assert l_url == "https://ex/linux" and "linux" in l_name.lower()


def test_verify_sha256(tmp_path):
    p = tmp_path / "dummy.bin"
    payload = b"audiogame-release-payload"
    p.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()
    assert verify_sha256(str(p), expected) is True
    assert verify_sha256(str(p), "0" * 64) is False