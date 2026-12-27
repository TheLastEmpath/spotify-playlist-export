"""Export a Spotify playlist to a sorted CSV checklist.

Usage: uv run playlist_export.py "PLAYLIST_LINK" output.csv
"""

import csv
import os
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

import requests
import spotipy
from dotenv import load_dotenv
from spotipy.cache_handler import CacheFileHandler
from spotipy.oauth2 import SpotifyOAuth, SpotifyOauthError

PROJECT_DIR = Path(__file__).resolve().parent
REDIRECT_URI = "http://127.0.0.1:8080/callback"
SCOPE = "playlist-read-private playlist-read-collaborative"
HEADER = ("Artist", "Song", "Album", "Got it?")


class ExportError(Exception):
    """A problem worth explaining to the user in one plain sentence."""


class Song(NamedTuple):
    artist: str
    title: str
    album: str


class Summary(NamedTuple):
    entries: int
    skipped: int
    duplicates: int
    written: int


def read_credentials():
    """Return (client_id, client_secret) from .env, or explain what is missing."""
    load_dotenv(PROJECT_DIR / ".env")
    names = ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET")
    values = tuple(os.environ.get(name, "").strip() for name in names)
    missing = [name for name, value in zip(names, values) if not value]
    if missing:
        raise ExportError(f"Fill in {' and '.join(missing)} in the .env file first.")
    return values


def connect():
    """Return a Spotify client. The first run opens the browser for approval."""
    client_id, client_secret = read_credentials()
    # An absolute path, so a scheduled run finds the same login from any folder.
    cache = CacheFileHandler(cache_path=str(PROJECT_DIR / ".cache"))
    return spotipy.Spotify(
        auth_manager=SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=REDIRECT_URI,
            scope=SCOPE,
            cache_handler=cache,
        )
    )


def fetch_entries(client, link):
    """Return every playlist entry, following pages until there are none left."""
    page = client.playlist_items(link)
    expected = page["total"]
    entries = []
    while page:
        entries = [*entries, *page["items"]]
        page = client.next(page) if page["next"] else None
    if len(entries) != expected:
        raise ExportError(
            f"Spotify said {expected} entries but sent {len(entries)}. "
            "Nothing was saved. Try again."
        )
    return entries


def to_song(entry):
    """Turn one playlist entry into a Song, or None if it is not a song."""
    # Spotify renamed "track" to "item" in February 2026.
    item = entry.get("item")
    if not item or not item.get("artists") or not item.get("name"):
        return None  # removed song or podcast episode
    album = item.get("album") or {}
    return Song(
        artist=item["artists"][0].get("name") or "Unknown artist",
        title=item["name"],
        album=album.get("name") or "",
    )


def count_unavailable(entries):
    """Count entries Spotify lists but gives no details for."""
    return sum(1 for entry in entries if not entry.get("item"))


def sort_key(song):
    return tuple(field.casefold() for field in song)


def build_checklist(entries):
    """Return (sorted unique songs, summary of what was counted)."""
    songs = [song for song in map(to_song, entries) if song]
    unique = sorted(set(songs), key=sort_key)
    if not unique:
        raise ExportError(
            "No songs came back. The playlist may be empty, or this Spotify "
            "account may not be allowed to read it. Nothing was saved."
        )
    summary = Summary(
        entries=len(entries),
        skipped=len(entries) - len(songs),
        duplicates=len(songs) - len(unique),
        written=len(unique),
    )
    return unique, summary


def check_output(path):
    if path.exists():
        raise ExportError(
            f"{path.name} already exists. Choose another name, so your "
            '"Got it?" marks are not erased.'
        )
    if not path.parent.is_dir():
        raise ExportError(f"The folder {path.parent} does not exist.")


def replace_file(path, write):
    """Call write(temporary path), then move the result into place in one step.

    If anything fails partway, the existing file is left as it was.
    """
    descriptor, temp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    os.close(descriptor)
    try:
        write(Path(temp_name))
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def write_csv(songs, path):
    def write(temp_path):
        with open(temp_path, "w", newline="", encoding="utf-8-sig") as file:
            csv.writer(file).writerows([HEADER, *((*song, "") for song in songs)])

    check_output(path)
    replace_file(path, write)


def export(client, link, path):
    check_output(path)
    songs, summary = build_checklist(fetch_entries(client, link))
    write_csv(songs, path)
    return summary


def main(argv):
    if len(argv) != 2:
        print('Usage: playlist_export.py "PLAYLIST_LINK" output.csv', file=sys.stderr)
        return 2
    link, path = argv[0], Path(argv[1])
    try:
        check_output(path)
        summary = export(connect(), link, path)
    except ExportError as error:
        print(error, file=sys.stderr)
        return 1
    except SpotifyOauthError as error:
        print(f"Spotify login failed: {error}", file=sys.stderr)
        print("Check .env. If the login expired, delete .cache and run again.", file=sys.stderr)
        return 1
    except (spotipy.SpotifyException, requests.RequestException, OSError) as error:
        print(f"Export failed, nothing was saved: {error}", file=sys.stderr)
        return 1
    print(f"Saved {summary.written} songs to {path}")
    print(
        f"Playlist entries: {summary.entries} | "
        f"duplicates: {summary.duplicates} | skipped: {summary.skipped}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
