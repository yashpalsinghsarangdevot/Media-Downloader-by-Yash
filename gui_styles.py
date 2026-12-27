# gui_styles.py - Accessible Dark & Light Mode Themes and Manual Styling


def get_dark_stylesheet():
    """Returns the polished, high-contrast Dark Mode stylesheet for the entire application."""
    return """
    QMainWindow {
        background-color: #0f1419;
        color: #f1f5f9;
    }

    QWidget {
        background-color: #0f1419;
        color: #f1f5f9;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 13px;
    }

    QStackedWidget, QWidget#PageContent {
        background-color: #0f1419;
        color: #f1f5f9;
    }

    QFrame#Sidebar {
        background-color: #161d24;
        border-right: 1px solid #2b3744;
        min-width: 220px;
        max-width: 220px;
    }

    QFrame#Sidebar QLabel {
        background-color: transparent;
    }

    QLabel {
        background-color: transparent;
        color: #f1f5f9;
    }

    QLabel#SidebarTitle {
        color: #00c2cc;
        font-size: 16px;
        font-weight: bold;
        padding: 8px 6px 14px 6px;
    }

    QLabel#GreetingLabel {
        color: #94a3b8;
        font-size: 11px;
        margin: 8px 10px 10px 10px;
        padding: 0 6px;
        font-style: italic;
    }

    QLabel[class="HeaderLabel"] {
        color: #f1f5f9;
        font-size: 22px;
        font-weight: bold;
        margin-bottom: 12px;
    }

    QLabel[class="SectionLabel"] {
        color: #00c2cc;
        font-size: 13px;
        font-weight: bold;
        margin-top: 6px;
    }

    QLabel#StatusLabel {
        color: #94a3b8;
        font-size: 13px;
        font-weight: 500;
        padding: 4px 2px;
    }

    QLabel#ThumbnailPreview {
        border: 2px dashed #334155;
        background-color: #161d24;
        color: #94a3b8;
        border-radius: 8px;
        font-size: 13px;
    }

    QPushButton {
        background-color: #1c252e;
        color: #f1f5f9;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 7px 14px;
        font-weight: 600;
    }

    QPushButton:hover {
        background-color: #25313d;
        border-color: #00c2cc;
        color: #ffffff;
    }

    QPushButton:pressed {
        background-color: #141c24;
    }

    QPushButton:disabled {
        background-color: #151c23;
        color: #64748b;
        border-color: #232d38;
    }

    QPushButton[class="NavButton"] {
        background-color: transparent;
        color: #cbd5e1;
        border: none;
        padding: 11px 16px;
        text-align: left;
        font-size: 14px;
        font-weight: 500;
        border-radius: 6px;
        margin: 2px 10px;
    }

    QPushButton[class="NavButton"]:hover {
        background-color: #222d38;
        color: #ffffff;
    }

    QPushButton[class="NavButton"]:checked {
        background-color: #00c2cc;
        color: #001f24;
        font-weight: bold;
    }

    QPushButton[class="SidebarOutlineBtn"] {
        background-color: transparent;
        color: #00c2cc;
        border: 1px solid #00c2cc;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 600;
        margin: 3px 12px;
        padding: 7px 10px;
    }

    QPushButton[class="SidebarOutlineBtn"]:hover {
        background-color: #163339;
        color: #7ff4fa;
        border-color: #00dce6;
    }

    QPushButton[class="SidebarOutlineBtn"]:disabled {
        color: #64748b;
        border-color: #2b3744;
        background-color: transparent;
    }

    QPushButton#ActionBtn {
        background-color: #00c2cc;
        color: #001f24;
        border: none;
        padding: 10px 20px;
        border-radius: 6px;
        font-size: 13px;
        font-weight: bold;
    }

    QPushButton#ActionBtn:hover {
        background-color: #00dce6;
        color: #00181c;
    }

    QPushButton#ActionBtn:pressed {
        background-color: #00a3ac;
    }

    QPushButton#ActionBtn:disabled {
        background-color: #26323f;
        color: #64748b;
    }

    QPushButton#CancelBtn, QPushButton#DangerBtn {
        background-color: #dc2626;
        color: #ffffff;
        border: none;
        padding: 9px 18px;
        border-radius: 6px;
        font-weight: bold;
    }

    QPushButton#CancelBtn:hover, QPushButton#DangerBtn:hover {
        background-color: #ef4444;
    }

    QPushButton#CancelBtn:pressed, QPushButton#DangerBtn:pressed {
        background-color: #b91c1c;
    }

    QPushButton#CancelBtn:disabled, QPushButton#DangerBtn:disabled {
        background-color: #3f2226;
        color: #94a3b8;
    }

    QLineEdit, QTimeEdit {
        background-color: #1c252e;
        color: #f1f5f9;
        border: 1px solid #2b3744;
        padding: 7px 10px;
        border-radius: 6px;
        selection-background-color: #00c2cc;
        selection-color: #001f24;
    }

    QLineEdit:focus, QTimeEdit:focus {
        border: 1px solid #00c2cc;
    }

    QLineEdit:disabled, QTimeEdit:disabled {
        background-color: #151c23;
        color: #64748b;
    }

    QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
        background-color: #25313d;
        border-left: 1px solid #2b3744;
        width: 18px;
    }

    QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {
        background-color: #334155;
    }

    QComboBox {
        background-color: #1c252e;
        color: #f1f5f9;
        border: 1px solid #2b3744;
        padding: 7px 10px;
        border-radius: 6px;
    }

    QComboBox:focus, QComboBox:hover {
        border-color: #00c2cc;
    }

    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 26px;
        border-left: 1px solid #2b3744;
        border-top-right-radius: 6px;
        border-bottom-right-radius: 6px;
        background-color: #222d38;
    }

    QComboBox QAbstractItemView {
        background-color: #1c252e;
        color: #f1f5f9;
        border: 1px solid #334155;
        selection-background-color: #00c2cc;
        selection-color: #001f24;
        outline: 0;
        padding: 4px;
    }

    QCheckBox {
        color: #f1f5f9;
        spacing: 8px;
        background-color: transparent;
    }

    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid #475569;
        background-color: #1c252e;
    }

    QCheckBox::indicator:hover {
        border-color: #00c2cc;
    }

    QCheckBox::indicator:checked {
        background-color: #00c2cc;
        border-color: #00c2cc;
    }

    QProgressBar {
        border: 1px solid #2b3744;
        border-radius: 6px;
        text-align: center;
        color: #f1f5f9;
        background-color: #1c252e;
        height: 22px;
        font-weight: 600;
    }

    QProgressBar::chunk {
        background-color: #00c2cc;
        border-radius: 5px;
    }

    QTableWidget {
        background-color: #161d24;
        alternate-background-color: #1c252e;
        color: #f1f5f9;
        gridline-color: #2b3744;
        border: 1px solid #2b3744;
        border-radius: 6px;
        selection-background-color: #25313d;
        selection-color: #ffffff;
    }

    QTableWidget::item {
        padding: 6px 8px;
        color: #f1f5f9;
    }

    QHeaderView::section {
        background-color: #1c252e;
        color: #cbd5e1;
        padding: 8px;
        border: none;
        border-bottom: 1px solid #2b3744;
        border-right: 1px solid #2b3744;
        font-weight: bold;
    }

    QScrollArea {
        border: none;
        background-color: #0f1419;
    }

    QScrollBar:vertical {
        border: none;
        background: #161d24;
        width: 10px;
        margin: 0px;
    }

    QScrollBar::handle:vertical {
        background: #334155;
        min-height: 24px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical:hover {
        background: #475569;
    }

    QScrollBar:horizontal {
        border: none;
        background: #161d24;
        height: 10px;
        margin: 0px;
    }

    QScrollBar::handle:horizontal {
        background: #334155;
        min-width: 24px;
        border-radius: 5px;
    }

    QScrollBar::add-line, QScrollBar::sub-line {
        width: 0px;
        height: 0px;
    }

    QMessageBox {
        background-color: #161d24;
        color: #f1f5f9;
    }

    QMessageBox QLabel {
        color: #f1f5f9;
        background-color: transparent;
    }
    """


def get_main_stylesheet():
    """Backwards-compatible alias for the Dark Mode stylesheet."""
    return get_dark_stylesheet()


def get_light_stylesheet():
    """Returns the polished, high-contrast Light Mode stylesheet for the entire application."""
    return """
    QMainWindow {
        background-color: #f4f6f8;
        color: #0f172a;
    }

    QWidget {
        background-color: #f4f6f8;
        color: #0f172a;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 13px;
    }

    QStackedWidget, QWidget#PageContent {
        background-color: #f4f6f8;
        color: #0f172a;
    }

    QFrame#Sidebar {
        background-color: #ffffff;
        border-right: 1px solid #cbd5e1;
        min-width: 220px;
        max-width: 220px;
    }

    QFrame#Sidebar QLabel {
        background-color: transparent;
    }

    QLabel {
        background-color: transparent;
        color: #0f172a;
    }

    QLabel#SidebarTitle {
        color: #007c85;
        font-size: 16px;
        font-weight: bold;
        padding: 8px 6px 14px 6px;
    }

    QLabel#GreetingLabel {
        color: #475569;
        font-size: 11px;
        margin: 8px 10px 10px 10px;
        padding: 0 6px;
        font-style: italic;
    }

    QLabel[class="HeaderLabel"] {
        color: #0f172a;
        font-size: 22px;
        font-weight: bold;
        margin-bottom: 12px;
    }

    QLabel[class="SectionLabel"] {
        color: #007c85;
        font-size: 13px;
        font-weight: bold;
        margin-top: 6px;
    }

    QLabel#StatusLabel {
        color: #334155;
        font-size: 13px;
        font-weight: 500;
        padding: 4px 2px;
    }

    QLabel#ThumbnailPreview {
        border: 2px dashed #cbd5e1;
        background-color: #ffffff;
        color: #475569;
        border-radius: 8px;
        font-size: 13px;
    }

    QPushButton {
        background-color: #ffffff;
        color: #0f172a;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 7px 14px;
        font-weight: 600;
    }

    QPushButton:hover {
        background-color: #f1f5f9;
        border-color: #007c85;
        color: #005f66;
    }

    QPushButton:pressed {
        background-color: #e2e8f0;
    }

    QPushButton:disabled {
        background-color: #e2e8f0;
        color: #94a3b8;
        border-color: #cbd5e1;
    }

    QPushButton[class="NavButton"] {
        background-color: transparent;
        color: #334155;
        border: none;
        padding: 11px 16px;
        text-align: left;
        font-size: 14px;
        font-weight: 500;
        border-radius: 6px;
        margin: 2px 10px;
    }

    QPushButton[class="NavButton"]:hover {
        background-color: #e6f4f5;
        color: #0f172a;
    }

    QPushButton[class="NavButton"]:checked {
        background-color: #007c85;
        color: #ffffff;
        font-weight: bold;
    }

    QPushButton[class="SidebarOutlineBtn"] {
        background-color: #ffffff;
        color: #007c85;
        border: 1px solid #007c85;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 600;
        margin: 3px 12px;
        padding: 7px 10px;
    }

    QPushButton[class="SidebarOutlineBtn"]:hover {
        background-color: #e6f4f5;
        color: #005b62;
        border-color: #00656d;
    }

    QPushButton[class="SidebarOutlineBtn"]:disabled {
        color: #94a3b8;
        border-color: #cbd5e1;
        background-color: #f8fafc;
    }

    QPushButton#ActionBtn {
        background-color: #007c85;
        color: #ffffff;
        border: none;
        padding: 10px 20px;
        border-radius: 6px;
        font-size: 13px;
        font-weight: bold;
    }

    QPushButton#ActionBtn:hover {
        background-color: #00656d;
        color: #ffffff;
    }

    QPushButton#ActionBtn:pressed {
        background-color: #005259;
    }

    QPushButton#ActionBtn:disabled {
        background-color: #cbd5e1;
        color: #64748b;
    }

    QPushButton#CancelBtn, QPushButton#DangerBtn {
        background-color: #dc2626;
        color: #ffffff;
        border: none;
        padding: 9px 18px;
        border-radius: 6px;
        font-weight: bold;
    }

    QPushButton#CancelBtn:hover, QPushButton#DangerBtn:hover {
        background-color: #b91c1c;
    }

    QPushButton#CancelBtn:pressed, QPushButton#DangerBtn:pressed {
        background-color: #991b1b;
    }

    QPushButton#CancelBtn:disabled, QPushButton#DangerBtn:disabled {
        background-color: #fecaca;
        color: #7f1d1d;
    }

    QLineEdit, QTimeEdit {
        background-color: #ffffff;
        color: #0f172a;
        border: 1px solid #cbd5e1;
        padding: 7px 10px;
        border-radius: 6px;
        selection-background-color: #007c85;
        selection-color: #ffffff;
    }

    QLineEdit:focus, QTimeEdit:focus {
        border: 1px solid #007c85;
    }

    QLineEdit:disabled, QTimeEdit:disabled {
        background-color: #e2e8f0;
        color: #64748b;
    }

    QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
        background-color: #f1f5f9;
        border-left: 1px solid #cbd5e1;
        width: 18px;
    }

    QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {
        background-color: #e2e8f0;
    }

    QComboBox {
        background-color: #ffffff;
        color: #0f172a;
        border: 1px solid #cbd5e1;
        padding: 7px 10px;
        border-radius: 6px;
    }

    QComboBox:focus, QComboBox:hover {
        border-color: #007c85;
    }

    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 26px;
        border-left: 1px solid #cbd5e1;
        border-top-right-radius: 6px;
        border-bottom-right-radius: 6px;
        background-color: #f1f5f9;
    }

    QComboBox QAbstractItemView {
        background-color: #ffffff;
        color: #0f172a;
        border: 1px solid #cbd5e1;
        selection-background-color: #007c85;
        selection-color: #ffffff;
        outline: 0;
        padding: 4px;
    }

    QCheckBox {
        color: #0f172a;
        spacing: 8px;
        background-color: transparent;
    }

    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid #94a3b8;
        background-color: #ffffff;
    }

    QCheckBox::indicator:hover {
        border-color: #007c85;
    }

    QCheckBox::indicator:checked {
        background-color: #007c85;
        border-color: #007c85;
    }

    QProgressBar {
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        text-align: center;
        color: #0f172a;
        background-color: #ffffff;
        height: 22px;
        font-weight: 600;
    }

    QProgressBar::chunk {
        background-color: #007c85;
        border-radius: 5px;
    }

    QTableWidget {
        background-color: #ffffff;
        alternate-background-color: #f8fafc;
        color: #0f172a;
        gridline-color: #e2e8f0;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        selection-background-color: #e6f4f5;
        selection-color: #0f172a;
    }

    QTableWidget::item {
        padding: 6px 8px;
        color: #0f172a;
    }

    QHeaderView::section {
        background-color: #f1f5f9;
        color: #334155;
        padding: 8px;
        border: none;
        border-bottom: 1px solid #cbd5e1;
        border-right: 1px solid #e2e8f0;
        font-weight: bold;
    }

    QScrollArea {
        border: none;
        background-color: #f4f6f8;
    }

    QScrollBar:vertical {
        border: none;
        background: #e2e8f0;
        width: 10px;
        margin: 0px;
    }

    QScrollBar::handle:vertical {
        background: #94a3b8;
        min-height: 24px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical:hover {
        background: #64748b;
    }

    QScrollBar:horizontal {
        border: none;
        background: #e2e8f0;
        height: 10px;
        margin: 0px;
    }

    QScrollBar::handle:horizontal {
        background: #94a3b8;
        min-width: 24px;
        border-radius: 5px;
    }

    QScrollBar::add-line, QScrollBar::sub-line {
        width: 0px;
        height: 0px;
    }

    QMessageBox {
        background-color: #ffffff;
        color: #0f172a;
    }

    QMessageBox QLabel {
        color: #0f172a;
        background-color: transparent;
    }
    """


def render_manual_html(is_dark: bool) -> str:
    """Render theme-aware HTML for the User Manual page."""
    accent = "#00c2cc" if is_dark else "#007c85"
    body = "#e2e8f0" if is_dark else "#1e293b"
    muted = "#94a3b8" if is_dark else "#475569"
    rule = "#2b3744" if is_dark else "#cbd5e1"

    return (
        f"<h1 style='color: {accent}; text-align: center;'>Media Downloader by Yash</h1>"
        f"<p style='color: {muted}; text-align: center; font-style: italic;'>Version 2.2 (Windows Desktop Edition)</p>"
        f"<hr style='border: 0; border-top: 1px solid {rule}; margin: 18px 0;'>"

        f"<h3 style='color: {accent}; margin-top: 0;'>1. Link Analysis</h3>"
        f"<p style='color: {body};'>Paste your link (YouTube, Instagram, TikTok, Spotify, and more) into the "
        f"<b>Paste link here...</b> box and click <b>ANALYZE LINK</b>. The app fetches the thumbnail, duration, "
        f"and best available qualities.</p>"

        f"<h3 style='color: {accent};'>2. Quality &amp; Extraction Category</h3>"
        f"<p style='color: {body};'>Pick your preferred resolution (up to <b>4K/2160p</b>) or audio bitrate, then choose:<br>"
        f"&nbsp;&bull; <b>Video:</b> Selected resolution merged with best audio as MP4.<br>"
        f"&nbsp;&bull; <b>Audio Only:</b> Extracted as high-quality 320 kbps MP3.<br>"
        f"&nbsp;&bull; <b>Video-Only (No Sound):</b> Video stream without audio track.</p>"

        f"<h3 style='color: {accent};'>3. Fast Trim</h3>"
        f"<p style='color: {body};'>Enable <b>Fast Trim</b> to download only a specific clip without downloading the entire file. "
        f"Set <b>Start</b> and <b>End</b> times in <b>HH:MM:SS</b> format (End must be greater than Start).</p>"

        f"<h3 style='color: {accent};'>4. Playlists, Queue &amp; Cancel</h3>"
        f"<p style='color: {body};'>Check <b>Playlist Mode</b> to save an entire playlist into its own subfolder with numbered files. "
        f"Use <b>Add to Queue</b> and <b>Process Queue</b> for batch downloads, and click <b>Cancel</b> anytime to stop an active transfer.</p>"

        f"<h3 style='color: {accent};'>5. Thumbnails &amp; Spotify</h3>"
        f"<p style='color: {body};'>Check <b>Download Thumbnail</b> to save the cover image as a standard <b>.jpg</b>. "
        f"Spotify links display track metadata automatically and download when <code>spotdl</code> is installed on your PATH.</p>"

        f"<h3 style='color: {accent};'>6. Finished Clips &amp; History</h3>"
        f"<p style='color: {body};'>Open <b>Finished Clips</b> to see past downloads, open the destination folder directly, "
        f"or reload any URL into the Link Analyzer.</p>"

        f"<h3 style='color: {accent};'>7. Background yt-dlp Updates</h3>"
        f"<p style='color: {body};'>The app checks for <b>yt-dlp</b> updates automatically in the background (once every 24 hours) "
        f"without delaying startup. You can also click <b>Check for Updates</b> in the sidebar anytime.</p>"
    )
