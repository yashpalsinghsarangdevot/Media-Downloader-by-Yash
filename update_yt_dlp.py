#!/usr/bin/env python
"""Auto-update module for yt-dlp in Media Downloader PC.

This module checks for newer versions of yt-dlp and upgrades them automatically.
Works in both development (Python) and compiled (.exe) environments.

In development mode: uses pip install --upgrade yt-dlp
In compiled .exe mode: downloads latest yt-dlp.exe from GitHub releases
"""

import subprocess
import sys
import os
import json
import urllib.request
import urllib.error
import re
import tempfile
import shutil
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("yt-dlp-auto-update")

IS_FROZEN = getattr(sys, 'frozen', False)


def get_current_yt_dlp_version():
    """Return the currently installed yt-dlp version string, or None if not installed."""
    try:
        import yt_dlp.version
        return getattr(yt_dlp.version, "__version__", None)
    except Exception as e:
        logger.debug(f"Could not determine current yt-dlp version: {e}")
        return None


def fetch_latest_yt_dlp_version_from_pypi():
    """Fetch the latest yt-dlp version from PyPI JSON API."""
    url = "https://pypi.org/pypi/yt-dlp/json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MediaDownloader/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.load(resp)
        return data.get("info", {}).get("version")
    except Exception as e:
        logger.warning(f"Could not fetch latest version from PyPI: {e}")
    return None


def fetch_latest_yt_dlp_exe_url():
    """Fetch the download URL for the latest yt-dlp.exe from GitHub releases.

    Returns:
        tuple: (version, download_url) or (None, None) on failure.
    """
    url = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "MediaDownloader/1.0",
            "Accept": "application/vnd.github.v3+json"
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.load(resp)
        
        tag_name = data.get("tag_name", "")
        version = tag_name.lstrip("v")
        
        # Find the yt-dlp.exe asset
        for asset in data.get("assets", []):
            if asset.get("name") == "yt-dlp.exe":
                return version, asset.get("browser_download_url")
        
        logger.warning("yt-dlp.exe asset not found in latest release.")
        return version, None
    except Exception as e:
        logger.warning(f"Could not fetch latest yt-dlp.exe from GitHub: {e}")
    return None, None


def compare_versions(v1, v2):
    """Compare two version strings. Returns -1, 0, or 1."""
    v1 = v1.lstrip("v")
    v2 = v2.lstrip("v")
    
    def normalize(v):
        return [int(x) for x in re.findall(r"\d+", v)]
    
    n1, n2 = normalize(v1), normalize(v2)
    max_len = max(len(n1), len(n2))
    n1.extend([0] * (max_len - len(n1)))
    n2.extend([0] * (max_len - len(n2)))
    
    for a, b in zip(n1, n2):
        if a < b:
            return -1
        if a > b:
            return 1
    return 0


def get_yt_dlp_exe_path():
    """Get the path to the bundled yt-dlp.exe (for frozen mode)."""
    if IS_FROZEN:
        # In frozen mode, binaries are extracted to sys._MEIPASS
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, "yt-dlp.exe")


def download_file(url, dest_path, progress_callback=None):
    """Download a file from URL to dest_path."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MediaDownloader/1.0"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            total_size = int(resp.headers.get('Content-Length', 0))
            downloaded = 0
            chunk_size = 8192
            with open(dest_path, 'wb') as f:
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


def upgrade_yt_dlp_pip():
    """Upgrade yt-dlp using pip (development mode)."""
    try:
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"]
        logger.info(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0:
            logger.info("yt-dlp upgrade via pip completed successfully.")
            # Clear cached module info
            for mod in list(sys.modules.keys()):
                if "yt_dlp" in mod.lower():
                    del sys.modules[mod]
            return True
        else:
            logger.error(f"pip upgrade failed: {result.stderr[:500]}")
            return False
    except subprocess.TimeoutExpired:
        logger.error("pip upgrade timed out after 120 seconds.")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during pip upgrade: {e}")
        return False


def upgrade_yt_dlp_exe():
    """Upgrade yt-dlp.exe by downloading latest from GitHub (frozen mode)."""
    logger.info("Checking GitHub for latest yt-dlp.exe...")
    version, download_url = fetch_latest_yt_dlp_exe_url()
    
    if not download_url:
        logger.error("Could not get download URL for yt-dlp.exe")
        return False
    
    current_exe = get_yt_dlp_exe_path()
    logger.info(f"Current yt-dlp.exe path: {current_exe}")
    logger.info(f"Latest version available: {version}")
    
    # Download to temp file first
    temp_dir = tempfile.mkdtemp()
    temp_exe = os.path.join(temp_dir, "yt-dlp-new.exe")
    
    try:
        logger.info(f"Downloading yt-dlp.exe v{version}...")
        if not download_file(download_url, temp_exe):
            logger.error("Failed to download yt-dlp.exe")
            return False
        
        # Verify the downloaded file is valid (check if it's an executable)
        if not os.path.exists(temp_exe) or os.path.getsize(temp_exe) < 1000:
            logger.error("Downloaded file is too small or missing - likely not a valid exe")
            return False
        
        # Replace the old exe with the new one
        # We need to handle the case where the old exe is in use
        backup_exe = current_exe + ".backup"
        
        # Try to rename old exe to backup (in case it's locked)
        try:
            if os.path.exists(backup_exe):
                os.remove(backup_exe)
            if os.path.exists(current_exe):
                os.rename(current_exe, backup_exe)
        except OSError as e:
            logger.warning(f"Could not rename old exe (may be in use): {e}")
            # Try direct copy instead
            pass
        
        # Copy new exe to the target location
        try:
            shutil.copy2(temp_exe, current_exe)
            logger.info(f"Successfully replaced yt-dlp.exe with v{version}")
            
            # Clean up backup
            if os.path.exists(backup_exe):
                try:
                    os.remove(backup_exe)
                except:
                    pass
            
            return True
        except OSError as e:
            logger.error(f"Could not replace yt-dlp.exe: {e}")
            # Try to restore backup
            if os.path.exists(backup_exe) and not os.path.exists(current_exe):
                try:
                    os.rename(backup_exe, current_exe)
                    logger.info("Restored original yt-dlp.exe from backup")
                except:
                    pass
            return False
    finally:
        # Clean up temp files
        try:
            shutil.rmtree(temp_dir, ignore_errors=True)
        except:
            pass


def check_and_upgrade_if_needed(autoupdate=True, minimum_version=None):
    """Check if a newer yt-dlp version is available and upgrade if so.

    Works in both development and compiled .exe environments.

    Args:
        autoupdate: If True, automatically upgrade when a newer version is found.
        minimum_version: Optional version string. Upgrade only if latest > minimum_version.

    Returns:
        dict with keys: "current_version", "latest_version", "upgraded", "message".
    """
    if IS_FROZEN:
        # In frozen mode, we can't use pip or import yt_dlp.version reliably
        # We'll check GitHub releases for the latest yt-dlp.exe version
        logger.info("Running in frozen (.exe) mode")
        
        # Try to get current version from bundled yt-dlp
        current = get_current_yt_dlp_version()
        
        # Fetch latest version from GitHub
        latest, download_url = fetch_latest_yt_dlp_exe_url()
        
        if latest is None:
            return {
                "current_version": current,
                "latest_version": None,
                "upgraded": False,
                "message": "Could not check for latest yt-dlp.exe version (offline or rate-limited).",
            }
        
        message_parts = [f"Latest yt-dlp.exe version: {latest}"]
        
        if current:
            message_parts.append(f"Current yt-dlp version: {current}")
            cmp = compare_versions(current, latest)
            if cmp < 0:
                message_parts.append(f"A newer version ({latest}) is available than currently installed ({current}).")
                if autoupdate:
                    message_parts.append("Auto-upgrade enabled — upgrading now...")
                    upgraded = upgrade_yt_dlp_exe()
                    if upgraded:
                        message_parts.append(f"Upgrade successful! New version: {latest}")
                    else:
                        message_parts.append("Auto-upgrade failed. You may need to download manually.")
                else:
                    message_parts.append("Run with autoupdate=True to auto-upgrade.")
            elif cmp == 0:
                message_parts.append("You are already on the latest yt-dlp version.")
            else:
                message_parts.append(f"Current version ({current}) is newer than latest ({latest}).")
        else:
            message_parts.append("Could not determine current yt-dlp version.")
            if autoupdate and download_url:
                message_parts.append("Attempting upgrade anyway...")
                upgraded = upgrade_yt_dlp_exe()
                if upgraded:
                    message_parts.append(f"Upgrade successful! New version: {latest}")
                else:
                    message_parts.append("Auto-upgrade failed.")
        
        return {
            "current_version": current,
            "latest_version": latest,
            "upgraded": upgraded if 'upgraded' in dir() else False,
            "message": " | ".join(message_parts),
        }
    else:
        # Development mode: use pip
        logger.info("Running in development (Python) mode")
        current = get_current_yt_dlp_version()
        latest = fetch_latest_yt_dlp_version_from_pypi()
        
        if latest is None:
            return {
                "current_version": current,
                "latest_version": None,
                "upgraded": False,
                "message": "Could not check PyPI for latest yt-dlp version (offline or rate-limited).",
            }
        
        message_parts = [f"Latest yt-dlp version: {latest}"]
        
        if current is None:
            message_parts.append("yt-dlp is not installed in this environment.")
            return {
                "current_version": None,
                "latest_version": latest,
                "upgraded": False,
                "message": " | ".join(message_parts),
            }
        
        message_parts.append(f"Current yt-dlp version: {current}")
        cmp = compare_versions(current, latest)
        
        if cmp < 0:
            message_parts.append(f"A newer version ({latest}) is available than currently installed ({current}).")
            if autoupdate:
                message_parts.append("Auto-upgrade enabled — upgrading now...")
                upgraded = upgrade_yt_dlp_pip()
                if upgraded:
                    message_parts.append(f"Upgrade successful! New version: {latest}")
                else:
                    message_parts.append("Auto-upgrade failed. You may need to upgrade manually.")
            else:
                message_parts.append("Run with autoupdate=True to auto-upgrade.")
        elif cmp == 0:
            message_parts.append("You are already on the latest yt-dlp version.")
        else:
            message_parts.append(f"Current version ({current}) is newer than PyPI latest ({latest}).")
        
        # Apply minimum_version filter if provided
        if minimum_version:
            try:
                min_cmp = compare_versions(latest, minimum_version)
                if min_cmp < 0:
                    message_parts.append(f"Latest version ({latest}) is below minimum required ({minimum_version}). Not upgrading.")
                    upgraded = False
            except Exception as e:
                logger.warning(f"Error applying minimum_version filter: {e}")
        
        return {
            "current_version": current,
            "latest_version": latest,
            "upgraded": upgraded if 'upgraded' in dir() else False,
            "message": " | ".join(message_parts),
        }


if __name__ == "__main__":
    result = check_and_upgrade_if_needed(autoupdate=True)
    print(result["message"])
    if result["upgraded"]:
        print("yt-dlp has been upgraded. Please restart your application.")
    else:
        print("No upgrade performed.")