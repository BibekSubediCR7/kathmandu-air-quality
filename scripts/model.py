"""The forecasting models. Each predicts the change from today's PM2.5."""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = {
    "pm25": "PM2.5 today",
    "day_change": "Change since yesterday",
    "week_gap": "Gap from 7-day average",
    "evening_gap": "Evening compared with the whole day",
    "late_gap": "Late evening compared with the whole day",
    "temp_change": "Change in temperature",
    "humidity_change": "Change in humidity",
    "rain_change": "Change in rain",
    "pressure_change": "Change in air pressure",
    "wind_change": "Change in wind speed",
    "rain_tomorrow": "Rain tomorrow",
    "wind_tomorrow": "Wind speed tomorrow",
}
COLUMNS = list(FEATURES)


def ridge():
    return make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 4, 20)))


def random_forest():
    return RandomForestRegressor(400, min_samples_leaf=8, max_features=0.5,
                                 random_state=0, n_jobs=-1)


def gradient_boosting():
    return GradientBoostingRegressor(
        n_estimators=150, learning_rate=0.04, max_depth=2,
        min_samples_leaf=15, subsample=0.7, loss="huber", random_state=0)


def usable(table):
    """Keep the days where every feature and the answer are known."""
    return table.dropna(subset=[*COLUMNS, "target_pm25"])


def fit(make, train):
    return make().fit(train[COLUMNS], train["target_pm25"] - train["pm25"])


def predict(model, rows):
    """Add the predicted change to today's PM2.5, never going below zero."""
    return (rows["pm25"] + model.predict(rows[COLUMNS])).clip(lower=0)


def walk_forward(make, data, first_month, last_month, columns=COLUMNS):
    """Predict each month with a model trained only on earlier days."""
    parts = []
    for start in pd.date_range(first_month, last_month, freq="MS"):
        end = start + pd.offsets.MonthBegin(1)
        # A row's answer is the next day, so it must fall before `start`.
        train = data[data.index + pd.Timedelta(days=1) < start]
        test = data[(data.index >= start) & (data.index < end)]
        if len(test):
            model = make().fit(train[columns],
                               train["target_pm25"] - train["pm25"])
            parts.append((test["pm25"] + model.predict(test[columns]))
                         .clip(lower=0))
    return pd.concat(parts)
