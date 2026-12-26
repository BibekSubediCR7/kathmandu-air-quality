"""Compare all models on the last three complete months.

The daily forecast already retrains Ridge on all past data. This review asks a
different question: is Ridge still the right kind of model?
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from build_daily import build
from evaluate import MODELS, gain_interval, scores
from forecast import nepal_today
from model import usable, walk_forward

REPORT = Path("reports/monthly_review.md")
CURRENT = "Ridge"
MONTHS = 3
MIN_DAYS = 45  # too few days would make the comparison unreliable


def review(data, today):
    """Return the report for the three months before `today`'s month."""
    this_month = today.replace(day=1)
    first = this_month - pd.DateOffset(months=MONTHS)
    # Keep only days whose answer falls before this month.
    data = data[data.index + pd.Timedelta(days=1) < this_month]
    guesses = {name: walk_forward(make, data, first,
                                  this_month - pd.DateOffset(months=1))
               for name, make in MODELS.items()}
    rows = data.loc[guesses[CURRENT].index]
    truth = rows["target_pm25"]
    guesses = {"Same as today": rows["pm25"], **guesses}
    table = {name: scores(truth, guess) for name, guess in guesses.items()}

    last = this_month - pd.DateOffset(months=1)
    lines = ["# Monthly model review", "",
             f"{first:%B %Y} to {last:%B %Y}, {len(rows)} days. Each month was "
             "predicted by models trained only on earlier days.", "",
             "| Model | PM2.5 error (µg/m³) | AQI error (points) "
             "| Correct AQI category |", "|---|---|---|---|"]
    for name, s in table.items():
        lines.append(f"| {name} | {s['mae']:.1f} | {s['aqi_mae']:.1f} "
                     f"| {s['category']:.0%} |")
    lines += ["", "## Decision", ""]

    others = {n: s["mae"] for n, s in table.items() if n != CURRENT}
    best = min(others, key=others.get)
    if len(rows) < MIN_DAYS:
        lines.append(f"Too few days to judge. Keep {CURRENT}.")
    elif others[best] >= table[CURRENT]["mae"]:
        lines.append(f"Keep {CURRENT}: it had the lowest error.")
    else:
        low, high = gain_interval(truth, guesses[best], guesses[CURRENT])
        interval = f"95% interval {low:.1f} to {high:.1f} µg/m³"
        if low > 0:
            lines.append(f"Consider switching to {best}: its error was "
                         f"clearly lower than {CURRENT}'s ({interval}).")
        else:
            lines.append(f"Keep {CURRENT}: {best} had a lower error, but the "
                         f"difference could be chance ({interval}).")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    report = review(usable(build()), nepal_today(datetime.now(timezone.utc)))
    REPORT.write_text(report, encoding="utf-8")
    print(report)
