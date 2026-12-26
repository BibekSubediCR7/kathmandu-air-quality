"""Add the latest KIAS readings and weather forecasts to the saved data."""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from download_weather import OUT as WEATHER_FILE
from download_weather import VARIABLES
from download_weather import fetch as fetch_weather

SENSOR_ID = 12914045  # KIAS PM2.5 sensor
PM_FILE = "data/hourly/kias.csv"
LOOKBACK_DAYS = 10    # long enough to catch late or repaired readings


def fetch_readings(start):
    """Download raw hourly readings from the OpenAQ API."""
    query = urllib.parse.urlencode({"datetime_from": start, "limit": 1000})
    request = urllib.request.Request(
        f"https://api.openaq.org/v3/sensors/{SENSOR_ID}/measurements?{query}",
        headers={"X-API-Key": os.environ["OPENAQ_API_KEY"],
                 "User-Agent": "kathmandu-air-quality/0.1"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                return json.load(reply)["results"]
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                sys.exit("OpenAQ rejected the key. Check OPENAQ_API_KEY.")
            if error.code < 500 and error.code != 429:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(15 * (attempt + 1))
    sys.exit("OpenAQ could not be reached")


def merge(path, header, new_rows):
    """Update rows by their first column and write the file in time order."""
    with open(path, encoding="utf-8") as file:
        rows = {row[0]: row for row in list(csv.reader(file))[1:]}
    before = len(rows)
    rows.update({str(row[0]): row for row in new_rows})
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows[key] for key in sorted(rows))
    return len(rows) - before


def main():
    if not os.environ.get("OPENAQ_API_KEY"):
        sys.exit("OPENAQ_API_KEY is missing. Add it as a GitHub secret.")
    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%dT%H:00:00Z")
    # The archive stamps each reading with the end of its hour, so use that.
    readings = [(r["period"]["datetimeTo"]["local"], SENSOR_ID,
                 r["parameter"]["units"], r["value"])
                for r in fetch_readings(start) if r["value"] is not None]
    added = merge(PM_FILE, ["datetime", "sensor_id", "units", "pm25"], readings)

    today = (now + timedelta(hours=5, minutes=45)).date()  # Nepal date
    hourly = fetch_weather(today - timedelta(days=LOOKBACK_DAYS),
                           today + timedelta(days=1))
    columns = [hourly["time"],
               *(hourly[f"{v}_previous_day1"] for v in VARIABLES)]
    weather = [row for row in zip(*columns) if None not in row]
    merge(WEATHER_FILE, ["time", *VARIABLES], weather)
    print(f"{added} new readings, {len(weather)} weather hours refreshed")


if __name__ == "__main__":
    main()
