# launch.py - Application Entry Point and Environment Setup

import os
import sys


def setup_yt_dlp_override():
    """Prepend the per-user yt_dlp wheel overlay directory to sys.path before importing core modules."""
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    override_dir = os.path.join(local_app_data, "Media Downloader by Yash", "yt_dlp_override")
    if os.path.isdir(os.path.join(override_dir, "yt_dlp")) and override_dir not in sys.path:
        sys.path.insert(0, override_dir)


def setup_environment():
    """Prepend the runtime directory to PATH so local ffmpeg.exe, ffprobe.exe, and deno.exe are found."""
    if getattr(sys, "frozen", False):
        project_root = sys._MEIPASS
    else:
        project_root = os.path.dirname(os.path.abspath(__file__))

    current_path = os.environ.get("PATH", "")
    path_entries = current_path.split(os.pathsep) if current_path else []
    normalized_root = os.path.normcase(os.path.normpath(project_root))
    normalized_entries = {os.path.normcase(os.path.normpath(p)) for p in path_entries if p}

    if normalized_root not in normalized_entries:
        os.environ["PATH"] = project_root + (os.pathsep + current_path if current_path else "")


def main():
    # 1. Load any updated pure-Python yt_dlp override before importing app modules
    setup_yt_dlp_override()

    # 2. Initialize runtime binary PATH
    setup_environment()

    # 3. Create high-DPI aware application and launch main window
    from PyQt6.QtWidgets import QApplication
    from app_interface import MediaDownloaderApp

    app = QApplication(sys.argv)
    app.setApplicationName("Media Downloader by Yash")

    window = MediaDownloaderApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
