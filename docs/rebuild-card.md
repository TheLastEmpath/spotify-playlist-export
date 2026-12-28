---
created: 2026-12-27T19:40
updated: 2026-12-27T21:15
---
# Rebuild card: Spotify playlist export

The short version, enough to rebuild this by hand. The full details are in [How it works](how-it-works.md).

It keeps one Excel checklist per Spotify playlist, up to date every Friday, without losing your marks or formatting.

**Tested:** no. These steps have not been followed on a fresh copy yet.

## The flow in plain words

```
 playlists.toml   (a name and a link for each playlist)
        |
        v
 log in to Spotify   (browser approval the first time, saved login after that)
        |
        v
 get every song, 50 at a time   ----> count does not match? stop, save nothing
        |
        v
 compare with Song_Lists/<name>.xlsx   ----> nothing changed? leave it alone
        |
        v
 copy the old list to backups
        |
        v
 save:  new songs added, removed songs deleted,
        marks, colors and column widths kept

 Every Friday at 9:00 AM the Mac runs this by itself.
 If it fails, a window opens and stays until OK is clicked.
```

## What each part does

| File | What it does |
|---|---|
| `playlist_export.py` | Logs in, gets the songs, saves files safely. Can also export one playlist once, as a CSV |
| `workbook.py` | Reads and writes the Excel lists, keeping formatting |
| `checklist.py` | Works out what was added or removed, and makes backups |
| `update_lists.py` | The main command: updates every playlist |
| `scheduled_update.py` | The Friday version: no browser, retries, opens a window on failure |
| `schedule_job.py` | Turns the Friday run on or off |
| `tests/` | Checks everything with fake playlists |

Private files, never committed: `.env`, `.cache`, `playlists.toml`, `Song_Lists/`.

## Rebuild from scratch

1. **Tools:** a Mac, [uv](https://docs.astral.sh/uv/), and a Spotify Premium account.
2. **Spotify app:** create one in the [developer dashboard](https://developer.spotify.com/dashboard). Set its redirect URI to `http://127.0.0.1:8080/callback`.
3. **Project:** make a folder with a `pyproject.toml` that needs Python 3.12 or newer, `spotipy` 2.26 or newer, `python-dotenv`, `requests` and `openpyxl`. Run `uv sync`.
4. **Keep private files out of git:** list the four private files above in `.gitignore`.
5. **Keys:** put the Client ID and Client Secret in `.env`.
6. **Get the songs:** log in with `SpotifyOAuth`, call `playlist_items`, and follow `next` until there are no more pages. Stop if the count differs from `total`.
7. **Clean them up:** take the first artist, title and album from each `item`. Skip empty items and podcast episodes, drop exact duplicates, and sort by artist.
8. **Update the list:** match old rows on artist, title and album. If only the album changed, artist and title are enough. Keep everything to the right of the Album column.
9. **Save safely:** copy the old list to `backups`, write a temporary file, then swap it into place.
10. **Name the playlists:** put each name and link in `playlists.toml`, then run `uv run update_lists.py` and approve it in the browser.
11. **Friday run:** `uv run schedule_job.py on`. Click **Allow** if macOS asks about the Documents folder.
12. **Check it:** `uv run pytest`.

## Settings and formats that matter

`.env`

```
SPOTIFY_CLIENT_ID=
SPOTIFY_CLIENT_SECRET=
```

`playlists.toml`

```toml
[playlists]
Playlist_A = "PLAYLIST_LINK"
```

Each list has these columns: `Artist`, `Song`, `Album`, `Got it?`. You can add more to the right.

| Setting | Value |
|---|---|
| Spotify permissions | `playlist-read-private playlist-read-collaborative` |
| Friday run | 9:00 AM, macOS launchd, no AI tokens |
| Retries | 4 tries in all, 5 minutes apart |
| Backups kept | 10 per list |
| Log | `~/Library/Logs/SpotifyExport.log` |
| Exit codes | 0 updated, 1 failed, 3 needs approval |

## Easy to get wrong

- Use `127.0.0.1` in the redirect URI, not `localhost`.
- Each song is under `item`. Older examples say `track`.
- The Spotify login expires 6 months after approval, even if it is used every week. Delete `.cache` and approve again.
- If Spotify lists a song but gives no details for it, delete nothing on that run.
- A list that is open in Excel must be skipped. Excel leaves a `~$` file beside it.
- Use Excel files, not CSV. CSV cannot keep column widths or colors.
