"""Cross-platform GitHub Releases Auto-Updater (Windows & Linux) with SHA-256 verification."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import platform
import stat
import subprocess
import sys
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple


DEFAULT_REPO = "Lauju1909/Stellar_Frontier"
DEFAULT_BIN_NAME = "Stellar_Frontier"
TIMEOUT_SEC = 10


def parse_version(v_str: str) -> Tuple[int, int, int]:
    """Convert 'v1.2.3' or '1.2.3' into a comparable 3-int tuple."""
    try:
        clean = v_str.strip().lstrip("vV").split("-", 1)[0]
        parts = [int(p) for p in clean.split(".") if p.isdigit()]
        while len(parts) < 3:
            parts.append(0)
        return (parts[0], parts[1], parts[2])
    except Exception:
        return (0, 0, 0)


def select_platform_asset(
    assets: List[Dict[str, object]],
    system_name: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Return (download_url, asset_name, checksum_url) matching Windows or Linux."""
    sys_name = (system_name or platform.system()).lower()
    dl_url: Optional[str] = None
    dl_name: Optional[str] = None
    sum_url: Optional[str] = None

    for asset in assets:
        name = str(asset.get("name", ""))
        low = name.lower()
        url = str(asset.get("browser_download_url", ""))
        if not url:
            continue
        if "sha256" in low or "checksum" in low:
            sum_url = url
        elif sys_name == "windows" and low.endswith(".exe"):
            dl_url, dl_name = url, name
        elif sys_name == "linux" and ("linux" in low) and not low.endswith((".exe", ".apk", ".txt")):
            dl_url, dl_name = url, name

    return dl_url, dl_name, sum_url


def fetch_expected_sha256(sum_url: str, target_asset_name: str, timeout: int = TIMEOUT_SEC) -> Optional[str]:
    try:
        req = urllib.request.Request(sum_url, headers={"User-Agent": f"{DEFAULT_BIN_NAME}-Updater/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            body = res.read().decode("utf-8", errors="replace")
        for line in body.splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and target_asset_name.lower() in parts[-1].lower():
                return parts[0].strip().lower()
    except Exception:
        return None
    return None


def is_trusted_github_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and (
            host == "github.com"
            or host.endswith(".github.com")
            or host.endswith(".githubusercontent.com")
        )
    except Exception:
        return False


def verify_sha256(file_path: str, expected_hex: str) -> bool:
    h = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return hmac.compare_digest(h.hexdigest().lower(), expected_hex.strip().lower())
    except Exception:
        return False


def check_for_updates(
    current_version: str,
    repo_slug: str = DEFAULT_REPO,
    system_name: Optional[str] = None,
    timeout: int = TIMEOUT_SEC,
) -> Dict[str, object]:
    """Query GitHub Releases API and check whether a newer release exists."""
    api_url = f"https://api.github.com/repos/{repo_slug}/releases/latest"
    try:
        req = urllib.request.Request(
            api_url,
            headers={
                "User-Agent": f"{DEFAULT_BIN_NAME}-Updater/1.0",
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as res:
            if res.status != 200:
                return {"update_available": False, "error": f"http_{res.status}"}
            release = json.loads(res.read().decode("utf-8"))
    except Exception as exc:
        return {"update_available": False, "error": str(exc)}

    remote_tag = str(release.get("tag_name", "0.0.0"))
    remote_ver = remote_tag.lstrip("vV")
    assets = list(release.get("assets", []))
    dl_url, dl_name, sum_url = select_platform_asset(assets, system_name=system_name)
    html_url = str(release.get("html_url", f"https://github.com/{repo_slug}/releases"))
    body = str(release.get("body", "")).strip()
    changelog = " | ".join(line.strip("-* ") for line in body.splitlines() if line.strip())[:220]

    is_newer = parse_version(remote_ver) > parse_version(current_version)
    expected_sha = fetch_expected_sha256(sum_url, dl_name) if (is_newer and sum_url and dl_name) else None

    return {
        "update_available": bool(is_newer and dl_url),
        "version": remote_ver,
        "download_url": dl_url,
        "asset_name": dl_name,
        "sha256": expected_sha,
        "changelog": changelog,
        "html_url": html_url,
        "error": None,
    }


def download_and_apply_update(
    download_url: str,
    expected_sha256: Optional[str] = None,
    binary_prefix: str = DEFAULT_BIN_NAME,
) -> Tuple[bool, str]:
    """Download updated binary, validate SHA-256, replace self if frozen, and restart."""
    if not is_trusted_github_url(download_url):
        return False, "untrusted_download_url"
    is_win = platform.system().lower() == "windows"
    ext = ".exe" if is_win else ""
    tmp_path = os.path.join(os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.getcwd(), f"{binary_prefix}_update.tmp{ext}")

    try:
        req = urllib.request.Request(download_url, headers={"User-Agent": f"{binary_prefix}-Updater/1.0"})
        with urllib.request.urlopen(req, timeout=120) as res, open(tmp_path, "wb") as out:
            while True:
                chunk = res.read(65536)
                if not chunk:
                    break
                out.write(chunk)
    except Exception as exc:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False, f"download_failed: {exc}"

    if expected_sha256 and not verify_sha256(tmp_path, expected_sha256):
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        return False, "sha256_mismatch"

    if not is_win:
        os.chmod(tmp_path, os.stat(tmp_path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    if getattr(sys, "frozen", False):
        cur_exe = sys.executable
        if is_win:
            old_exe = cur_exe + ".old"
            if os.path.exists(old_exe):
                try:
                    os.remove(old_exe)
                except Exception:
                    pass
            os.rename(cur_exe, old_exe)
            os.rename(tmp_path, cur_exe)
            subprocess.Popen([cur_exe])
            os._exit(0)
        else:
            os.replace(tmp_path, cur_exe)
            os.execv(cur_exe, [cur_exe] + sys.argv[1:])
        return True, cur_exe

    # Running from Python source: save binary cleanly beside script
    final_path = os.path.join(os.getcwd(), f"{binary_prefix}{ext}")
    os.replace(tmp_path, final_path)
    return True, final_path
