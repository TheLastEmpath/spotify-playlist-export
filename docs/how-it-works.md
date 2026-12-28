---
created: 2026-12-27T13:22
updated: 2026-12-27T16:05
---
# How it works

## Simple view

![Pipeline: get every song from Spotify, check that all arrived, compare with the Excel list, back up the old list, then save](diagrams/pipeline.png)

```
playlist link
     |
     v
log in to Spotify ----> browser approval (first run only)
     |
     v
get songs, 50 at a time ----> repeat until no pages are left
     |
     v
check the count ----> wrong count? stop, save nothing
     |
     v
drop duplicates, sort by artist
     |
     v
save the list
```

### What a list looks like

![Example list with Artist, Song, Album and Got it? columns, sorted by artist, with some songs marked yes and one row highlighted](images/song-list.png)

*Example with made-up songs, drawn from a list the tool created.*

| File | What it does |
|---|---|
| `update_lists.py` | Updates every playlist in `playlists.toml` |
| `schedule_job.py` | Turns the Friday run on or off |
| `scheduled_update.py` | The Friday run: no browser, retries, opens a window on failure |
| `checklist.py` | Merges new songs into a list and keeps your marks |
| `workbook.py` | Reads and writes the Excel files, keeping your formatting |
| `playlist_export.py` | Logs in, reads a playlist, and saves files safely |
| `playlists.toml` | Your playlist names and links. Never committed |
| `Song_Lists/` | The finished lists and their backups. Never committed |
| `.env` | The Spotify app's ID and secret. Never committed |
| `.cache` | The saved Spotify login. Never committed |
| `tests/` | Checks the tool with fake playlists, no internet needed |
| `pyproject.toml`, `uv.lock` | The exact packages to install |

### Updating a list

```
playlists.toml ----> for each playlist:
                          |
                          v
                 get the current songs
                          |
                          v
                 compare with the Excel list ----> no changes? leave it alone
                          |
                          v
                 copy the old list to backups
                          |
                          v
                 save: new songs added, old rows deleted, marks kept
```

### The Friday run

```
Friday 9:00 AM ----> saved login still good? ----> no: open a window, stop
                          |
                         yes
                          v
                 update every list ----> failed? retry 3 times, then open a window
                          |
                          v
                 write to the log, stay quiet
```

### Rebuild from scratch

1. Install `uv`. It installs Python 3.12 or newer if needed.
2. Create an app in the Spotify developer dashboard. The owner needs Premium.
3. Set its redirect URI to `http://127.0.0.1:8080/callback`.
4. Put the Client ID and Client Secret in `.env`.
5. Copy `playlists.example.toml` to `playlists.toml` and add your links.
6. Run `uv sync`, then the commands in the [README](../README.md).
7. Optional: run `uv run schedule_job.py on`.

## Advanced view

### Login

1. The browser opens Spotify's own page, so the tool never sees the password.
2. After approval, Spotify sends a one-time code to port 8080 on the same computer.
3. The `spotipy` package swaps the code for an access token (a short-lived pass) and a refresh token (used to get new passes).
4. Both are saved in `.cache`, which only the current user can read.

The tool asks for read access only: `playlist-read-private` and `playlist-read-collaborative`.

A refresh token expires 6 months after approval. Using it does not extend it. After that, Spotify answers `invalid_grant` and the browser approval is needed again. See [Spotify's announcement](https://developer.spotify.com/blog/2026-06-18-refresh-token-expiration).

### Reading songs

- `spotipy` 2.26 or newer is required. It uses Spotify's current `/playlists/{id}/items` address.
- Each entry keeps its song under `item`. Before February 2026 this was `track`.
- Entries with no artist are skipped: removed songs and podcast episodes.
- Two songs are duplicates only if first artist, song and album all match exactly.

### Protecting the file

- The number of entries received must equal the total Spotify reports.
- Zero songs counts as a failure.
- Songs go to a temporary file first, which is moved into place in one step.
- `playlist_export.py` never overwrites an existing CSV.
- `update_lists.py` backs up a list before changing it, and keeps the last 10 backups.
- If Spotify lists a song but gives no details for it, new songs are still added but nothing is deleted that time.
- A list it cannot read, or that is open in Excel, is left alone.
- A mark matches on artist, song and album. If only the album changed, artist and song are enough.
- Any failure exits with a non-zero code, so a scheduler can notice it.
