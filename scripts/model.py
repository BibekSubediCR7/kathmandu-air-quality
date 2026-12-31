"""The forecasting models. Each predicts the change from today's PM2.5."""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RECENT = "Recent pollution"
PATTERN = "Pollution by time of day"
WEATHER = "Weather forecast"
SEASON = "Time of year"
PARTS = ["night", "day", "evening"]
GROUPS = {
    RECENT: ["pm25", "day_change", "week_gap"],
    PATTERN: ["evening_gap", "late_gap", "night_gap", "morning_gap",
              "midday_gap", "last_gap"],
    WEATHER: ["temp_change", "humidity_change", "rain_change",
              "pressure_change", "wind_change", "rain_tomorrow",
              "wind_tomorrow",
              *(f"{kind}_{part}_{when}" for kind in ("wind", "temp")
                for part in PARTS for when in ("tomorrow", "change"))],
    SEASON: ["season_sin", "season_cos"],
}
COLUMNS = [name for names in GROUPS.values() for name in names]
# The first live version (26 to 31 December 2026) used KIAS data and these.
V1_COLUMNS = ["pm25", "day_change", "week_gap", "evening_gap", "late_gap",
              "temp_change", "humidity_change", "rain_change",
              "pressure_change", "wind_change", "rain_tomorrow",
              "wind_tomorrow"]
ONE_DAY = pd.Timedelta(days=1)


def ridge():
    return make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 4, 20)))


def random_forest():
    return RandomForestRegressor(400, min_samples_leaf=8, max_features=0.5,
                                 random_state=0, n_jobs=-1)


def gradient_boosting():
    return GradientBoostingRegressor(
        n_estimators=150, learning_rate=0.04, max_depth=2,
        min_samples_leaf=15, subsample=0.7, loss="huber", random_state=0)


def usable(table, columns=COLUMNS):
    """Keep the days where every feature and the answer are known."""
    return table.dropna(subset=[*columns, "target_pm25"])


def fit(make, train, columns=COLUMNS):
    return make().fit(train[columns], train["target_pm25"] - train["pm25"])


def predict(model, rows, columns=COLUMNS):
    """Add the predicted change to today's PM2.5, never going below zero."""
    return (rows["pm25"] + model.predict(rows[columns])).clip(lower=0)


def known_before(tables, start):
    """Join the tables, keeping rows whose answer came before `start`."""
    return pd.concat([t[t.index + ONE_DAY < start] for t in tables])


def walk_forward(make, data, first_month, last_month, columns=COLUMNS,
                 extra=()):
    """Predict each month with a model trained only on earlier days.

    `extra` tables add training days from other stations.
    """
    parts = []
    for start in pd.date_range(first_month, last_month, freq="MS"):
        test = data[(data.index >= start)
                    & (data.index < start + pd.offsets.MonthBegin(1))]
        if len(test):
            model = fit(make, known_before([data, *extra], start), columns)
            parts.append(predict(model, test, columns))
    return pd.concat(parts)
