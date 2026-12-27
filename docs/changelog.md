---
created: 2026-12-27T13:22
updated: 2026-12-27T15:38
---
# Developer changelog

## 0.1.0 (2026-12-27)

- Added `playlist_export.py`: login, paging, duplicate removal, sorting and CSV output.
- Required `spotipy` 2.26 or newer, which uses Spotify's current playlist address.
- Fixed the locations of `.env` and `.cache` to the project folder, so the tool works from any folder.
- Added safety checks: entry count must match, zero songs is a failure, no overwriting, one-step file replacement.
- Tests: 13 pass, 98% coverage, simulated data only.
- Live run 1: 193 entries, 1 duplicate, 0 skipped, 192 songs written.
- Live run 2: 161 entries, 1 duplicate, 0 skipped, 160 songs written.
