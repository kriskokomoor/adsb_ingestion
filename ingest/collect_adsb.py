import json
import re
import sys
import time
from datetime import datetime

import psycopg2

READSB_PATH = "/run/readsb/aircraft.json"

DB_CONFIG = {
    "host": "scratch.local",
    "port": 5432,
    "dbname": "homedb",
    "user": "homeuser",
    "password": "secret"
}

INSERT_SQL = """
INSERT INTO adsb_observations (
    observed_at,
    icao,
    callsign,
    lat,
    lon,
    altitude,
    ground_speed,
    track,
    vertical_rate,
    seen_seconds,
    messages,
    rssi
) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""


def parse_duration(duration_str: str) -> int:
    """
    Parses a duration string (e.g., "10s", "5m", "1h") into seconds.
    A duration of "0" means run forever.
    """
    if duration_str == '0':
        return 0

    match = re.match(r"(\d+)([smh])$", duration_str.lower())
    if not match:
        raise ValueError("Invalid duration format. Use '0' for forever, or a number followed by 's', 'm', or 'h'.")

    value, unit = match.groups()
    value = int(value)

    if unit == 's':
        return value
    if unit == 'm':
        return value * 60
    if unit == 'h':
        return value * 3600

    # This part should not be reachable due to the regex
    raise ValueError("Invalid duration unit.")


def collect(duration_seconds: int):
    """
    Collects ADS-B data for a specified duration.
    """
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    start_time = time.time()
    run_forever = duration_seconds == 0

    try:
        while run_forever or (time.time() - start_time) < duration_seconds:
            try:
                with open(READSB_PATH, "r") as f:
                    data = json.load(f)

                now = datetime.utcnow()

                for a in data.get("aircraft", []):
                    cur.execute(
                        INSERT_SQL,
                        (
                            now,
                            a.get("hex"),
                            a.get("flight", "").strip() or None,
                            a.get("lat"),
                            a.get("lon"),
                            a.get("alt_baro"),
                            a.get("gs"),
                            a.get("track"),
                            a.get("baro_rate"),
                            a.get("seen"),
                            a.get("messages"),
                            a.get("rssi"),
                        )
                    )

                conn.commit()
                time.sleep(1)

            except FileNotFoundError:
                print(f"[ERROR] Data file not found at {READSB_PATH}. Is readsb running?")
                time.sleep(5)
            except Exception as e:
                print(f"[ERROR] An unexpected error occurred: {e}")
                conn.rollback()  # Rollback on error
                time.sleep(5)
    finally:
        print("\nCollection finished. Closing database connection.")
        cur.close()
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python collect_adsb.py <duration>")
        print("Duration examples: '30s' (30 seconds), '10m' (10 minutes), '1h' (1 hour).")
        print("Use '0' to run forever.")
        sys.exit(1)

    duration_arg = sys.argv[1]

    try:
        duration = parse_duration(duration_arg)
        if duration == 0:
            print("Starting collection process to run indefinitely. Press Ctrl+C to stop.")
        else:
            print(f"Starting collection process for {duration_arg}.")

        collect(duration)

    except ValueError as e:
        print(f"[ERROR] Invalid duration: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCollection interrupted by user.")
        sys.exit(0)

