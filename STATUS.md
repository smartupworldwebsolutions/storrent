# STorrent Pro - STATUS

## NOW
- Version in code: **2.2.0** on branch `claude/v2.2` (built on top of `claude/v2.1`, so it contains 2.1 too). Neither branch is merged. Live: v2.0.4.
- 2.2 = everything uTorrent Pro has: Stream + buffer bar, built-in player, converter, Scan now, VPN kill switch, phone remote control, bandwidth High/Normal/Low, peer country. All 8 parts done, 40 tests.
- Waiting for Mahmud: download the test build from the `claude/v2.2` GitHub Actions run, try it on pain (checklist in BLUEPRINT section 9), then say "merge".
- Merge plan: merge `claude/v2.2` into main (it already holds v2.1), delete both branches. GitHub then publishes release v2.2.0 by itself. Then a Microsoft Store update (Partner Center > STorrent Pro > Start update, MSIX from the Actions run).
- Next round: 2.3 = languages + normal http/ftp downloads (BLUEPRINT section 9).

## What exists
- One app file `storrent.py` (Python 3.11, PyQt6, libtorrent 2.x), installer `installer.iss` (Inno Setup), Store package `msix/`.
- GitHub Actions `.github/workflows/build.yml`: tests -> exe -> 12 s start test -> installer -> MSIX -> release (main only).
- Tests: `tests/test_storrent.py` (40 tests, run without a screen; they also run real streaming, converting and the web server).
- `tools/build_country_db.py`: makes `countries.bin` from DB-IP Lite; the build downloads it fresh each time (not stored in git).
- Website https://smartupworld.com/storrent/ (live), Store https://apps.microsoft.com/detail/9pgbdfg8wc6m, SourceForge storrent-pro (only 2.0.0 source there).

## Open bugs / gaps
- Store listing: age-rating fix (Submission 2) outcome not confirmed; live Store package version unknown.
- Website page: no Store badge, no screenshots, no app schema, wrong search title, "One window only" card text wrong.
- SourceForge files out of date; GitHub repo has no description/topics; no winget package; installer not code-signed.
- `ses.status()`, `has_metadata()`, `files()`, `file_priorities()` are deprecated in libtorrent 2.x (still work); move to the new calls later.
- 2.2 not yet tried on a real PC: player on real videos, converter speed, remote control from a phone, VPN kill switch with a real VPN.
- Installer is about 60-80 MB bigger in 2.2 (PyAV/FFmpeg for the converter). Fine for now; if size matters, make the converter a separate download later.

## Decisions
- 2026-12-25 Claude suggested, Mahmud asked for the big upgrade: split into 3 releases (2.1 fixes + easy features, 2.2 normal downloads, 2.3 more features from docs/feature-research-gemini-2026-12-25.md).
- 2026-12-25 Claude: 2.2 branched from `claude/v2.1` (not main as asked), because main has no 2.1 code and no STATUS/BLUEPRINT; branching from main would have lost 2.1.
- 2026-12-25 Claude: remote control uses the browser's password box (HTTP Basic) + pbkdf2 hash, home network only by default, POST needs JSON (blocks other websites); no HTTPS (home network only).
- 2026-12-25 Claude: country data is downloaded during each GitHub build (fresh every month, no 1.4 MB binary in git); if the download fails the build still works and the column is empty.
- Torrent "priority" = libtorrent queue order (libtorrent 2.x has no per-torrent bandwidth priority; qBittorrent does the same).

- signed: Claude Opus 5.5, windows-app project chat, 2026-12-25
