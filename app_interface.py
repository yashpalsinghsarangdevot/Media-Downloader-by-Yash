# app_interface.py - Main User Interface and Logic Orchestration

import os
import sys
import urllib.request
import json

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame, 
    QPushButton, QStackedWidget, QLabel, QLineEdit, QComboBox,
    QProgressBar, QScrollArea, QFileDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QCheckBox, QHeaderView, QTimeEdit
)
from PyQt6.QtCore import Qt, pyqtSlot, QTime
from PyQt6.QtGui import QPixmap, QImage, QIcon, QColor
from gui_styles import get_main_stylesheet
from core_engine import DownloadThread, InfoFetcherThread

class MediaDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Media Downloader by Yash v2.1")
        
        logo_path = resource_path("assets/logo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        self.setMinimumSize(1100, 700)
        self.setStyleSheet(get_main_stylesheet())
        
        self.is_pipeline_running = False
        self.current_worker = None
        self.info_fetcher = None
        
        self.current_video_formats = []
        self.current_audio_formats = []
        
        self.history_file = os.path.join(os.path.expanduser("~"), ".media_downloader_history_v2.json")
        self.download_history = []

        # New features
        self.speed_limit_kb = 0  # 0 = unlimited
        self.is_dark_theme = True
        self.download_queue = []  # Batch download queue
        self.is_processing_queue = False

        self.init_ui()
        self.load_history()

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

        logo_path = resource_path("assets/logo.png")
        if os.path.exists(logo_path):
            logo_label = QLabel()
            logo_label.setPixmap(QPixmap(logo_path).scaled(180, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo_label.setStyleSheet("margin-top: 15px;")
            sidebar_layout.addWidget(logo_label)

        title_label = QLabel("Media Download\nby Yash")
        title_label.setObjectName("SidebarTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #00adb5; font-size: 16px; font-weight: bold; padding: 10px 0; line-height: 1.8;")
        sidebar_layout.addWidget(title_label)

        self.nav_buttons = []
        # Removed Control Panel
        nav_items = [
            ("Link Analyzer", 0),
            ("Finished Clips", 1),
            ("User Manual", 2)
        ]

        for text, index in nav_items:
            btn = QPushButton(text)
            btn.setProperty("index", index)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setProperty("class", "NavButton")
            btn.clicked.connect(self.switch_page)
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)
        
        self.nav_buttons[0].setChecked(True)
        sidebar_layout.addStretch()

        # Social buttons removed per user request for cleaner UI

        # Support Button Restored
        support_btn = QPushButton("☕ Support My Work")
        support_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        support_btn.setStyleSheet("color: #00adb5; border: 1px solid #00adb5; border-radius: 3px; font-size: 11px; margin: 5px 10px; padding: 5px;")
        support_btn.clicked.connect(lambda: QMessageBox.information(self, "Support", "Thank you for your interest! You can reach out via Instagram or GitHub for support details."))
        sidebar_layout.addWidget(support_btn)

        # Footer Greeting with Design
        greeting_label = QLabel("Thank you for using Media Downloader by Yash\nCreated by Yashpal Singh")
        greeting_label.setObjectName("GreetingLabel")
        greeting_label.setWordWrap(True)
        greeting_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        greeting_label.setStyleSheet("color: #666; font-size: 10px; margin-bottom: 15px; padding: 0 10px; font-style: italic;")
        sidebar_layout.addWidget(greeting_label)

        # Update Check Button (new feature)
        update_btn = QPushButton("Check for Updates")
        update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        update_btn.setStyleSheet("color: #00adb5; border: 1px solid #00adb5; border-radius: 3px; font-size: 11px; margin: 5px 10px; padding: 5px;")
        update_btn.clicked.connect(self.check_updates)
        sidebar_layout.addWidget(update_btn)

        # Theme Toggle Button (new feature)
        self.theme_btn = QPushButton("Dark Mode")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.setStyleSheet("color: #ffffff; border: 1px solid #444; border-radius: 3px; font-size: 11px; margin: 5px 10px; padding: 5px;")
        self.theme_btn.clicked.connect(self.toggle_theme)
        sidebar_layout.addWidget(self.theme_btn)

        main_layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.page_link_analyzer = self.create_analyzer_page()
        self.page_finished = self.create_finished_page()
        self.page_manual = self.create_manual_page()

        self.stack.addWidget(self.page_link_analyzer)
        self.stack.addWidget(self.page_finished)
        self.stack.addWidget(self.page_manual)
        main_layout.addWidget(self.stack)

    def switch_page(self, arg=None):
        if type(arg) is int:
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
        h_label = QLabel("Link Analyzer")
        h_label.setProperty("class", "HeaderLabel")
        layout.addWidget(h_label)
        
        url_h_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste link here...")
        paste_btn = QPushButton("Paste")
        paste_btn.setFixedWidth(70)
        paste_btn.clicked.connect(lambda: self.url_input.setText(QApplication.clipboard().text().strip()))
        clear_url_btn = QPushButton("Clear")
        clear_url_btn.setFixedWidth(65)
        clear_url_btn.clicked.connect(self.url_input.clear)
        self.analyze_btn = QPushButton("ANALYZE LINK")
        self.analyze_btn.setObjectName("ActionBtn")
        self.analyze_btn.setFixedWidth(150)
        self.analyze_btn.clicked.connect(self.fetch_metadata)
        url_h_layout.addWidget(self.url_input)
        url_h_layout.addWidget(paste_btn)
        url_h_layout.addWidget(clear_url_btn)
        url_h_layout.addWidget(self.analyze_btn)
        layout.addLayout(url_h_layout)

        meta_layout = QHBoxLayout()
        self.thumb_label = QLabel("Preview Thumbnail")
        self.thumb_label.setFixedSize(320, 180)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet("border: 2px dashed #333; background: #0a0a0a;")
        meta_layout.addWidget(self.thumb_label)
        
        info_v_layout = QVBoxLayout()
        title_label = QLabel("File Title:")
        title_label.setProperty("class", "SectionLabel")
        info_v_layout.addWidget(title_label)
        self.title_input = QLineEdit()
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
        self.trim_checkbox = QCheckBox("Fast Trim (downloads only selected clip)")
        start_lbl = QLabel("Start:")
        self.start_time_input = QTimeEdit(QTime(0, 0, 0))
        self.start_time_input.setDisplayFormat("HH:mm:ss")
        self.start_time_input.setFixedWidth(110)
        end_lbl = QLabel("End:")
        self.end_time_input = QTimeEdit(QTime(0, 0, 0))
        self.end_time_input.setDisplayFormat("HH:mm:ss")
        self.end_time_input.setFixedWidth(110)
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
        self.dir_input = QLineEdit(os.path.join(os.path.expanduser("~"), "Downloads"))
        self.browse_btn = QPushButton("Browse"); self.browse_btn.clicked.connect(self.browse_directory)
        dir_layout.addWidget(self.dir_input)
        dir_layout.addWidget(self.browse_btn)
        layout.addLayout(dir_layout)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        self.status_label = QLabel("Ready...")
        self.status_label.setStyleSheet("color: #ffffff;")
        layout.addWidget(self.status_label)

        # Download speed limit (new feature)
        speed_layout = QHBoxLayout()
        speed_label = QLabel("Speed Limit (KB/s, 0=unlimited):")
        speed_label.setStyleSheet("color: #ffffff;")
        speed_layout.addWidget(speed_label)
        self.speed_input = QLineEdit("0")
        self.speed_input.setFixedWidth(80)
        speed_layout.addWidget(self.speed_input)
        layout.addLayout(speed_layout)

        # Batch download queue (new feature)
        queue_layout = QHBoxLayout()
        self.queue_btn = QPushButton("Add to Queue")
        self.queue_btn.clicked.connect(self.add_to_queue)
        queue_layout.addWidget(self.queue_btn)
        self.process_queue_btn = QPushButton("Process Queue")
        self.process_queue_btn.clicked.connect(self.process_queue)
        queue_layout.addWidget(self.process_queue_btn)
        layout.addLayout(queue_layout)

        # Playlist mode toggle (new feature)
        self.playlist_checkbox = QCheckBox("Playlist Mode (download entire playlist)")
        layout.addWidget(self.playlist_checkbox)

        # Thumbnail download (new feature)
        self.thumb_download_checkbox = QCheckBox("Download Thumbnail")
        layout.addWidget(self.thumb_download_checkbox)

        layout.addStretch()
        self.run_btn = QPushButton("DOWNLOAD NOW")
        self.run_btn.setObjectName("ActionBtn")
        self.run_btn.clicked.connect(self.start_download)
        layout.addWidget(self.run_btn)
        return page

    def create_finished_page(self):
        page = QWidget()
        page.setObjectName("PageContent")
        layout = QVBoxLayout(page)
        h_label = QLabel("Finished Clips & History")
        h_label.setProperty("class", "HeaderLabel")
        layout.addWidget(h_label)
        
        # S.No column removed as requested
        self.finished_table = QTableWidget(0, 5)
        self.finished_table.verticalHeader().setVisible(False)
        
        self.finished_table.setHorizontalHeaderLabels(["File Name", "Category", "Status", "Save Path", "Actions"])
        
        # Lock interactions
        self.finished_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.finished_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.finished_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        
        header = self.finished_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        
        # Column widths adjusted for readability without S.No
        self.finished_table.setColumnWidth(0, 450) # File Name 
        self.finished_table.setColumnWidth(1, 100) # Category 
        self.finished_table.setColumnWidth(2, 100) # Status
        self.finished_table.setColumnWidth(3, 200) # Save Path 
        self.finished_table.setColumnWidth(4, 120) # Actions
        
        layout.addWidget(self.finished_table)
        clear_btn = QPushButton("Clear History")
        clear_btn.setStyleSheet("background: #ff4d4d; color: white; padding: 5px;")
        clear_btn.clicked.connect(self.clear_history)
        layout.addWidget(clear_btn, alignment=Qt.AlignmentFlag.AlignRight)
        return page

    def create_manual_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content.setObjectName("PageContent")
        layout = QVBoxLayout(content)
        
        h_label = QLabel("How to Use - Detailed Guide")
        h_label.setProperty("class", "HeaderLabel")
        layout.addWidget(h_label)
        
        manual_text = (
            "<h1 style='color: #00adb5; text-align: center;'>Media Downloader by Yash</h1>"
            "<p style='color: #aaaaaa; text-align: center; font-style: italic;'>Version 2.1 (2026 Edition)</p>"
            "<hr style='border: 0; border-top: 1px solid #333; margin: 20px 0;'>"
            
            "<h3 style='color: #00adb5; margin-top: 0;'>🚀 1. Link Analysis</h3>"
            "<p style='color: #ffffff;'>Paste your link (YouTube, Instagram, Spotify, etc.) into the <b>Media URL</b> box and click <b>ANALYZE LINK</b>. The app will fetch the thumbnail, duration, and available qualities.</p>"
                
            "<h3 style='color: #00adb5;'>🎸 2. Spotify Support</h3>"
            "<p style='color: #ffffff;'>Simply paste any Spotify <b>Track</b> or <b>Playlist</b> link. The app will automatically sync metadata (album art, artist, lyrics) and download the audio in high quality.</p>"

            "<h3 style='color: #00adb5;'>🎥 3. Quality & Type</h3>"
            "<p style='color: #ffffff;'>Select your desired resolution (up to <b>4K/2160p</b>) or bitrate. Then choose a category:<br>"
            "&nbsp;&bull; <b>Video:</b> Full clip with sound.<br>"
            "&nbsp;&bull; <b>Audio Only:</b> Music as a high-quality MP3.<br>"
            "&nbsp;&bull; <b>Video-Only:</b> High-res visual without sound.</p>"
                
            "<h3 style='color: #00adb5;'>✂️ 4. Precision Trimming</h3>"
            "<p style='color: #ffffff;'>Check <b>Enable Trimming</b> to download a specific part. Enter the <b>Start</b> and <b>End</b> times in <b>HH:MM:SS</b> format (e.g., 00:01:30).</p>"
   
            "<h3 style='color: #00adb5;'>⚡ 5. Fast Extraction & Queue</h3>"
            "<p style='color: #ffffff;'>Set your <b>Save Path</b> and click <b>DOWNLOAD NOW</b>. Use <b>Add to Queue</b> to prepare multiple downloads and <b>Process Queue</b> to download them all at once.</p>"
                
            "<h3 style='color: #00adb5;'>📜 6. Tracking History</h3>"
            "<p style='color: #ffffff;'>Go to <b>Finished Clips</b> to view all past downloads. Use the <b>Retry / Load</b> button to instantly reload a past link for a new download.</p>"

            "<h3 style='color: #00adb5;'>🔄 7. Auto-Updates</h3>"
            "<p style='color: #ffffff;'>The app automatically checks for <b>yt-dlp</b> updates on every launch. You can also manually check using the button in the sidebar to ensure the downloader always works with the latest website changes.</p>"
        )
        text_label = QLabel(manual_text)
        text_label.setWordWrap(True)
        text_label.setStyleSheet("color: #ffffff; font-size: 16px; line-height: 1.4;")
        layout.addWidget(text_label)
        
        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def browse_directory(self):
        p = QFileDialog.getExistingDirectory(self, "Select Save Folder")
        if p: self.dir_input.setText(p)

    def fetch_metadata(self):
        u = self.url_input.text().strip()
        if u:
            self.analyze_btn.setEnabled(False); self.analyze_btn.setText("Analyzing...")
            self.info_fetcher = InfoFetcherThread(u)
            self.info_fetcher.info_signal.connect(self.on_metadata_fetched)
            self.info_fetcher.error_signal.connect(self.on_metadata_error)
            self.info_fetcher.start()

    @pyqtSlot(dict)
    def on_metadata_fetched(self, d):
        self.analyze_btn.setEnabled(True); self.analyze_btn.setText("ANALYZE LINK")
        self.title_input.setText(d['title'])
        self.start_time_input.setTime(QTime(0, 0, 0))
        end_qtime = QTime.fromString(d.get('duration_str', '00:00:00'), "HH:mm:ss")
        self.end_time_input.setTime(end_qtime if end_qtime.isValid() else QTime(0, 0, 0))
        self.current_video_formats = d.get('video_formats', []); self.current_audio_formats = d.get('audio_formats', [])
        self.update_quality_options()
        if d.get('thumbnail_data'):
            img = QImage(); img.loadFromData(d['thumbnail_data'])
            self.thumb_label.setPixmap(QPixmap.fromImage(img).scaled(320, 180, Qt.AspectRatioMode.KeepAspectRatio))

    def update_quality_options(self):
        cat = self.category_combo.currentText(); self.quality_combo.clear()
        fmts = self.current_audio_formats if "Audio" in cat else self.current_video_formats
        for f in fmts:
            lbl = f"{f['abr']}kbps" if "Audio" in cat else f"{f['height']}p"
            self.quality_combo.addItem(f"{lbl} ({f['ext']})", f['format_id'])

    @pyqtSlot(str)
    def on_metadata_error(self, e):
        self.analyze_btn.setEnabled(True); QMessageBox.warning(self, "Error", e)

    def start_download(self):
        u = self.url_input.text().strip()
        if not u: return
        self.current_task = {
            'url': u, 'save_path': self.dir_input.text(), 'title': self.title_input.text().strip() or 'video',
            'category': self.category_combo.currentText(), 'trim_enabled': self.trim_checkbox.isChecked(),
            'start_time': self.start_time_input.time().toString("HH:mm:ss"),
            'end_time': self.end_time_input.time().toString("HH:mm:ss"),
            'format_id': self.quality_combo.currentData(),
            'download_thumbnail': self.thumb_download_checkbox.isChecked()
        }
        try:
            speed_kb = int(self.speed_input.text().strip() or 0)
        except ValueError:
            speed_kb = 0
        speed_bytes = speed_kb * 1024 if speed_kb > 0 else None

        self.run_btn.setEnabled(False)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(True)
        self.status_label.setText("<font color='#00adb5'>Connecting...</font>")
        self.current_worker = DownloadThread(
            self.current_task,
            speed_limit=speed_bytes,
            playlist_mode=self.playlist_checkbox.isChecked()
        )
        self.current_worker.progress_signal.connect(self.update_progress)
        self.current_worker.finished_signal.connect(self.on_download_finished)
        self.current_worker.start()

    @pyqtSlot(dict)
    def update_progress(self, d):
        percent = d.get('percent', -1)
        stage = d.get('stage', 'Downloading...')
        if percent < 0:
            self.progress_bar.setRange(0, 0)
        else:
            if self.progress_bar.maximum() == 0:
                self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(int(percent))
        parts = [stage]
        if d.get('speed'):
            parts.append(f"Speed: {d['speed']}")
        if d.get('eta'):
            parts.append(f"ETA: {d['eta']}")
        self.status_label.setText(f"<font color='white'>{'  |  '.join(parts)}</font>")

    @pyqtSlot(bool, str)
    def on_download_finished(self, s, msg):
        self.run_btn.setEnabled(True); self.progress_bar.setVisible(False)
        status = "Finished" if s else "Failed"
        self.add_to_history(self.current_task['title'], self.current_task['category'], status, self.current_task['save_path'], self.current_task['url'])
        # Better error recovery: show retry option on failure
        if not s:
            reply = QMessageBox.question(self, "Download Failed",
                f"{msg}\n\nWould you like to retry this download?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.retry_download(self.current_task['url'])
        else:
            QMessageBox.information(self, "Result", msg)

    def check_updates(self):
        """Manually check for yt-dlp updates."""
        try:
            from update_yt_dlp import check_and_upgrade_if_needed
            result = check_and_upgrade_if_needed(autoupdate=True)
            QMessageBox.information(self, "Update Check", result["message"])
        except Exception as e:
            QMessageBox.warning(self, "Update Error", f"Could not check for updates: {e}")

    def toggle_theme(self):
        """Toggle between dark and light themes."""
        self.is_dark_theme = not self.is_dark_theme
        if self.is_dark_theme:
            self.setStyleSheet(get_main_stylesheet())
            self.theme_btn.setText("Dark Mode")
        else:
            light_style = """
            QWidget { background: #f5f5f5; color: #333; }
            QMainWindow { background: #ffffff; }
            QFrame#Sidebar { background: #e0e0e0; border-right: 1px solid #ccc; }
            QLabel { color: #333; }
            QLineEdit { background: #ffffff; color: #333; border: 1px solid #ccc; }
            QComboBox { background: #ffffff; color: #333; border: 1px solid #ccc; }
            QPushButton { background: #00adb5; color: white; border: none; padding: 8px; }
            QPushButton:hover { background: #008c95; }
            QTableWidget { background: #ffffff; color: #333; gridline-color: #ccc; }
            QHeaderView::section { background: #e0e0e0; color: #333; }
            QProgressBar { border: 1px solid #ccc; background: #f0f0f0; }
            QProgressBar::chunk { background: #00adb5; }
            """
            self.setStyleSheet(light_style)
            self.theme_btn.setText("Light Mode")

    def add_to_history(self, t, c, s, p, u):
        self.download_history.append({'title': t, 'category': c, 'status': s, 'path': p, 'url': u})
        self.save_history(); self.refresh_history_table()

    def refresh_history_table(self):
        self.finished_table.setRowCount(0)
        for i, e in enumerate(reversed(self.download_history)):
            row = self.finished_table.rowCount(); self.finished_table.insertRow(row)
            # S.No logic removed. Populating directly from col 0
            for col, val in enumerate([e['title'], e['category'], e['status'], e['path']]):
                item = QTableWidgetItem(str(val))
                item.setToolTip(str(val))
                self.finished_table.setItem(row, col, item)
            btn = QPushButton("Retry / Load"); btn.clicked.connect(lambda _, u=e['url']: self.retry_download(u))
            self.finished_table.setCellWidget(row, 4, btn)

    def retry_download(self, u): self.url_input.setText(u); self.switch_page(0); self.fetch_metadata()
    def load_history(self):
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r') as f: self.download_history = json.load(f)
                self.refresh_history_table()
            except: pass
    def save_history(self):
        try:
            with open(self.history_file, 'w') as f: json.dump(self.download_history, f)
        except: pass
    def clear_history(self): self.download_history = []; self.save_history(); self.refresh_history_table()

    # === NEW FEATURES ===
    
    def add_to_queue(self):
        """Add current URL to download queue for batch processing."""
        u = self.url_input.text().strip()
        if not u:
            QMessageBox.warning(self, "Empty URL", "Please paste a URL first.")
            return
        self.download_queue.append({
            'url': u,
            'title': self.title_input.text().strip() or 'video',
            'category': self.category_combo.currentText(),
            'format_id': self.quality_combo.currentData(),
            'trim_enabled': self.trim_checkbox.isChecked(),
            'start_time': self.start_time_input.time().toString("HH:mm:ss"),
            'end_time': self.end_time_input.time().toString("HH:mm:ss"),
            'save_path': self.dir_input.text(),
            'download_thumbnail': self.thumb_download_checkbox.isChecked(),
        })
        QMessageBox.information(self, "Added to Queue", f"Added to queue. Total items: {len(self.download_queue)}")

    def process_queue(self):
        """Process all items in the download queue sequentially."""
        if not self.download_queue:
            QMessageBox.information(self, "Empty Queue", "No items in queue. Add items first.")
            return
        if self.is_processing_queue:
            QMessageBox.information(self, "Already Processing", "Queue is already being processed.")
            return
        self.is_processing_queue = True
        self.process_next_in_queue()

    def process_next_in_queue(self):
        """Process the next item in the queue."""
        if not self.download_queue:
            self.is_processing_queue = False
            QMessageBox.information(self, "Queue Complete", "All queued downloads finished!")
            return
        task = self.download_queue.pop(0)
        self.current_task = task
        self.url_input.setText(task['url'])
        self.title_input.setText(task['title'])
        self.category_combo.setCurrentText(task['category'])
        self.dir_input.setText(task['save_path'])
        st = QTime.fromString(task['start_time'], "HH:mm:ss")
        et = QTime.fromString(task['end_time'], "HH:mm:ss")
        self.start_time_input.setTime(st if st.isValid() else QTime(0, 0, 0))
        self.end_time_input.setTime(et if et.isValid() else QTime(0, 0, 0))
        self.trim_checkbox.setChecked(task['trim_enabled'])
        
        # Apply speed limit
        try:
            speed_kb = int(self.speed_input.text().strip() or 0)
        except ValueError:
            speed_kb = 0
        speed_bytes = speed_kb * 1024 if speed_kb > 0 else None
        
        self.run_btn.setEnabled(False)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(True)
        self.status_label.setText("<font color='#00adb5'>Connecting...</font>")
        self.current_worker = DownloadThread(task, speed_limit=speed_bytes, playlist_mode=self.playlist_checkbox.isChecked())
        self.current_worker.progress_signal.connect(self.update_progress)
        self.current_worker.finished_signal.connect(self.on_queue_download_finished)
        self.current_worker.start()

    def on_queue_download_finished(self, s, msg):
        self.run_btn.setEnabled(True); self.progress_bar.setVisible(False)
        status = "Finished" if s else "Failed"
        self.add_to_history(self.current_task['title'], self.current_task['category'], status, self.current_task['save_path'], self.current_task['url'])
        # Process next item
        self.process_next_in_queue()

    def keyPressEvent(self, event):
        """Keyboard shortcuts."""
        from PyQt6.QtCore import Qt
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_V:
                # Ctrl+V: paste URL from clipboard
                clipboard = QApplication.clipboard()
                text = clipboard.text()
                if text:
                    self.url_input.setText(text.strip())
            elif event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                # Ctrl+Enter: analyze link
                self.fetch_metadata()
            elif event.key() == Qt.Key.Key_D:
                # Ctrl+D: download now
                self.start_download()
        super().keyPressEvent(event)
