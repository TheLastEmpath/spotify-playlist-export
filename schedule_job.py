"""Turn the Friday morning update on or off (macOS only).

Usage: uv run schedule_job.py on
       uv run schedule_job.py off
"""

import os
import plistlib
import subprocess
import sys
from pathlib import Path

from playlist_export import PROJECT_DIR

LABEL = "local.spotify_export.weekly_update"
PLIST = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
LOG = Path.home() / "Library/Logs/SpotifyExport.log"
FRIDAY_9_AM = {"Weekday": 5, "Hour": 9, "Minute": 0}


def build_job():
    return {
        "Label": LABEL,
        "ProgramArguments": [
            str(PROJECT_DIR / ".venv/bin/python"),
            str(PROJECT_DIR / "scheduled_update.py"),
        ],
        "EnvironmentVariables": {"PYTHONUNBUFFERED": "1"},
        "StartCalendarInterval": FRIDAY_9_AM,
        "RunAtLoad": False,
        "StandardOutPath": str(LOG),
        "StandardErrorPath": str(LOG),
    }


def turn_off():
    target = f"gui/{os.getuid()}/{LABEL}"
    subprocess.run(["launchctl", "bootout", target], check=False, capture_output=True)
    PLIST.unlink(missing_ok=True)


def turn_on():
    turn_off()
    PLIST.parent.mkdir(exist_ok=True)
    PLIST.write_bytes(plistlib.dumps(build_job()))
    subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(PLIST)], check=True)


def main(argv):
    if argv == ["on"]:
        turn_on()
        print("On: every Friday at 9:00 AM.")
        return 0
    if argv == ["off"]:
        turn_off()
        print("Off.")
        return 0
    print("Usage: schedule_job.py on|off", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
