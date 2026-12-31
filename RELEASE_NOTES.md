Free, ad-free BitTorrent client for Windows by Smartupworld.

**Install:** download **STorrent-Pro-Setup-2.2.1.exe** below and run it.

Windows may show a blue "Windows protected your PC" screen because the installer is new and not signed yet: click **More info → Run anyway**.

**2.2.1 - fix**
- Fixed: "Start STorrent when Windows starts" could be ticked but silently not work. STorrent now checks that Windows kept the setting, uses the Startup folder if it is blocked, and tells you if both fail.

**2.2.0 - everything uTorrent Pro has, free**
- New: **Stream** button - buffers the start of a video (and its last pieces), then plays it while it downloads.
- New: **built-in player** - play, pause, seek, volume, full screen (F), arrow keys; "Open in other player" (VLC etc.) any time. Turn off in Preferences > General.
- New: **file converter** - right-click > Convert: Phone MP4 720p, Tablet/TV MP4 1080p, MP3 audio, or a quick MP4 without re-encoding.
- New: **Scan with Microsoft Defender** in the right-click menu, any time.
- New: **VPN kill switch** - when you bind STorrent to a VPN and the VPN drops, all transfers stop (red sign in the status bar) and start again when it is back.
- New: **remote control from your phone** - Preferences > Remote Control: a web page on your home Wi-Fi, with password.
- New: **bandwidth priority** High / Normal / Low (right-click) - shares your speed limit 3 : 2 : 1, with a Bandwidth column.
- New: **peer country** column in the Peers tab (IP data by DB-IP, CC BY 4.0).

**2.1.0 - fixes and new features**
- Fixed: selecting many torrents by dragging the mouse (the list no longer jumps while you drag). New: Ctrl+A / Edit > Select All.
- New: torrent priority - right-click > Priority (Highest, Higher, Lower, Lowest) or Ctrl+Up / Ctrl+Down; works on all selected torrents.
- New: when all downloads finish - exit, sleep, hibernate or shut down (Options menu), with 30 seconds to cancel.
- New: run your own program when a download completes, and optional Microsoft Defender scan of finished downloads (Preferences > When Complete).
- New: "Download first and last pieces first" for quick previews, super seeding, Copy Info Hash.
- New: port status in the bottom bar (green = open, orange = not reachable from outside).
- New: recently used folders in the Add Torrent window; show/hide and move list columns (right-click the column titles).
- New: portable mode - put an empty portable.txt next to STorrent.exe and all data stays in a Data folder there.
- New: web seeds in the torrent creator; optional "add the magnet link I copied"; switch off the update check.
- Fixed: adding a torrent that is already in the list now says so (and adds its new trackers).
- Fixed: skipped files no longer lose their .!st ending when a torrent finishes; watch folder no longer grabs a .torrent that is still being copied.
- Fixed: Store version now starts minimized to the tray when Windows starts it; IPv6 peer addresses shown correctly; RSS and .torrent downloads limited to 20 MB.
- Scheduler: the same start and end hour now means all day.

**2.0.4:** the app now checks for new versions (once at startup, then every 12 hours) and shows "Update available" in the bottom bar with a download link. Nothing is installed automatically and no personal data is sent.

**2.0.3:** the Name column can now be resized by dragging; the Pause button is now called Stop (it fully stops a torrent, downloading or seeding, and keeps it in the list until you press Start).

**2.0.2:** adds the Microsoft Store (MSIX) package build. No changes to how the installer version works.

**2.0.1:** fixed a crash when clicking a torrent that has peers (the app closed without a message). Errors in the details panel are now logged instead of closing the app.

**What's new in 2.0.0:** single-window mode, start with Windows, light/dark theme fix, Program Files installer, every setting now works, torrent creator, RSS auto-download, scheduler, transfer cap, speed graph and more.
