---
created: 2026-12-27T13:22
updated: 2026-12-27T15:38
---
# Plan

Finish and check each phase before starting the next.

1. **Repo and live run (done 2026-12-27).** Export two playlists, Playlist A and Playlist B.
   Done when each CSV's row count equals playlist entries minus duplicates and skipped entries.
2. **Tests.** Most are already written. After the live run, add any case it reveals.
3. **Named playlists.** Keep links in an uncommitted config file, so one command exports them all.
4. **Keep the "Got it?" marks.** Merge new songs into the existing CSV. Required before phase 5.
5. **Automation.** Run on a schedule on the Mac and update the files.

## Decisions

| Decision | Choice |
|---|---|
| Where automation runs | The owner's Mac |
| When songs change | Update the file, no notification about song changes |
| Safety | Failproof: a bad run must never damage an existing file |
| Audio | Out of scope |

## To settle before phase 5

- Spotify's login expires every 6 months, and only a person can approve it again. A scheduled run must stop safely and say that it needs approval.
- What should happen to a marked song that is removed from the playlist: keep it, or drop it?
