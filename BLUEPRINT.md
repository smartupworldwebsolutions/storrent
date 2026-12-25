# STorrent Pro - BLUEPRINT
Last checked against the real code: 2026-12-25 (v2.1.0, storrent.py about 3,460 lines). Read the section for the area you touch, then the real code.

## Index
1. Files and build  2. Startup and single window  3. Data folder and settings  4. Session (libtorrent)
5. Main window and list  6. Adding torrents  7. Completion pipeline  8. Store (MSIX) differences
9. Plan for 2.2 normal downloads  10. Traps and past mistakes

## 1. Files and build
- `storrent.py` the whole app. `installer.iss` Inno Setup (Program Files, shortcuts, .torrent/magnet association, firewall rule, autostart option, uninstaller; AppMutex = STorrentProMutex).
- `msix/AppxManifest.xml` Store package (version `__VERSION__` filled by CI as APP_VERSION + ".0"; file/protocol association; startupTask disabled by default).
- `.github/workflows/build.yml`: on push to main or `claude/**`: pytest -> PyInstaller `--collect-all libtorrent` -> exe must stay running 12 s -> installer -> MSIX -> release (main only, tag v<APP_VERSION>).
- New version = change `APP_VERSION` in storrent.py AND `#define AppVersion` in installer.iss, update RELEASE_NOTES.md (shown on the release page).

## 2. Startup and single window
- `main()`: tries `send_to_running_instance` (QLocalSocket `STorrentPro-<user>`), then a Windows mutex, then starts `QLocalServer`. Later launches send their args (files/magnets) as JSON.
- `--minimized` starts in the tray. Store version: boot launch detected by `system_uptime_seconds() < 240` with no args (startup task cannot pass args).

## 3. Data folder and settings
- `DATA_DIR`: env `STORRENT_DATA_DIR` (tests) > portable (`portable.txt` next to exe -> `<exe>\Data`) > `%APPDATA%\STorrent`.
- `config.json` = DEFAULTS + saved values; written atomically (`.tmp` + replace). Resume files `state\<infohash>.fastresume`, session state `session.dat`.
- Per-torrent lists saved in config: torrent_labels, finished_hashes, goal_done, stored_torrents, first_last, rss_seen, recent_folders, table_header_state (base64 QHeaderView state).

## 4. Session (libtorrent)
- `create_session` / `apply_session_settings`: listen + outgoing interface (VPN binding acts as kill switch), DHT/LSD/UPnP/NAT-PMP, encryption, proxy, queue limits. `disable_leaks` forces anonymous mode and switches off UPnP/NAT-PMP/LSD.
- Rate limits: `apply_rate_limits` (scheduler window via `in_time_window`, or the 🐢 button).
- Alerts handled in `process_alerts` every second (resume data, finished, metadata, errors, moves, listen ok/failed).

## 5. Main window and list
- `refresh(tick)` every second builds rows, counts, cap and goals; `_fill_table` writes the table; `_update_status` the status bar/title/tray/graph.
- Drag-select fix (2.1): when the mouse button is held over the list, `_fill_table` is skipped for that tick.
- Priority = queue order (`move_queue` top/up/down/bottom; Ctrl+Up/Down/Home/End; context menu "Priority").
- Column 0 = queue number. Header right-click = show/hide columns, "Reset columns".

## 6. Adding torrents
- `add_torrent_file`, `add_magnet_link`, `add_from_url` (UrlTorrentWorker, 20 MB cap) -> `_finalize_add` (dialog with recent folders, label, sequential, first/last; duplicate check: lt 2.1 returns the existing handle, lt 2.0 raises "duplicate").
- Watch folder: every 5 s, skips files changed in the last 3 s, renames loaded ones to `.loaded` (or deletes).
- Clipboard: optional magnet offer (`watch_clipboard`); `_copy_quiet` stops our own copies being offered back.

## 7. Completion pipeline
- `on_torrent_finished`: strip `.!st` only from complete files -> notify -> `after_complete` (Defender scan in ScanWorker via MpCmdRun.exe; user command with %N %F %D %L %I %Z) -> move completed -> move stored .torrent.
- `check_all_done`: when the last download finishes and an action is set: 30 s countdown, then exit/sleep/hibernate/shut down; the action resets to Nothing.

## 8. Store (MSIX) differences (`IS_PACKAGED`)
- No registry autostart (Windows Settings > Apps > Startup), no firewall rule, association via ms-settings:defaultapps, no update check, data folder redirected by Windows.
- Still to test on a real PC with the Store version: association, data folder, one-window handover, boot start minimized.

## 9. Plans (not built yet)
### 2.2 = "everything uTorrent Pro has, free" (Mahmud 2026-12-25: "add everything utorrent pro has, don't miss anything")
uTorrent Pro official list (utorrent.com/pro, checked 2026-12-25): built-in antivirus, HD player that plays while downloading, file converter for other devices, no ads, premium support; Pro+VPN = a CyberGhost subscription (cannot be bundled).
Build in this order, one commit each, tests for each:
1. Stream button + buffer bar: sequential + first/last on, wait until the first N MB (about 2% or 20 MB) of the file is contiguous (`h.have_piece`), show progress, then open.
2. Built-in player window: QtMultimedia QMediaPlayer + QVideoWidget (FFmpeg backend in PyQt6-Qt6 wheels); play/pause/seek/volume/fullscreen; "Open in VLC / default player" fallback. Check that PyInstaller collects the multimedia plugins and that the MSIX still passes.
3. File converter: PyAV (`av` package, bundles FFmpeg libs, GPL-3 compatible) in a QThread; presets Phone MP4 H.264 720p + AAC, Tablet 1080p, Audio MP3, Quick MP4 (remux, no re-encode); progress bar; right-click > Convert.
4. Antivirus: right-click "Scan now with Microsoft Defender" (ScanWorker already exists).
5. VPN kill switch: when bind_interface is set and that interface/IP disappears, pause all and show a red status; resume when it is back (check every 5 s with psutil or socket).
6. Remote control (WebUI): small HTTP server on a QThread (http.server, no extra package), off by default, password (pbkdf2), port 8090, LAN only by default; mobile page: list, add magnet/URL, start/stop/remove; JSON API.
7. Bandwidth allocation per torrent High/Normal/Low: only when a global limit is active, split the limit by weights 3/2/1 every 5 s with per-torrent set_download_limit/set_upload_limit; column "Bandwidth".
8. Peer country column: DB-IP "IP to Country Lite" (CC BY 4.0, credit in About) as a compact range file, loaded lazily.
### 2.3
- Languages (QTranslator; translations done by Gemini/Qwen, Claude only wires them), normal http/https/ftp download manager (segments, resume, clipboard, auto folders, checksum), browser extension later.

## 10. Traps and past mistakes
- Never assume libtorrent peer flags exist (`_pf`); `utp_socket` is gone in 2.1.
- PyQt6 aborts on an unhandled error in a slot: `_log_uncaught` writes `%TEMP%\storrent-error.log`; keep slots inside try/except where libtorrent can throw.
- Re-ordering the list every second broke drag-select (fixed 2.1, section 5).
- From Claude sessions tag pushes and release API calls are blocked; the workflow publishes the release itself.

- signed: Claude Opus 5.5, windows-app project chat, 2026-12-25
