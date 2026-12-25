# STorrent Pro: Competitive Feature Analysis & Product Roadmap

**Target Stack:** Python + PyQt6 + libtorrent 2.x (Windows 10/11, GPL-3.0)  
**Scope:** Hybrid BitTorrent Client + Normal (HTTP/HTTPS/FTP) Download Manager  
**Note:** All features analyzed below are strictly legitimate protocol, networking, productivity, and UX capabilities. Piracy-enabling tools (such as built-in torrent index scrapers or DRM bypasses) are intentionally excluded.

---

## 1. Feature-by-Feature Comparison Matrix

**Legend:** ✅ Native / Built-in | 🔌 Via Plugin/Extension | 💰 Paid / Pro Tier Only | ⚠️ Partial / Limited | ❌ Missing

| Feature | STorrent Pro | qBittorrent | uTorrent Pro | BitTorrent Pro | BitComet | Deluge | Transmission | Tixati | Motrix | FDM | IDM |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **License / Price** | GPL-3.0 (Free) | GPL-3.0 (Free) | Paid ($19.95/yr) | Paid ($19.95/yr) | Freeware (Ads) | GPL-3.0 (Free) | GPL/MIT (Free) | Freeware | MIT (Free) | Freeware | Paid ($24.95) |
| **BitTorrent + Magnet** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **HTTP/HTTPS/FTP Manager** | 🚧 Planned | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| **Multi-Connection HTTP Acceleration** | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| **Browser Extension (Auto-Intercept)** | ❌ | ❌ | ❌ | ❌ | 🔌 | ❌ | ❌ | ❌ | 🔌 | 🔌 | 🔌 |
| **Single Window / Tray / Autostart** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Light / Dark / System Theme** | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Add-Torrent Dialog + Free Space** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | N/A |
| **Torrent Creator** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| **RSS Auto-Download + Filters** | ✅ | ✅ | ✅ | ✅ | ✅ | 🔌 | ❌ | ✅ | ❌ | ❌ | ❌ |
| **Bandwidth Scheduler (Overnight)** | ✅ | ✅ | ✅ | ✅ | ✅ | 🔌 | ✅ | ✅ | ❌ | ✅ | ✅ |
| **One-Click Speed Limiter** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Transfer Caps (Daily/Monthly)** | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ |
| **Seeding Goals (Ratio / Time)** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | N/A |
| **Watch Folders & Move Completed** | ✅ | ✅ | ✅ | ✅ | ✅ | 🔌 | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Per-File Priority & Sequential** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | N/A |
| **VPN / Network Interface Binding** | ✅ | ✅ | ❌ | ❌ | ❌ | ⚠️ | ❌ | ✅ | ❌ | ❌ | ❌ |
| **SOCKS / HTTP Proxy** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ |
| **IP Blocklists (.p2p / .dat)** | ✅ | ✅ | ✅ | ✅ | ✅ | 🔌 | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Web UI / Remote Control** | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **Super-Seeding (Initial Seeding)** | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | N/A |
| **Post-Download Script / Command** | ❌ | ✅ | ✅ | ✅ | ✅ | 🔌 | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Auto-Shutdown / Hibernate** | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ | ✅ | ✅ |
| **Portable Mode (USB / No-Install)** | ❌ | ⚠️ | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ | ✅ | ⚠️ | ❌ |
| **Antivirus Scan on Completion** | ❌ | ❌ | 💰 | 💰 | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |

**Primary Feature Sources:**
* [qBittorrent GitHub & Options Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)
* [uTorrent Classic Pro Official Features](https://www.utorrent.com/pro/)
* [BitComet Official Feature List](https://www.bitcomet.com/en/features) & [BitComet Wiki](https://wiki.bitcomet.com/bitcomet-feature-list/)
* [Deluge Official About & Features](https://deluge-torrent.org/about/)
* [Transmission Features Overview (FossHub)](https://www.fosshub.com/Transmission.html)
* [Tixati Official Features & Windows Editions](https://tixati.com/) | [Tixati Windows](https://tixati.com/windows)
* [Motrix Official Site](https://motrix.app/) & [Motrix 2.0 Feature Review](https://www.opensourcealternatives.to/item/motrix)
* [Free Download Manager Official Features](https://www.freedownloadmanager.org/features.htm)
* [Internet Download Manager Official Features](https://www.internetdownloadmanager.com/features2.html) & [IDM Changelog](https://www.internetdownloadmanager.com/news.html)

---

## 2. Missing Features Analysis

*Difficulty is estimated specifically for **Python + PyQt6 + libtorrent 2.x** on Windows 10/11.*

### A) Torrent Features

1. **Web UI & REST API (Remote Control)**
   * **What it does:** Lets users view, add, pause, and manage torrents from a phone or another PC through a web browser.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitTorrent Pro, BitComet, Deluge, Transmission, Tixati, Motrix, FDM.
   * **User demand:** **High** — Power users frequently request mobile-friendly Web UIs and API access for home servers and remote management ([r/torrents](https://www.reddit.com/r/torrents/comments/1qz5s3m/whats_the_best_torrent_client_to_use_newcomer/), [r/qBittorrent](https://www.reddit.com/r/qBittorrent/comments/1fua9nh/another_dark_theme_complaint_thread_totally/)).
   * **Difficulty:** **Medium** (FastAPI/aiohttp local server + lightweight responsive HTML/JS frontend).

2. **First-and-Last Piece Priority**
   * **What it does:** Downloads the very first and last pieces of a file first so users can preview legitimate media or archives before completion.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitTorrent Pro, BitComet, Tixati.
   * **User demand:** **High** — Essential companion to sequential downloading for instant media previewing ([qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent), [BitComet Features](https://www.bitcomet.com/en/features)).
   * **Difficulty:** **Easy** (Natively supported in `libtorrent` via `piece_priority()`).

3. **Super-Seeding (Initial Seeding)**
   * **What it does:** Optimizes bandwidth when you are the sole uploader of a new torrent by sending unique pieces to different peers so the swarm forms faster.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitTorrent Pro, BitComet, Deluge, Tixati.
   * **User demand:** **Medium** — Valued by open-source project maintainers and original uploaders ([BitComet Wiki](https://wiki.bitcomet.com/bitcomet-feature-list/)).
   * **Difficulty:** **Easy** (Single flag `torrent_flags.super_seeding` in `libtorrent`).

4. **Post-Download External Command / Script Runner**
   * **What it does:** Automatically runs a user-defined script, batch file, or executable when a torrent finishes downloading.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitTorrent Pro, Deluge (plugin), Transmission, Tixati.
   * **User demand:** **High** — Core feature for automation workflows (file sorting, unpacking, notifications) ([qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
   * **Difficulty:** **Easy** (`subprocess.Popen` with safe placeholder variables like `%N`, `%F`, `%D`).

5. **Smart Categories & Multi-Tagging with Auto-Save Paths**
   * **What it does:** Automatically routes torrents into specific folders based on assigned categories or tags, moving files if the category changes.
   * **Apps that have it:** qBittorrent, BitComet, Deluge (Label plugin), Tixati.
   * **User demand:** **High** — Users with large libraries rely on automated folder management rather than manual path selection ([BitComet Wiki](https://wiki.bitcomet.com/bitcomet-feature-list/)).
   * **Difficulty:** **Medium** (Requires category-to-path mapping and `move_storage()` integration).

6. **Auto-Recheck on Completion & Force Recheck**
   * **What it does:** Verifies the cryptographic SHA-1/SHA-256 hash of every downloaded piece on disk to guarantee zero file corruption.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitTorrent Pro, BitComet, Deluge, Transmission, Tixati.
   * **User demand:** **Medium** — Frequently requested by users with external HDDs or unstable storage ([qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
   * **Difficulty:** **Easy** (`handle.force_recheck()` in `libtorrent`).

7. **Automatic Public Tracker List Sync & Health Check**
   * **What it does:** Periodically fetches updated public tracker lists (e.g., from ngosang/trackerslist) and optionally appends them to new non-private torrents.
   * **Apps that have it:** Motrix, qBittorrent (manual auto-append list).
   * **User demand:** **Medium** — Highlighted as a major convenience feature in Motrix 2.0 ([Motrix Overview](https://www.opensourcealternatives.to/item/motrix)).
   * **Difficulty:** **Easy** (HTTP fetch + respect `private` flag so private torrents are never modified).

8. **Web Seeds Support (BEP 19 / HTTP-FTP Seeding)**
   * **What it does:** Allows a BitTorrent download to pull pieces simultaneously from standard HTTP/FTP servers alongside P2P peers.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitComet, Deluge, Transmission, Tixati.
   * **User demand:** **Medium** — Widely used by Linux ISOs and Internet Archive torrents ([Deluge About](https://deluge-torrent.org/about/)).
   * **Difficulty:** **Easy** (Built into `libtorrent 2.x`; just expose UI to add/view web seeds).

9. **UPnP / NAT-PMP Port Forwarding + Connection Status Indicator**
   * **What it does:** Automatically opens the listening port on the user's router and shows a clear green/yellow/red icon indicating whether incoming connections work.
   * **Apps that have it:** qBittorrent, uTorrent Pro, BitComet, Deluge, Transmission, Tixati.
   * **User demand:** **High** — Newcomers constantly struggle with slow speeds due to closed ports ([r/qBittorrent](https://www.reddit.com/r/qBittorrent/comments/e7hnhx/down_speed_fluctuates_between_25_mibs_and_40_kibs/)).
   * **Difficulty:** **Easy** (`libtorrent` handles UPnP/NAT-PMP; add a status-bar indicator).

10. **Disk Cache, Pre-Allocation & Choking Algorithm Controls**
    * **What it does:** Lets power users tune disk pre-allocation (to reduce fragmentation), RAM cache limits, and upload choking algorithms (Fastest, Round-Robin, Anti-Leech).
    * **Apps that have it:** qBittorrent, BitComet, Deluge (`ltConfig`), Tixati.
    * **User demand:** **Medium** — Crucial for gigabit connections and mechanical HDDs to avoid speed drops ([r/qBittorrent](https://www.reddit.com/r/qBittorrent/comments/e7hnhx/down_speed_fluctuates_between_25_mibs_and_40_kibs/), [qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
    * **Difficulty:** **Easy** (Expose `libtorrent` `settings_pack` options in an Advanced tab).

11. **Plugin / Extension System**
    * **What it does:** Allows third-party developers and users to add custom scripts, link resolvers, or UI tweaks without modifying the core app.
    * **Apps that have it:** Deluge, Motrix, qBittorrent (Lua/Python plugins), FDM.
    * **User demand:** **Medium** — Power users love extensibility ([Motrix Overview](https://www.opensourcealternatives.to/item/motrix), [Deluge About](https://deluge-torrent.org/about/)).
    * **Difficulty:** **Hard** (Requires a stable plugin API, sandboxing/permissions, and lifecycle management).

---

### B) Normal Download-Manager Features (HTTP / HTTPS / FTP)

12. **Multi-Connection Dynamic File Segmentation**
    * **What it does:** Splits a single HTTP/HTTPS/FTP file into multiple byte ranges and downloads them in parallel, dynamically reassigning fast connections to remaining chunks.
    * **Apps that have it:** IDM, FDM, Motrix, BitComet.
    * **User demand:** **High** — The #1 reason users still install dedicated download managers over browser downloads ([r/BDDevs](https://www.reddit.com/r/BDDevs/comments/1uud2gz/do_people_actually_still_use_internet_download/), [IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Medium** (Asyncio + `aiohttp`/`httpx` with `Range` headers, or embedding `aria2c`).

13. **Reliable Pause / Resume & Auto-Retry with Expired Link Refresh**
    * **What it does:** Resumes interrupted downloads after network drops or PC restarts, and lets users paste a fresh URL if a temporary download token expires.
    * **Apps that have it:** IDM, FDM, Motrix, BitComet.
    * **User demand:** **High** — Essential for large files on unstable connections ([r/BDDevs](https://www.reddit.com/r/BDDevs/comments/1uud2gz/do_people_actually_still_use_internet_download/), [IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Medium** (Persist byte-range state in SQLite + `If-Range`/`ETag` validation).

14. **Browser Integration Extension (Chrome, Edge, Firefox)**
    * **What it does:** Automatically intercepts file downloads clicked in a web browser and sends them (with cookies and referrer headers) straight to STorrent Pro.
    * **Apps that have it:** IDM, FDM, Motrix, BitComet.
    * **User demand:** **High** — Users consider seamless browser capture mandatory for a real IDM replacement ([r/software](https://www.reddit.com/r/software/comments/1peonii/windows_does_internet_download_manager_still_do/), [FDM Features](https://www.freedownloadmanager.org/)).
    * **Difficulty:** **Hard** (Requires a Manifest V3 browser extension + Native Messaging host in Python).

15. **Legitimate Web Media / Stream Sniffer & Muxer (HLS/DASH/MP4)**
    * **What it does:** Detects standard unencrypted web video/audio streams (e.g., open lectures, Creative Commons, self-hosted HLS/TS streams) and merges audio/video into a single MP4.
    * **Apps that have it:** IDM, FDM (via add-on), Motrix (via extension).
    * **User demand:** **High** — Frequently cited as the main feature keeping users on IDM ([r/BDDevs](https://www.reddit.com/r/BDDevs/comments/1uud2gz/do_people_actually_still_use_internet_download/), [IDM Changelog](https://www.internetdownloadmanager.com/news.html)).
    * **Difficulty:** **Hard** (Requires extension network-request inspection + FFmpeg muxing).

16. **Automatic File Categorization by Extension**
    * **What it does:** Automatically sorts normal downloads into folders like Documents, Music, Video, Archives, and Programs based on file extension.
    * **Apps that have it:** IDM, FDM, BitComet.
    * **User demand:** **High** — Keeps the Downloads folder clean without manual effort ([IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Easy** (Extension-to-folder dictionary with user-editable rules).

17. **Batch URL & Multi-Mirror Downloading**
    * **What it does:** Lets users paste a list of URLs (or numeric wildcard ranges like `file[01-20].zip`) and optionally pull a single file from multiple mirror servers at once.
    * **Apps that have it:** IDM, FDM, BitComet, Motrix.
    * **User demand:** **Medium** — Very useful for developers, researchers, and dataset downloads ([BitComet Wiki](https://wiki.bitcomet.com/bitcomet-feature-list/)).
    * **Difficulty:** **Easy** (URL parser + queue batch adder; multi-mirror is Medium).

18. **Download Queues & Scheduled Queue Execution**
    * **What it does:** Groups normal downloads into named queues that can start, stop, or synchronize at scheduled times with custom concurrency limits.
    * **Apps that have it:** IDM, FDM.
    * **User demand:** **Medium** — Helpful for overnight batch downloading on metered or shared connections ([IDM Home](https://www.internetdownloadmanager.com/)).
    * **Difficulty:** **Easy** (Extend STorrent Pro's existing scheduler to trigger specific queues).

19. **Clipboard URL Monitoring**
    * **What it does:** Watches the Windows clipboard and offers a non-intrusive prompt to start a download when a supported file URL or magnet link is copied.
    * **Apps that have it:** IDM, FDM, Motrix.
    * **User demand:** **Medium** — Saves clicks when copying direct links from chat apps or terminals ([IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Easy** (`QApplication.clipboard().dataChanged` signal in PyQt6).

20. **Preserve Original Server File Timestamp**
    * **What it does:** Sets the downloaded file's "Date Modified" on disk to match the HTTP `Last-Modified` header from the server rather than the current time.
    * **Apps that have it:** IDM, FDM.
    * **User demand:** **Low–Medium** — Praised by archivists and power users as something web browsers fail to do ([r/software](https://www.reddit.com/r/software/comments/1uud4k8/do_people_actually_still_use_internet_download/)).
    * **Difficulty:** **Easy** (`os.utime()` using the HTTP `Last-Modified` header).

21. **Checksum Verification (MD5 / SHA-1 / SHA-256)**
    * **What it does:** Lets users paste an expected hash and automatically verifies the downloaded HTTP/FTP file upon completion.
    * **Apps that have it:** FDM (partial/community), BitComet (partial), Motrix (via plugin).
    * **User demand:** **Medium** — High value for downloading OS ISOs, installers, and open-source software.
    * **Difficulty:** **Easy** (Python's built-in `hashlib`).

22. **Site Grabber / Offline Website Spider**
    * **What it does:** Crawls a specified website (respecting filters like file types and depth) to download documentation or image galleries for offline viewing.
    * **Apps that have it:** IDM, FDM (legacy 3.x).
    * **User demand:** **Low** — Niche feature mostly used by archivists ([IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Hard** (Requires HTML parser, link graph crawler, and rate limiting).

---

### C) Interface and Ease of Use

23. **Search Bar, Filter Sidebar & Customizable Columns**
    * **What it does:** Provides instant text search, a left sidebar to filter by status/category/tracker/protocol (Torrent vs. HTTP), and right-click column toggling.
    * **Apps that have it:** qBittorrent, uTorrent Pro, BitComet, Tixati, IDM, FDM.
    * **User demand:** **High** — Essential once a user has more than 20–50 active or completed items ([IDM Changelog](https://www.internetdownloadmanager.com/news.html)).
    * **Difficulty:** **Easy** (`QSortFilterProxyModel` + `QHeaderView` state persistence in PyQt6).

24. **Peer Country Flags (GeoIP) & Reverse DNS**
    * **What it does:** Displays the country flag next to each connected peer's IP address using a local offline GeoIP database.
    * **Apps that have it:** qBittorrent, uTorrent Pro, BitComet, Deluge, Tixati.
    * **User demand:** **Medium** — Users like seeing swarm geography at a glance ([qBittorrent GitHub](https://github.com/qbittorrent/qbittorrent)).
    * **Difficulty:** **Easy** (Bundle free DB-IP Lite / GeoLite2 database + `geoip2` or `maxminddb`).

25. **Portable Mode (Zero-Install / USB Ready)**
    * **What it does:** Stores all settings, session data, and databases in the application's own folder so it can run from a USB drive or synced folder without touching the Windows Registry.
    * **Apps that have it:** Tixati, BitComet, Motrix, FDM (legacy).
    * **User demand:** **Medium** — Popular among Windows power users and people who reinstall OSes frequently ([Tixati Windows](https://tixati.com/windows)).
    * **Difficulty:** **Easy** (Check for a `portable.txt` marker file next to the `.exe` to redirect config paths).

26. **Multi-Language Support (i18n)**
    * **What it does:** Translates the entire user interface into multiple languages (Spanish, French, German, Arabic, Chinese, Russian, etc.).
    * **Apps that have it:** qBittorrent, uTorrent Pro, BitComet, Deluge, Transmission, Motrix, FDM, IDM.
    * **User demand:** **High** — Crucial for global adoption outside English-speaking markets ([FDM Features](https://www.freedownloadmanager.org/features.htm), [IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Medium** (PyQt6 `QTranslator` + `.ts`/`.qm` files + community translation workflow like Weblate).

27. **Recently Used Save-Folders Dropdown**
    * **What it does:** Remembers the last 10–15 download folders in a quick dropdown inside the Add Download/Torrent dialog so users don't have to browse repeatedly.
    * **Apps that have it:** qBittorrent, uTorrent Pro, JDownloader 2 (explicitly requested by IDM users).
    * **User demand:** **High** — IDM users specifically complain about lacking this simple UX feature ([r/software](https://www.reddit.com/r/software/comments/1peonii/windows_does_internet_download_manager_still_do/)).
    * **Difficulty:** **Easy** (`QComboBox` backed by a persisted LRU list).

28. **Accessibility Font Scaling & Customizable Double-Click Actions**
    * **What it does:** Respects Windows "Make text bigger" settings, lets users pick UI font sizes, and lets users choose what double-clicking a download does (open file, open folder, or pause/resume).
    * **Apps that have it:** qBittorrent, IDM.
    * **User demand:** **Medium** — Important for HiDPI 4K monitors and accessibility ([IDM Changelog](https://www.internetdownloadmanager.com/news.html), [qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
    * **Difficulty:** **Easy** (PyQt6 respects DPI scaling; add font-size and double-click preferences).

---

### D) Privacy and Security

29. **Anonymous Mode**
    * **What it does:** Hides identifying client metadata (like user-agent strings and local IPs) from trackers and peers when using a proxy or VPN.
    * **Apps that have it:** qBittorrent, BitComet.
    * **User demand:** **Medium** — Privacy-conscious users enable this alongside VPN binding ([qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
    * **Difficulty:** **Easy** (`settings_pack.anonymous_mode = True` in `libtorrent`).

30. **Post-Download Antivirus Scan Integration**
    * **What it does:** Automatically invokes Windows Defender (`MpCmdRun.exe`) or a user-selected antivirus CLI to scan completed downloads before opening them.
    * **Apps that have it:** IDM, FDM, BitComet, uTorrent Pro (paid).
    * **User demand:** **Medium** — Gives peace of mind when downloading executables or archives ([IDM Features](https://www.internetdownloadmanager.com/features2.html), [uTorrent Pro](https://www.utorrent.com/pro/)).
    * **Difficulty:** **Easy** (Invoke `MpCmdRun.exe -Scan -ScanType 3 -File <path>` via `subprocess`).

31. **GUI & Web UI Password Lock**
    * **What it does:** Protects the desktop app (when restoring from tray) and Web UI with a password so others on a shared PC or network cannot view or alter downloads.
    * **Apps that have it:** qBittorrent, Deluge, Transmission, Tixati.
    * **User demand:** **Medium** — Standard security feature for shared computers and remote access ([Deluge About](https://deluge-torrent.org/about/)).
    * **Difficulty:** **Easy** (Hashed password check with `argon2`/`bcrypt` or `pbkdf2_hmac`).

32. **Signed Releases (Authenticode + GPG Signatures)**
    * **What it does:** Cryptographically signs Windows `.exe` installers and provides GPG/SHA-256 checksums so Windows SmartScreen and users can verify the binary wasn't tampered with.
    * **Apps that have it:** qBittorrent (GPG), Tixati (Authenticode + GPG), FDM (SHA-256), IDM (Authenticode).
    * **User demand:** **High** — Users are rightly wary of unsigned downloaders triggering antivirus false positives ([Tixati Windows](https://tixati.com/windows), [qBittorrent GitHub](https://github.com/qbittorrent/qbittorrent)).
    * **Difficulty:** **Easy** (GPG is free; Authenticode requires a code-signing certificate or SignPath.io free tier for open-source projects).

33. **Advanced Proxy Authentication (Basic / NTLM / Kerberos) & Per-Protocol Proxy**
    * **What it does:** Supports authenticated corporate/university proxies and lets users route HTTP downloads directly while routing BitTorrent through a SOCKS5 proxy.
    * **Apps that have it:** IDM, qBittorrent (per-purpose proxy).
    * **User demand:** **Low–Medium** — Important for users on restricted networks ([IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * **Difficulty:** **Medium** (Separate proxy configs for `libtorrent` vs. HTTP engine).

---

### E) Windows Integration

34. **Auto-Shutdown / Hibernate / Sleep on Completion**
    * **What it does:** Automatically shuts down, hibernates, puts the PC to sleep, or exits the app once all active downloads finish.
    * **Apps that have it:** qBittorrent, uTorrent Pro, BitComet, Tixati, FDM, IDM.
    * **User demand:** **High** — One of the most used features for overnight downloading ([BitComet Features](https://www.bitcomet.com/en/features), [qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
    * **Difficulty:** **Easy** (Windows `shutdown /s /t 30` or `SetSuspendState` via `ctypes`, with a 30-second cancelable countdown dialog).

35. **Windows Taskbar Progress Bar & Jump Lists**
    * **What it does:** Shows overall download progress directly on the Windows taskbar icon (green for active, yellow for paused, red for error) and adds quick actions to the taskbar right-click menu.
    * **Apps that have it:** qBittorrent, FDM, IDM, Motrix.
    * **User demand:** **Medium** — Makes the app feel native to Windows 10/11.
    * **Difficulty:** **Easy** (`ITaskbarList3` COM interface via `comtypes`/`pywin32`).

36. **Windows Firewall Auto-Configuration**
    * **What it does:** Automatically adds an inbound/outbound rule to Windows Defender Firewall during installation so BitTorrent peers aren't blocked.
    * **Apps that have it:** qBittorrent (installer), BitComet, uTorrent Pro.
    * **User demand:** **Medium** — Prevents "0 peers / stalled" issues for non-technical Windows users ([BitComet Features](https://www.bitcomet.com/en/features)).
    * **Difficulty:** **Easy** (Single `netsh advfirewall` command in the Inno Setup / NSIS installer).

37. **Winget & Microsoft Store Distribution + Windows ARM64 Support**
    * **What it does:** Lets Windows 10/11 users install and update STorrent Pro with one command (`winget install`) or via the Microsoft Store, including on ARM64 laptops.
    * **Apps that have it:** qBittorrent (Winget), FDM (MS Store + Winget), IDM (ARM64 support).
    * **User demand:** **Medium** — Growing expectation on modern Windows 11 systems ([FDM Download](https://www.freedownloadmanager.org/download.htm), [IDM Changelog](https://www.internetdownloadmanager.com/news.html)).
    * **Difficulty:** **Easy** (Submitting a manifest to `microsoft/winget-pkgs` is free and straightforward).

38. **Process & Memory Priority Control**
    * **What it does:** Lets users set the app's Windows process/memory priority (e.g., Below Normal) so heavy downloads never cause stutter during gaming or video editing.
    * **Apps that have it:** qBittorrent.
    * **User demand:** **Low–Medium** — Appreciated by gamers and heavy multitaskers ([qBittorrent Wiki](https://github.com/qbittorrent/qBittorrent/wiki/Explanation-of-Options-in-qBittorrent)).
    * **Difficulty:** **Easy** (`psutil.Process().nice()` / Windows `SetPriorityClass`).

---

## 3. Top 15 User Complaints About uTorrent, qBittorrent & IDM (And How to Avoid Them)

### uTorrent Complaints
1. **Intrusive Ads & Nagware:** Users hate banner ads, video ads, and constant "Upgrade to Pro" popups in the free version ([r/torrents](https://www.reddit.com/r/torrents/comments/1qz5s3m/whats_the_best_torrent_client_to_use_newcomer/)).
   * *STorrent Pro Advantage:* Stay 100% free, open-source (GPL-3.0), and strictly ad-free forever.
2. **Bundled Bloatware & Historical Trust Issues:** Users still distrust uTorrent due to bundled third-party offers in its installer and its infamous 2015 crypto-miner incident ([r/antivirus](https://www.reddit.com/r/antivirus/comments/1md3kgh/my_dad_uses_utorrent_and_i_want_to_know_just_how/), [r/utorrent](https://www.reddit.com/r/utorrent/comments/116m3wc/help_whats_all_the_bloat_ware_that_comes_with/)).
   * *STorrent Pro Advantage:* Clean, transparent GitHub Releases builds with reproducible installers and zero bundled offers.
3. **High CPU Usage & Tracker Registration Bugs in Newer Builds:** Modern uTorrent 3.6 builds are criticized for high CPU spikes and failing to register torrents properly with trackers ([r/utorrent](https://www.reddit.com/r/utorrent/comments/116m3wc/help_whats_all_the_bloat_ware_that_comes_with/)).
   * *STorrent Pro Advantage:* Keep UI refresh intervals reasonable (e.g., 1000–1500 ms) and rely on `libtorrent 2.x`'s proven tracker engine.
4. **Paywalled Basic Features (No Ads / Antivirus / Media):** Locking ad-removal and basic security behind a $19.95/year subscription alienates users ([uTorrent Pro](https://www.utorrent.com/pro/)).
   * *STorrent Pro Advantage:* Include Windows Defender scanning and clean UI out of the box for free.
5. **No Native VPN Interface Binding:** uTorrent lacks a simple, reliable kill-switch/interface-binding setting, making IP leaks easier.
   * *STorrent Pro Advantage:* You already have VPN/network interface binding—highlight it prominently with a live status indicator.

### qBittorrent Complaints
6. **Extreme RAM Usage with Large Torrent Libraries:** Recent updates (e.g., v5.3) drew major backlash for consuming tens of gigabytes of RAM when seeding thousands of torrents ([r/qBittorrent](https://www.reddit.com/r/qBittorrent/comments/1y0s0hm/i_am_using_v_51_is_there_any_urgent_reason_to/)).
   * *STorrent Pro Advantage:* Profile memory usage with 1,000+ torrents, tune `libtorrent` cache settings, and use virtualized PyQt6 `QAbstractTableModel` views.
7. **Torrents Randomly Getting "Stalled" or Wild Speed Fluctuations:** Users frequently report torrents sitting stalled despite active seeds, or speeds oscillating wildly due to disk I/O bottlenecks ([r/qBittorrent Stalled](https://www.reddit.com/r/qBittorrent/comments/g2lmvj/about_to_give_up_with_qbittorrent_after_many/), [r/qBittorrent Speed](https://www.reddit.com/r/qBittorrent/comments/e7hnhx/down_speed_fluctuates_between_25_mibs_and_40_kibs/)).
   * *STorrent Pro Advantage:* Add a clear "Why is this stalled?" diagnostic tooltip (e.g., disk overload, VPN interface down, 0 seeds, port closed).
8. **Buggy Updates & Tracker Bans on New Releases:** Major updates sometimes introduce regressions that cause private trackers to temporarily ban the new version ([r/qBittorrent](https://www.reddit.com/r/qBittorrent/comments/1xdpgj9/bunch_of_problems_with_qbit/)).
   * *STorrent Pro Advantage:* Offer a Beta/Stable update channel split and never force silent auto-updates.
9. **Broken or Inconsistent Dark Theme / Web UI Updates:** The v5.0 UI/theme overhaul caused white-on-white text bugs and unreadable dark mode panels, frustrating long-time users ([r/qBittorrent UI](https://www.reddit.com/r/qBittorrent/comments/1fxwrek/new_ui_is_terrible/), [r/qBittorrent Dark Theme](https://www.reddit.com/r/qBittorrent/comments/1fua9nh/another_dark_theme_complaint_thread_totally/)).
   * *STorrent Pro Advantage:* Maintain a clean, well-tested QSS design system for Light, Dark, and System themes with verified contrast ratios.
10. **No Normal (HTTP/HTTPS/FTP) Download Manager:** Users have to install a separate app (like IDM or FDM) for direct web downloads.
    * *STorrent Pro Advantage:* Your planned hybrid HTTP/HTTPS/FTP + BitTorrent architecture directly solves this gap.

### Internet Download Manager (IDM) Complaints
11. **Dated, Cluttered 1990s-Style UI:** Even loyal IDM fans complain that the interface looks outdated and clunky compared to modern Windows 11 apps ([r/software](https://www.reddit.com/r/software/comments/1no764i/idm_is_so_fast_but_ui_sucks/)).
    * *STorrent Pro Advantage:* Modern, clean PyQt6 Windows 11-friendly UI with Fluent-inspired spacing and crisp icons.
12. **Aggressive Browser Interception & Annoying Popups:** Users hate that IDM hijacks downloads they don't want it to grab, shows intrusive floating panels, and sometimes auto-launches itself in the background ([r/software Auto-Launch](https://www.reddit.com/r/software/comments/1mkp0vj/latest_version_of_internet_download_manager/), [r/software Hijack](https://www.reddit.com/r/software/comments/1peonii/windows_does_internet_download_manager_still_do/)).
    * *STorrent Pro Advantage:* Make browser interception opt-in per file size/type, provide a reliable `Alt`/modifier bypass key, and never auto-launch the app when the user closed it.
13. **Paid License & Confusing "Lifetime" Update Limits:** Users resent paying $25+ for a license where updates expire after 3 years or annual subscriptions are pushed ([r/software](https://www.reddit.com/r/software/comments/s7jyio/is_internet_download_manager_idm_worth_the_price/), [r/software 2026](https://www.reddit.com/r/software/comments/1uud4k8/do_people_actually_still_use_internet_download/)).
    * *STorrent Pro Advantage:* Free, open-source GPL-3.0 with lifetime updates.
14. **Missing "Recently Used Folders" Dropdown:** Users complain that IDM makes it slow to pick previously used save directories ([r/software](https://www.reddit.com/r/software/comments/1peonii/windows_does_internet_download_manager_still_do/)).
    * *STorrent Pro Advantage:* Include a recent-folders dropdown in both Add Torrent and Add HTTP Download dialogs.
15. **No BitTorrent Support:** IDM cannot handle `.torrent` files or magnet links at all ([IDM Features](https://www.internetdownloadmanager.com/features2.html)).
    * *STorrent Pro Advantage:* Unified engine for both BitTorrent and HTTP/HTTPS/FTP in one lightweight window.

---

## 4. Ranked "Top 25 Features to Add" Roadmap

*Ranked by **User Demand**, **Strategic Differentiation**, and **Effort-to-Impact Ratio** for Python + PyQt6 + libtorrent 2.x.*

| Rank | Feature | Category | User Demand | Difficulty | Why It Matters for STorrent Pro |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **1** | **Multi-Connection HTTP/HTTPS/FTP Engine** | Normal DM | High | Medium | Core pillar of your hybrid vision; #1 reason users install IDM/FDM. |
| **2** | **Reliable HTTP Pause/Resume & Expired Link Refresh** | Normal DM | High | Medium | Makes large direct downloads resilient to network drops. |
| **3** | **Browser Extension (Chrome / Edge / Firefox)** | Normal DM | High | Hard | Essential for one-click capture; make it polite and non-intrusive unlike IDM. |
| **4** | **Search Bar, Filter Sidebar & Custom Columns** | UI / UX | High | Easy | Vital for usability once users manage both torrents and HTTP downloads. |
| **5** | **Auto-Shutdown / Hibernate / Sleep on Completion** | Windows | High | Easy | Huge user favorite for overnight downloading; very fast to implement. |
| **6** | **Smart Categories & Auto-Save Paths** | Torrent / DM | High | Medium | Automates file organization for both torrents and HTTP file extensions. |
| **7** | **First-and-Last Piece Priority** | Torrent | High | Easy | Completes your sequential streaming feature with a 1-line `libtorrent` call. |
| **8** | **UPnP / NAT-PMP + Port & VPN Status Indicator** | Torrent | High | Easy | Eliminates the #1 cause of "stalled" complaints for Windows users. |
| **9** | **Web UI & REST API (Remote Control)** | Torrent / DM | High | Medium | Unlocks phone/tablet control and home-server use cases. |
| **10** | **Post-Download External Script / Command Runner** | Torrent / DM | High | Easy | Unlocks power-user automation (unpacking, media sorting, webhooks). |
| **11** | **Recently Used Save-Folders Dropdown** | UI / UX | High | Easy | Directly fixes a top IDM UX complaint in under an hour of coding. |
| **12** | **Automatic File Categorization by Extension** | Normal DM | High | Easy | Keeps Windows Downloads folders organized automatically. |
| **13** | **Signed Releases (GPG + Authenticode / SmartScreen)** | Security | High | Easy | Builds immediate user trust and avoids antivirus false positives. |
| **14** | **Legitimate Web Media / Stream Sniffer & Muxer** | Normal DM | High | Hard | High-impact IDM differentiator for open/unencrypted HLS/DASH streams. |
| **15** | **Multi-Language Support (i18n)** | UI / UX | High | Medium | Opens STorrent Pro to a global audience via PyQt6 `QTranslator`. |
| **16** | **Auto-Recheck on Completion & Force Recheck** | Torrent | Medium | Easy | Guarantees data integrity on external drives and unreliable storage. |
| **17** | **Windows Taskbar Progress Bar & Jump Lists** | Windows | Medium | Easy | Gives STorrent Pro a polished, native Windows 10/11 feel. |
| **18** | **Clipboard URL Monitoring (Non-Intrusive)** | Normal DM | Medium | Easy | Quick workflow boost for copying direct links and magnet URIs. |
| **19** | **Post-Download Windows Defender Scan** | Security | Medium | Easy | Delivers uTorrent Pro's paid antivirus feature for free using `MpCmdRun.exe`. |
| **20** | **Portable Mode (Zero-Install / USB)** | UI / UX | Medium | Easy | Beloved by Windows power users; simple path-redirection toggle. |
| **21** | **Batch URL & Mirror Downloading** | Normal DM | Medium | Easy | Great for researchers and developers grabbing multi-file datasets. |
| **22** | **Checksum Verification (MD5 / SHA-256)** | Normal DM | Medium | Easy | High-trust feature for ISO and software downloads. |
| **23** | **Winget Package & Windows Firewall Auto-Rule** | Windows | Medium | Easy | Frictionless installation and zero-config peer connectivity. |
| **24** | **Anonymous Mode & GUI Password Lock** | Security | Medium | Easy | Strengthens your already-strong privacy positioning. |
| **25** | **Peer Country Flags (GeoIP) & Super-Seeding** | Torrent | Medium | Easy | Low-effort power-user features that round out parity with qBittorrent. |