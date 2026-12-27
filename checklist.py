"""Update a CSV checklist without losing what the user typed into it."""

import csv
import shutil
from datetime import datetime
from typing import NamedTuple

from playlist_export import HEADER, ExportError, Song, replace_file, sort_key

SONG_COLUMNS = len(Song._fields)
BACKUPS_KEPT = 10


class Update(NamedTuple):
    added: tuple
    removed: tuple
    total: int


def read_list(path):
    """Return (header, {song: the user's columns}) from an existing checklist."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:
            rows = [row for row in csv.reader(file) if any(cell.strip() for cell in row)]
    except (UnicodeDecodeError, csv.Error) as error:
        raise ExportError(
            f"{path.name} could not be read, so it was left alone. "
            "Save it as CSV UTF-8 and try again."
        ) from error
    if not rows or tuple(rows[0][:SONG_COLUMNS]) != HEADER[:SONG_COLUMNS]:
        raise ExportError(
            f"{path.name} does not start with the columns Artist, Song, Album, "
            "so it was left alone."
        )
    if any(len(row) < SONG_COLUMNS for row in rows):
        raise ExportError(f"{path.name} has an incomplete row, so it was left alone.")
    header, *body = rows
    return header, {Song(*row[:SONG_COLUMNS]): row[SONG_COLUMNS:] for row in body}


def loose_key(song):
    return song.artist.casefold(), song.title.casefold()


def merge(songs, header, old):
    """Return rows for the current songs, carrying over the user's columns."""
    current = set(songs)
    # Spotify sometimes renames an album. Match those by artist and title.
    renamed = {loose_key(s): extra for s, extra in old.items() if s not in current}
    width = max(len(header) - SONG_COLUMNS, 0)

    def user_columns(song):
        extra = old[song] if song in old else renamed.get(loose_key(song), [])
        return [*extra, *[""] * (width - len(extra))]

    return [[*song, *user_columns(song)] for song in sorted(songs, key=sort_key)]


def back_up(path):
    """Copy the list into backups/ and keep only the most recent copies."""
    folder = path.parent / "backups"
    folder.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    shutil.copy2(path, folder / f"{path.stem}__{stamp}.csv")
    for old_copy in sorted(folder.glob(f"{path.stem}__*.csv"))[:-BACKUPS_KEPT]:
        old_copy.unlink()


def update_list(songs, path):
    """Make the checklist match the playlist. Unchanged lists are not touched."""
    exists = path.exists()
    header, old = read_list(path) if exists else (HEADER, {})
    added = tuple(song for song in songs if song not in old)
    removed = tuple(song for song in old if song not in set(songs))
    if added or removed:
        rows = merge(songs, header, old)
        if exists:
            back_up(path)
        replace_file(path, [header, *rows])
    return Update(added, removed, len(songs))
