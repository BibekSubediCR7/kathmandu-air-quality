"""Compare all models on every past month, adding the newest one each time.

Each month is predicted by models trained on all the data before it. The daily
forecast already retrains Ridge on everything, so this review asks a different
question: is Ridge still the right kind of model?
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from build_daily import build, build_embassy
from evaluate import MODELS, gain_interval, scores
from forecast import nepal_today
from model import usable, walk_forward

REPORT = Path("reports/monthly_review.md")
CURRENT = "Ridge"
FIRST_MONTH = pd.Timestamp("2025-12-01")  # earlier months are only for training
RECENT_MONTHS = 3


def table_lines(title, truth, guesses):
    """Format one table of scores."""
    lines = [f"## {title}", "",
             "| Model | PM2.5 error (µg/m³) | AQI error (points) "
             "| Correct AQI category |", "|---|---|---|---|"]
    for name, guess in guesses.items():
        s = scores(truth, guess)
        lines.append(f"| {name} | {s['mae']:.1f} | {s['aqi_mae']:.1f} "
                     f"| {s['category']:.0%} |")
    return [*lines, ""]


def decide(truth, guesses):
    """Suggest a switch only when another model is clearly better."""
    errors = {n: (g - truth).abs().mean() for n, g in guesses.items()}
    best = min((n for n in errors if n != CURRENT), key=errors.get)
    if errors[best] >= errors[CURRENT]:
        return f"Keep {CURRENT}: it has the lowest error over all months."
    low, high = gain_interval(truth, guesses[best], guesses[CURRENT])
    interval = f"95% interval {low:.1f} to {high:.1f} µg/m³"
    if low > 0:
        return (f"Consider switching to {best}: its error is clearly lower "
                f"than {CURRENT}'s over all months ({interval}).")
    return (f"Keep {CURRENT}: {best} has a lower error, but the difference "
            f"could be chance ({interval}).")


def review(data, embassy, today):
    """Return the report for every complete month before `today`."""
    this_month = today.replace(day=1)
    last = this_month - pd.DateOffset(months=1)
    recent = this_month - pd.DateOffset(months=RECENT_MONTHS)
    # Keep only days whose answer falls before this month.
    data = data[data.index + pd.Timedelta(days=1) < this_month]
    guesses = {name: walk_forward(make, data, FIRST_MONTH, last,
                                  extra=[embassy])
               for name, make in MODELS.items()}
    rows = data.loc[guesses[CURRENT].index]
    truth = rows["target_pm25"]
    guesses = {"Same as today": rows["pm25"], **guesses}
    new = truth.index >= recent
    lines = ["# Monthly model review", "",
             "Each month is predicted by models trained on all the data before "
             "it. The newest month is added at every review.", "",
             f"**Decision:** {decide(truth, guesses)}", ""]
    lines += table_lines(f"All months: {FIRST_MONTH:%B %Y} to {last:%B %Y} "
                         f"({len(truth)} days)", truth, guesses)
    lines += table_lines(f"Latest {RECENT_MONTHS} months ({new.sum()} days)",
                         truth[new], {n: g[new] for n, g in guesses.items()})
    lines += ["The decision uses all months. The latest months are shown to "
              "spot a model that is getting worse. Ridge and its inputs were "
              "chosen using some of these months, which may favour it "
              "slightly in the first table."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    report = review(usable(build()), usable(build_embassy()),
                    nepal_today(datetime.now(timezone.utc)))
    REPORT.write_text(report, encoding="utf-8")
    print(report)
