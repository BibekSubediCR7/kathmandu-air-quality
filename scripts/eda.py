"""Draw the EDA figures used in reports/eda.md."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from aqi import BREAKPOINTS, CATEGORIES
from build_daily import SEASONS, build, load_hourly

OUT = Path("reports/figures")
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
LABELS = {
    "pm25": "PM2.5 today", "pm25_yesterday": "PM2.5 yesterday",
    "pm25_7day": "PM2.5, 7-day average", "temp_tomorrow": "Temperature",
    "humidity_tomorrow": "Humidity", "rain_tomorrow": "Rain",
    "pressure_tomorrow": "Air pressure", "wind_tomorrow": "Wind speed",
    "wind_u_tomorrow": "Wind, west to east",
    "wind_v_tomorrow": "Wind, south to north", "target_pm25": "PM2.5 tomorrow",
}
UNITS = {"temp_tomorrow": "°C", "humidity_tomorrow": "%", "rain_tomorrow": "mm",
         "pressure_tomorrow": "hPa", "wind_tomorrow": "m/s",
         "wind_u_tomorrow": "m/s", "wind_v_tomorrow": "m/s"}
plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titlesize": 11, "figure.dpi": 150, "savefig.bbox": "tight"})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def timeline(daily):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for _, high, _, aqi, _ in BREAKPOINTS[:4]:
        ax.axhline(high, color=MUTED, lw=0.8, ls=(0, (4, 3)))
        ax.text(1.005, high, f"AQI {aqi}", color=MUTED, fontsize=9,
                va="center", transform=ax.get_yaxis_transform())
    ax.plot(daily.index, daily["pm25"], color=BLUE, lw=1.6)
    for middle in ("2025-10-24", "2026-06-14"):
        ax.text(np.datetime64(middle), 165, "no data", color=MUTED, ha="center")
    ax.set(ylim=(0, 185), ylabel="Daily average PM2.5 (µg/m³)",
           title="PM2.5 is far higher in winter and spring than in the monsoon")
    ax.grid(False)
    save(fig, "timeline")


def hour_of_day(hourly):
    season = hourly.index.month.map(SEASONS)
    table = hourly.groupby([hourly.index.hour, season]).mean().unstack()
    colors = {"Winter": BLUE, "Pre-monsoon": ORANGE,
              "Post-monsoon": AQUA, "Monsoon": YELLOW}
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for name, color in colors.items():
        ax.plot(table.index, table[name], color=color, lw=2, label=name)
        ax.text(23.3, table[name].iloc[-1], name, va="center", color=INK)
    ax.set(xlim=(0, 23), xticks=range(0, 24, 3), ylim=(0, None),
           xlabel="Hour of day (Nepal time)", ylabel="Average PM2.5 (µg/m³)",
           title="Pollution peaks in the morning and evening, and dips after noon")
    ax.legend(frameon=False, ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, -0.17))
    save(fig, "hour_of_day")


def distributions(data, features):
    fig, axes = plt.subplots(3, 4, figsize=(11, 7.4))
    for ax, name in zip(axes.flat, [*features, "target_pm25"]):
        ax.hist(data[name], bins=25, color=BLUE, edgecolor="white", lw=0.8)
        ax.set_title(LABELS[name], fontsize=10)
        ax.set_xlabel(UNITS.get(name, "µg/m³"), fontsize=9)
        ax.grid(axis="x", visible=False)
    for ax in axes.flat[len(features) + 1:]:
        ax.set_visible(False)
    fig.suptitle("Distribution of every feature (number of days)", x=0.01,
                 ha="left", fontsize=12)
    fig.tight_layout()
    save(fig, "distributions")


def correlations(data, features):
    names = [*features, "target_pm25"]
    table = data[names].corr(method="spearman")
    cmap = LinearSegmentedColormap.from_list(
        "blue_red", ["#1757ac", "#84b9f3", "#efefef", "#f3a3a3", "#c22f30"])
    fig, ax = plt.subplots(figsize=(9, 7.6))
    image = ax.imshow(table, cmap=cmap, vmin=-1, vmax=1)
    for (row, column), value in np.ndenumerate(table.to_numpy()):
        ax.text(column, row, f"{value:.2f}", ha="center", va="center",
                fontsize=8, color="white" if abs(value) > 0.75 else INK)
    labels = [LABELS[name] for name in names]
    ax.set_xticks(range(len(names)), labels, rotation=40, ha="right")
    ax.set_yticks(range(len(names)), labels)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    ax.set_title("Spearman correlation between all features")
    fig.colorbar(image, shrink=0.7).outline.set_visible(False)
    save(fig, "correlations")


def level_or_change(data, features):
    change = data["target_pm25"] - data["pm25"]
    level = data[features].corrwith(data["target_pm25"], method="spearman")
    move = data[features].corrwith(change, method="spearman")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True, sharex=True)
    titles = ("Link with tomorrow's level", "Link with the change from today")
    for ax, values, title in zip(axes, (level, move), titles):
        ax.barh([LABELS[f] for f in features], values, color=BLUE, height=0.6)
        ax.axvline(0, color=MUTED, lw=1)
        for y, value in enumerate(values):
            ax.text(value + (0.03 if value >= 0 else -0.03), y, f"{value:.2f}",
                    va="center", ha="left" if value >= 0 else "right",
                    fontsize=9)
        ax.set(xlim=(-1.1, 1.15), title=title, xlabel="Spearman correlation")
        ax.grid(axis="y", visible=False)
    axes[0].invert_yaxis()
    fig.tight_layout()
    save(fig, "level_or_change")


def aqi_categories(daily):
    counts = daily["aqi_category"].value_counts().reindex(CATEGORIES,
                                                          fill_value=0)
    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    ax.barh(counts.index, counts, color=BLUE, height=0.6)
    for y, value in enumerate(counts):
        ax.text(value + 2, y, f"{value} ({value / counts.sum():.0%})",
                va="center")
    ax.invert_yaxis()
    ax.set(xlabel="Days", xlim=(0, counts.max() * 1.15),
           title="Days in each AQI category")
    ax.grid(axis="y", visible=False)
    save(fig, "aqi_categories")


def main():
    hourly, _ = load_hourly()
    daily = build()
    features = [name for name in LABELS if name != "target_pm25"]
    data = daily.dropna(subset=[*features, "target_pm25"])
    timeline(daily)
    hour_of_day(hourly)
    distributions(data, features)
    correlations(data, features)
    level_or_change(data, features)
    aqi_categories(daily)


if __name__ == "__main__":
    main()
