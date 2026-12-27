"""Update every playlist named in playlists.toml.

Usage: uv run update_lists.py
"""

import re
import sys
import tomllib

import requests
import spotipy
from spotipy.oauth2 import SpotifyOauthError

from playlist_export import (
    PROJECT_DIR,
    ExportError,
    build_checklist,
    connect,
    count_unavailable,
    fetch_entries,
)
from checklist import update_list

CONFIG = PROJECT_DIR / "playlists.toml"
LISTS_DIR = PROJECT_DIR / "Song_Lists"
OK, FAILED, LOGIN_NEEDED = 0, 1, 3
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]*")


def read_playlists(path):
    """Return {name: link} from the config file, or explain what is wrong."""
    try:
        playlists = tomllib.loads(path.read_text(encoding="utf-8")).get("playlists")
    except FileNotFoundError as error:
        raise ExportError(
            f"{path.name} is missing. Copy playlists.example.toml and add your links."
        ) from error
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ExportError(f"{path.name} has a typo: {error}") from error
    if not isinstance(playlists, dict) or not playlists:
        raise ExportError(f"{path.name} has no playlists in it.")
    for name, link in playlists.items():
        if not SAFE_NAME.fullmatch(name):
            raise ExportError(
                f'{path.name}: "{name}" can only use letters, numbers, spaces, - and _.'
            )
        if not isinstance(link, str) or not link.strip():
            raise ExportError(f'{path.name}: "{name}" needs a link in quotes.')
    # The Mac treats List.csv and list.csv as the same file.
    if len({name.casefold() for name in playlists}) != len(playlists):
        raise ExportError(f"{path.name} uses the same name twice.")
    return playlists


def describe(name, update):
    if not update.added and not update.removed:
        return f"{name}: no changes ({update.total} songs)"
    lines = [
        f"{name}: {len(update.added)} added, {len(update.removed)} removed "
        f"({update.total} songs)",
        *(f"  + {song.title} - by {song.artist}" for song in update.added),
        *(f"  - {song.title} - by {song.artist}" for song in update.removed),
    ]
    return "\n".join(lines)


def update_one(client, name, link, lists_dir):
    """Update one playlist. Return True if it worked."""
    try:
        entries = fetch_entries(client, link)
        songs, _ = build_checklist(entries)
        unavailable = count_unavailable(entries)
        lists_dir.mkdir(exist_ok=True)
        path = lists_dir / f"{name}.xlsx"
        print(describe(name, update_list(songs, path, keep_missing=unavailable > 0)))
        if unavailable:
            print(f"  Unavailable on Spotify: {unavailable}, so nothing was deleted.")
        return True
    except SpotifyOauthError as error:
        reason = f"Spotify login failed: {error}. Check .env, or delete .cache and run again."
    except (ExportError, spotipy.SpotifyException, requests.RequestException, OSError) as error:
        reason = str(error)
    print(f"{name}: not updated. {reason}", file=sys.stderr)
    return False


def has_saved_login(client):
    """Check the saved login, refreshing it if needed, without a browser."""
    auth = client.auth_manager
    try:
        return bool(auth.validate_token(auth.cache_handler.get_cached_token()))
    except SpotifyOauthError as error:
        if error.error == "invalid_grant":  # the 6-month login has expired
            return False
        raise


def main(config=CONFIG, lists_dir=LISTS_DIR, unattended=False):
    try:
        playlists = read_playlists(config)
        client = connect()
        if unattended and not has_saved_login(client):
            print("Spotify needs your approval again.", file=sys.stderr)
            return LOGIN_NEEDED
    except (ExportError, SpotifyOauthError, requests.RequestException, OSError) as error:
        print(error, file=sys.stderr)
        return FAILED
    results = [update_one(client, *item, lists_dir) for item in playlists.items()]
    return OK if all(results) else FAILED


if __name__ == "__main__":
    sys.exit(main())
