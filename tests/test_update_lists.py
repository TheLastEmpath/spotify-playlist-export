import openpyxl
import pytest
import spotipy
from openpyxl.styles import PatternFill
from openpyxl.worksheet.table import Table

import checklist
import playlist_export as app
import update_lists
from test_playlist_export import EPISODE, REMOVED, FakeSpotify, song

HEADER = list(app.HEADER)
A = app.Song("Alpha", "One", "Album")
B = app.Song("Beta", "Two", "Album")
C = app.Song("Gamma", "Three", "Album")


def write_rows(path, *rows):
    book = openpyxl.Workbook()
    for row in rows:
        book.active.append(row)
    book.save(path)


def read_rows(path):
    sheet = openpyxl.load_workbook(path).worksheets[0]
    return [[value or "" for value in row] for row in sheet.iter_rows(values_only=True)]


@pytest.fixture
def path(tmp_path):
    return tmp_path / "List.xlsx"


def backups(path):
    return sorted((path.parent / "backups").glob("*.xlsx"))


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


def test_damaged_file_is_left_alone(path):
    path.write_bytes(b"not a workbook")
    with pytest.raises(app.ExportError, match="List.xlsx"):
        checklist.update_list([A], path)
    assert path.read_bytes() == b"not a workbook"


@pytest.mark.parametrize(
    "rows",
    [[["Song", "Artist"], ["x", "y"]], [HEADER, ["only artist"]]],
    ids=["wrong columns", "broken row"],
)
def test_unexpected_layout_is_left_alone(path, rows):
    write_rows(path, *rows)
    before = path.read_bytes()
    with pytest.raises(app.ExportError, match="List.xlsx"):
        checklist.update_list([A], path)
    assert path.read_bytes() == before


def test_list_open_in_excel_is_left_alone(path):
    write_rows(path, HEADER, [*A, "yes"])
    before = path.read_bytes()
    (path.parent / "~$List.xlsx").write_bytes(b"")
    with pytest.raises(app.ExportError, match="Close it"):
        checklist.update_list([B], path)
    assert path.read_bytes() == before


def test_formatting_survives_an_update(path):
    checklist.update_list([B, C], path)
    book = openpyxl.load_workbook(path)
    sheet = book.active
    sheet.column_dimensions["B"].width = 77
    sheet["A2"].fill = PatternFill("solid", fgColor="FFFF00")  # Beta's row
    sheet["D2"] = "yes"
    book.create_sheet("My notes")["A1"] = "keep me"
    book.save(path)

    checklist.update_list([A, B], path)  # Beta moves down to row 3

    book = openpyxl.load_workbook(path)
    sheet = book.worksheets[0]
    assert sheet.column_dimensions["B"].width == 77
    assert [sheet[f"A{n}"].fill.fgColor.rgb for n in (2, 3)] == ["00000000", "00FFFF00"]
    assert sheet["D3"].value == "yes"
    assert sheet.auto_filter.ref == "A1:D3"
    assert book["My notes"]["A1"].value == "keep me"


def test_excel_table_grows_with_the_list(path):
    write_rows(path, HEADER, [*A, "yes"])
    book = openpyxl.load_workbook(path)
    book.active.add_table(Table(displayName="Songs", ref="A1:D2"))
    book.save(path)
    checklist.update_list([A, B, C], path)
    table = openpyxl.load_workbook(path).active.tables["Songs"]
    assert table.ref == table.autoFilter.ref == "A1:D4"


def test_odd_titles_stay_text(path):
    odd = [app.Song("311", "=1+1", ""), app.Song("Band", "1979", "2/3")]
    checklist.update_list(odd, path)
    before = path.read_bytes()
    assert checklist.update_list(odd, path).added == ()
    assert path.read_bytes() == before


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
    assert [p.name for p in lists.iterdir()] == ["Second.xlsx"]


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
    path = tmp_path / "List.xlsx"
    write_rows(path, HEADER, [*A, "yes"], [*B, "yes"])
    client = FakeSpotify([song("Alpha", "One"), entry])
    assert update_lists.update_one(client, "List", "link", tmp_path)
    assert len(read_rows(path)) - 1 == rows_left
    assert message in capsys.readouterr().out
