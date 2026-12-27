#!/usr/bin/env python
"""Auto-update module for yt-dlp in Media Downloader PC.

Checks PyPI for newer versions of yt-dlp and upgrades safely:
- Development (Python) mode: runs `pip install --upgrade yt-dlp` without hot-unloading sys.modules.
- Frozen (.exe) mode: downloads the pure-Python yt-dlp wheel from PyPI, verifies SHA-256 digest,
  atomically installs into `%LOCALAPPDATA%\\Media Downloader by Yash\\yt_dlp_override`, and records
  the version so the next launch loads it via sys.path.
"""

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

logger = logging.getLogger("yt-dlp-auto-update")
logger.addHandler(logging.NullHandler())

IS_FROZEN = getattr(sys, "frozen", False)
APP_DATA_DIR_NAME = "Media Downloader by Yash"
PYPI_URL = "https://pypi.org/pypi/yt-dlp/json"
USER_AGENT = "MediaDownloaderByYash/2.2"


def get_app_data_dir():
    """Return the per-user LocalAppData directory for Media Downloader by Yash."""
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, APP_DATA_DIR_NAME)


def get_override_dir():
    """Return the pure-Python yt_dlp wheel overlay directory used in frozen builds."""
    return os.path.join(get_app_data_dir(), "yt_dlp_override")


def get_update_timestamp_file():
    """Return path to JSON file storing the last background update check timestamp."""
    return os.path.join(get_app_data_dir(), "last_update_check.json")


def should_run_background_update_check(interval_hours=24):
    """Return True if at least `interval_hours` have passed since the last update check."""
    ts_file = get_update_timestamp_file()
    try:
        if not os.path.isfile(ts_file):
            return True
        with open(ts_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        last_ts = float(data.get("last_check", 0))
        return (time.time() - last_ts) >= (interval_hours * 3600)
    except Exception:
        return True


def record_update_check_timestamp():
    """Record current timestamp atomically for 24-hour background update throttling."""
    ts_file = get_update_timestamp_file()
    try:
        os.makedirs(os.path.dirname(ts_file), exist_ok=True)
        tmp_path = ts_file + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({"last_check": time.time()}, f)
        os.replace(tmp_path, ts_file)
    except Exception as e:
        logger.debug(f"Could not record update check timestamp: {e}")


def get_override_version():
    """Return the version recorded in the override directory, if present."""
    version_file = os.path.join(get_override_dir(), "version.txt")
    try:
        if os.path.isfile(version_file):
            with open(version_file, "r", encoding="utf-8") as f:
                v = f.read().strip()
                return v or None
    except Exception:
        pass
    return None


def get_current_yt_dlp_version():
    """Return the currently installed yt-dlp version string, or None if not installed."""
    loaded_version = None
    try:
        import yt_dlp.version
        loaded_version = getattr(yt_dlp.version, "__version__", None)
    except Exception as e:
        logger.debug(f"Could not determine current yt-dlp version: {e}")

    if IS_FROZEN:
        override_v = get_override_version()
        if override_v and compare_versions(override_v, loaded_version) > 0:
            return override_v
    return loaded_version


def fetch_latest_pypi_release():
    """Fetch latest yt-dlp version, wheel URL, and SHA-256 digest in a single PyPI request."""
    try:
        req = urllib.request.Request(PYPI_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.load(resp)
        version = data.get("info", {}).get("version")
        wheel_url = None
        sha256 = None
        for file_info in data.get("urls", []):
            if file_info.get("packagetype") == "bdist_wheel" and str(file_info.get("filename", "")).endswith(".whl"):
                wheel_url = file_info.get("url")
                sha256 = (file_info.get("digests") or {}).get("sha256")
                if "none-any" in file_info.get("filename", ""):
                    break
        if version:
            return {"version": version, "wheel_url": wheel_url, "sha256": sha256}
    except Exception as e:
        logger.warning(f"Could not fetch latest release from PyPI: {e}")
    return None


def fetch_latest_yt_dlp_version_from_pypi():
    """Fetch the latest yt-dlp version string from PyPI JSON API."""
    release = fetch_latest_pypi_release()
    return release.get("version") if release else None


def compare_versions(v1, v2):
    """Compare two version strings safely (handles None/empty). Returns -1, 0, or 1."""
    s1 = str(v1 or "").strip().lstrip("v")
    s2 = str(v2 or "").strip().lstrip("v")
    if not s1 and not s2:
        return 0
    if not s1:
        return -1
    if not s2:
        return 1

    def normalize(v):
        return [int(x) for x in re.findall(r"\d+", v)]

    n1, n2 = normalize(s1), normalize(s2)
    max_len = max(len(n1), len(n2))
    n1.extend([0] * (max_len - len(n1)))
    n2.extend([0] * (max_len - len(n2)))

    for a, b in zip(n1, n2):
        if a < b:
            return -1
        if a > b:
            return 1
    return 0


def download_file(url, dest_path, progress_callback=None):
    """Download a file from URL to dest_path."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=180) as resp:
            total_size = int(resp.headers.get("Content-Length", 0) or 0)
            downloaded = 0
            chunk_size = 16384
            with open(dest_path, "wb") as f:
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback and total_size > 0:
                        progress_callback(downloaded, total_size)
        return True
    except Exception as e:
        logger.error(f"Download failed: {e}")
        return False


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_extract_wheel(wheel_path, target_dir):
    """Safely extract yt_dlp package files from a wheel archive without path traversal."""
    real_target = os.path.realpath(target_dir)
    with zipfile.ZipFile(wheel_path, "r") as zf:
        for member in zf.infolist():
            name = member.filename
            if member.is_dir():
                continue
            if not (name.startswith("yt_dlp/") or ".dist-info/" in name):
                continue
            dest = os.path.realpath(os.path.join(real_target, name))
            if not (dest.startswith(real_target + os.sep) or dest == real_target):
                raise ValueError(f"Unsafe wheel member path: {name}")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(member, "r") as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)


def install_yt_dlp_wheel_overlay(wheel_url, expected_sha256, version):
    """Download, verify SHA-256, and atomically install a yt-dlp wheel overlay."""
    if not wheel_url or not expected_sha256:
        logger.error("Missing wheel URL or SHA-256 digest.")
        return False

    override_dir = get_override_dir()
    parent_dir = os.path.dirname(override_dir)
    os.makedirs(parent_dir, exist_ok=True)

    temp_root = tempfile.mkdtemp(prefix="yt_dlp_whl_", dir=parent_dir)
    wheel_path = os.path.join(temp_root, "yt_dlp.whl")
    staging_dir = os.path.join(temp_root, "staging")
    backup_dir = override_dir + ".old"

    try:
        if not download_file(wheel_url, wheel_path):
            return False

        actual_sha = _sha256_file(wheel_path)
        if actual_sha.lower() != str(expected_sha256).strip().lower():
            logger.error(f"SHA-256 mismatch for yt-dlp wheel: expected {expected_sha256}, got {actual_sha}")
            return False

        os.makedirs(staging_dir, exist_ok=True)
        _safe_extract_wheel(wheel_path, staging_dir)

        if not os.path.isfile(os.path.join(staging_dir, "yt_dlp", "__init__.py")):
            logger.error("Extracted wheel does not contain yt_dlp/__init__.py")
            return False

        with open(os.path.join(staging_dir, "version.txt"), "w", encoding="utf-8") as vf:
            vf.write(str(version or ""))

        if os.path.exists(backup_dir):
            shutil.rmtree(backup_dir, ignore_errors=True)

        moved_old = False
        if os.path.exists(override_dir):
            os.replace(override_dir, backup_dir)
            moved_old = True

        try:
            os.replace(staging_dir, override_dir)
        except Exception:
            if moved_old and os.path.exists(backup_dir) and not os.path.exists(override_dir):
                os.replace(backup_dir, override_dir)
            raise

        if os.path.exists(backup_dir):
            shutil.rmtree(backup_dir, ignore_errors=True)
        return True
    except Exception as e:
        logger.error(f"Failed to install yt-dlp wheel overlay: {e}")
        return False
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


def upgrade_yt_dlp_pip():
    """Upgrade yt-dlp using pip (development mode) without mutating sys.modules."""
    try:
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"]
        logger.info(f"Running: {' '.join(cmd)}")
        run_kwargs = {
            "capture_output": True,
            "text": True,
            "timeout": 120,
            "encoding": "utf-8",
            "errors": "replace",
        }
        if os.name == "nt":
            run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        result = subprocess.run(cmd, **run_kwargs)
        if result.returncode == 0:
            logger.info("yt-dlp upgrade via pip completed successfully.")
            return True
        logger.error(f"pip upgrade failed: {(result.stderr or '')[:500]}")
        return False
    except subprocess.TimeoutExpired:
        logger.error("pip upgrade timed out after 120 seconds.")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during pip upgrade: {e}")
        return False


def check_and_upgrade_if_needed(autoupdate=True, minimum_version=None):
    """Check PyPI for a newer yt-dlp version and upgrade safely if available.

    Returns:
        dict with keys: "current_version", "latest_version", "upgraded", "restart_required", "message".
    """
    current = get_current_yt_dlp_version()
    release = fetch_latest_pypi_release()
    record_update_check_timestamp()

    if not release or not release.get("version"):
        return {
            "current_version": current,
            "latest_version": None,
            "upgraded": False,
            "restart_required": False,
            "message": "Could not check PyPI for the latest yt-dlp version (offline or rate-limited).",
        }

    latest = release["version"]
    if minimum_version and compare_versions(latest, minimum_version) < 0:
        return {
            "current_version": current,
            "latest_version": latest,
            "upgraded": False,
            "restart_required": False,
            "message": f"Latest version ({latest}) is below minimum required ({minimum_version}). Skipping upgrade.",
        }

    if current is None and not IS_FROZEN:
        return {
            "current_version": None,
            "latest_version": latest,
            "upgraded": False,
            "restart_required": False,
            "message": f"yt-dlp is not installed in this environment (latest: {latest}).",
        }

    cmp = compare_versions(current, latest)
    if cmp >= 0:
        return {
            "current_version": current,
            "latest_version": latest,
            "upgraded": False,
            "restart_required": False,
            "message": f"yt-dlp is already up to date (v{current}).",
        }

    if not autoupdate:
        return {
            "current_version": current,
            "latest_version": latest,
            "upgraded": False,
            "restart_required": False,
            "message": f"A newer yt-dlp version ({latest}) is available (current: {current}).",
        }

    if IS_FROZEN:
        upgraded = install_yt_dlp_wheel_overlay(release.get("wheel_url"), release.get("sha256"), latest)
    else:
        upgraded = upgrade_yt_dlp_pip()

    if upgraded:
        return {
            "current_version": current,
            "latest_version": latest,
            "upgraded": True,
            "restart_required": True,
            "message": f"Updated yt-dlp from v{current or 'unknown'} to v{latest}. Please restart the app to use the new version.",
        }

    return {
        "current_version": current,
        "latest_version": latest,
        "upgraded": False,
        "restart_required": False,
        "message": f"Failed to upgrade yt-dlp to v{latest}. Current version remains v{current or 'unknown'}.",
    }


if __name__ == "__main__":
    res = check_and_upgrade_if_needed(autoupdate=True)
    print(res["message"])
