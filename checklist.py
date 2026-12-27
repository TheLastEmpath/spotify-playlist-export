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
            rows = [row for row in csv.reader(file) if has_text(row)]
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


def has_text(cells):
    return any(cell.strip() for cell in cells)


def merge(songs, header, old):
    """Return rows for the current songs, carrying over the user's columns."""
    current = set(songs)
    # Spotify sometimes renames an album. Match those by artist and title.
    renamed = {
        loose_key(song): extra
        for song, extra in old.items()
        if song not in current and has_text(extra)
    }
    width = max(len(header) - SONG_COLUMNS, 0)

    def user_columns(song):
        own = old.get(song, [])
        extra = own if has_text(own) else renamed.get(loose_key(song), own)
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


def update_list(songs, path, keep_missing=False):
    """Make the checklist match the playlist. Unchanged lists are not touched.

    With keep_missing, new songs are added but no row is deleted.
    """
    exists = path.exists()
    header, old = read_list(path) if exists else (HEADER, {})
    added = tuple(song for song in songs if song not in old)
    missing = tuple(song for song in old if song not in set(songs))
    removed = () if keep_missing else missing
    if added or removed:
        kept = missing if keep_missing else ()
        rows = merge([*songs, *kept], header, old)
        if exists:
            back_up(path)
        replace_file(path, [header, *rows])
    return Update(added, removed, len(songs))
