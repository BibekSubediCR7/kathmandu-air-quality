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


def part_of_day_pm25(hourly, day_mean):
    """Compare each part of the day with the whole-day average."""
    parts = {"night_gap": (0, 5), "morning_gap": (6, 10), "midday_gap": (11, 16)}
    table = pd.DataFrame(index=day_mean.index)
    for name, (first, last) in parts.items():
        rows = hourly[(hourly.index.hour >= first) & (hourly.index.hour <= last)]
        days = rows.groupby(rows.index.normalize()).agg(["mean", "count"])
        enough = days["count"] >= (last - first + 1) // 2
        table[name] = days["mean"].where(enough) - day_mean
    table["last_gap"] = hourly.groupby(hourly.index.normalize()).last() - day_mean
    return table


def summarise_weather(hourly):
    """Turn hourly weather into one row per day, skipping incomplete days."""
    hourly = hourly.copy()
    complete = hourly.notna().all(axis=1).resample("D").sum() >= 24
    angle = np.deg2rad(hourly["wind_direction_10m"])
    hourly["wind_u"] = -hourly["wind_speed_10m"] * np.sin(angle)
    hourly["wind_v"] = -hourly["wind_speed_10m"] * np.cos(angle)
    table = hourly.resample("D").agg(
        temp=("temperature_2m", "mean"), humidity=("relative_humidity_2m", "mean"),
        rain=("precipitation", "sum"), pressure=("surface_pressure", "mean"),
        wind=("wind_speed_10m", "mean"), wind_u=("wind_u", "mean"),
        wind_v=("wind_v", "mean"))
    for name, (first, last) in {"night": (0, 8), "day": (9, 17),
                                "evening": (18, 23)}.items():
        rows = hourly[(hourly.index.hour >= first) & (hourly.index.hour <= last)]
        days = rows.resample("D").mean()
        table[f"wind_{name}"] = days["wind_speed_10m"]
        table[f"temp_{name}"] = days["temperature_2m"]
    return table[complete].asfreq("D")


def daily_weather():
    """Summarise the day-ahead forecast for each day."""
    return summarise_weather(pd.read_csv(
        "data/weather_forecast_hourly.csv", parse_dates=["time"],
        index_col="time"))


def weather_features(weather):
    """Tomorrow's weather, and how much it differs from today's."""
    tomorrow = weather.shift(-1)
    return tomorrow.add_suffix("_tomorrow").join(
        (tomorrow - weather).add_suffix("_change"))


def make_table(hourly, weather, extra_day=None):
    """Each row holds what is known at the end of `date`, plus tomorrow's PM2.5.

    `weather` holds the output of weather_features. `extra_day` makes sure
    that date has a row, even with no readings.
    """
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
    table = table.join(part_of_day_pm25(hourly, pm)).join(weather)
    tomorrow = table.index + pd.Timedelta(days=1)
    angle = tomorrow.dayofyear * 2 * np.pi / 365.25
    table["season_sin"], table["season_cos"] = np.sin(angle), np.cos(angle)
    table["season_tomorrow"] = [SEASONS[m] for m in tomorrow.month]
    table["weekday_tomorrow"] = tomorrow.day_name()
    table["target_pm25"] = pm.shift(-1)
    table.index.name = "date"
    return table


def build(extra_day=None):
    """Build the KIAS table and add AQI."""
    hourly, _ = load_hourly()
    table = make_table(hourly, weather_features(daily_weather()), extra_day)
    for source, name in (("pm25", "aqi"), ("target_pm25", "target_aqi")):
        pairs = [pm25_to_aqi(v) if v == v else (np.nan, None)
                 for v in table[source]]
        table[name] = [p[0] for p in pairs]
        table[f"{name}_category"] = [p[1] for p in pairs]
    return table


def build_embassy():
    """Build the US Embassy table (2017 to June 2026), used only for training.

    Its weather comes from day-ahead forecasts where they exist, and from
    reanalysis (ERA5) for earlier years.
    """
    hourly, _ = load_hourly("us_embassy")
    history = pd.read_csv("data/weather_history_daily.csv",
                          parse_dates=["date"], index_col="date")
    by_source = {name: rows.drop(columns="source").asfreq("D")
                 for name, rows in history.groupby("source")}
    recent = daily_weather()
    forecast = pd.concat([by_source["forecast"], recent])
    forecast = forecast[~forecast.index.duplicated(keep="last")].sort_index()
    features = weather_features(forecast.asfreq("D"))
    older = weather_features(by_source["era5"])
    days = older.index.union(features.index)
    features, older = features.reindex(days), older.reindex(days)
    known = features.notna().all(axis=1)
    return make_table(hourly, features.where(known, older))


if __name__ == "__main__":
    daily = build()
    daily.round(3).to_csv("data/daily.csv")
    print(f"{len(daily)} calendar days, {daily['pm25'].notna().sum()} usable")
