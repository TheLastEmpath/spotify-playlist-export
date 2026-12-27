"""Update a checklist without losing what the user typed into it."""

import shutil
from datetime import datetime
from typing import NamedTuple

import workbook
from playlist_export import sort_key
from workbook import Row, is_blank

BACKUPS_KEPT = 10


class Update(NamedTuple):
    added: tuple
    removed: tuple
    total: int


def loose_key(song):
    return song.artist.casefold(), song.title.casefold()


def has_marks(row):
    return any(not is_blank(value) for value in row.user_values)


def merge(songs, old):
    """Return rows for the current songs, carrying over the user's columns."""
    current = set(songs)
    # Spotify sometimes renames an album. Match those by artist and title.
    renamed = {
        loose_key(song): row
        for song, row in old.items()
        if song not in current and has_marks(row)
    }

    def row_for(song):
        own = old.get(song)
        if own and has_marks(own):
            return own
        source = renamed.get(loose_key(song), own)
        return Row((*song, *source.user_values), source.styles) if source else Row(song)

    return [row_for(song) for song in sorted(songs, key=sort_key)]


def back_up(path):
    """Copy the list into backups/ and keep only the most recent copies."""
    folder = path.parent / "backups"
    folder.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    shutil.copy2(path, folder / f"{path.stem}__{stamp}{path.suffix}")
    for old_copy in sorted(folder.glob(f"{path.stem}__*{path.suffix}"))[:-BACKUPS_KEPT]:
        old_copy.unlink()


def update_list(songs, path, keep_missing=False):
    """Make the checklist match the playlist. Unchanged lists are not touched.

    With keep_missing, new songs are added but no row is deleted.
    """
    workbook.check_not_open(path)
    exists = path.exists()
    book, rows = workbook.load(path) if exists else (None, [])
    old = {row.song: row for row in rows}
    added = tuple(song for song in songs if song not in old)
    missing = tuple(song for song in old if song not in set(songs))
    removed = () if keep_missing else missing
    if added or removed:
        kept = missing if keep_missing else ()
        merged = merge([*songs, *kept], old)
        if exists:
            back_up(path)
        workbook.save(path, merged, book)
    return Update(added, removed, len(songs))
