"""Test the first version of the model on dates it never saw.

Kept so that reports/model.md can be reproduced. See evaluate_v2.py for the
model that is running now.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

from aqi import pm25_to_aqi
from build_daily import build
from model import (V1_COLUMNS as COLUMNS, fit, gradient_boosting, predict, random_forest,
                   ridge, usable, walk_forward)

MODELS = {"Ridge": ridge, "Random Forest": random_forest,
          "Gradient boosting": gradient_boosting}
PERIODS = {"development": ("2025-12-01", "2026-08-01"),
           "final_test": ("2026-09-01", "2026-12-01")}


def scores(truth, guess):
    error = guess - truth
    real = [pm25_to_aqi(v) for v in truth]
    said = [pm25_to_aqi(v) for v in guess]
    return {"days": len(truth), "mae": error.abs().mean(),
            "rmse": float(np.sqrt((error ** 2).mean())), "bias": error.mean(),
            "aqi_mae": np.mean([abs(a[0] - b[0]) for a, b in zip(real, said)]),
            "category": np.mean([a[1] == b[1] for a, b in zip(real, said)])}


def gain_interval(truth, model, baseline, block=7, draws=5000):
    """95% interval for the drop in MAE, resampling whole weeks."""
    gain = ((baseline - truth).abs() - (model - truth).abs()).to_numpy()
    rng = np.random.default_rng(0)
    starts = rng.integers(0, len(gain) - block + 1,
                          (draws, int(np.ceil(len(gain) / block))))
    picks = (starts[..., None] + np.arange(block)).reshape(draws, -1)
    return np.percentile(gain[picks[:, :len(gain)]].mean(axis=1), [2.5, 97.5])


def main():
    data = usable(build(), COLUMNS)
    data = data[data.index <= "2026-12-21"]  # frozen for this report
    result = {"rows": len(data)}
    for period, (first, last) in PERIODS.items():
        table, saved = {}, {}
        for name, make in MODELS.items():
            saved[name] = walk_forward(make, data, first, last, COLUMNS)
        rows = data.loc[saved["Ridge"].index]
        truth, today = rows["target_pm25"], rows["pm25"]
        table["Same as today"] = scores(truth, today)
        for name, guess in saved.items():
            table[name] = scores(truth, guess)
        result[period] = table
        result[f"{period}_gain"] = gain_interval(
            truth, saved["Ridge"], today).tolist()
        if period == "final_test":
            save = pd.DataFrame({"actual": truth, "ridge": saved["Ridge"],
                                 "same_as_today": today})
            save.index += pd.Timedelta(days=1)
            save.index.name = "date"
            save.round(2).to_csv("reports/final_test.csv")
            season = rows["season_tomorrow"]
            result["final_by_season"] = {
                s: {"days": int((season == s).sum()),
                    "ridge": (saved["Ridge"] - truth)[season == s].abs().mean(),
                    "today": (today - truth)[season == s].abs().mean()}
                for s in season.unique()}

    # What each group of features adds (development period only)
    groups = {"PM2.5 history only": COLUMNS[:3], "+ evening": COLUMNS[:5],
              "+ weather changes": COLUMNS}
    first, last = PERIODS["development"]
    result["ablation"] = {}
    for name, columns in groups.items():
        guess = walk_forward(ridge, data, first, last, columns)
        result["ablation"][name] = (
            guess - data.loc[guess.index, "target_pm25"]).abs().mean()

    # Checks on the training data before the final test
    train = data[data.index + pd.Timedelta(days=1) < "2026-09-01"]
    result["train_mae"] = {
        name: (predict(fit(make, train, COLUMNS), train, COLUMNS) - train["target_pm25"])
        .abs().mean() for name, make in MODELS.items()}
    scaled = (train[COLUMNS] - train[COLUMNS].mean()) / train[COLUMNS].std()
    matrix = scaled.assign(constant=1).to_numpy()
    result["vif"] = {c: variance_inflation_factor(matrix, i)
                     for i, c in enumerate(COLUMNS)}
    model = fit(ridge, train, COLUMNS)
    fitted = predict(model, train, COLUMNS)
    residual = train["target_pm25"] - fitted
    result["alpha"] = model[-1].alpha_
    result["coefficients"] = dict(zip(COLUMNS, model[-1].coef_))
    result["residuals"] = {
        "mean": residual.mean(), "skew": stats.skew(residual),
        "durbin_watson": durbin_watson(residual),
        "size_vs_level": stats.spearmanr(residual.abs(), fitted).statistic}
    text = json.dumps(result, indent=2, default=float)
    Path("reports/model_results.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
