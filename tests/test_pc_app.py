import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest.mock import MagicMock, patch

# Ensure offscreen Qt platform before importing PyQt6
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PC_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PC_ROOT not in sys.path:
    sys.path.insert(0, PC_ROOT)

from PyQt6.QtCore import Qt, QTime
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication, QMessageBox

import yt_dlp

# Create one QApplication instance for all Qt tests
_APP = QApplication.instance() or QApplication(sys.argv)


class TestCoreEngine(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="md_pc_test_")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    # --- C2: Quality selection & category standardization ---
    def test_format_string_video_with_and_without_format_id(self):
        from core_engine import DownloadThread

        t1 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Video", "format_id": "137"})
        self.assertEqual(
            t1._get_format_string(),
            "137+bestaudio[ext=m4a]/137+bestaudio/137/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best",
        )

        t2 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Video with Sound", "format_id": "137"})
        self.assertEqual(t2._get_format_string(), t1._get_format_string())

        t3 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Video", "format_id": None})
        self.assertEqual(
            t3._get_format_string(),
            "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best",
        )

    def test_format_string_audio_and_video_only(self):
        from core_engine import DownloadThread

        ta1 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Audio Only", "format_id": "251"})
        self.assertEqual(ta1._get_format_string(), "251/bestaudio/best")

        ta2 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Audio Only", "format_id": None})
        self.assertEqual(ta2._get_format_string(), "bestaudio/best")

        tv1 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Video-Only (No Sound)", "format_id": "137"})
        self.assertEqual(tv1._get_format_string(), "137/bestvideo/best")

        tv2 = DownloadThread({"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "category": "Video-Only (No Sound)", "format_id": None})
        self.assertEqual(tv2._get_format_string(), "bestvideo/best")

    def test_download_sets_merge_output_format_mp4_for_video_and_video_only(self):
        from core_engine import DownloadThread

        for category in ("Video", "Video-Only (No Sound)"):
            captured_opts = {}

            class FakeYDL:
                def __init__(self, opts):
                    captured_opts.update(opts)

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    return False

                def download(self, urls):
                    pass

            task = {
                "url": "https://youtu.be/abc",
                "save_path": self.tmp_dir,
                "title": "Sample",
                "category": category,
                "format_id": "137",
            }
            thread = DownloadThread(task, project_root=self.tmp_dir)
            with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
                thread.run()
            self.assertEqual(captured_opts.get("merge_output_format"), "mp4", f"Failed for {category}")

    # --- C3: Playlist mode ---
    def test_playlist_mode_options_and_folder_and_no_trim(self):
        from core_engine import DownloadThread

        captured_opts = {}

        class FakeYDL:
            def __init__(self, opts):
                captured_opts.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def download(self, urls):
                pass

        task = {
            "url": "https://www.youtube.com/playlist?list=PL123",
            "save_path": self.tmp_dir,
            "title": "My: Playlist?",
            "category": "Video-Only (No Sound)",
            "format_id": None,
            "trim_enabled": True,
            "start_time": "00:00:05",
            "end_time": "00:00:10",
        }
        thread = DownloadThread(task, project_root=self.tmp_dir, playlist_mode=True)
        with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
            thread.run()

        self.assertFalse(captured_opts.get("noplaylist", True))
        self.assertNotIn("extract_flat", captured_opts)
        self.assertNotIn("None", captured_opts.get("format", ""))
        self.assertEqual(captured_opts.get("format"), "bestvideo/best")
        self.assertIn("%(playlist_index)02d - %(title).150s.%(ext)s", captured_opts.get("outtmpl", ""))
        # Must save inside a sanitized playlist subfolder
        out_dir = os.path.dirname(captured_opts["outtmpl"])
        self.assertNotEqual(os.path.normpath(out_dir), os.path.normpath(self.tmp_dir))
        self.assertTrue(os.path.isdir(out_dir))
        # Must not apply single-clip trim to entire playlist
        self.assertNotIn("download_ranges", captured_opts)

    def test_playlist_mode_never_uses_single_video_format_id(self):
        from core_engine import DownloadThread

        captured_opts = {}

        class FakeYDL:
            def __init__(self, opts):
                captured_opts.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def download(self, urls):
                pass

        task = {
            "url": "https://www.youtube.com/playlist?list=PL999",
            "save_path": self.tmp_dir,
            "title": "Mix",
            "category": "Video",
            "format_id": "137",
        }
        thread = DownloadThread(task, project_root=self.tmp_dir, playlist_mode=True)
        with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
            thread.run()

        self.assertNotIn("137", captured_opts.get("format", ""))
        self.assertNotIn("None", captured_opts.get("format", ""))

    # --- H4: Windows filename sanitization & case-insensitive stem dedup ---
    def test_sanitize_filename_windows_rules(self):
        from core_engine import DownloadThread

        t = DownloadThread({"url": "https://example.com", "save_path": self.tmp_dir})
        self.assertEqual(t.sanitize_filename("a\x00b\x1fc:d*e?f\"g<h>i|j/k\\l"), "abcdefghijkl")
        self.assertEqual(t.sanitize_filename("trailing dots...   "), "trailing dots")
        self.assertEqual(t.sanitize_filename("   ???...   "), "video")
        # Reserved Windows device names
        for name in ("CON", "prn", "AUX", "nul", "COM1", "com9", "LPT1", "lpt9", "CON.txt"):
            sanitized = t.sanitize_filename(name)
            base_part = sanitized.split(".")[0].upper()
            self.assertNotIn(
                base_part,
                {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))},
                f"Reserved device name not handled: {name} -> {sanitized}",
            )
        # Max length 150
        long_title = "a" * 300
        self.assertLessEqual(len(t.sanitize_filename(long_title)), 150)

    def test_duplicate_detection_uses_case_insensitive_stems(self):
        from core_engine import DownloadThread

        # Create "Clip 2.mp4" - should NOT conflict with "Clip"
        open(os.path.join(self.tmp_dir, "Clip 2.mp4"), "w").close()

        captured_opts = {}

        class FakeYDL:
            def __init__(self, opts):
                captured_opts.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def download(self, urls):
                pass

        task = {"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "title": "Clip", "category": "Video"}
        thread = DownloadThread(task, project_root=self.tmp_dir)
        with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
            thread.run()
        self.assertEqual(os.path.basename(captured_opts["outtmpl"]), "Clip.%(ext)s")

        # Now create "clip.mkv" - SHOULD conflict with "Clip" case-insensitively
        open(os.path.join(self.tmp_dir, "clip.mkv"), "w").close()
        captured_opts.clear()
        thread2 = DownloadThread(task, project_root=self.tmp_dir)
        with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
            thread2.run()
        self.assertEqual(os.path.basename(captured_opts["outtmpl"]), "1 - Clip.%(ext)s")

    # --- H8: Cooperative cancellation ---
    def test_download_cooperative_cancel(self):
        from core_engine import DownloadThread

        results = []

        class FakeYDL:
            def __init__(self, opts):
                self.hooks = opts.get("progress_hooks", [])

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def download(self, urls):
                for h in self.hooks:
                    h({"status": "downloading", "downloaded_bytes": 100, "total_bytes": 1000})

        task = {"url": "https://youtu.be/abc", "save_path": self.tmp_dir, "title": "Clip", "category": "Video"}
        thread = DownloadThread(task, project_root=self.tmp_dir)
        thread.finished_signal.connect(lambda ok, msg: results.append((ok, msg)))
        self.assertTrue(hasattr(thread, "cancel"))
        thread.cancel()
        with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
            thread.run()
        self.assertEqual(results, [(False, "Download cancelled.")])

    # --- M4, M5, M6, M9, C5 ---
    def test_no_path_mutation_and_isdir_validation_and_ansi_strip_and_standard_opts(self):
        from core_engine import DownloadThread, get_error_message, get_standard_ydl_opts

        # M6: ANSI stripped in get_error_message
        clean = get_error_message(Exception("\x1b[0;31mERROR:\x1b[0m Something failed"))
        self.assertEqual(clean, "ERROR: Something failed")

        # M9: No hardcoded Chrome 120/121 user_agent and no unconditional source_address
        opts = get_standard_ydl_opts(self.tmp_dir)
        self.assertNotIn("user_agent", opts)
        self.assertNotIn("source_address", opts)

        # M5: File path (not dir) rejected
        file_path = os.path.join(self.tmp_dir, "not_a_dir.txt")
        open(file_path, "w").close()
        results = []
        t = DownloadThread({"url": "https://youtu.be/abc", "save_path": file_path, "title": "Clip"}, project_root=self.tmp_dir)
        t.finished_signal.connect(lambda ok, msg: results.append((ok, msg)))
        before_path = os.environ.get("PATH", "")
        t.run()
        after_path = os.environ.get("PATH", "")
        self.assertEqual(before_path, after_path, "DownloadThread.run() must not mutate os.environ['PATH']")
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0][0])

    def test_thumbnail_download_adds_jpg_converter_postprocessor(self):
        from core_engine import DownloadThread

        captured_opts = {}

        class FakeYDL:
            def __init__(self, opts):
                captured_opts.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def download(self, urls):
                pass

        task = {
            "url": "https://youtu.be/abc",
            "save_path": self.tmp_dir,
            "title": "ThumbTest",
            "category": "Audio Only",
            "download_thumbnail": True,
        }
        t = DownloadThread(task, project_root=self.tmp_dir)
        with patch("core_engine.yt_dlp.YoutubeDL", FakeYDL):
            t.run()
        self.assertTrue(captured_opts.get("writethumbnail"))
        pps = captured_opts.get("postprocessors", [])
        self.assertTrue(
            any(pp.get("key") == "FFmpegThumbnailsConvertor" and pp.get("format") == "jpg" for pp in pps),
            f"Expected FFmpegThumbnailsConvertor jpg in {pps}",
        )
        self.assertTrue(any(pp.get("key") == "FFmpegExtractAudio" for pp in pps))

    def test_spotify_info_oembed_and_download_spotdl_check(self):
        from core_engine import DownloadThread, InfoFetcherThread

        # InfoFetcherThread uses Spotify oEmbed cleanly
        oembed_payload = json.dumps({"title": "Blinding Lights", "thumbnail_url": "https://i.scdn.co/image/abc"}).encode("utf-8")

        class FakeResp:
            def __init__(self, data):
                self._data = data

            def read(self, n=-1):
                return self._data if n == -1 else self._data[:n]

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        seen_requests = []

        def fake_urlopen(req, timeout=None):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            seen_requests.append((url, timeout))
            if "oembed" in url:
                return FakeResp(oembed_payload)
            return FakeResp(b"IMGDATA")

        emitted = []
        errors = []
        fetcher = InfoFetcherThread("https://open.spotify.com/track/0VjIjW4GlUZAMYd2vXMi3b")
        fetcher.info_signal.connect(emitted.append)
        fetcher.error_signal.connect(errors.append)
        with patch("core_engine.urllib.request.urlopen", side_effect=fake_urlopen):
            fetcher.run()
        self.assertEqual(errors, [])
        self.assertEqual(len(emitted), 1)
        self.assertEqual(emitted[0]["title"], "Blinding Lights")
        self.assertEqual(emitted[0]["thumbnail_data"], b"IMGDATA")
        self.assertTrue(any("open.spotify.com/oembed" in u and t == 10 for u, t in seen_requests))

        # DownloadThread checks shutil.which('spotdl') first
        results = []
        dt = DownloadThread({"url": "https://open.spotify.com/track/123", "save_path": self.tmp_dir, "title": "Song"})
        dt.finished_signal.connect(lambda ok, msg: results.append((ok, msg)))
        with patch("shutil.which", return_value=None):
            dt.run()
        self.assertFalse(results[0][0])
        self.assertIn("spotdl", results[0][1].lower())

        # When spotdl exists, passes encoding/errors and CREATE_NO_WINDOW on Windows
        results.clear()
        dt2 = DownloadThread({"url": "https://open.spotify.com/track/123", "save_path": self.tmp_dir, "title": "Song"})
        dt2.finished_signal.connect(lambda ok, msg: results.append((ok, msg)))
        fake_proc = MagicMock(returncode=0, stdout="ok", stderr="")
        with patch("shutil.which", return_value="C:\\spotdl.exe"), patch("subprocess.run", return_value=fake_proc) as mock_run:
            dt2.run()
        self.assertTrue(results[0][0])
        kwargs = mock_run.call_args.kwargs
        self.assertEqual(kwargs.get("encoding"), "utf-8")
        self.assertEqual(kwargs.get("errors"), "replace")
        if os.name == "nt":
            self.assertEqual(kwargs.get("creationflags"), subprocess.CREATE_NO_WINDOW)

    # --- H2 & H3: InfoFetcherThread ---
    def test_info_fetcher_ranking_precedence_null_info_playlist_and_thumb_limits(self):
        from core_engine import InfoFetcherThread

        # 1. None info guarded cleanly
        errors = []
        f_none = InfoFetcherThread("https://youtu.be/missing")
        f_none.error_signal.connect(errors.append)

        class NoneYDL:
            def __init__(self, opts):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=False):
                return None

        with patch("core_engine.yt_dlp.YoutubeDL", NoneYDL):
            f_none.run()
        self.assertEqual(len(errors), 1)
        self.assertTrue(len(errors[0]) > 0)

        # 2. Playlist URL sets extract_flat='in_playlist' and ranks video formats + audio precedence + safe title + thumb cap
        captured_opts = {}
        fake_info = {
            "title": None,
            "duration": 125,
            "thumbnail": "https://img.example.com/t.jpg",
            "formats": [
                {"format_id": "248", "vcodec": "vp9", "acodec": "none", "height": 1080, "ext": "webm", "tbr": 1200},
                {"format_id": "137", "vcodec": "avc1.640028", "acodec": "none", "height": 1080, "ext": "mp4", "tbr": 2500},
                {"format_id": "249", "vcodec": "none", "acodec": "opus", "abr": 0, "ext": "webm", "format_note": None},
                {"format_id": "140", "vcodec": "none", "acodec": "mp4a", "abr": 128, "ext": "m4a", "format_note": None},
            ],
        }

        class MockYDL:
            def __init__(self, opts):
                captured_opts.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=False):
                return fake_info

        seen_thumb_call = {}

        class BigThumbResp:
            def read(self, n=-1):
                seen_thumb_call["read_limit"] = n
                return b"x" * 100

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def fake_urlopen(req, timeout=None):
            seen_thumb_call["is_request"] = hasattr(req, "headers")
            seen_thumb_call["timeout"] = timeout
            return BigThumbResp()

        emitted = []
        f = InfoFetcherThread("https://www.youtube.com/playlist?list=PL123")
        f.info_signal.connect(emitted.append)
        with patch("core_engine.yt_dlp.YoutubeDL", MockYDL), patch("core_engine.urllib.request.urlopen", side_effect=fake_urlopen):
            f.run()

        self.assertEqual(captured_opts.get("extract_flat"), "in_playlist")
        self.assertEqual(len(emitted), 1)
        data = emitted[0]
        self.assertEqual(data["title"], "video")
        # Ranked 1080p must pick mp4/h264/higher tbr format 137 over webm 248
        self.assertEqual(data["video_formats"][0]["format_id"], "137")
        # Audio format with abr=0 should have note == 'webm' (not '0kbps')
        audio_by_id = {a["format_id"]: a for a in data["audio_formats"]}
        self.assertEqual(audio_by_id["249"]["note"], "webm")
        self.assertEqual(audio_by_id["140"]["note"], "128kbps")
        # Thumbnail request checks
        self.assertTrue(seen_thumb_call.get("is_request"))
        self.assertEqual(seen_thumb_call.get("timeout"), 10)
        self.assertIsNotNone(seen_thumb_call.get("read_limit"))
        self.assertGreater(seen_thumb_call["read_limit"], 0)
        self.assertLessEqual(seen_thumb_call["read_limit"], 5 * 1024 * 1024 + 1)


class TestUpdaterAndLaunch(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="md_pc_upd_")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_compare_versions_handles_none(self):
        import update_yt_dlp

        self.assertEqual(update_yt_dlp.compare_versions(None, None), 0)
        self.assertEqual(update_yt_dlp.compare_versions(None, "2026.1.1"), -1)
        self.assertEqual(update_yt_dlp.compare_versions("2026.1.1", None), 1)
        self.assertEqual(update_yt_dlp.compare_versions("2026.01.01", "2026.02.01"), -1)

    def test_minimum_version_checked_before_upgrading(self):
        import update_yt_dlp

        with patch.object(update_yt_dlp, "IS_FROZEN", False), \
             patch.object(update_yt_dlp, "get_current_yt_dlp_version", return_value="2025.01.01"), \
             patch.object(update_yt_dlp, "fetch_latest_pypi_release", return_value={"version": "2026.01.01", "wheel_url": None, "sha256": None}), \
             patch.object(update_yt_dlp, "upgrade_yt_dlp_pip") as mock_upgrade:
            res = update_yt_dlp.check_and_upgrade_if_needed(autoupdate=True, minimum_version="2027.01.01")
        mock_upgrade.assert_not_called()
        self.assertFalse(res["upgraded"])

    def test_upgrade_pip_does_not_delete_sys_modules_and_uses_no_window(self):
        import update_yt_dlp

        fake_proc = MagicMock(returncode=0, stdout="ok", stderr="")
        with patch("subprocess.run", return_value=fake_proc) as mock_run:
            ok = update_yt_dlp.upgrade_yt_dlp_pip()
        self.assertTrue(ok)
        self.assertIn("yt_dlp", sys.modules, "Must not delete yt_dlp from sys.modules mid-session")
        if os.name == "nt":
            self.assertEqual(mock_run.call_args.kwargs.get("creationflags"), subprocess.CREATE_NO_WINDOW)

    def test_frozen_wheel_overlay_verifies_sha256_and_extracts(self):
        import update_yt_dlp

        # Build a tiny valid wheel zip in memory
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("yt_dlp/__init__.py", "__version__ = '2026.12.31'\n")
            zf.writestr("yt_dlp/version.py", "__version__ = '2026.12.31'\n")
        whl_bytes = buf.getvalue()
        good_sha = hashlib.sha256(whl_bytes).hexdigest()

        override_dir = os.path.join(self.tmp_dir, "yt_dlp_override")

        def fake_download(url, dest_path, progress_callback=None):
            with open(dest_path, "wb") as f:
                f.write(whl_bytes)
            return True

        # Reject bad SHA256
        with patch.object(update_yt_dlp, "get_override_dir", return_value=override_dir), \
             patch.object(update_yt_dlp, "download_file", side_effect=fake_download):
            ok_bad = update_yt_dlp.install_yt_dlp_wheel_overlay("https://example.com/yt_dlp.whl", "0" * 64, "2026.12.31")
        self.assertFalse(ok_bad)
        self.assertFalse(os.path.exists(os.path.join(override_dir, "yt_dlp", "version.py")))

        # Accept good SHA256
        with patch.object(update_yt_dlp, "get_override_dir", return_value=override_dir), \
             patch.object(update_yt_dlp, "download_file", side_effect=fake_download):
            ok_good = update_yt_dlp.install_yt_dlp_wheel_overlay("https://example.com/yt_dlp.whl", good_sha, "2026.12.31")
        self.assertTrue(ok_good)
        self.assertTrue(os.path.isfile(os.path.join(override_dir, "yt_dlp", "version.py")))

    def test_launch_does_not_run_blocking_update_on_import(self):
        # Inspect launch.py source / import without calling check_and_upgrade_if_needed
        with patch("update_yt_dlp.check_and_upgrade_if_needed") as mock_check:
            if "launch" in sys.modules:
                del sys.modules["launch"]
            import launch
            mock_check.assert_not_called()

        # setup_environment uses sys._MEIPASS when frozen
        fake_meipass = os.path.join(self.tmp_dir, "meipass_dir")
        os.makedirs(fake_meipass, exist_ok=True)
        orig_path = os.environ.get("PATH", "")
        try:
            with patch.object(sys, "frozen", True, create=True), \
                 patch.object(sys, "_MEIPASS", fake_meipass, create=True):
                launch.setup_environment()
            self.assertIn(fake_meipass, os.environ["PATH"].split(os.pathsep))
        finally:
            os.environ["PATH"] = orig_path


class TestUIAndStyles(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="md_pc_ui_")
        self.orig_home = os.path.expanduser("~")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_stylesheets_complete_dark_and_light(self):
        import gui_styles

        self.assertTrue(hasattr(gui_styles, "get_dark_stylesheet"))
        dark = gui_styles.get_dark_stylesheet()
        light = gui_styles.get_light_stylesheet()
        self.assertEqual(gui_styles.get_main_stylesheet(), dark)

        required_selectors = [
            "QMainWindow",
            "QWidget",
            "QFrame#Sidebar",
            "QLabel",
            "QLineEdit",
            "QComboBox",
            "QComboBox QAbstractItemView",
            "QTimeEdit",
            "QPushButton",
            "QPushButton#ActionBtn",
            "QPushButton#CancelBtn",
            "QPushButton#DangerBtn",
            "QCheckBox::indicator",
            "QProgressBar",
            "QTableWidget",
            "QHeaderView::section",
            "QScrollBar",
            "QMessageBox",
        ]
        for sel in required_selectors:
            self.assertIn(sel, dark, f"Dark stylesheet missing {sel}")
            self.assertIn(sel, light, f"Light stylesheet missing {sel}")

    def test_app_ui_no_hardcoded_white_styles_and_theme_persistence(self):
        import app_interface

        # Source must not contain hardcoded dark-only inline font color='white' or #0a0a0a
        with open(os.path.join(PC_ROOT, "app_interface.py"), "r", encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("<font color='white'>", src)
        self.assertNotIn("background: #0a0a0a", src)

        settings_path = os.path.join(self.tmp_dir, "settings.json")
        history_path = os.path.join(self.tmp_dir, "history.json")

        with patch.object(app_interface.MediaDownloaderApp, "_get_settings_path", return_value=settings_path), \
             patch.object(app_interface.MediaDownloaderApp, "_get_history_path", return_value=history_path), \
             patch.object(app_interface.MediaDownloaderApp, "start_background_update_check"):
            win = app_interface.MediaDownloaderApp()
            try:
                self.assertTrue(win.is_dark_theme)
                self.assertIn("Light", win.theme_btn.text())
                dark_manual = win.manual_label.text()

                win.toggle_theme()
                self.assertFalse(win.is_dark_theme)
                self.assertIn("Dark", win.theme_btn.text())
                light_manual = win.manual_label.text()
                self.assertNotEqual(dark_manual, light_manual, "Manual HTML must update on theme toggle")
                self.assertTrue(os.path.isfile(settings_path))

                # Reload new instance -> restores Light theme
                win2 = app_interface.MediaDownloaderApp()
                try:
                    self.assertFalse(win2.is_dark_theme)
                    self.assertIn("Dark", win2.theme_btn.text())
                finally:
                    win2.close()
            finally:
                win.close()

    def test_app_ux_fixes_audio_fallback_cancel_queue_validation_shortcuts_history(self):
        import app_interface

        settings_path = os.path.join(self.tmp_dir, "settings.json")
        history_path = os.path.join(self.tmp_dir, "history.json")

        with patch.object(app_interface.MediaDownloaderApp, "_get_settings_path", return_value=settings_path), \
             patch.object(app_interface.MediaDownloaderApp, "_get_history_path", return_value=history_path), \
             patch.object(app_interface.MediaDownloaderApp, "start_background_update_check"):
            win = app_interface.MediaDownloaderApp()
            try:
                # 1. Audio fallback when audio_formats is empty
                win.current_audio_formats = []
                win.category_combo.setCurrentText("Audio Only")
                win.update_quality_options()
                self.assertGreaterEqual(win.quality_combo.count(), 1)
                self.assertIn("MP3 320kbps", win.quality_combo.itemText(0))

                # 2. Cancel button exists
                self.assertTrue(hasattr(win, "cancel_btn"))

                # 3. on_metadata_error resets ANALYZE LINK
                win.analyze_btn.setEnabled(False)
                win.analyze_btn.setText("Analyzing...")
                with patch.object(QMessageBox, "warning"):
                    win.on_metadata_error("boom")
                self.assertTrue(win.analyze_btn.isEnabled())
                self.assertEqual(win.analyze_btn.text(), "ANALYZE LINK")

                # 4. Queue stores playlist_mode & speed_bytes, updates Process Queue (N), and has Clear Queue
                win.dir_input.setText(self.tmp_dir)
                win.url_input.setText("https://youtu.be/test1")
                win.speed_input.setText("500")
                win.playlist_checkbox.setChecked(True)
                with patch.object(QMessageBox, "information"):
                    win.add_to_queue()
                self.assertEqual(len(win.download_queue), 1)
                self.assertTrue(win.download_queue[0]["playlist_mode"])
                self.assertEqual(win.download_queue[0]["speed_bytes"], 500 * 1024)
                self.assertIn("(1)", win.process_queue_btn.text())
                self.assertTrue(hasattr(win, "clear_queue_btn"))

                # 5. Validation: invalid trim end <= start prevents download (single-clip mode)
                win.playlist_checkbox.setChecked(False)
                win.url_input.setText("https://youtu.be/test1")
                win.dir_input.setText(self.tmp_dir)
                win.trim_checkbox.setChecked(True)
                win.start_time_input.setTime(QTime(0, 1, 0))
                win.end_time_input.setTime(QTime(0, 0, 30))
                with patch.object(QMessageBox, "warning") as mock_warn, \
                     patch("app_interface.DownloadThread") as mock_dt:
                    win.start_download()
                mock_warn.assert_called()
                mock_dt.assert_not_called()

                # 6. Clear History requires confirmation
                win.download_history = [{"title": "A", "category": "Video", "status": "Finished", "path": self.tmp_dir, "url": "https://a"}]
                with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
                    win.clear_history()
                self.assertEqual(len(win.download_history), 1)

                # 7. keyPressEvent Ctrl+D does NOT trigger on User Manual tab
                win.switch_page(2)
                with patch.object(win, "start_download") as mock_sd:
                    ev = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)
                    win.keyPressEvent(ev)
                mock_sd.assert_not_called()

                # 8. retry_download retries current_task directly, NOT fetch_metadata
                win.current_task = {
                    "url": "https://youtu.be/retry1",
                    "save_path": self.tmp_dir,
                    "title": "RetryClip",
                    "category": "Video",
                    "trim_enabled": False,
                    "start_time": "00:00:00",
                    "end_time": "00:00:00",
                    "format_id": "137",
                    "download_thumbnail": False,
                }
                with patch.object(win, "fetch_metadata") as mock_fetch, \
                     patch("app_interface.DownloadThread") as mock_dt:
                    mock_dt.return_value = MagicMock()
                    win.retry_download()
                mock_fetch.assert_not_called()
                mock_dt.assert_called_once()

                # 9. URL change resets stale metadata (title/formats/thumbnail)
                win.current_video_formats = [{"format_id": "137", "height": 1080, "ext": "mp4"}]
                win.title_input.setText("Old Title")
                win.url_input.setText("https://youtu.be/new_video_id")
                self.assertEqual(win.current_video_formats, [])
                self.assertEqual(win.title_input.text(), "")
                self.assertEqual(win.thumb_label.text(), "Preview Thumbnail")

                # 10. load_from_history switches to Link Analyzer and fetches metadata
                win.switch_page(1)
                with patch.object(win, "fetch_metadata") as mock_fetch:
                    win.load_from_history("https://youtu.be/from_hist")
                self.assertEqual(win.stack.currentIndex(), 0)
                self.assertEqual(win.url_input.text(), "https://youtu.be/from_hist")
                mock_fetch.assert_called_once()

                # 11. check_updates runs asynchronously via UpdateCheckThread
                with patch("app_interface.UpdateCheckThread") as mock_ut:
                    mock_inst = MagicMock()
                    mock_ut.return_value = mock_inst
                    win.check_updates()
                    mock_ut.assert_called_once_with(silent=False)
                    mock_inst.start.assert_called_once()

                # 12. Queue summary tracks succeeded/failed counts and unanalyzed title isn't literal 'video'
                win.download_queue.clear()
                win.url_input.setText("https://youtu.be/q1")
                win.title_input.clear()
                win.trim_checkbox.setChecked(False)
                win.dir_input.setText(self.tmp_dir)
                with patch.object(QMessageBox, "information"):
                    win.add_to_queue()
                self.assertEqual(win.download_queue[0]["title"], "")

                # 13. closeEvent cancels active worker cleanly
                fake_worker = MagicMock()
                fake_worker.isRunning.return_value = True
                win.current_worker = fake_worker
                win.close()
                fake_worker.cancel.assert_called_once()
                fake_worker.wait.assert_called()
            finally:
                win.current_worker = None
                win.close()

    def test_info_fetcher_has_no_download_thumbnail_or_awake_call(self):
        from core_engine import InfoFetcherThread

        f = InfoFetcherThread("https://youtu.be/abc")
        self.assertFalse(hasattr(f, "download_thumbnail"))
        with patch("core_engine._set_windows_awake") as mock_awake, \
             patch("core_engine.yt_dlp.YoutubeDL") as mock_ydl:
            mock_ydl.return_value.__enter__.return_value.extract_info.return_value = {"title": "OK", "formats": []}
            f.run()
        mock_awake.assert_not_called()

    def test_update_throttle_24h_and_override_sys_path(self):
        import update_yt_dlp
        import launch

        ts_file = os.path.join(self.tmp_dir, "last_update_check.json")
        with patch.object(update_yt_dlp, "get_update_timestamp_file", return_value=ts_file):
            self.assertTrue(update_yt_dlp.should_run_background_update_check(24))
            update_yt_dlp.record_update_check_timestamp()
            self.assertFalse(update_yt_dlp.should_run_background_update_check(24))
            # Backdate 25 hours
            with open(ts_file, "w", encoding="utf-8") as f:
                json.dump({"last_check": time.time() - 25 * 3600}, f)
            self.assertTrue(update_yt_dlp.should_run_background_update_check(24))

        fake_local = os.path.join(self.tmp_dir, "LocalAppData")
        override_pkg = os.path.join(fake_local, "Media Downloader by Yash", "yt_dlp_override", "yt_dlp")
        os.makedirs(override_pkg, exist_ok=True)
        override_root = os.path.dirname(override_pkg)
        orig_sys_path = list(sys.path)
        try:
            with patch.dict(os.environ, {"LOCALAPPDATA": fake_local}):
                launch.setup_yt_dlp_override()
            self.assertEqual(sys.path[0], override_root)
        finally:
            sys.path[:] = orig_sys_path

    def test_resource_path_uses_file_dir_not_cwd(self):
        import app_interface

        orig_cwd = os.getcwd()
        try:
            os.chdir(self.tmp_dir)
            p = app_interface.resource_path("assets/logo.png")
            self.assertTrue(os.path.normpath(p).startswith(os.path.normpath(PC_ROOT)))
        finally:
            os.chdir(orig_cwd)


class TestPackagingAndCI(unittest.TestCase):
    def test_pyinstaller_spec_fixed(self):
        with open(os.path.join(PC_ROOT, "Media Downloader by Yash.spec"), "r", encoding="utf-8") as f:
            spec = f.read()
        self.assertIn("collect_all('yt_dlp_ejs')", spec)
        self.assertIn("collect_data_files('certifi')", spec)
        self.assertIn("optimize=1", spec)
        self.assertNotIn("yt-dlp.exe", spec)
        self.assertNotIn("('assets', 'assets')", spec)
        self.assertIn("logo.png", spec)
        self.assertIn("logo.ico", spec)

    def test_inno_setup_script_fixed(self):
        with open(os.path.join(PC_ROOT, "installer.iss"), "r", encoding="utf-8") as f:
            iss = f.read()
        self.assertIn("#ifndef MyAppVersion", iss)
        self.assertIn("2.2.0", iss)
        self.assertIn("ArchitecturesAllowed=x64compatible", iss)
        self.assertIn("ArchitecturesInstallIn64BitMode=x64compatible", iss)
        self.assertIn("CloseApplications=force", iss)
        self.assertIn("[InstallDelete]", iss)
        self.assertIn("[UninstallDelete]", iss)

    def test_github_workflow_fixed(self):
        with open(os.path.join(PC_ROOT, ".github", "workflows", "pc-release.yml"), "r", encoding="utf-8") as f:
            wf = f.read()
        self.assertIn("/DMyAppVersion=", wf)
        self.assertIn("unittest", wf)
        self.assertNotIn("spotdl", wf)
        self.assertNotIn("pillow", wf)
        self.assertNotIn("yt-dlp.exe", wf)


if __name__ == "__main__":
    unittest.main()
