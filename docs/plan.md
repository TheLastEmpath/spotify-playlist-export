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
5. **Automation (set up 2026-12-27).** Done when the first Friday run succeeds by itself.

## Decisions

| Decision | Choice |
|---|---|
| Where automation runs | The owner's Mac, Fridays at 9:00 AM, using launchd. No AI tokens are used |
| Later | Possibly add every playlist to the same weekly run |
| When songs change | Update the file. Show an alert window only when a run fails |
| When a song leaves the playlist | Delete its row, even if marked. Backups keep the old version |
| Safety | Failproof: a bad run must never damage an existing file |
| Formats | One running Excel file per playlist, because CSV cannot keep column widths. PDFs are made only on request |
| Audio | Out of scope |
| Playlist names in the repo | Placeholders only (Playlist A, Playlist B). Real names stay in `playlists.toml` |
