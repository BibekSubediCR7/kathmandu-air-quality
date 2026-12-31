"""Score earlier forecasts, make the new one, and refresh the README."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from aqi import pm25_to_aqi
from build_daily import build, build_embassy
from model import COLUMNS, GROUPS, fit, known_before, predict, ridge, usable

MODEL_NAME = "Ridge v2"  # v1 made the forecasts for 26 to 31 December 2026
LOG = Path("forecasts/log.csv")
LOG_COLUMNS = ["date", "method", "forecast_pm25", "forecast_aqi", "category",
               "baseline_pm25", "main_reason", "made_at_utc", "actual_pm25",
               "actual_aqi", "error_pm25", "baseline_error_pm25"]
CHART = Path("reports/figures/forecast_vs_actual.png")
START, END = "<!-- forecast:start -->", "<!-- forecast:end -->"


def nepal_today(now):
    return pd.Timestamp((now + timedelta(hours=5, minutes=45)).date())


def main_reason(model, row):
    """Name the group of inputs that moved the forecast most."""
    scaler, linear = model[0], model[-1]
    parts = pd.Series(scaler.transform(row[COLUMNS])[0] * linear.coef_, COLUMNS)
    totals = pd.Series({g: parts[names].sum() for g, names in GROUPS.items()})
    name = totals.abs().idxmax()
    return f"{name} ({totals[name]:+.1f})"


def make_forecast(table, embassy, day, now):
    """Forecast `day` using only what was known when the day before ended."""
    row = table.loc[[day - pd.Timedelta(days=1)]]
    today = row["pm25"].iloc[0]
    if pd.isna(today):
        return None  # no reliable reading to start from
    if row[COLUMNS].notna().all(axis=None):
        # The answer for the newest training row must be from before `day`.
        model = fit(ridge, known_before([usable(table), embassy], day))
        value, method = predict(model, row).iloc[0], MODEL_NAME
        reason = main_reason(model, row)
    else:
        value, method, reason = today, "Same as today", "Some inputs missing"
    aqi, category = pm25_to_aqi(value)
    return {"date": f"{day:%Y-%m-%d}", "method": method,
            "forecast_pm25": round(value, 1), "forecast_aqi": aqi,
            "category": category, "baseline_pm25": round(today, 1),
            "main_reason": reason, "made_at_utc": f"{now:%Y-%m-%d %H:%M}"}


def score(log, table):
    """Fill in the real value for each forecast day that has finished."""
    for i, line in log.iterrows():
        day = pd.Timestamp(line["date"])
        if pd.notna(line["actual_pm25"]) or day not in table.index:
            continue
        actual = table.loc[day, "pm25"]
        if pd.isna(actual):
            continue
        log.loc[i, "actual_pm25"] = round(actual, 1)
        log.loc[i, "actual_aqi"] = pm25_to_aqi(actual)[0]
        log.loc[i, "error_pm25"] = round(line["forecast_pm25"] - actual, 1)
        log.loc[i, "baseline_error_pm25"] = round(
            line["baseline_pm25"] - actual, 1)
    return log


def draw(log):
    recent = log.tail(60)
    dates = pd.to_datetime(recent["date"])
    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=150)
    ax.plot(dates, recent["actual_pm25"], color="#257de0", lw=2, marker="o",
            ms=5, label="Actual")
    ax.plot(dates, recent["forecast_pm25"], color="#f47230", lw=2, marker="o",
            ms=5, label="Forecast")
    ax.set_ylim(0, None)
    ax.set_xlim(dates.min() - pd.Timedelta(days=1),
                max(dates.max(), dates.min() + pd.Timedelta(days=6))
                + pd.Timedelta(days=1))
    ax.set_ylabel("Daily average PM2.5 (µg/m³)", color="#666666")
    ax.set_title("Live forecasts and what happened", loc="left")
    ax.grid(axis="y", color="#e6e6e6")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, ncol=2, loc="lower right",
              bbox_to_anchor=(1, 1))
    fig.autofmt_xdate()
    fig.savefig(CHART, bbox_inches="tight")
    plt.close(fig)


def summary(log, day):
    """Write the README section."""
    lines = [START, "## Latest forecast", ""]
    latest = log[log["date"] == f"{day:%Y-%m-%d}"]
    if len(latest):
        row = latest.iloc[0]
        lines += [f"**{day.day} {day:%B %Y}: AQI {row['forecast_aqi']:.0f} "
                  f"({row['category']})**, average PM2.5 "
                  f"{row['forecast_pm25']:.1f} µg/m³", ""]
        if row["method"].startswith("Ridge"):
            lines += [f"Biggest influence: {row['main_reason']} µg/m³.", ""]
        else:
            lines += ["Some inputs were missing, so this repeats the day "
                      "before.", ""]
    else:
        lines += [f"No forecast for {day.day} {day:%B %Y}, because the sensor "
                  "had too few readings the day before.", ""]
    done = log.dropna(subset=["actual_pm25"])
    if len(done):
        lines += [f"| Live results over {len(done)} scored "
                  f"{'day' if len(done) == 1 else 'days'} | Average error "
                  "(µg/m³) |", "|---|---|",
                  f"| Forecast | {done['error_pm25'].abs().mean():.1f} |",
                  "| Baseline: same as the day before | "
                  f"{done['baseline_error_pm25'].abs().mean():.1f} |", "",
                  f"![Forecasts and actual values]({CHART})", ""]
    else:
        lines += ["No forecast has been scored yet.", ""]
    lines += ["Every forecast is kept in [forecasts/log.csv]"
              "(forecasts/log.csv).", END]
    readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    before, rest = text.split(START)
    readme.write_text(before + "\n".join(lines) + rest.split(END)[1],
                      encoding="utf-8")


def main(now=None):
    now = now or datetime.now(timezone.utc)
    day = nepal_today(now)
    table = build(extra_day=day)
    log = (pd.read_csv(LOG) if LOG.exists()
           else pd.DataFrame(columns=LOG_COLUMNS))
    # Today is still in progress, so never score it early.
    log = score(log, table[table.index < day])
    if f"{day:%Y-%m-%d}" not in set(log["date"]):
        new = make_forecast(table, usable(build_embassy()), day, now)
        if new:
            log = pd.DataFrame([*log.to_dict("records"), new],
                               columns=LOG_COLUMNS)
    LOG.parent.mkdir(exist_ok=True)
    log.to_csv(LOG, index=False)
    table[table.index < day].round(3).to_csv("data/daily.csv")
    if log["actual_pm25"].notna().any():
        draw(log)
    summary(log, day)
    print(log.tail(3).to_string())


if __name__ == "__main__":
    main()
