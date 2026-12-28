---
created: 2026-12-27T13:22
updated: 2026-12-27T22:04
---
# Developer changelog

## 0.4.1 (2026-12-27)

- Changed the license from all rights reserved to MIT. No code changes.

## 0.4.0 (2026-12-27)

- Running lists are now `.xlsx`, written with `openpyxl` in the new `workbook.py`. CSV cannot store column widths.
- Updates edit the existing workbook. Cell styles move with their song, and filters and tables are resized.
- A workbook with an Excel `~$` lock file beside it is not touched.
- `playlist_export.py` still writes a one-time CSV.
- Tests: 58 pass, 94% coverage. A live update on a copy kept a custom width, color and mark.

## 0.3.1 (2026-12-27)

- Replaced the failure notification with an alert window. macOS had muted the notification, so it never popped up.
- Tests: 55 pass. The window was seen on screen when started through launchd.

## 0.3.0 (2026-12-27)

- Added `schedule_job.py` (turns the macOS launchd job on or off) and `scheduled_update.py` (the unattended run).
- An unattended run checks the saved login first and never opens a browser.
- Failures are retried 3 times, 5 minutes apart. An expired login is not retried.
- Exit codes: 0 updated, 1 failed, 3 needs approval.
- Tests: 54 pass, 92% coverage. Two live runs through launchd succeeded. The Friday trigger itself has not fired yet.

## 0.2.0 (2026-12-27)

- Added `update_lists.py` (all playlists in `playlists.toml`) and `checklist.py` (merging).
- A mark follows a song if Spotify renames its album. Unchanged lists are not rewritten.
- One failing playlist does not stop the others, but the exit code is still 1.
- Split `replace_file` out of `write_csv`, so both commands save the same safe way.
- Nothing is deleted while Spotify reports songs as unavailable, so a temporary gap cannot erase marks.
- Tests: 43 pass, 98% coverage. Live run on two playlists: 192 and 160 songs, and a second run found no changes.

## 0.1.0 (2026-12-27)

- Added `playlist_export.py`: login, paging, duplicate removal, sorting and CSV output.
- Required `spotipy` 2.26 or newer, which uses Spotify's current playlist address.
- Fixed the locations of `.env` and `.cache` to the project folder, so the tool works from any folder.
- Added safety checks: entry count must match, zero songs is a failure, no overwriting, one-step file replacement.
- Tests: 13 pass, 98% coverage, simulated data only.
- Live run 1: 193 entries, 1 duplicate, 0 skipped, 192 songs written.
- Live run 2: 161 entries, 1 duplicate, 0 skipped, 160 songs written.
