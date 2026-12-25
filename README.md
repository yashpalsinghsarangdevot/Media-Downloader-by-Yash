<div align="center">

  <img src="./assets/logo.png" width="160" alt="Media Downloader by Yash Logo" />

  <h1>🎬 Media Downloader by Yash (PC)</h1>

  <p>
    <strong>Ultra-HD 4K/8K Video, 320kbps Audio & Spotify Downloader for Windows</strong><br />
    Powered by a self-updating <code>yt-dlp</code> engine, <code>FFmpeg</code>, <code>Deno</code>, and <code>spotDL</code>.
  </p>

  <p>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows" />
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/UI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PyQt6" />
    <img src="https://img.shields.io/badge/Engine-yt--dlp%20%2B%20FFmpeg-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="yt-dlp + FFmpeg" />
    <img src="https://img.shields.io/badge/Spotify-spotDL-1DB954?style=for-the-badge&logo=spotify&logoColor=white" alt="Spotify" />
    <img src="https://img.shields.io/badge/Auto--Update-Enabled-00ADB5?style=for-the-badge" alt="Auto Update" />
  </p>

  <p>
    <a href="#-key-features">Features</a> •
    <a href="#-ui-preview">Preview</a> •
    <a href="#-download--install">Download</a> •
    <a href="#-auto-update-engine">Auto-Update</a> •
    <a href="#-keyboard-shortcuts">Shortcuts</a> •
    <a href="#-looking-for-android">Android App</a>
  </p>

</div>

---

## 📸 UI Preview

<p align="center">
  <img src="./assets/gui_preview.png" width="820" alt="Media Downloader PC Interface" />
</p>

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| 🔄 **Self-Updating Core** | Automatically checks & updates `yt-dlp` on every launch — works in **both Python and standalone `.exe`** mode so YouTube changes never break the app. |
| 🎥 **4K / 8K Ultra-HD Video** | No resolution caps. Extracts 2160p/4K, 1440p, 1080p60, and Video-Only streams with lossless FFmpeg merging. |
| 🎧 **320kbps Studio Audio** | Extracts crystal-clear MP3 audio at up to 320kbps with automatic metadata. |
| 🎵 **Spotify Tracks & Playlists** | Paste any Spotify track, album, or playlist link — powered by `spotDL` with cover art, artist tags, and synced lyrics. |
| 📋 **Playlist & Batch Queue** | Toggle **Playlist Mode** to grab entire playlists, or use **Add to Queue → Process Queue** to batch-download multiple links sequentially. |
| ✂️ **Precision Trimming** | Download only the exact clip you want using `HH:MM:SS` start/end timestamps with keyframe-accurate FFmpeg cutting. |
| 🖼️ **Thumbnail Saver** | Optionally save the full-resolution video thumbnail alongside your download. |
| ⚡ **Speed Limiter & Sharding** | Multi-threaded fragment downloading with an optional KB/s speed cap to keep your connection smooth. |
| 🔁 **Smart Error Recovery** | Persistent download history with one-click retry dialogs if a network drop interrupts a download. |
| 🎨 **Dark & Light Themes** | Instant one-click theme switching built right into the sidebar. |

---

## 🌐 Supported Platforms (1,000+ Sites)

| Category | Supported Platforms |
| :--- | :--- |
| **Video** | YouTube (Videos, Shorts, Playlists, 4K/8K), Vimeo, Dailymotion, BiliBili |
| **Social Media** | Instagram (Reels, Posts, Stories), TikTok, Facebook, X (Twitter), Reddit, Pinterest, LinkedIn |
| **Music & Audio** | **Spotify** (Tracks, Albums, Playlists), SoundCloud, Bandcamp, Mixcloud |
| **Livestreams & Gaming** | Twitch (Clips & VODs), Kick |

---

## 🔄 Auto-Update Engine

YouTube and social platforms frequently change their encryption and JS challenge systems. **Media Downloader by Yash** solves this permanently:

- **On every startup:** Silently checks for a newer `yt-dlp` release and updates automatically.
- **Manual trigger:** Click **Check for Updates** in the sidebar anytime for an instant status check.
- **Standalone `.exe` ready:** In compiled `.exe` mode, `update_yt_dlp.py` fetches the latest `yt-dlp.exe` directly from GitHub Releases, safely swaps it with automatic backup/rollback protection, and requires **zero user setup**.

See [AUTO_UPDATE_GUIDE.md](./AUTO_UPDATE_GUIDE.md) for technical details.

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl + V` | Paste URL from clipboard |
| `Ctrl + Enter` | Analyze Link |
| `Ctrl + D` | Start Download |

---

## 📥 Download & Install

### Option 1: Standalone Windows Executable (No Python Required)
1. Go to the **[Releases](https://github.com/yashpalsinghsarangdevot/Media-Downloader-by-Yash/releases/latest)** page.
2. Download `Media Downloader by Yash.exe`.
3. Double-click and run — `FFmpeg`, `FFprobe`, `Deno`, and `yt-dlp` are all bundled inside.

### Option 2: Run from Source (Developers)
```bash
# 1. Clone the repository
git clone https://github.com/yashpalsinghsarangdevot/Media-Downloader-by-Yash.git
cd "Media-Downloader-by-Yash"

# 2. Install Python dependencies
pip install PyQt6 yt-dlp spotdl pillow

# 3. Ensure local binaries are in the project root
#    ffmpeg.exe, ffprobe.exe, deno.exe, yt-dlp.exe

# 4. Launch the app
python launch.py
```

### Build Standalone `.exe`
```bash
pyinstaller "Media Downloader by Yash.spec"
```
The compiled executable will be generated in `dist/Media Downloader by Yash.exe`.

---

## 💻 System Requirements

- **OS:** Windows 10 / Windows 11 (64-bit)
- **RAM:** 4 GB minimum (8 GB recommended for 4K/8K merging)
- **Storage:** ~500 MB for bundled binaries and temporary cache
- **Python (Source only):** Python 3.10+

---

## 📱 Looking for Android?

Media Downloader is also available as a **native Android app** built with **Kotlin, Jetpack Compose, WorkManager, Room, `youtubedl-android`, and `FFmpegKit`** — featuring Share-to-Download, background downloads, video & audio trimming, and automatic cloud APK builds via GitHub Actions.

👉 Check out the **[Android Repository](https://github.com/yashpalsinghsarangdevot/Media-Dowmloader-Yash-Android)**!

---

## 👤 Author & Support

<p align="left">
  <a href="https://github.com/yashpalsinghsarangdevot" target="_blank">
    <img src="./assets/github.png" width="26" align="center" alt="GitHub" /> <strong>GitHub</strong>
  </a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://instagram.com/yashhpalsingh_sarangdevot" target="_blank">
    <img src="./assets/instagram.png" width="26" align="center" alt="Instagram" /> <strong>Instagram</strong>
  </a>
</p>

**Crafted with ❤️ by Yashpal Singh Sarangdevot**

---

> **Disclaimer:** This software is intended for personal archival and educational use. Please respect copyright laws and the Terms of Service of the platforms you access.
