# app_interface.py - Main User Interface and Logic Orchestration

import json
import os
import sys

from PyQt6.QtCore import Qt, QThread, QTime, QTimer, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QDesktopServices, QIcon, QImage, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from core_engine import DownloadThread, InfoFetcherThread
from gui_styles import get_dark_stylesheet, get_light_stylesheet, render_manual_html


def resource_path(relative_path):
    """Get absolute path to resource, works both in dev and PyInstaller frozen builds."""
    if getattr(sys, "frozen", False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def _atomic_write_json(path, payload):
    """Write JSON atomically using UTF-8 encoding."""
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


class UpdateCheckThread(QThread):
    finished_signal = pyqtSignal(dict, bool)
    error_signal = pyqtSignal(str, bool)

    def __init__(self, silent=False):
        super().__init__()
        self.silent = silent

    def run(self):
        try:
            from update_yt_dlp import check_and_upgrade_if_needed
            result = check_and_upgrade_if_needed(autoupdate=True)
            self.finished_signal.emit(result, self.silent)
        except Exception as e:
            self.error_signal.emit(str(e), self.silent)


class MediaDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Media Downloader by Yash v2.2")

        logo_path = resource_path("assets/logo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        self.setMinimumSize(1100, 720)

        self.current_worker = None
        self.info_fetcher = None
        self.update_thread = None
        self.current_task = None
        self._suppress_url_reset = False

        self.current_video_formats = []
        self.current_audio_formats = []

        self.settings_file = self._get_settings_path()
        self.history_file = self._get_history_path()
        self.download_history = []

        self.is_dark_theme = self._load_theme_preference()
        self.download_queue = []
        self.is_processing_queue = False
        self.queue_succeeded = 0
        self.queue_failed = 0

        self.init_ui()
        self.apply_theme()
        self.load_history()
        self._update_queue_controls()

        # Run non-blocking background update check shortly after window displays (throttled to 24h)
        QTimer.singleShot(1500, self.start_background_update_check)

    def _get_settings_path(self):
        return os.path.join(os.path.expanduser("~"), ".media_downloader_settings.json")

    def _get_history_path(self):
        return os.path.join(os.path.expanduser("~"), ".media_downloader_history_v2.json")

    def _load_theme_preference(self):
        try:
            if os.path.isfile(self.settings_file):
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                theme = str(data.get("theme", "dark")).lower()
                return theme != "light"
        except Exception:
            pass
        return True

    def _save_theme_preference(self):
        try:
            data = {}
            if os.path.isfile(self.settings_file):
                try:
                    with open(self.settings_file, "r", encoding="utf-8") as f:
                        data = json.load(f) or {}
                except Exception:
                    data = {}
            data["theme"] = "dark" if self.is_dark_theme else "light"
            _atomic_write_json(self.settings_file, data)
        except Exception:
            pass

    def init_ui(self):
        """Creates the modern sidenav sidebar workspace."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Sidebar ---
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        sidebar_layout.setContentsMargins(6, 12, 6, 12)
        sidebar_layout.setSpacing(4)

        logo_path = resource_path("assets/logo.png")
        if os.path.exists(logo_path):
            logo_label = QLabel()
            logo_label.setPixmap(
                QPixmap(logo_path).scaled(
                    148,
                    148,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sidebar_layout.addWidget(logo_label)

        title_label = QLabel("Media Downloader\nby Yash")
        title_label.setObjectName("SidebarTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(title_label)

        self.nav_buttons = []
        nav_items = [
            ("Link Analyzer", 0),
            ("Finished Clips", 1),
            ("User Manual", 2),
        ]

        for text, index in nav_items:
            btn = QPushButton(text)
            btn.setProperty("index", index)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setProperty("class", "NavButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(self.switch_page)
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        self.nav_buttons[0].setChecked(True)
        sidebar_layout.addStretch()

        support_btn = QPushButton("☕ Support My Work")
        support_btn.setProperty("class", "SidebarOutlineBtn")
        support_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        support_btn.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Support",
                "Thank you for using Media Downloader by Yash! You can reach out via Instagram or GitHub for support details.",
            )
        )
        sidebar_layout.addWidget(support_btn)

        self.update_btn = QPushButton("Check for Updates")
        self.update_btn.setProperty("class", "SidebarOutlineBtn")
        self.update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_btn.clicked.connect(self.check_updates)
        sidebar_layout.addWidget(self.update_btn)

        self.theme_btn = QPushButton("☀ Switch to Light Mode")
        self.theme_btn.setProperty("class", "SidebarOutlineBtn")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.clicked.connect(self.toggle_theme)
        sidebar_layout.addWidget(self.theme_btn)

        greeting_label = QLabel("Thank you for using Media Downloader by Yash\nCreated by Yashpal Singh")
        greeting_label.setObjectName("GreetingLabel")
        greeting_label.setWordWrap(True)
        greeting_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(greeting_label)

        main_layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.page_link_analyzer = self.create_analyzer_page()
        self.page_finished = self.create_finished_page()
        self.page_manual = self.create_manual_page()

        self.stack.addWidget(self.page_link_analyzer)
        self.stack.addWidget(self.page_finished)
        self.stack.addWidget(self.page_manual)
        main_layout.addWidget(self.stack)

    def apply_theme(self):
        """Apply Dark or Light stylesheet and refresh theme-dependent widgets."""
        if self.is_dark_theme:
            self.setStyleSheet(get_dark_stylesheet())
            self.theme_btn.setText("☀ Switch to Light Mode")
        else:
            self.setStyleSheet(get_light_stylesheet())
            self.theme_btn.setText("🌙 Switch to Dark Mode")
        if hasattr(self, "manual_label"):
            self.manual_label.setText(render_manual_html(self.is_dark_theme))

    def toggle_theme(self):
        """Toggle between Dark and Light themes and persist preference."""
        self.is_dark_theme = not self.is_dark_theme
        self.apply_theme()
        self._save_theme_preference()

    def switch_page(self, arg=None):
        if isinstance(arg, int):
            self.stack.setCurrentIndex(arg)
            if 0 <= arg < len(self.nav_buttons):
                self.nav_buttons[arg].setChecked(True)
        else:
            btn = self.sender()
            if btn:
                target_index = btn.property("index")
                if target_index is not None:
                    self.stack.setCurrentIndex(target_index)

    def create_analyzer_page(self):
        page = QWidget()
        page.setObjectName("PageContent")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        h_label = QLabel("Link Analyzer")
        h_label.setProperty("class", "HeaderLabel")
        layout.addWidget(h_label)

        url_h_layout = QHBoxLayout()
        url_h_layout.setSpacing(8)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste link here...")
        self.url_input.textChanged.connect(self._on_url_changed)

        paste_btn = QPushButton("Paste")
        paste_btn.setFixedWidth(74)
        paste_btn.clicked.connect(lambda: self.url_input.setText(QApplication.clipboard().text().strip()))

        clear_url_btn = QPushButton("Clear")
        clear_url_btn.setFixedWidth(70)
        clear_url_btn.clicked.connect(self.url_input.clear)

        self.analyze_btn = QPushButton("ANALYZE LINK")
        self.analyze_btn.setObjectName("ActionBtn")
        self.analyze_btn.setFixedWidth(155)
        self.analyze_btn.clicked.connect(self.fetch_metadata)

        url_h_layout.addWidget(self.url_input)
        url_h_layout.addWidget(paste_btn)
        url_h_layout.addWidget(clear_url_btn)
        url_h_layout.addWidget(self.analyze_btn)
        layout.addLayout(url_h_layout)

        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(16)
        self.thumb_label = QLabel("Preview Thumbnail")
        self.thumb_label.setObjectName("ThumbnailPreview")
        self.thumb_label.setFixedSize(320, 180)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        meta_layout.addWidget(self.thumb_label)

        info_v_layout = QVBoxLayout()
        info_v_layout.setSpacing(6)
        title_label = QLabel("File Title:")
        title_label.setProperty("class", "SectionLabel")
        info_v_layout.addWidget(title_label)
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Auto-detected from link (optional)")
        info_v_layout.addWidget(self.title_input)

        cat_label = QLabel("Extraction Category:")
        cat_label.setProperty("class", "SectionLabel")
        info_v_layout.addWidget(cat_label)
        self.category_combo = QComboBox()
        self.category_combo.addItems(["Video", "Audio Only", "Video-Only (No Sound)"])
        self.category_combo.currentIndexChanged.connect(self.update_quality_options)
        info_v_layout.addWidget(self.category_combo)

        quality_label = QLabel("Preferred Quality:")
        quality_label.setProperty("class", "SectionLabel")
        info_v_layout.addWidget(quality_label)
        self.quality_combo = QComboBox()
        info_v_layout.addWidget(self.quality_combo)
        meta_layout.addLayout(info_v_layout)
        layout.addLayout(meta_layout)

        trim_layout = QHBoxLayout()
        trim_layout.setSpacing(8)
        self.trim_checkbox = QCheckBox("Fast Trim (downloads only selected clip)")
        start_lbl = QLabel("Start:")
        self.start_time_input = QTimeEdit(QTime(0, 0, 0))
        self.start_time_input.setDisplayFormat("HH:mm:ss")
        self.start_time_input.setFixedWidth(115)
        end_lbl = QLabel("End:")
        self.end_time_input = QTimeEdit(QTime(0, 0, 0))
        self.end_time_input.setDisplayFormat("HH:mm:ss")
        self.end_time_input.setFixedWidth(115)
        trim_layout.addWidget(self.trim_checkbox)
        trim_layout.addSpacing(12)
        trim_layout.addWidget(start_lbl)
        trim_layout.addWidget(self.start_time_input)
        trim_layout.addSpacing(8)
        trim_layout.addWidget(end_lbl)
        trim_layout.addWidget(self.end_time_input)
        trim_layout.addStretch()
        layout.addLayout(trim_layout)

        dir_layout = QHBoxLayout()
        dir_layout.setSpacing(8)
        dir_label = QLabel("Save Folder:")
        dir_label.setProperty("class", "SectionLabel")
        self.dir_input = QLineEdit(os.path.join(os.path.expanduser("~"), "Downloads"))
        self.browse_btn = QPushButton("Browse")
        self.browse_btn.setFixedWidth(90)
        self.browse_btn.clicked.connect(self.browse_directory)
        dir_layout.addWidget(dir_label)
        dir_layout.addWidget(self.dir_input)
        dir_layout.addWidget(self.browse_btn)
        layout.addLayout(dir_layout)

        options_layout = QHBoxLayout()
        options_layout.setSpacing(16)
        self.playlist_checkbox = QCheckBox("Playlist Mode (download entire playlist)")
        self.thumb_download_checkbox = QCheckBox("Download Thumbnail (.jpg)")
        speed_label = QLabel("Speed Limit (KB/s, 0=unlimited):")
        self.speed_input = QLineEdit("0")
        self.speed_input.setFixedWidth(85)
        options_layout.addWidget(self.playlist_checkbox)
        options_layout.addWidget(self.thumb_download_checkbox)
        options_layout.addStretch()
        options_layout.addWidget(speed_label)
        options_layout.addWidget(self.speed_input)
        layout.addLayout(options_layout)

        queue_layout = QHBoxLayout()
        queue_layout.setSpacing(8)
        self.queue_btn = QPushButton("Add to Queue")
        self.queue_btn.clicked.connect(self.add_to_queue)
        self.process_queue_btn = QPushButton("Process Queue")
        self.process_queue_btn.clicked.connect(self.process_queue)
        self.clear_queue_btn = QPushButton("Clear Queue")
        self.clear_queue_btn.clicked.connect(self.clear_queue)
        queue_layout.addWidget(self.queue_btn)
        queue_layout.addWidget(self.process_queue_btn)
        queue_layout.addWidget(self.clear_queue_btn)
        layout.addLayout(queue_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("StatusLabel")
        layout.addWidget(self.status_label)

        layout.addStretch()

        action_layout = QHBoxLayout()
        action_layout.setSpacing(10)
        self.run_btn = QPushButton("DOWNLOAD NOW")
        self.run_btn.setObjectName("ActionBtn")
        self.run_btn.clicked.connect(self.start_download)

        self.cancel_btn = QPushButton("Cancel Download")
        self.cancel_btn.setObjectName("CancelBtn")
        self.cancel_btn.setFixedWidth(160)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_download)

        action_layout.addWidget(self.run_btn)
        action_layout.addWidget(self.cancel_btn)
        layout.addLayout(action_layout)

        self.update_quality_options()
        return page

    def create_finished_page(self):
        page = QWidget()
        page.setObjectName("PageContent")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        h_label = QLabel("Finished Clips & History")
        h_label.setProperty("class", "HeaderLabel")
        layout.addWidget(h_label)

        self.finished_table = QTableWidget(0, 5)
        self.finished_table.verticalHeader().setVisible(False)
        self.finished_table.setAlternatingRowColors(True)
        self.finished_table.setHorizontalHeaderLabels(["File Name", "Category", "Status", "Save Path", "Actions"])

        self.finished_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.finished_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.finished_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        header = self.finished_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)

        self.finished_table.setColumnWidth(1, 130)
        self.finished_table.setColumnWidth(2, 90)
        self.finished_table.setColumnWidth(3, 210)
        self.finished_table.setColumnWidth(4, 180)

        layout.addWidget(self.finished_table)

        clear_btn = QPushButton("Clear History")
        clear_btn.setObjectName("DangerBtn")
        clear_btn.clicked.connect(self.clear_history)
        layout.addWidget(clear_btn, alignment=Qt.AlignmentFlag.AlignRight)
        return page

    def create_manual_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content.setObjectName("PageContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        h_label = QLabel("How to Use - Detailed Guide")
        h_label.setProperty("class", "HeaderLabel")
        layout.addWidget(h_label)

        self.manual_label = QLabel(render_manual_html(self.is_dark_theme))
        self.manual_label.setWordWrap(True)
        self.manual_label.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(self.manual_label)

        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def _on_url_changed(self, _text):
        """Clear stale metadata when the user enters a different URL."""
        if self._suppress_url_reset:
            return
        self.current_video_formats = []
        self.current_audio_formats = []
        self.title_input.clear()
        self.thumb_label.setPixmap(QPixmap())
        self.thumb_label.setText("Preview Thumbnail")
        self.start_time_input.setTime(QTime(0, 0, 0))
        self.end_time_input.setTime(QTime(0, 0, 0))
        self.update_quality_options()

    def browse_directory(self):
        p = QFileDialog.getExistingDirectory(self, "Select Save Folder", self.dir_input.text())
        if p:
            self.dir_input.setText(p)

    def _is_download_active(self):
        return self.current_worker is not None and self.current_worker.isRunning()

    def _is_analyzer_active(self):
        return self.info_fetcher is not None and self.info_fetcher.isRunning()

    def _parse_speed_bytes(self):
        try:
            speed_kb = int(self.speed_input.text().strip() or 0)
        except ValueError:
            speed_kb = 0
        return speed_kb * 1024 if speed_kb > 0 else None

    def _validate_download_inputs(self, url, save_path, trim_enabled, start_qtime, end_qtime, playlist_mode):
        if not url:
            QMessageBox.warning(self, "Empty URL", "Please paste a media URL first.")
            return False
        if not save_path or not os.path.isdir(save_path):
            QMessageBox.warning(self, "Invalid Folder", f"Please choose an existing save folder.\nInvalid path: {save_path}")
            return False
        if trim_enabled and not playlist_mode:
            if end_qtime <= start_qtime:
                QMessageBox.warning(self, "Invalid Trim Range", "End time must be greater than Start time for Fast Trim.")
                return False
        return True

    def fetch_metadata(self):
        if self._is_analyzer_active():
            return
        u = self.url_input.text().strip()
        if not u:
            QMessageBox.warning(self, "Empty URL", "Please paste a URL to analyze.")
            return
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.setText("Analyzing...")
        self.status_label.setText("Analyzing link...")
        self.info_fetcher = InfoFetcherThread(u)
        self.info_fetcher.info_signal.connect(self.on_metadata_fetched)
        self.info_fetcher.error_signal.connect(self.on_metadata_error)
        self.info_fetcher.start()

    @pyqtSlot(dict)
    def on_metadata_fetched(self, d):
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("ANALYZE LINK")
        self.status_label.setText("Analysis complete. Ready to download.")
        self.title_input.setText(d.get("title") or "video")
        self.start_time_input.setTime(QTime(0, 0, 0))
        end_qtime = QTime.fromString(d.get("duration_str", "00:00:00"), "HH:mm:ss")
        self.end_time_input.setTime(end_qtime if end_qtime.isValid() else QTime(0, 0, 0))
        self.current_video_formats = d.get("video_formats", [])
        self.current_audio_formats = d.get("audio_formats", [])
        if d.get("is_playlist"):
            self.playlist_checkbox.setChecked(True)
        self.update_quality_options()
        if d.get("thumbnail_data"):
            img = QImage()
            if img.loadFromData(d["thumbnail_data"]):
                self.thumb_label.setPixmap(
                    QPixmap.fromImage(img).scaled(
                        320,
                        180,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )

    def update_quality_options(self):
        cat = self.category_combo.currentText()
        self.quality_combo.clear()
        if "Audio" in cat:
            if self.current_audio_formats:
                for f in self.current_audio_formats:
                    lbl = f"{f['abr']}kbps" if f.get("abr") else f.get("note", "Audio")
                    ext = f.get("ext") or "audio"
                    self.quality_combo.addItem(f"{lbl} ({ext})", f.get("format_id"))
            else:
                self.quality_combo.addItem("Best Available (MP3 320kbps)", None)
        else:
            if self.current_video_formats:
                for f in self.current_video_formats:
                    self.quality_combo.addItem(f"{f['height']}p ({f.get('ext', 'mp4')})", f.get("format_id"))
            else:
                self.quality_combo.addItem("Best Available", None)

    @pyqtSlot(str)
    def on_metadata_error(self, e):
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("ANALYZE LINK")
        self.status_label.setText("Ready")
        QMessageBox.warning(self, "Analysis Error", e)

    def _set_download_busy(self, busy: bool):
        self.run_btn.setEnabled(not busy)
        self.process_queue_btn.setEnabled((not busy) and bool(self.download_queue))
        self.cancel_btn.setVisible(busy)
        self.cancel_btn.setEnabled(busy)
        if not busy:
            self.progress_bar.setVisible(False)
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)

    def _launch_download_task(self, task, speed_bytes=None, playlist_mode=False, is_queue=False):
        self.current_task = task
        self._set_download_busy(True)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(True)
        self.status_label.setText("Connecting...")

        self.current_worker = DownloadThread(
            task,
            speed_limit=speed_bytes,
            playlist_mode=playlist_mode,
        )
        self.current_worker.progress_signal.connect(self.update_progress)
        if is_queue:
            self.current_worker.finished_signal.connect(self.on_queue_download_finished)
        else:
            self.current_worker.finished_signal.connect(self.on_download_finished)
        self.current_worker.start()

    def start_download(self):
        if self._is_download_active() or self.is_processing_queue:
            QMessageBox.information(self, "Download Active", "A download is already in progress.")
            return

        u = self.url_input.text().strip()
        save_path = self.dir_input.text().strip()
        trim_enabled = self.trim_checkbox.isChecked()
        playlist_mode = self.playlist_checkbox.isChecked()
        start_qt = self.start_time_input.time()
        end_qt = self.end_time_input.time()

        if not self._validate_download_inputs(u, save_path, trim_enabled, start_qt, end_qt, playlist_mode):
            return

        task = {
            "url": u,
            "save_path": save_path,
            "title": self.title_input.text().strip(),
            "category": self.category_combo.currentText(),
            "trim_enabled": trim_enabled,
            "start_time": start_qt.toString("HH:mm:ss"),
            "end_time": end_qt.toString("HH:mm:ss"),
            "format_id": self.quality_combo.currentData(),
            "download_thumbnail": self.thumb_download_checkbox.isChecked(),
            "speed_bytes": self._parse_speed_bytes(),
            "playlist_mode": playlist_mode,
        }
        self._launch_download_task(
            task,
            speed_bytes=task["speed_bytes"],
            playlist_mode=task["playlist_mode"],
            is_queue=False,
        )

    def cancel_download(self):
        if self.current_worker is not None:
            self.cancel_btn.setEnabled(False)
            self.status_label.setText("Cancelling download...")
            self.current_worker.cancel()
        if self.is_processing_queue:
            self.download_queue.clear()
            self._update_queue_controls()

    @pyqtSlot(dict)
    def update_progress(self, d):
        percent = d.get("percent", -1)
        stage = d.get("stage", "Downloading...")
        if percent < 0:
            self.progress_bar.setRange(0, 0)
        else:
            if self.progress_bar.maximum() == 0:
                self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(int(percent))
        parts = [stage]
        if d.get("speed"):
            parts.append(f"Speed: {d['speed']}")
        if d.get("eta"):
            parts.append(f"ETA: {d['eta']}")
        self.status_label.setText("  |  ".join(parts))

    @pyqtSlot(bool, str)
    def on_download_finished(self, s, msg):
        self._set_download_busy(False)
        self.status_label.setText("Ready")
        cancelled = (not s) and ("cancelled" in msg.lower())
        status = "Finished" if s else ("Cancelled" if cancelled else "Failed")
        task = self.current_task or {}
        display_title = task.get("title") or task.get("url") or "Media"
        self.add_to_history(
            display_title,
            task.get("category", "Video"),
            status,
            task.get("save_path", ""),
            task.get("url", ""),
        )

        if cancelled:
            QMessageBox.information(self, "Download Cancelled", msg)
        elif not s:
            reply = QMessageBox.question(
                self,
                "Download Failed",
                f"{msg}\n\nWould you like to retry this download?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.retry_download()
        else:
            QMessageBox.information(self, "Result", msg)

    def retry_download(self, task=None):
        """Retry the last (or provided) download task directly without re-running metadata fetch."""
        if self._is_download_active() or self.is_processing_queue:
            return
        target = task or self.current_task
        if not target:
            return
        self._launch_download_task(
            target,
            speed_bytes=target.get("speed_bytes"),
            playlist_mode=bool(target.get("playlist_mode", False)),
            is_queue=False,
        )

    def load_from_history(self, url):
        """Load a historical URL into the Link Analyzer and fetch its metadata."""
        if not url:
            return
        self.switch_page(0)
        self.url_input.setText(url)
        self.fetch_metadata()

    def open_folder(self, folder_path):
        if folder_path and os.path.isdir(folder_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder_path))
        else:
            QMessageBox.warning(self, "Folder Not Found", f"The folder no longer exists:\n{folder_path}")

    # --- Asynchronous Update Checker ---

    def start_background_update_check(self):
        """Run a throttled (24h) background yt-dlp update check without blocking startup."""
        try:
            from update_yt_dlp import should_run_background_update_check
            if not should_run_background_update_check(interval_hours=24):
                return
        except Exception:
            return
        if self.update_thread is not None and self.update_thread.isRunning():
            return
        self.update_thread = UpdateCheckThread(silent=True)
        self.update_thread.finished_signal.connect(self._on_update_check_finished)
        self.update_thread.error_signal.connect(self._on_update_check_error)
        self.update_thread.start()

    def check_updates(self):
        """Manually trigger an asynchronous yt-dlp update check."""
        if self.update_thread is not None and self.update_thread.isRunning():
            QMessageBox.information(self, "Update Check", "An update check is already running.")
            return
        self.update_btn.setEnabled(False)
        self.update_btn.setText("Checking...")
        self.update_thread = UpdateCheckThread(silent=False)
        self.update_thread.finished_signal.connect(self._on_update_check_finished)
        self.update_thread.error_signal.connect(self._on_update_check_error)
        self.update_thread.start()

    @pyqtSlot(dict, bool)
    def _on_update_check_finished(self, result, silent):
        self.update_btn.setEnabled(True)
        self.update_btn.setText("Check for Updates")
        msg = result.get("message", "Update check completed.")
        if silent:
            if result.get("upgraded"):
                self.status_label.setText(msg)
        else:
            QMessageBox.information(self, "Update Check", msg)

    @pyqtSlot(str, bool)
    def _on_update_check_error(self, err, silent):
        self.update_btn.setEnabled(True)
        self.update_btn.setText("Check for Updates")
        if not silent:
            QMessageBox.warning(self, "Update Error", f"Could not check for updates: {err}")

    # --- History Management ---

    def add_to_history(self, t, c, s, p, u):
        self.download_history.append({"title": t, "category": c, "status": s, "path": p, "url": u})
        self.save_history()
        self.refresh_history_table()

    def refresh_history_table(self):
        self.finished_table.setRowCount(0)
        for e in reversed(self.download_history):
            row = self.finished_table.rowCount()
            self.finished_table.insertRow(row)
            self.finished_table.setRowHeight(row, 40)
            for col, val in enumerate([e.get("title", ""), e.get("category", ""), e.get("status", ""), e.get("path", "")]):
                item = QTableWidgetItem(str(val))
                item.setToolTip(str(val))
                self.finished_table.setItem(row, col, item)

            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(4, 2, 4, 2)
            actions_layout.setSpacing(6)

            open_btn = QPushButton("Open Folder")
            open_btn.clicked.connect(lambda _, path=e.get("path", ""): self.open_folder(path))

            load_btn = QPushButton("Load")
            load_btn.clicked.connect(lambda _, u=e.get("url", ""): self.load_from_history(u))

            actions_layout.addWidget(open_btn)
            actions_layout.addWidget(load_btn)
            self.finished_table.setCellWidget(row, 4, actions_widget)

    def load_history(self):
        if os.path.isfile(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self.download_history = data
                    self.refresh_history_table()
            except Exception:
                pass

    def save_history(self):
        try:
            _atomic_write_json(self.history_file, self.download_history)
        except Exception:
            pass

    def clear_history(self):
        if not self.download_history:
            return
        reply = QMessageBox.question(
            self,
            "Clear History",
            "Are you sure you want to clear all download history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.download_history = []
            self.save_history()
            self.refresh_history_table()

    # --- Batch Download Queue ---

    def _update_queue_controls(self):
        count = len(self.download_queue)
        if count > 0:
            self.process_queue_btn.setText(f"Process Queue ({count})")
        else:
            self.process_queue_btn.setText("Process Queue")
        self.process_queue_btn.setEnabled((not self.is_processing_queue) and (not self._is_download_active()) and count > 0)
        self.clear_queue_btn.setEnabled((not self.is_processing_queue) and count > 0)

    def add_to_queue(self):
        """Add current URL & settings to the batch download queue."""
        u = self.url_input.text().strip()
        save_path = self.dir_input.text().strip()
        trim_enabled = self.trim_checkbox.isChecked()
        playlist_mode = self.playlist_checkbox.isChecked()
        start_qt = self.start_time_input.time()
        end_qt = self.end_time_input.time()

        if not self._validate_download_inputs(u, save_path, trim_enabled, start_qt, end_qt, playlist_mode):
            return

        self.download_queue.append({
            "url": u,
            "title": self.title_input.text().strip(),
            "category": self.category_combo.currentText(),
            "format_id": self.quality_combo.currentData(),
            "trim_enabled": trim_enabled,
            "start_time": start_qt.toString("HH:mm:ss"),
            "end_time": end_qt.toString("HH:mm:ss"),
            "save_path": save_path,
            "download_thumbnail": self.thumb_download_checkbox.isChecked(),
            "playlist_mode": playlist_mode,
            "speed_bytes": self._parse_speed_bytes(),
        })
        self._update_queue_controls()
        QMessageBox.information(self, "Added to Queue", f"Added to queue. Total items: {len(self.download_queue)}")

    def clear_queue(self):
        if self.is_processing_queue or not self.download_queue:
            return
        self.download_queue.clear()
        self._update_queue_controls()

    def process_queue(self):
        """Process all items in the download queue sequentially."""
        if not self.download_queue:
            QMessageBox.information(self, "Empty Queue", "No items in queue. Add items first.")
            return
        if self.is_processing_queue or self._is_download_active():
            QMessageBox.information(self, "Already Running", "A download or queue is already running.")
            return
        self.is_processing_queue = True
        self.queue_succeeded = 0
        self.queue_failed = 0
        self._update_queue_controls()
        self.process_next_in_queue()

    def process_next_in_queue(self):
        """Process the next item in the queue."""
        if not self.download_queue:
            self.is_processing_queue = False
            self._set_download_busy(False)
            self.status_label.setText("Ready")
            self._update_queue_controls()
            QMessageBox.information(
                self,
                "Queue Complete",
                f"Queue finished!\nSucceeded: {self.queue_succeeded}\nFailed / Cancelled: {self.queue_failed}",
            )
            return

        task = self.download_queue.pop(0)
        self._update_queue_controls()

        self._suppress_url_reset = True
        try:
            self.url_input.setText(task["url"])
            self.title_input.setText(task.get("title", ""))
            self.category_combo.setCurrentText(task["category"])
            self.dir_input.setText(task["save_path"])
            st = QTime.fromString(task["start_time"], "HH:mm:ss")
            et = QTime.fromString(task["end_time"], "HH:mm:ss")
            self.start_time_input.setTime(st if st.isValid() else QTime(0, 0, 0))
            self.end_time_input.setTime(et if et.isValid() else QTime(0, 0, 0))
            self.trim_checkbox.setChecked(task["trim_enabled"])
            self.playlist_checkbox.setChecked(bool(task.get("playlist_mode", False)))
        finally:
            self._suppress_url_reset = False

        self._launch_download_task(
            task,
            speed_bytes=task.get("speed_bytes"),
            playlist_mode=bool(task.get("playlist_mode", False)),
            is_queue=True,
        )

    @pyqtSlot(bool, str)
    def on_queue_download_finished(self, s, msg):
        if s:
            self.queue_succeeded += 1
            status = "Finished"
        else:
            self.queue_failed += 1
            status = "Cancelled" if "cancelled" in msg.lower() else "Failed"

        task = self.current_task or {}
        display_title = task.get("title") or task.get("url") or "Media"
        self.add_to_history(
            display_title,
            task.get("category", "Video"),
            status,
            task.get("save_path", ""),
            task.get("url", ""),
        )
        self.process_next_in_queue()

    # --- Keyboard Shortcuts & Clean Shutdown ---

    def keyPressEvent(self, event):
        """Keyboard shortcuts scoped to the Link Analyzer tab."""
        if self.stack.currentIndex() == 0 and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_V:
                focused = QApplication.focusWidget()
                if not isinstance(focused, (QLineEdit, QTimeEdit)):
                    text = QApplication.clipboard().text()
                    if text:
                        self.url_input.setText(text.strip())
                    return
            elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.analyze_btn.isEnabled():
                    self.fetch_metadata()
                return
            elif event.key() == Qt.Key.Key_D:
                if self.run_btn.isEnabled():
                    self.start_download()
                return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        """Cancel running downloads and wait cleanly for worker threads before exiting."""
        if self.current_worker is not None and self.current_worker.isRunning():
            self.current_worker.cancel()
            self.current_worker.wait(3000)
        if self.info_fetcher is not None and self.info_fetcher.isRunning():
            self.info_fetcher.wait(2000)
        if self.update_thread is not None and self.update_thread.isRunning():
            self.update_thread.wait(2000)
        super().closeEvent(event)
