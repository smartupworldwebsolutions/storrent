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

## 9. Plan for 2.2 normal downloads (not built yet)
- New `HttpDownload` engine in a QThread pool: HEAD/GET with Range, N segments (default 8) written into one pre-sized file, state saved in `DATA_DIR\http\<id>.json` for resume, retry with backoff, "refresh link" for expired URLs, speed limit shared with the scheduler/🐢, checksum check, Last-Modified timestamp, auto folders by file type, batch URLs.
- UI: a "Downloads" group in the sidebar (same table, own columns) and "+ Download URL" button; clipboard offer extended to http links.
- Browser extension = 2.3 (needs Native Messaging host).

## 10. Traps and past mistakes
- Never assume libtorrent peer flags exist (`_pf`); `utp_socket` is gone in 2.1.
- PyQt6 aborts on an unhandled error in a slot: `_log_uncaught` writes `%TEMP%\storrent-error.log`; keep slots inside try/except where libtorrent can throw.
- Re-ordering the list every second broke drag-select (fixed 2.1, section 5).
- From Claude sessions tag pushes and release API calls are blocked; the workflow publishes the release itself.

- signed: Claude Opus 5.5, windows-app project chat, 2026-12-25
