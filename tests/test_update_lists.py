import csv

import pytest
import spotipy

import checklist
import playlist_export as app
import update_lists
from test_playlist_export import EPISODE, REMOVED, FakeSpotify, read_rows, song

HEADER = list(app.HEADER)
A = app.Song("Alpha", "One", "Album")
B = app.Song("Beta", "Two", "Album")
C = app.Song("Gamma", "Three", "Album")


def write_rows(path, *rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerows(rows)


@pytest.fixture
def path(tmp_path):
    return tmp_path / "List.csv"


def backups(path):
    return sorted((path.parent / "backups").glob("*.csv"))


def test_first_update_creates_the_list(path):
    result = checklist.update_list([A, B], path)
    assert (result.added, result.removed) == ((A, B), ())
    assert read_rows(path) == [HEADER, [*A, ""], [*B, ""]]
    assert backups(path) == []


def test_marks_stay_new_songs_join_and_removed_rows_go(path):
    write_rows(path, HEADER, [*A, "yes"], [*B, "yes"])
    result = checklist.update_list([A, C], path)
    assert (result.added, result.removed) == ((C,), (B,))
    assert read_rows(path) == [HEADER, [*A, "yes"], [*C, ""]]


def test_previous_version_is_backed_up(path):
    write_rows(path, HEADER, [*B, "yes"])
    checklist.update_list([A], path)
    assert [read_rows(p) for p in backups(path)] == [[HEADER, [*B, "yes"]]]


def test_only_recent_backups_are_kept(path, monkeypatch):
    monkeypatch.setattr(checklist, "BACKUPS_KEPT", 2)
    for songs in ([A], [B], [C], [A], [B]):
        checklist.update_list(songs, path)
    assert [read_rows(p)[1][0] for p in backups(path)] == ["Gamma", "Alpha"]


def test_unchanged_list_is_not_rewritten(path):
    write_rows(path, HEADER, [*B, "yes"], [*A, ""])  # the user's own order
    before = path.read_bytes()
    result = checklist.update_list([A, B], path)
    assert (result.added, result.removed) == ((), ())
    assert path.read_bytes() == before
    assert backups(path) == []


def test_mark_survives_a_renamed_album(path):
    write_rows(path, HEADER, [*A, "yes"])
    checklist.update_list([A._replace(album="Album (Deluxe)")], path)
    assert read_rows(path)[1] == ["Alpha", "One", "Album (Deluxe)", "yes"]


def test_mark_is_not_copied_to_a_second_album(path):
    write_rows(path, HEADER, [*A, "yes"])
    checklist.update_list([A, A._replace(album="Hits")], path)
    assert [row[3] for row in read_rows(path)[1:]] == ["yes", ""]


def test_extra_columns_are_kept(path):
    write_rows(path, [*HEADER, "Notes"], [*A, "yes", "live one"])
    checklist.update_list([A, B], path)
    assert read_rows(path) == [
        [*HEADER, "Notes"],
        [*A, "yes", "live one"],
        [*B, "", ""],
    ]


def test_blank_rows_and_missing_mark_cells_are_fine(path):
    write_rows(path, HEADER, [*A], [], ["", "", "", ""])
    checklist.update_list([A, B], path)
    assert read_rows(path) == [HEADER, [*A, ""], [*B, ""]]


@pytest.mark.parametrize(
    "content",
    [b"", b"Song;Artist\r\nx;y\r\n", "Artist,Song,Album\r\nM\u00f6we,b,c".encode("cp1252"),
     b"Artist,Song,Album,Got it?\r\nonly artist\r\n"],
    ids=["empty", "wrong columns", "wrong encoding", "broken row"],
)
def test_unreadable_list_is_left_alone(path, content):
    path.write_bytes(content)
    with pytest.raises(app.ExportError, match="List.csv"):
        checklist.update_list([A], path)
    assert path.read_bytes() == content


def test_nothing_is_deleted_while_songs_are_unavailable(path):
    write_rows(path, HEADER, [*A, "yes"], [*B, "yes"])
    result = checklist.update_list([A, C], path, keep_missing=True)
    assert (result.added, result.removed) == ((C,), ())
    assert read_rows(path) == [HEADER, [*A, "yes"], [*B, "yes"], [*C, ""]]


def test_mark_moves_to_the_unmarked_copy_that_stays(path):
    other = A._replace(album="Hits")
    write_rows(path, HEADER, [*A, "yes"], [*other, ""])
    checklist.update_list([other], path)
    assert read_rows(path) == [HEADER, [*other, "yes"]]


def test_blank_copy_does_not_hide_a_mark(path):
    write_rows(path, HEADER, [*A, "yes"], [*A._replace(album="Hits"), ""])
    checklist.update_list([A._replace(album="New")], path)
    assert read_rows(path)[1][3] == "yes"


@pytest.fixture
def config(tmp_path):
    file = tmp_path / "playlists.toml"
    file.write_text('[playlists]\nFirst = "link-1"\nSecond = "link-2"\n')
    return file


def test_config_is_read(config):
    assert update_lists.read_playlists(config) == {"First": "link-1", "Second": "link-2"}


@pytest.mark.parametrize(
    "text",
    ["", "[playlists]", "not toml", '[playlists]\n"../x" = "a"', "[playlists]\nA = 5",
     '[playlists]\nA = " "', '[playlists]\nA = "x"\na = "y"'],
)
def test_bad_config_is_explained(tmp_path, text):
    file = tmp_path / "playlists.toml"
    file.write_text(text)
    with pytest.raises(app.ExportError, match="playlists.toml"):
        update_lists.read_playlists(file)


def test_missing_config_is_explained(tmp_path):
    with pytest.raises(app.ExportError, match="playlists.example.toml"):
        update_lists.read_playlists(tmp_path / "playlists.toml")


class ManyPlaylists:
    def __init__(self, playlists):
        self.playlists = playlists

    def playlist_items(self, link):
        found = self.playlists[link]
        if isinstance(found, Exception):
            raise found
        return found.playlist_items(link)

    def next(self, page):
        raise AssertionError("single page expected")


def test_one_failure_does_not_stop_the_others(tmp_path, config, monkeypatch, capsys):
    client = ManyPlaylists({
        "link-1": spotipy.SpotifyException(404, -1, "not found"),
        "link-2": FakeSpotify([song("Alpha", "One")]),
    })
    monkeypatch.setattr(update_lists, "connect", lambda: client)
    lists = tmp_path / "lists"
    assert update_lists.main(config, lists) == 1
    output = capsys.readouterr()
    assert "First" in output.err
    assert "+ One - by Alpha" in output.out
    assert [p.name for p in lists.iterdir()] == ["Second.csv"]


def test_all_good_returns_zero(tmp_path, config, monkeypatch, capsys):
    page = FakeSpotify([song()])
    client = ManyPlaylists({"link-1": page, "link-2": page})
    monkeypatch.setattr(update_lists, "connect", lambda: client)
    assert update_lists.main(config, tmp_path / "lists") == 0
    assert update_lists.main(config, tmp_path / "lists") == 0
    assert "no changes" in capsys.readouterr().out


def test_login_problem_is_explained(tmp_path, config, monkeypatch, capsys):
    def fail():
        raise app.ExportError("Fill in the .env file")

    monkeypatch.setattr(update_lists, "connect", fail)
    assert update_lists.main(config, tmp_path / "lists") == 1
    assert ".env" in capsys.readouterr().err


@pytest.mark.parametrize(
    "entry, rows_left, message",
    [(REMOVED, 2, "nothing was deleted"), (EPISODE, 1, "1 removed")],
    ids=["unavailable song", "podcast episode"],
)
def test_only_unavailable_songs_block_deleting(tmp_path, capsys, entry, rows_left, message):
    path = tmp_path / "List.csv"
    write_rows(path, HEADER, [*A, "yes"], [*B, "yes"])
    client = FakeSpotify([song("Alpha", "One"), entry])
    assert update_lists.update_one(client, "List", "link", tmp_path)
    assert len(read_rows(path)) - 1 == rows_left
    assert message in capsys.readouterr().out
