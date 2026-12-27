# Spotify Playlist Export

Give it a Spotify playlist link and get back a sorted CSV checklist of every song: artist, song, album, and an empty "Got it?" column.

It exports names only. It does not download audio.

**Status:** working. Two live playlists have been exported and checked.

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

Each playlist becomes a file in `Song_Lists`. Run it again any time: new songs are added, songs no longer on the playlist are deleted, and your "Got it?" marks stay. The last 10 versions of each list are kept in `Song_Lists/backups`.

In Excel, save as **CSV UTF-8**, not as an Excel workbook. Close the CSV before updating. If it is open in another app, saving there can undo the update.

### Update every Friday automatically (Mac)

```bash
uv run schedule_job.py on
```

This updates every playlist in `playlists.toml` on Fridays at 9:00 AM. If the Mac is asleep then, it runs when the Mac wakes. If the Mac is shut down, it waits for the next Friday. Use `off` to stop it.

The first run asks to let Python use the Documents folder. Click **Allow**.

If something goes wrong, a small window opens and stays until you click OK. Otherwise it is silent. The log is `~/Library/Logs/SpotifyExport.log`.

About every 6 months Spotify needs your approval again. Delete `.cache`, run `uv run update_lists.py`, and approve it in the browser.

### Export one playlist once

```bash
uv run playlist_export.py "PLAYLIST_LINK" songs.csv
```

Keep the quotes, because the link contains `?`. The first run opens the browser so you can approve access.

This command will not overwrite an existing CSV, so your "Got it?" marks are safe.

## Tests

```bash
uv run pytest --cov=playlist_export --cov=checklist --cov=update_lists --cov=scheduled_update --cov=schedule_job
```

## More

- [How it works](docs/how-it-works.md)
- [Plan](docs/plan.md)
- [Known bugs and risks](docs/bugs.md)
- [What's new](CHANGELOG.md)

## License

All rights reserved. See [LICENSE](LICENSE). Third-party packages keep their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
