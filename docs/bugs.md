---
created: 2026-12-27T13:22
updated: 2026-12-27T16:05
---
# Known bugs and risks

## High

- **Fixed in 0.1.0: never run against live Spotify.** The first live export worked on 2026-12-27.

## Medium

- **The login expires after 6 months.** From Spotify's announcement. A person must approve again. Handled in 0.3.0: the run stops safely and opens an alert window. Tested with fake data only.
- **A playlist owned by someone else may not be readable.** Untested. Spotify's pages disagree on this. Fix: try it live, then use a collaborator invite if needed.
- **Fixed in 0.2.0: an existing CSV could not be updated.** `update_lists.py` merges instead.
- **Editing a list while it updates could lose changes.** Handled in 0.4.0 for Excel, which marks open files with a `~$` file. Tested with a fake one only. Other apps may not do this. Fix: close the list first.

- **A song that stays unavailable on Spotify blocks deleting.** Found in the code, and deliberate. The update says so each time. Fix: remove the unavailable song from the playlist.
- **Fixed in 0.4.0: column widths were lost.** Seen in testing: CSV cannot store them. Lists are now Excel files.
- **Charts, pictures and some newer Excel features may be lost when a list is updated.** Untested, a known limit of `openpyxl`. Fix: keep those in a separate file.

- **A new Python version can bring back the Documents permission prompt.** Seen in testing: the first scheduled run waited until it was allowed. Fix: after reinstalling, trigger one run and click Allow.

- **Fixed in 0.3.1: failure notifications could be hidden.** Seen in testing: macOS muted the test notification. An alert window is used instead.

## Low

- **The same song on two albums appears twice.** Seen in testing: 2 songs in the second live run. Fix: compare artist and song only, if this turns out to be annoying.
- **Only the first artist is listed.** Found in the code. Fix: join all artist names.
- **Login fails if another program is using port 8080.** Found in the code. Fix: close that program, or change the port here and in the dashboard.

## Before going public

- **Done 2026-12-27:** scanned the full git history for names, links and secrets. None found.
- **The rebuild steps have not been tried on a fresh copy.** Untested. Fix: follow only the rebuild card in an empty folder.
