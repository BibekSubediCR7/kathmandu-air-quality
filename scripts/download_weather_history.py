"""Download past weather for the US Embassy training years. Run once.

ERA5 describes the weather that happened. The day-ahead forecasts match what
the live model sees, but only exist from 2024.
"""
import json
import time
import urllib.parse
import urllib.request

import pandas as pd

from build_daily import summarise_weather
from download_weather import LAT, LON, VARIABLES

SOURCES = {
    "era5": ("https://archive-api.open-meteo.com/v1/archive", "",
             [(f"{y}-01-01", f"{y}-12-31") for y in range(2017, 2024)]
             + [("2024-01-01", "2024-03-31")]),
    "forecast": ("https://previous-runs-api.open-meteo.com/v1/forecast",
                 "_previous_day1",
                 [("2024-01-01", "2024-06-30"), ("2024-07-01", "2024-12-31"),
                  ("2025-01-01", "2025-05-01")]),
}


def fetch(api, suffix, start, end):
    query = urllib.parse.urlencode({
        "latitude": LAT, "longitude": LON, "timezone": "Asia/Kathmandu",
        "wind_speed_unit": "ms", "start_date": start, "end_date": end,
        "hourly": ",".join(v + suffix for v in VARIABLES)})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(f"{api}?{query}", timeout=120) as reply:
                hourly = json.load(reply)["hourly"]
            return pd.DataFrame(
                {v: hourly[v + suffix] for v in VARIABLES},
                index=pd.to_datetime(hourly["time"]), dtype=float)
        except OSError:
            time.sleep(15 * (attempt + 1))
    raise SystemExit(f"Could not download {start} to {end}")


def save(hourly_by_source):
    tables = []
    for source, hourly in hourly_by_source.items():
        table = summarise_weather(hourly).dropna()
        tables.append(table.assign(source=source))
    history = pd.concat(tables)
    history.index.name = "date"
    history.round(3).to_csv("data/weather_history_daily.csv")
    print(history.groupby("source").size().to_dict())


if __name__ == "__main__":
    save({source: pd.concat([fetch(api, suffix, *dates) for dates in ranges])
          for source, (api, suffix, ranges) in SOURCES.items()})
