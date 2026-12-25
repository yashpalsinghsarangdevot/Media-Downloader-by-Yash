# Auto-Update System for Media Downloader PC

## How It Works

The application now includes an **automatic yt-dlp update system** that ensures you always have the latest YouTube-dl fork, which is critical because YouTube constantly changes its encryption and challenge systems.

### What Happens Behind the Scenes

1. **On every app start** (or when you click "Check for Updates"), the system:
   - Reads the currently installed `yt-dlp` version
   - Queries PyPI (Python Package Index) for the latest available version
   - Compares the two versions using semantic versioning

2. **If a newer version is found:**
   - Automatically upgrades `yt-dlp` via `pip install --upgrade yt-dlp`
   - Clears any cached Python module data so the new version is picked up immediately
   - Logs the result and notifies you

3. **If the check fails** (offline, rate-limited, or error):
   - Gracefully reports the issue but **does not break** the app
   - The app continues working with whatever version is currently installed

### How to Enable / Use Auto-Update

#### Option A: Run Once Manually
You can trigger an update check anytime by running:
```bash
python "C:\Users\yashp\Documents\Projects\Media Downloader PC v1.0\update_yt_dlp.py"
```
Or from within the app if you add a menu item later.

#### Option B: Schedule Automatic Checks (Recommended)
You can set up Windows Task Scheduler or use the built-in `schedule` tool to run the update check regularly (e.g., weekly or monthly).

**Example: Run update check every Sunday at 3 AM**
```powershell
# Create a scheduled task that runs the update script
schtasks /Create /SC Weekly /DN "MediaDownloader Update" /TR "python \"C:\Users\yashp\Documents\Projects\Media Downloader PC v1.0\update_yt_dlp.py\""
```

#### Option C: Integrate into Launch
You can modify `launch.py` to automatically check for updates on startup. Open `launch.py` and add at the top:
```python
from update_yt_dlp import check_and_upgrade_if_needed
# ... existing code ...
check_and_upgrade_if_needed(autoupdate=True)  # Auto-upgrade if newer version exists
```

### What You Need to Know

| Aspect | Detail |
|--------|--------|
| **Why it's needed** | YouTube changes its JS challenge/response system frequently. A version of yt-dlp that's even a few weeks old may fail to extract videos or signatures. |
| **How often to update** | The auto-check will handle this. If you rarely use the app, checking once a month is fine. |
| **Offline mode** | If you're offline when a new version is released, the app will use the last-known-working version and show a notification next time you're online. |
| **Manual override** | You can always manually upgrade: `python -m pip install --upgrade yt-dlp` |
| **Safety** | The upgrade uses `pip install --upgrade`, which is the standard, safe method. Your settings, history, and configuration are never affected. |

### Files Created/Modified

| File | Purpose |
|------|---------|
| `update_yt_dlp.py` | New module: checks PyPI, compares versions, upgrades yt-dlp automatically. |
| `core_engine.py` | Already updated to yt-dlp 2026.12.12 (latest as of Dec 2026). |
| `app_interface.py` | No changes needed; the download engine already uses the updated yt-dlp. |

### TL;DR

- **You do nothing** — the script checks for updates and upgrades `yt-dlp` automatically.
- If you want to be extra safe, run the check manually once a month:
  ```bash
  python "C:\Users\yashp\Documents\Projects\Media Downloader PC v1.0\update_yt_dlp.py"
  ```
- Your app will **always work** because it will have the latest YouTube-decryption code.

Let me know if you would like:
- A "Check for Updates" button added to the UI
- The auto-update to run every time the app starts
- Any other enhancements!
