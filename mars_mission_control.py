
Juno
mars_mission_control.py
#!/usr/bin/env python3
"""
MARS MISSION CONTROL  --  starter script
=========================================
Runs on your Raspberry Pi 500. Pulls upcoming SpaceX launches from the
free public SpaceX API and prints them out like a mission briefing.

No extra libraries needed -- this uses only Python's standard library,
so it works on a fresh Raspberry Pi OS install.

Run it with:
    python3 mars_mission_control.py
"""

import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

# The free, no-key-needed SpaceX API
UPCOMING_URL = "https://api.spacexdata.com/v5/launches/upcoming"


def fetch_upcoming_launches():
    """Ask the SpaceX API for upcoming launches. Returns a list of dicts."""
    try:
        with urllib.request.urlopen(UPCOMING_URL, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data
    except urllib.error.URLError as exc:
        print(f"Could not reach the SpaceX API: {exc.reason}")
        print("Check your Pi's internet connection and try again.")
        return []
    except Exception as exc:  # keep the script friendly, not crashy
        print(f"Something unexpected happened: {exc}")
        return []


def name_for(endpoint, item_id):
    """Look up a human-readable name (rocket, launchpad) from the API."""
    if not item_id:
        return "TBD"
    try:
        with urllib.request.urlopen(f"{endpoint}/{item_id}", timeout=15) as response:
            return json.loads(response.read().decode("utf-8")).get("name", "TBD")
    except Exception:
        return "TBD"


def format_date(utc_string):
    """Turn an ISO date like '2026-10-04T...' into something readable."""
    try:
        dt = datetime.fromisoformat(utc_string.replace("Z", "+00:00"))
        local = dt.astimezone()  # your Pi's local timezone
        return local.strftime("%a %b %d, %Y at %I:%M %p")
    except Exception:
        return utc_string or "TBD"


def main():
    print()
    print("  ============================================")
    print("   MARS MISSION CONTROL  //  SpaceX briefing")
    print("  ============================================")
    print()

    launches = fetch_upcoming_launches()
    if not launches:
        print("No launch data right now. The countdown continues another day.")
        return

    # Sort by soonest first, show the next 5
    launches.sort(key=lambda l: l.get("date_utc") or "9999")
    upcoming = launches[:5]

    for i, launch in enumerate(upcoming, start=1):
        mission = launch.get("name", "Unnamed mission")
        rocket = name_for("https://api.spacexdata.com/v5/rockets",
                          launch.get("rocket"))
        pad = name_for("https://api.spacexdata.com/v5/launchpads",
                       launch.get("launchpad"))
        when = format_date(launch.get("date_utc"))
        details = launch.get("details") or "No details published yet."

        print(f"  [{i}] {mission}")
        print(f"      Rocket   : {rocket}")
        print(f"      Launchpad: {pad}")
        print(f"      Liftoff  : {when}")
        print(f"      Intel    : {details[:120]}")
        print()

    print("  End of briefing. Ad astra, commander.")
    print()


if __name__ == "__main__":
    main()



