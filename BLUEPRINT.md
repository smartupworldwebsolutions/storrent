# STorrent Pro - BLUEPRINT
Last checked against the real code: 2026-12-25 (v2.2.0, storrent.py about 4,500 lines). Read the section for the area you touch, then the real code.

## Index
1. Files and build  2. Startup and single window  3. Data folder and settings  4. Session (libtorrent)
5. Main window and list  6. Adding torrents  7. Completion pipeline  8. Store (MSIX) differences
9. 2.2 features (built) + 2.3 plan  10. Traps and past mistakes

## 1. Files and build
- `storrent.py` the whole app. `installer.iss` Inno Setup (Program Files, shortcuts, .torrent/magnet association, firewall rule, autostart option, uninstaller; AppMutex = STorrentProMutex).
- `msix/AppxManifest.xml` Store package (version `__VERSION__` filled by CI as APP_VERSION + ".0"; file/protocol association; startupTask disabled by default).
- `.github/workflows/build.yml`: on push to main or `claude/**`: download DB-IP + build countries.bin -> pytest -> PyInstaller `--collect-all libtorrent --collect-all av` (+ countries.bin if present) -> exe must stay running 12 s -> `STorrent.exe --selftest` (Qt Multimedia FFmpeg plugin + PyAV present; writes %TEMP%\storrent-selftest.txt) -> installer -> MSIX -> release (main only, tag v<APP_VERSION>).
- `tools/build_country_db.py` (countries.bin format in its docstring). `requirements.txt`: PyQt6, libtorrent, av, psutil.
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

## 9. 2.2 features (built 2026-12-25) and 2.3 plan
2.2 = "everything uTorrent Pro has, free" (utorrent.com/pro: antivirus, HD player while downloading, converter, no ads; Pro+VPN = CyberGhost subscription, cannot be bundled).
1. Stream: `stream_buffer_target` (2% of the file, 5-20 MB), `stream_piece_plan` (head pieces + last 2 pieces), `stream_buffer_status` (head counts only while contiguous). `StreamDialog` sets sequential + file priority 7 + `set_piece_deadline`, polls every 500 ms, "Play now" skips the wait. Entry: toolbar ⏵ Stream, right-click, Files tab double-click -> `_open_media` -> `play_path_now` -> `open_media_path`.
2. Player: `PlayerWindow` (QMediaPlayer + QVideoWidget + QAudioOutput), keys Space/F/Esc/arrows, error -> offer default player. Setting `builtin_player` (Preferences > General). `HAS_PLAYER` false = default player. Windows kept in `self.players`, closed in `shutdown`.
3. Converter: `convert_media(src, dst, preset, progress, cancelled)` with `CONVERT_PRESETS` (libx264 crf + veryfast, aac/mp3; "Quick MP4" = remux only for `REMUX_OK` codecs, else ValueError). Half-written output is deleted on error/cancel. `ConvertWorker` (QThread) + `ConvertDialog`; only for complete files (`open_converter`).
4. Scan now: `scan_selected` (right-click) reuses `ScanWorker`.
5. VPN kill switch: `check_vpn` every 5 s and at start; `local_interfaces` (psutil, up interfaces only) + `interface_present` (name or IP, None = unknown = never pause). Down -> `ses.pause()` + red `vpn_label`; back -> `apply_session_settings` + `ses.resume()`. Setting `vpn_kill_switch` (on by default, only active when `bind_interface` is set).
6. Remote control: `WebRemote` = ThreadingHTTPServer on its own thread; it NEVER calls libtorrent. Reads `snapshot` (written by `web_snapshot` every tick), queues commands in `actions`, the window runs them in `run_web_actions` (on_tick). Auth: `check_basic_auth` (pbkdf2 200k, `webui_salt` + `webui_pass_hash`, no plain password stored); `client_allowed` (loopback + private/link-local when `webui_lan_only`); POST must be JSON (CSRF guard); hash must be 40/64 hex. `update_webui` starts/restarts/stops it after Preferences. Page = `WEBUI_PAGE`. API: GET /api/torrents, POST /api/add {url}, POST /api/action {hash, action: start|stop|remove|remove_data}.
7. Bandwidth priority: `torrent_bandwidth` {ih: High|Low} (Normal not stored), weights 3/2/1. `allocate_bandwidth` every 5 s: only when a global limit is on, some torrent is not Normal, and 2+ torrents are active; `split_limit` gives a slow torrent 1.5x what it uses and shares the rest. Manual per-torrent limits are kept in `user_limits` and win (min). Limits are handed back when allocation stops (`bw_managed`). Column 12 "Bandwidth".
8. Peer country: `CountryDB` / `country_of` (lazy load of `countries.bin` via `resource_path`; missing file = empty column). Peers tab column 6. Credit in About (CC BY 4.0 requires it).
Test on pain before merge: Stream a video torrent (bar, then player opens); seek + full screen; Convert a finished video to Phone and MP3; right-click Scan; set Bind to your VPN, disconnect the VPN (red sign, transfers stop), reconnect; Preferences > Remote Control on + password, open the shown address on the phone; set a speed limit and High on one torrent; Peers tab Country column.
### 2.3
- Languages (QTranslator; translations done by Gemini/Qwen, Claude only wires them), normal http/https/ftp download manager (segments, resume, clipboard, auto folders, checksum), browser extension later.

## 10. Traps and past mistakes
- Never assume libtorrent peer flags exist (`_pf`); `utp_socket` is gone in 2.1.
- PyQt6 aborts on an unhandled error in a slot: `_log_uncaught` writes `%TEMP%\storrent-error.log`; keep slots inside try/except where libtorrent can throw.
- Re-ordering the list every second broke drag-select (fixed 2.1, section 5).
- From Claude sessions tag pushes and release API calls are blocked; the workflow publishes the release itself.
- New torrents are "paused + auto-managed" (queued) for about a second before libtorrent starts them: tests must wait for that, code must treat it as queued, not stopped (2.2).
- PyAV: use `stream.codec_context.width/options/...`; `stream.width` etc. are deprecated (2.2). The MP3 decoder reports its name as "mp3float".
- Start with Windows (2.2.1): `set_autostart` writes the Run key, READS IT BACK, falls back to `startup_folder_file()` (Startup\\STorrent.cmd), never both; failure reason in `AUTOSTART_ERROR`, shown to the user. Seen on pain 2026-12-31: setting ticked but no Run entry. Cause NOT confirmed (on 2.2.1 the same PC saved fine). Never trust a registry write without reading it back.
- The web server thread must never touch libtorrent or Qt objects: snapshot + queue only (2.2).
- Adding a table column: a saved header state from an older version restores fine (Qt adds the new column at the end, checked 2026-12-25).

- signed: Claude Opus 5.5, windows-app project chat, 2026-12-25 (2.1); updated for 2.2 by Claude Opus 5.5, windows-app project chat, 2026-12-25
