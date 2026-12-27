# core_engine.py - Media Extraction and Trimming Engine
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.parse
import urllib.request

from PyQt6.QtCore import QThread, pyqtSignal
import yt_dlp

ANSI_RE = re.compile(r'\x1b\[[0-9;]*m')
CONTROL_CHARS_RE = re.compile(r'[\x00-\x1f\x7f]')
ILLEGAL_WIN_CHARS_RE = re.compile(r'[\\/*?:"<>|]')
WINDOWS_RESERVED_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})
MAX_FILENAME_LEN = 150
MAX_THUMBNAIL_BYTES = 5 * 1024 * 1024  # 5 MB cap
DEFAULT_HTTP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Safari/537.36"

if getattr(sys, "frozen", False):
    DEFAULT_PROJECT_ROOT = sys._MEIPASS
else:
    DEFAULT_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


def _strip_ansi(s):
    return ANSI_RE.sub('', str(s or '')).strip()


def _set_windows_awake(keep_awake: bool):
    """Prevent Windows sleep/screen timeout while downloading, restore when done."""
    if os.name != 'nt':
        return
    try:
        # ES_CONTINUOUS = 0x80000000, ES_SYSTEM_REQUIRED = 0x00000001, ES_DISPLAY_REQUIRED = 0x00000002
        flags = 0x80000003 if keep_awake else 0x80000000
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except Exception:
        pass


def sanitize_filename(title):
    """Sanitize a filename safely for Windows filesystems."""
    cleaned = str(title or "")
    cleaned = CONTROL_CHARS_RE.sub("", cleaned)
    cleaned = ILLEGAL_WIN_CHARS_RE.sub("", cleaned)
    cleaned = cleaned.strip(" .")
    if len(cleaned) > MAX_FILENAME_LEN:
        cleaned = cleaned[:MAX_FILENAME_LEN].rstrip(" .")
    if not cleaned:
        return "video"
    base_part = cleaned.split(".")[0].strip().upper()
    if base_part in WINDOWS_RESERVED_NAMES:
        cleaned = f"_{cleaned}"
        if len(cleaned) > MAX_FILENAME_LEN:
            cleaned = cleaned[:MAX_FILENAME_LEN].rstrip(" .")
    return cleaned or "video"


def parse_time_to_seconds(time_str):
    """Converts HH:MM:SS or MM:SS or SS string to total seconds (float)."""
    try:
        parts = str(time_str).strip().split(':')
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        else:
            return float(parts[0])
    except (ValueError, IndexError):
        return 0.0


def format_seconds_to_hhmmss(seconds):
    """Converts seconds (int/float) to HH:MM:SS string."""
    try:
        seconds = max(0, int(float(seconds)))
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h:02d}:{m:02d}:{s:02d}"
    except (ValueError, TypeError):
        return "00:00:00"


def get_error_message(e):
    """Parses exceptions into user-friendly instructions without ANSI codes."""
    error_msg = _strip_ansi(str(e))
    if "Sign in to confirm you're not a bot" in error_msg:
        return (
            "YouTube Bot Detection: Access denied. This can happen if the video is "
            "age-restricted or YouTube has flagged the current IP. Try a different video "
            "or wait a few minutes."
        )
    if "cookie database" in error_msg.lower():
        return (
            "Browser Lock Error: Please CLOSE your web browser (Chrome/Edge/Firefox) "
            "so the app can sync your session data."
        )
    return error_msg


def get_standard_ydl_opts(project_root, nocheckcertificate=False, speed_limit=None):
    """Returns a robust yt-dlp configuration for standalone distribution."""
    opts = {
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'concurrent_fragment_downloads': 6,
        'buffersize': 1024 * 512,
        'ffmpeg_location': project_root,
    }

    if nocheckcertificate:
        opts['nocheckcertificate'] = True

    if speed_limit and speed_limit > 0:
        opts['ratelimit'] = speed_limit

    return opts


def _looks_like_playlist_url(url: str) -> bool:
    lower = (url or "").lower()
    return ("list=" in lower) or ("/playlist" in lower) or ("/sets/" in lower)


def _fetch_thumbnail_bytes(thumb_url: str):
    """Download thumbnail bytes safely with User-Agent, timeout, and 5 MB cap."""
    if not thumb_url:
        return None
    try:
        req = urllib.request.Request(thumb_url, headers={'User-Agent': DEFAULT_HTTP_UA})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read(MAX_THUMBNAIL_BYTES + 1)
            if len(data) > MAX_THUMBNAIL_BYTES:
                return data[:MAX_THUMBNAIL_BYTES]
            return data
    except Exception:
        return None


class DownloadThread(QThread):
    progress_signal = pyqtSignal(dict)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, task_data, project_root=DEFAULT_PROJECT_ROOT, speed_limit=None, playlist_mode=False):
        super().__init__()
        self.task_data = task_data
        self.project_root = project_root
        self.speed_limit = speed_limit
        self.playlist_mode = bool(playlist_mode)
        self.url = (task_data.get('url') or '').strip()
        self.save_path = (task_data.get('save_path') or '').strip()
        self.title = task_data.get('title')
        self.category = task_data.get('category', 'Video')
        self.trim_enabled = bool(task_data.get('trim_enabled', False))
        self.start_time = task_data.get('start_time', '00:00:00')
        self.end_time = task_data.get('end_time', '00:00:00')
        self.cookiefile = task_data.get('cookiefile', None)
        self.format_id = task_data.get('format_id')
        self.download_thumbnail = bool(task_data.get('download_thumbnail', False))
        self._cancel_event = threading.Event()

    def cancel(self):
        """Request cooperative cancellation of the active download."""
        self._cancel_event.set()

    def sanitize_filename(self, title):
        return sanitize_filename(title)

    def _is_audio_only(self):
        return "audio only" in (self.category or "").lower()

    def _is_video_only(self):
        return "video-only" in (self.category or "").lower()

    def _get_format_string(self, playlist_mode=False):
        fid = None if playlist_mode else (str(self.format_id).strip() if self.format_id else None)
        if self._is_audio_only():
            if fid:
                return f"{fid}/bestaudio/best"
            return "bestaudio/best"
        if self._is_video_only():
            if fid:
                return f"{fid}/bestvideo/best"
            return "bestvideo/best"
        # "Video" or "Video with Sound" (compatibility)
        if fid:
            return f"{fid}+bestaudio[ext=m4a]/{fid}+bestaudio/{fid}/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best"
        return "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"

    def run(self):
        _set_windows_awake(True)
        try:
            project_root = self.project_root if self.project_root else DEFAULT_PROJECT_ROOT

            if not self.url:
                self.finished_signal.emit(False, "No URL provided.")
                return

            if not self.save_path or not os.path.isdir(self.save_path):
                self.finished_signal.emit(False, f"Save path is not a valid folder: {self.save_path}")
                return

            if self._cancel_event.is_set():
                self.finished_signal.emit(False, "Download cancelled.")
                return

            # Spotify handling via spotdl if available
            if "spotify.com" in self.url.lower():
                spotdl_path = shutil.which("spotdl")
                if not spotdl_path:
                    self.finished_signal.emit(
                        False,
                        "Spotify downloads require 'spotdl' to be installed and available on PATH "
                        "(run: pip install spotdl).",
                    )
                    return
                cmd = [spotdl_path, self.url, "--output", self.save_path]
                self.progress_signal.emit({
                    'percent': -1,
                    'speed': '',
                    'eta': '',
                    'stage': 'Syncing from Spotify...',
                    'title': self.title or 'Spotify Track',
                })
                run_kwargs = {
                    'capture_output': True,
                    'text': True,
                    'encoding': 'utf-8',
                    'errors': 'replace',
                }
                if os.name == 'nt':
                    run_kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
                res = subprocess.run(cmd, **run_kwargs)
                if self._cancel_event.is_set():
                    self.finished_signal.emit(False, "Download cancelled.")
                elif res.returncode == 0:
                    self.finished_signal.emit(True, "Spotify download completed successfully.")
                else:
                    err_text = _strip_ansi((res.stderr or res.stdout or "Unknown spotdl error")[:300])
                    self.finished_signal.emit(False, f"Spotify error: {err_text}")
                return

            ydl_opts = get_standard_ydl_opts(project_root, speed_limit=self.speed_limit)

            if self.playlist_mode:
                ydl_opts['noplaylist'] = False
                ydl_opts['format'] = self._get_format_string(playlist_mode=True)
                raw_folder = (self.title or "").strip() or "Playlist"
                playlist_folder = self.sanitize_filename(raw_folder)
                playlist_dir = os.path.join(self.save_path, playlist_folder)
                os.makedirs(playlist_dir, exist_ok=True)
                output_template = os.path.join(playlist_dir, "%(playlist_index)02d - %(title).150s.%(ext)s")
            else:
                ydl_opts['format'] = self._get_format_string(playlist_mode=False)
                raw_title = (self.title or "").strip()
                if raw_title:
                    base_name = self.sanitize_filename(raw_title)
                    final_name = base_name
                    counter = 1
                    existing_stems = {
                        os.path.splitext(f)[0].lower()
                        for f in os.listdir(self.save_path)
                    }
                    while final_name.lower() in existing_stems:
                        final_name = f"{counter} - {base_name}"
                        counter += 1
                    output_template = os.path.join(self.save_path, f"{final_name}.%(ext)s")
                else:
                    output_template = os.path.join(self.save_path, "%(title).150s.%(ext)s")

            ydl_opts.update({
                'outtmpl': output_template,
                'progress_hooks': [self._progress_hook],
            })
            if self.cookiefile:
                ydl_opts['cookiefile'] = self.cookiefile

            postprocessors = []
            if self._is_audio_only():
                postprocessors.append({
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '320',
                })
                ydl_opts['merge_output_format'] = None
            else:
                ydl_opts['merge_output_format'] = 'mp4'

            if self.download_thumbnail:
                ydl_opts['writethumbnail'] = True
                postprocessors.append({
                    'key': 'FFmpegThumbnailsConvertor',
                    'format': 'jpg',
                })

            if postprocessors:
                ydl_opts['postprocessors'] = postprocessors

            # Do not apply single-clip trimming to entire playlists
            if self.trim_enabled and not self.playlist_mode:
                start_val = parse_time_to_seconds(self.start_time)
                end_val = parse_time_to_seconds(self.end_time)
                if end_val > start_val:
                    ydl_opts['download_ranges'] = yt_dlp.utils.download_range_func(None, [(start_val, end_val)])
                    ydl_opts['force_keyframes_at_cuts'] = True
                else:
                    self.finished_signal.emit(False, "End time must be greater than start time for trimming.")
                    return

            self.progress_signal.emit({
                'percent': -1,
                'speed': '',
                'eta': '',
                'stage': 'Connecting...',
                'title': self.title or 'Media',
            })
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])

            if self._cancel_event.is_set():
                self.finished_signal.emit(False, "Download cancelled.")
            else:
                self.finished_signal.emit(True, "Download completed successfully.")
        except yt_dlp.utils.DownloadCancelled:
            self.finished_signal.emit(False, "Download cancelled.")
        except Exception as e:
            if self._cancel_event.is_set():
                self.finished_signal.emit(False, "Download cancelled.")
            else:
                self.finished_signal.emit(False, get_error_message(e))
        finally:
            _set_windows_awake(False)

    def _progress_hook(self, d):
        if self._cancel_event.is_set():
            raise yt_dlp.utils.DownloadCancelled("Download cancelled by user.")
        status = d.get('status')
        if status == 'downloading':
            downloaded = d.get('downloaded_bytes') or 0
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            if total > 0:
                percent = max(0.0, min(100.0, (downloaded / total) * 100.0))
            else:
                p_str = _strip_ansi(d.get('_percent_str', '')).replace('%', '').strip()
                try:
                    percent = float(p_str)
                except Exception:
                    percent = -1.0
            speed = _strip_ansi(d.get('_speed_str', ''))
            eta = _strip_ansi(d.get('_eta_str', ''))
            stage = 'Fast Trimming...' if (self.trim_enabled and not self.playlist_mode) else 'Downloading...'
            self.progress_signal.emit({
                'percent': percent,
                'speed': speed if speed and speed != 'Unknown B/s' else '',
                'eta': eta if eta and eta != 'Unknown' else '',
                'stage': stage,
                'title': self.title or 'Media',
            })
        elif status == 'finished':
            self.progress_signal.emit({
                'percent': -1,
                'speed': '',
                'eta': '',
                'stage': 'Merging / Processing...',
                'title': self.title or 'Media',
            })


class InfoFetcherThread(QThread):
    info_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)

    def __init__(self, url, cookiefile=None, project_root=DEFAULT_PROJECT_ROOT):
        super().__init__()
        self.url = (url or "").strip()
        self.cookiefile = cookiefile
        self.project_root = project_root

    def _fetch_spotify_oembed(self):
        oembed_url = f"https://open.spotify.com/oembed?url={urllib.parse.quote(self.url, safe='')}"
        req = urllib.request.Request(oembed_url, headers={'User-Agent': DEFAULT_HTTP_UA})
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode('utf-8', errors='replace'))
        title = payload.get('title') or 'Spotify Track'
        thumb_data = _fetch_thumbnail_bytes(payload.get('thumbnail_url'))
        return {
            'title': title,
            'thumbnail_data': thumb_data,
            'duration': 0,
            'duration_str': '00:00:00',
            'uploader': payload.get('provider_name') or 'Spotify',
            'video_formats': [],
            'audio_formats': [],
            'is_playlist': '/playlist/' in self.url.lower() or '/album/' in self.url.lower(),
        }

    def run(self):
        try:
            if not self.url:
                self.error_signal.emit("Please enter a valid URL.")
                return

            if "spotify.com" in self.url.lower():
                data = self._fetch_spotify_oembed()
                self.info_signal.emit(data)
                return

            project_root = self.project_root if self.project_root else DEFAULT_PROJECT_ROOT
            ydl_opts = get_standard_ydl_opts(project_root)
            if self.cookiefile:
                ydl_opts['cookiefile'] = self.cookiefile

            if _looks_like_playlist_url(self.url):
                ydl_opts['extract_flat'] = 'in_playlist'
                ydl_opts['noplaylist'] = False

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)

            if not info or not isinstance(info, dict):
                self.error_signal.emit("Could not extract media metadata from this URL.")
                return

            is_playlist = info.get('_type') == 'playlist' or ('entries' in info and not info.get('formats'))
            best_video_by_height = {}
            best_audio_by_key = {}

            for f in (info.get('formats') or []):
                if not isinstance(f, dict):
                    continue
                vcodec = f.get('vcodec')
                acodec = f.get('acodec')
                ext = f.get('ext') or ''
                if vcodec != 'none' and f.get('height'):
                    try:
                        height = int(f['height'])
                    except (ValueError, TypeError):
                        continue
                    vcodec_lower = str(vcodec or '').lower()
                    tbr = float(f.get('tbr') or f.get('vbr') or 0)
                    rank = (
                        1 if ext.lower() == 'mp4' else 0,
                        1 if ('avc' in vcodec_lower or 'h264' in vcodec_lower) else 0,
                        tbr,
                    )
                    existing = best_video_by_height.get(height)
                    if existing is None or rank > existing[0]:
                        best_video_by_height[height] = (rank, {
                            'format_id': f.get('format_id'),
                            'height': height,
                            'ext': ext,
                            'note': f.get('format_note') or f.get('resolution') or f"{height}p",
                        })
                elif vcodec == 'none' and acodec != 'none':
                    abr = f.get('abr') or 0
                    try:
                        abr_int = int(float(abr))
                    except (ValueError, TypeError):
                        abr_int = 0
                    key = f"{abr_int}_{ext}"
                    if key not in best_audio_by_key:
                        note = f.get('format_note') or (f"{abr_int}kbps" if abr_int else (ext or "audio"))
                        best_audio_by_key[key] = {
                            'format_id': f.get('format_id'),
                            'abr': abr_int,
                            'ext': ext,
                            'note': note,
                        }

            video_formats = [item[1] for item in best_video_by_height.values()]
            video_formats.sort(key=lambda x: x['height'], reverse=True)

            audio_formats = list(best_audio_by_key.values())
            audio_formats.sort(key=lambda x: x['abr'], reverse=True)

            thumb_url = info.get('thumbnail')
            if not thumb_url:
                thumbs = info.get('thumbnails') or []
                if thumbs and isinstance(thumbs[-1], dict):
                    thumb_url = thumbs[-1].get('url')
            if not thumb_url and is_playlist:
                entries = info.get('entries')
                if isinstance(entries, list) and entries:
                    first = entries[0] or {}
                    thumb_url = first.get('thumbnail')
                    if not thumb_url and first.get('thumbnails'):
                        thumb_url = first['thumbnails'][-1].get('url')

            thumb_data = _fetch_thumbnail_bytes(thumb_url)
            duration = info.get('duration') or 0
            data = {
                'title': info.get('title') or 'video',
                'thumbnail_data': thumb_data,
                'duration': duration,
                'duration_str': format_seconds_to_hhmmss(duration),
                'uploader': info.get('uploader'),
                'video_formats': video_formats,
                'audio_formats': audio_formats,
                'is_playlist': is_playlist,
            }
            self.info_signal.emit(data)
        except Exception as e:
            self.error_signal.emit(get_error_message(e))
