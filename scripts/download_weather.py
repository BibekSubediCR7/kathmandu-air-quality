"""Download weather for the KIAS station from Open-Meteo (no key needed).

Saves the forecast made about one day ahead, because that is what a model
would really know when it predicts tomorrow.
"""
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

API = "https://previous-runs-api.open-meteo.com/v1/forecast"
LAT, LON = 27.6716935, 85.30167  # KIAS
START = date(2025, 5, 1)
VARIABLES = ["temperature_2m", "relative_humidity_2m", "precipitation",
             "surface_pressure", "wind_speed_10m", "wind_direction_10m"]
OUT = Path("data/weather_forecast_hourly.csv")


def fetch(start, end):
    """Download one date range, retrying temporary failures."""
    query = urllib.parse.urlencode({
        "latitude": LAT, "longitude": LON, "timezone": "Asia/Kathmandu",
        "wind_speed_unit": "ms", "start_date": start, "end_date": end,
        "hourly": ",".join(f"{v}_previous_day1" for v in VARIABLES)})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(f"{API}?{query}", timeout=60) as reply:
                return json.load(reply)["hourly"]
        except urllib.error.HTTPError as error:
            if error.code < 500 and error.code != 429:
                raise SystemExit(f"Open-Meteo: {error.read().decode()}")
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(5 * (attempt + 1))
    raise SystemExit("Open-Meteo could not be reached")


def main():
    rows, start, today = [], START, date.today()
    while start <= today:
        end = min(start + timedelta(days=89), today)
        hourly = fetch(start, end)
        rows += zip(hourly["time"],
                    *(hourly[f"{v}_previous_day1"] for v in VARIABLES))
        start = end + timedelta(days=1)
    with open(OUT, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["time", *VARIABLES])
        writer.writerows(rows)
    missing = sum(None in row for row in rows)
    print(f"weather: {len(rows)} hours, {missing} incomplete, "
          f"{rows[0][0]} to {rows[-1][0]}")


if __name__ == "__main__":
    main()
