"""Clean the hourly data and build one row per day for KIAS."""
import numpy as np
import pandas as pd

from aqi import pm25_to_aqi

MIN_HOURS = 18  # a day needs 75% of its hours
SEASONS = {12: "Winter", 1: "Winter", 2: "Winter",
           3: "Pre-monsoon", 4: "Pre-monsoon", 5: "Pre-monsoon",
           6: "Monsoon", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
           10: "Post-monsoon", 11: "Post-monsoon"}


def load_hourly(station="kias"):
    """Read hourly PM2.5 and drop error codes and lone sensor spikes."""
    raw = pd.read_csv(f"data/hourly/{station}.csv")
    times = pd.to_datetime(raw["datetime"].str[:19])  # local Nepal time
    series = pd.Series(raw["pm25"].to_numpy(), index=times).sort_index()
    valid = series[(series >= 0) & (series < 900)]
    hour = pd.Timedelta(hours=1)
    before = valid.reindex(valid.index - hour).to_numpy()
    after = valid.reindex(valid.index + hour).to_numpy()
    neighbour = np.fmax(before, after)
    # A lone spike is 100 above and 3 times both neighbouring hours.
    spike = (valid > neighbour + 100) & (valid > neighbour * 3)
    spike &= ~np.isnan(before) & ~np.isnan(after)
    return valid[~spike], valid[spike]


def daily_pm25(hourly):
    """Average each day, leaving days with too few hours empty.

    OpenAQ stamps each reading at the end of its hour (00:45 covers 23:45 to
    00:45), so most of every reading falls on the date in its stamp.
    """
    days = hourly.groupby(hourly.index.normalize()).agg(["mean", "count"])
    days = days.asfreq("D")
    return days["mean"].where(days["count"] >= MIN_HOURS)


def evening_pm25(hourly, first_hour, min_hours):
    """Average the readings stamped from `first_hour` to midnight."""
    part = hourly[hourly.index.hour >= first_hour]
    days = part.groupby(part.index.normalize()).agg(["mean", "count"])
    return days["mean"].where(days["count"] >= min_hours)


def daily_weather():
    """Summarise the day-ahead forecast for each day."""
    hourly = pd.read_csv("data/weather_forecast_hourly.csv",
                         parse_dates=["time"], index_col="time")
    angle = np.deg2rad(hourly["wind_direction_10m"])
    hourly["wind_u"] = -hourly["wind_speed_10m"] * np.sin(angle)
    hourly["wind_v"] = -hourly["wind_speed_10m"] * np.cos(angle)
    return hourly.resample("D").agg(
        temp=("temperature_2m", "mean"), humidity=("relative_humidity_2m", "mean"),
        rain=("precipitation", "sum"), pressure=("surface_pressure", "mean"),
        wind=("wind_speed_10m", "mean"), wind_u=("wind_u", "mean"),
        wind_v=("wind_v", "mean"))


def build(extra_day=None):
    """Each row holds what is known at the end of `date`, plus tomorrow's PM2.5.

    `extra_day` makes sure that date has a row, even with no readings.
    """
    hourly, _ = load_hourly()
    pm = daily_pm25(hourly)
    if extra_day is not None:
        last = max(pm.index.max(), pd.Timestamp(extra_day))
        pm = pm.reindex(pd.date_range(pm.index.min(), last))
    table = pd.DataFrame({"pm25": pm})
    table["pm25_yesterday"] = pm.shift(1)
    table["pm25_7day"] = pm.rolling(7, min_periods=5).mean()
    table["day_change"] = pm - table["pm25_yesterday"]
    table["week_gap"] = pm - table["pm25_7day"]
    table["evening_gap"] = evening_pm25(hourly, 18, 4) - pm
    table["late_gap"] = evening_pm25(hourly, 21, 2) - pm
    weather = daily_weather()
    table = table.join(weather.shift(-1).add_suffix("_tomorrow"))
    change = weather.shift(-1) - weather
    table = table.join(change[["temp", "humidity", "rain", "pressure",
                               "wind"]].add_suffix("_change"))
    tomorrow = table.index + pd.Timedelta(days=1)
    table["season_tomorrow"] = [SEASONS[m] for m in tomorrow.month]
    table["weekday_tomorrow"] = tomorrow.day_name()
    table["target_pm25"] = pm.shift(-1)
    for source, name in (("pm25", "aqi"), ("target_pm25", "target_aqi")):
        pairs = [pm25_to_aqi(v) if v == v else (np.nan, None)
                 for v in table[source]]
        table[name] = [p[0] for p in pairs]
        table[f"{name}_category"] = [p[1] for p in pairs]
    table.index.name = "date"
    return table


if __name__ == "__main__":
    daily = build()
    daily.round(3).to_csv("data/daily.csv")
    print(f"{len(daily)} calendar days, {daily['pm25'].notna().sum()} usable")
