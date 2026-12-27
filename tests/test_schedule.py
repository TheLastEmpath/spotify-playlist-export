from types import SimpleNamespace

import pytest
from spotipy.oauth2 import SpotifyOauthError

import playlist_export as app
import schedule_job
import scheduled_update
import update_lists
from test_playlist_export import FakeSpotify, song


@pytest.fixture
def config(tmp_path):
    file = tmp_path / "playlists.toml"
    file.write_text('[playlists]\nPlaylist_A = "link"\n')
    return file


def client_with_login(token=None, error=None):
    def validate_token(saved):
        if error:
            raise error
        return token

    client = FakeSpotify([song()])
    client.auth_manager = SimpleNamespace(
        validate_token=validate_token,
        cache_handler=SimpleNamespace(get_cached_token=lambda: "saved"),
    )
    return client


@pytest.mark.parametrize(
    "client, code",
    [
        (client_with_login(token="ok"), update_lists.OK),
        (client_with_login(token=None), update_lists.LOGIN_NEEDED),
        (client_with_login(error=SpotifyOauthError("x", error="invalid_grant")),
         update_lists.LOGIN_NEEDED),
        (client_with_login(error=SpotifyOauthError("x", error="server_error")),
         update_lists.FAILED),
        (client_with_login(error=app.requests.ConnectionError("offline")),
         update_lists.FAILED),
    ],
    ids=["logged in", "never logged in", "login expired", "spotify down", "offline"],
)
def test_unattended_run_never_opens_the_browser(tmp_path, config, monkeypatch, client, code):
    monkeypatch.setattr(update_lists, "connect", lambda: client)
    lists = tmp_path / "lists"
    assert update_lists.main(config, lists, unattended=True) == code
    assert (lists / "Playlist_A.xlsx").exists() == (code == update_lists.OK)


def run_with(codes):
    remaining, waits, notes = iter(codes), [], []
    code = scheduled_update.run(
        update=lambda: next(remaining), wait=waits.append, notify=notes.append
    )
    return code, len(waits), notes


def test_success_is_quiet():
    assert run_with([0]) == (0, 0, [])


def test_failure_is_retried():
    assert run_with([1, 0]) == (0, 1, [])


def test_repeated_failure_notifies_once():
    code, waits, notes = run_with([1] * scheduled_update.ATTEMPTS)
    assert (code, waits, len(notes)) == (1, scheduled_update.ATTEMPTS - 1, 1)


def test_expired_login_is_not_retried():
    code, waits, notes = run_with([update_lists.LOGIN_NEEDED])
    assert (code, waits) == (update_lists.LOGIN_NEEDED, 0)
    assert "approval" in notes[0]


def test_a_crash_still_notifies():
    def crash():
        raise RuntimeError("surprise")

    notes = []
    assert scheduled_update.run(update=crash, wait=lambda s: None, notify=notes.append) == 1
    assert len(notes) == 1


def test_alert_is_a_window_that_waits(monkeypatch):
    calls = []
    monkeypatch.setattr(
        scheduled_update.subprocess, "run", lambda command, **kw: calls.append(command)
    )
    scheduled_update.show_alert('A "quoted" problem')
    assert "display alert" in calls[0][2]
    assert calls[0][-1] == 'A "quoted" problem'


def test_job_runs_friday_at_nine():
    job = schedule_job.build_job()
    assert job["StartCalendarInterval"] == {"Weekday": 5, "Hour": 9, "Minute": 0}
    assert job["ProgramArguments"][1] == str(app.PROJECT_DIR / "scheduled_update.py")
    assert job["RunAtLoad"] is False
