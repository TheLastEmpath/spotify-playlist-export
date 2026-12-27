"""The unattended version of update_lists.py, started by the Mac's scheduler.

It never opens a browser. It retries short outages, and shows a notification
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

LOGIN_MESSAGE = (
    "Spotify needs your approval again. Delete .cache in the project folder, "
    "then run update_lists.py."
)
FAILED_MESSAGE = "Some lists were not updated. See SpotifyExport.log in Library/Logs."


def show_notification(message):
    script = f'display notification "{message}" with title "Spotify Export"'
    subprocess.run(["/usr/bin/osascript", "-e", script], check=False, timeout=30)


def unattended_update():
    return update_lists.main(unattended=True)


def try_once(update):
    try:
        return update()
    except Exception:  # an unattended run must report every kind of failure
        traceback.print_exc()
        return update_lists.FAILED


def run(update=unattended_update, wait=time.sleep, notify=show_notification):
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
