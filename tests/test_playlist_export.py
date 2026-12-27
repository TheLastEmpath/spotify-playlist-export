import csv

import pytest
import spotipy
from spotipy.oauth2 import SpotifyOauthError

import playlist_export as app


def song(artist="Artist", title="Title", album="Album"):
    return {
        "item": {
            "name": title,
            "artists": [{"name": artist}],
            "album": {"name": album} if album else None,
        }
    }


EPISODE = {"item": {"name": "Episode 1", "show": {"name": "A podcast"}}}
REMOVED = {"item": None}


class FakeSpotify:
    """Serves playlist pages the way Spotify does, without the internet."""

    def __init__(self, *pages, total=None):
        self.pages = pages
        self.total = sum(map(len, pages)) if total is None else total

    def _page(self, index):
        more = index + 1 < len(self.pages)
        return {
            "items": self.pages[index],
            "total": self.total,
            "next": index + 1 if more else None,
        }

    def playlist_items(self, link):
        return self._page(0)

    def next(self, page):
        return self._page(page["next"])


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.reader(file))


def test_exports_every_page_sorted_without_duplicates(tmp_path):
    out = tmp_path / "songs.csv"
    client = FakeSpotify(
        [song("beta", "Two"), song("Alpha", "One"), REMOVED],
        [song("beta", "Two"), EPISODE],
        [song("Alpha", "Another", album=None)],
    )
    summary = app.export(client, "link", out)
    assert summary == app.Summary(entries=6, skipped=2, duplicates=1, written=3)
    assert read_rows(out) == [
        list(app.HEADER),
        ["Alpha", "Another", "", ""],
        ["Alpha", "One", "Album", ""],
        ["beta", "Two", "Album", ""],
    ]


def test_missing_artist_name_does_not_crash():
    assert app.to_song(song(artist=None)).artist == "Unknown artist"


@pytest.mark.parametrize(
    "client",
    [
        FakeSpotify([song()], total=2),
        FakeSpotify([]),
        FakeSpotify([EPISODE, REMOVED]),
    ],
    ids=["count mismatch", "empty playlist", "no songs"],
)
def test_bad_results_save_nothing(tmp_path, client):
    with pytest.raises(app.ExportError):
        app.export(client, "link", tmp_path / "songs.csv")
    assert list(tmp_path.iterdir()) == []


def test_existing_file_is_never_overwritten(tmp_path):
    out = tmp_path / "songs.csv"
    out.write_text("my marks")
    with pytest.raises(app.ExportError, match="already exists"):
        app.export(FakeSpotify([song()]), "link", out)
    assert out.read_text() == "my marks"


def test_failed_write_leaves_no_files(tmp_path, monkeypatch):
    def broken(*args):
        raise OSError("disk full")

    monkeypatch.setattr(app.os, "replace", broken)
    with pytest.raises(OSError):
        app.write_csv([app.Song("a", "b", "c")], tmp_path / "songs.csv")
    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def no_env_file(monkeypatch):
    monkeypatch.setattr(app, "load_dotenv", lambda path: None)


def test_blank_credentials_are_explained(monkeypatch, no_env_file):
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "example-id")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", " ")
    with pytest.raises(app.ExportError, match="SPOTIFY_CLIENT_SECRET"):
        app.read_credentials()


def test_login_is_kept_in_the_project_folder(monkeypatch, no_env_file):
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "example-id")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "example-secret")
    cache = app.connect().auth_manager.cache_handler
    assert cache.cache_path == str(app.PROJECT_DIR / ".cache")


def test_main_success_and_usage(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(app, "connect", lambda: FakeSpotify([song()]))
    assert app.main(["link", str(tmp_path / "songs.csv")]) == 0
    assert "Saved 1 songs" in capsys.readouterr().out
    assert app.main([]) == 2


@pytest.mark.parametrize(
    "error, message",
    [
        (app.ExportError("plain reason"), "plain reason"),
        (SpotifyOauthError("invalid_grant"), "delete .cache"),
        (spotipy.SpotifyException(404, -1, "not found"), "nothing was saved"),
    ],
)
def test_main_reports_errors(tmp_path, monkeypatch, capsys, error, message):
    def fail():
        raise error

    monkeypatch.setattr(app, "connect", fail)
    assert app.main(["link", str(tmp_path / "songs.csv")]) == 1
    assert message in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []
