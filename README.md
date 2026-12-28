# Spotify Playlist Export

Keeps a sorted Excel checklist of every song on your Spotify playlists: artist, song, album, and a "Got it?" column for you to fill in.

![Example list with Artist, Song, Album and Got it? columns, sorted by artist, with some songs marked yes and one row highlighted](docs/images/song-list.png)

*Example with made-up songs. Your marks, colors and column widths are kept when the list updates.*

It exports names only. It does not download audio.

**Status:** working. Two live playlists have been exported and checked.

![Pipeline: get every song from Spotify, check that all arrived, compare with the Excel list, back up the old list, then save](docs/diagrams/pipeline.png)

## Setup

You need [uv](https://docs.astral.sh/uv/) and an app in the [Spotify developer dashboard](https://developer.spotify.com/dashboard). The account that owns the app needs Spotify Premium.

1. In the dashboard, add this exact redirect URI to the app: `http://127.0.0.1:8080/callback`
2. Copy `.env.example` to `.env` and type in the Client ID and Client Secret.
3. Run `uv sync`.

Never share or commit `.env` or `.cache`. Together they give access to the Spotify login.

## Usage

### Update all your playlists

1. Copy `playlists.example.toml` to `playlists.toml` and add a name and link for each playlist.
2. Run:

```bash
uv run update_lists.py
```

Each playlist becomes an Excel file in `Song_Lists`. Run it again any time: new songs are added, songs no longer on the playlist are deleted, and your "Got it?" marks, column widths and colors stay. The last 10 versions of each list are kept in `Song_Lists/backups`.

Close the list in Excel before updating. A list that is open is skipped, and you are told.

### Update every Friday automatically (Mac)

```bash
uv run schedule_job.py on
```

This updates every playlist in `playlists.toml` on Fridays at 9:00 AM. If the Mac is asleep then, it runs when the Mac wakes. If the Mac is shut down, it waits for the next Friday. Use `off` to stop it.

The first run asks to let Python use the Documents folder. Click **Allow**.

If something goes wrong, a small window opens and stays until you click OK. Otherwise it is silent. The log is `~/Library/Logs/SpotifyExport.log`.

About every 6 months Spotify needs your approval again. Delete `.cache`, run `uv run update_lists.py`, and approve it in the browser.

### Export one playlist once, as a CSV

```bash
uv run playlist_export.py "PLAYLIST_LINK" songs.csv
```

Keep the quotes, because the link contains `?`. The first run opens the browser so you can approve access.

This command will not overwrite an existing CSV, so your "Got it?" marks are safe.

## Tests

```bash
uv run pytest --cov=playlist_export --cov=workbook --cov=checklist --cov=update_lists --cov=scheduled_update --cov=schedule_job
```

## More

- [Rebuild card](docs/rebuild-card.md): the short version
- [How it works](docs/how-it-works.md)
- [Plan](docs/plan.md)
- [Known bugs and risks](docs/bugs.md)
- [What's new](CHANGELOG.md)

## License

[MIT](LICENSE): you can use, change and share this code, as long as you keep the copyright notice. Third-party packages keep their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
