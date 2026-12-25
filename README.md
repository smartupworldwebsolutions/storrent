# STorrent Pro

Free, ad-free BitTorrent client for Windows by [Smartupworld](https://smartupworld.com).
No ads, no trackers, no telemetry.

## Download
Get the latest installer from the [Releases](../../releases) page.

## Features
- Stream while downloading: buffer bar, built-in player (or your own, e.g. VLC)
- File converter (phone / tablet-TV MP4, MP3, quick remux), Microsoft Defender scan
- VPN kill switch, phone remote control (web page, password, home network only)
- Bandwidth priority High/Normal/Low, peer country column
- Single window: opening a .torrent or magnet link sends it to the running app
- Starts with Windows (minimized to tray), light / dark / system theme
- Choose files, folder and label when adding; drag & drop; .torrent URLs
- Torrent creator, sequential streaming, per-torrent speed limits, queue control
- RSS feeds with auto-download filters
- Bandwidth scheduler, 🐢 speed limiter, transfer cap (daily/monthly)
- Seeding goals (ratio / time), move completed downloads, watch folders
- Proxy (SOCKS/HTTP), VPN/interface binding, IP blocklists, encryption
- Torrent priority (queue order), first and last pieces first, super seeding
- When all downloads finish: exit, sleep, hibernate or shut down
- Run your own program and/or a Microsoft Defender scan when a download completes
- Port status indicator, recent folders, show/hide columns, portable mode

## Build from source
Windows: install Python 3.11 and Inno Setup 6, then run `build.bat`.
GitHub Actions builds the installer automatically on every push (see `.github/workflows/build.yml`).

## Tests
`python -m pytest -q tests` (runs without a screen). GitHub runs them before every build.

## License
GPL-3.0 — see [LICENSE](LICENSE).
