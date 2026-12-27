"""The unattended version of update_lists.py, started by the Mac's scheduler.

It never opens a browser. It retries short outages, and opens a small window
only when something needs attention.
"""

import subprocess
import sys
import time
import traceback
from datetime import datetime

import update_lists

ATTEMPTS = 4
WAIT_SECONDS = 300  # gives Wi-Fi time to return after the Mac wakes

ALERT_SECONDS = 3 * 24 * 60 * 60

LOGIN_MESSAGE = (
    "Spotify needs your approval again. Delete .cache in the project folder, "
    "then run update_lists.py."
)
FAILED_MESSAGE = (
    "Some lists were not updated. If one is open in Excel, close it and run "
    "update_lists.py. Details are in Library/Logs/SpotifyExport.log."
)


def show_alert(message):
    """Open a window that stays until OK is clicked, or for 3 days.

    A normal notification is easy to miss, because Focus modes hide it.
    """
    script = (
        "on run argv\n"
        'display alert "Spotify Export" message (item 1 of argv) '
        f"giving up after {ALERT_SECONDS}\n"
        "end run"
    )
    subprocess.run(["/usr/bin/osascript", "-e", script, message], check=False)


def unattended_update():
    return update_lists.main(unattended=True)


def try_once(update):
    try:
        return update()
    except Exception:  # an unattended run must report every kind of failure
        traceback.print_exc()
        return update_lists.FAILED


def run(update=unattended_update, wait=time.sleep, notify=show_alert):
    for attempt in range(ATTEMPTS):
        if attempt:
            wait(WAIT_SECONDS)
        print(f"--- {datetime.now():%Y-%m-%d %H:%M} attempt {attempt + 1}")
        code = try_once(update)
        if code != update_lists.FAILED:
            break
    if code != update_lists.OK:
        needs_login = code == update_lists.LOGIN_NEEDED
        notify(LOGIN_MESSAGE if needs_login else FAILED_MESSAGE)
    return code


if __name__ == "__main__":
    sys.exit(run())
