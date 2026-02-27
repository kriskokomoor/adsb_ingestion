import socket
import pandas as pd
import os
import time
from datetime import datetime, timezone, timedelta

READSB_HOST = "host.docker.internal"
READSB_PORT = 30003
ADSB_OUTPUT_PATH = "/home/kokomk/data/adsb"
BUFFER_TIME_MINUTES = 10


def parse_sbs(line):
    """Parse SBS/BaseStation message."""
    parts = line.strip().split(",")

    if len(parts) < 22 or parts[0] != "MSG":
        return None

    try:
        return {
            "observed_at": datetime.now(timezone.utc),
            "icao": parts[4] or None,
            "callsign": parts[10].strip() or None,
            "altitude": int(parts[11]) if parts[11] else None,
            "ground_speed": float(parts[12]) if parts[12] else None,
            "track": float(parts[13]) if parts[13] else None,
            "lat": float(parts[14]) if parts[14] else None,
            "lon": float(parts[15]) if parts[15] else None,
            "vertical_rate": float(parts[16]) if parts[16] else None,
        }
    except Exception:
        return None


def persist():
    print("Connecting to readsb network feed...")

    while True:
        try:
            sock = socket.create_connection((READSB_HOST, READSB_PORT))
            f = sock.makefile()

            buffer = []
            last_flush = datetime.now(timezone.utc)

            for line in f:
                record = parse_sbs(line)
                if record:
                    buffer.append(record)

                now = datetime.now(timezone.utc)

                if now - last_flush >= timedelta(minutes=BUFFER_TIME_MINUTES):
                    if buffer:
                        df = pd.DataFrame(buffer)
                        buffer.clear()

                        output_dir = os.path.join(
                            ADSB_OUTPUT_PATH,
                            f"year={now.year}",
                            f"month={now.month:02d}",
                            f"day={now.day:02d}",
                            f"hour={now.hour:02d}",
                        )
                        os.makedirs(output_dir, exist_ok=True)

                        output_filename = f"adsb_{now.strftime('%Y%m%d_%H%M%S')}.parquet"
                        df.to_parquet(
                            os.path.join(output_dir, output_filename),
                            engine="pyarrow",
                            index=False,
                        )

                        print(f"[{now}] wrote {len(df)} records")

                    last_flush = now

        except Exception as e:
            print(f"Connection error: {e}. Retrying in 5s...")
            time.sleep(5)


if __name__ == "__main__":
    persist()