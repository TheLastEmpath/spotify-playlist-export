---
created: 2026-12-27T13:22
updated: 2026-12-27T16:05
---
# Plan

Finish and check each phase before starting the next.

1. **Repo and live run (done 2026-12-27).** Export two playlists, Playlist A and Playlist B.
   Done when each CSV's row count equals playlist entries minus duplicates and skipped entries.
2. **Tests (done 2026-12-27).**
3. **Named playlists (done 2026-12-27).** Links live in `playlists.toml`, which is never committed.
4. **Keep the "Got it?" marks (done 2026-12-27).** Updates merge into the existing CSV.
5. **Automation.** Run on a schedule on the Mac and update the files.

## Decisions

| Decision | Choice |
|---|---|
| Where automation runs | The owner's Mac |
| When songs change | Update the file, no notification about song changes |
| When a song leaves the playlist | Delete its row, even if marked. Backups keep the old version |
| Safety | Failproof: a bad run must never damage an existing file |
| Audio | Out of scope |
| Playlist names in the repo | Placeholders only (Playlist A, Playlist B). Real names stay in `playlists.toml` |

## To settle before phase 5

- Spotify's login expires every 6 months, and only a person can approve it again. A scheduled run must stop safely and say that it needs approval.
