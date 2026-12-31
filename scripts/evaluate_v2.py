"""Compare version 2 with version 1, the baseline and non-linear models."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler
from sklearn.svm import SVR

from build_daily import build, build_embassy
from evaluate import gain_interval, scores
from model import (COLUMNS, V1_COLUMNS,
                   gradient_boosting, random_forest, ridge, usable,
                   walk_forward)


def spline():
    return make_pipeline(
        StandardScaler(),
        SplineTransformer(n_knots=4, degree=3, extrapolation="linear"),
        RidgeCV(np.logspace(0, 5, 16)))


def svr():
    return make_pipeline(StandardScaler(), SVR(C=15, epsilon=2, gamma=0.01))


def main():
    data, embassy = usable(build()), usable(build_embassy())
    data = data[data.index <= "2026-12-29"]  # frozen for this report

    def run(make, columns=COLUMNS, extra=(embassy,)):
        return walk_forward(make, data, "2025-12-01", "2026-12-01", columns,
                            extra)

    guesses = {
        "Version 1: Ridge, KIAS only": run(ridge, V1_COLUMNS, ()),
        "+ US Embassy history": run(ridge, V1_COLUMNS),
        "Version 2: Ridge, + time of day": run(ridge),
        "Curved Ridge (splines)": run(spline),
        "Support vector regression": run(svr),
        "Random Forest": run(random_forest),
        "Gradient boosting": run(gradient_boosting),
    }
    rows = data.loc[guesses["+ US Embassy history"].index]
    truth = rows["target_pm25"]
    guesses = {"Same as today": rows["pm25"], **guesses}
    main_part = truth.index < "2026-11-30"  # answers up to 30 November
    result = {"training_days": {"KIAS": len(data), "US Embassy": len(embassy)}}
    for name, part in (("main", main_part), ("december", ~main_part)):
        result[name] = {n: scores(truth[part], g[part])
                        for n, g in guesses.items()}
    v1 = guesses["Version 1: Ridge, KIAS only"]
    v2 = guesses["Version 2: Ridge, + time of day"]
    result["v2_gain_over_v1"] = gain_interval(
        truth[main_part], v2[main_part], v1[main_part]).tolist()
    dirty = main_part & (truth >= 100)
    result["dirty_days"] = {
        "days": int(dirty.sum()),
        **{n: (g - truth)[dirty].abs().mean() for n, g in guesses.items()}}
    text = json.dumps(result, indent=2, default=float)
    Path("reports/model_v2_results.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
