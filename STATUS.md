# STorrent Pro - STATUS

## NOW
- Version in code: **2.1.0** on branch `claude/v2.1` (not merged yet). Live: v2.0.4 (GitHub release, website, Store version not confirmed).
- Waiting for Mahmud: download the test build from the branch's GitHub Actions run, try it on pain, then say "merge".
- After merge: GitHub publishes release v2.1.0 by itself; then a Microsoft Store update submission (Partner Center > STorrent Pro > Start update, upload the MSIX from the Actions run).
- Next round: **2.2 = everything uTorrent Pro has** (stream + buffer, built-in player, converter, Scan now, VPN kill switch, phone remote control, High/Normal/Low bandwidth, peer country) - plan in BLUEPRINT.md section 9. Build it in a FRESH chat, after 2.1 is merged. 2.3 = languages + normal web downloads.

## What exists
- One app file `storrent.py` (Python 3.11, PyQt6, libtorrent 2.x), installer `installer.iss` (Inno Setup), Store package `msix/`.
- GitHub Actions `.github/workflows/build.yml`: tests -> exe -> 12 s start test -> installer -> MSIX -> release (main only).
- Tests: `tests/test_storrent.py` (15 tests, run without a screen).
- Website https://smartupworld.com/storrent/ (live), Store https://apps.microsoft.com/detail/9pgbdfg8wc6m, SourceForge storrent-pro (only 2.0.0 source there).

## Open bugs / gaps
- Store listing: age-rating fix (Submission 2) outcome not confirmed; live Store package version unknown.
- Website page: no Store badge, no screenshots, no app schema, wrong search title, "One window only" card text wrong.
- SourceForge files out of date; GitHub repo has no description/topics; no winget package; installer not code-signed.
- `ses.status()` is deprecated in libtorrent 2.x (still works); move to session stats later.

## Decisions
- 2026-12-25 Claude suggested, Mahmud asked for the big upgrade: split into 3 releases (2.1 fixes + easy features, 2.2 normal downloads, 2.3 more features from docs/feature-research-gemini-2026-12-25.md).
- Torrent "priority" = libtorrent queue order (libtorrent 2.x has no per-torrent bandwidth priority; qBittorrent does the same).

- signed: Claude Opus 5.5, windows-app project chat, 2026-12-25
