# Exploratory data analysis: KIAS station

Data covers 1 May 2025 to 22 December 2026. PM2.5 is the daily average at KIAS, Kathmandu. Weather is the Open-Meteo forecast made about one day ahead.

## Main findings

1. **The baseline will be hard to beat.** "Tomorrow equals today" is already off by only 8.0 µg/m³ on average, or 11.9 AQI points.
2. **Season drives the level.** The median is 84 µg/m³ in winter and 14 in the monsoon.
3. **Weather tracks the season, not the daily change.** Temperature, humidity and rain correlate strongly with tomorrow's level, but hardly at all with the change from today. Later work found that *changes* in the weather do help: see the [model comparison](model.md).
4. **The data covers only one full winter,** so results for winter are less certain.

## Data quality

| Check | Result | Decision |
|---|---|---|
| Calendar days | 601 | |
| Usable days (at least 18 hours) | 478 | Keep |
| Days with some data, but under 18 hours | 14 | Leave empty |
| Days with no data | 109 | Leave empty, never fill |
| Longest gaps | 19 Sep to 27 Nov 2025, and 25 May to 3 Jul 2026 | Treat as separate periods |
| Lone sensor spike | 358 µg/m³ at 13:45 on 13 Dec 2026 | Remove: four other stations read 59 to 73 |
| Days ready for modelling | 448 | |

![Daily PM2.5](figures/timeline.png)

## Seasons and time of day

| Season | Usable days | Mean PM2.5 | Median PM2.5 | Median AQI |
|---|---|---|---|---|
| Winter (Dec to Feb) | 107 | 85.7 | 84.3 | 171 |
| Pre-monsoon (Mar to May) | 113 | 59.9 | 49.9 | 136 |
| Post-monsoon (Oct to Nov) | 60 | 43.4 | 40.1 | 112.5 |
| Monsoon (Jun to Sep) | 198 | 17.1 | 14.0 | 60 |

![PM2.5 by hour](figures/hour_of_day.png)

## AQI

AQI here is the PM2.5 AQI, using the US EPA 2024 breakpoints. Other pollutants are not included. AQI was in the "Unhealthy" range or worse on 165 of 478 days (35%).

The categories are unbalanced: only 8 days were "Very unhealthy" and none were "Hazardous". The model will therefore predict PM2.5 and convert it to AQI, instead of predicting a category.

![AQI categories](figures/aqi_categories.png)

## Distributions

PM2.5 is skewed to the right, with many clean monsoon days and a long tail. Rain is mostly zero with a few very wet days.

![Distributions](figures/distributions.png)

## Outliers

Checked with the 1.5 × IQR rule and with z-scores above 3.

| Feature | IQR | z-score | Decision |
|---|---|---|---|
| PM2.5 | 2 | 2 | Keep: 22 and 23 April 2026 were also extreme at other stations |
| Rain | 25 | 6 | Keep: heavy monsoon rain |
| Wind speed | 14 | 4 | Keep: plausible windy days |
| Wind, west to east | 35 | 8 | Keep: plausible windy days |
| Wind, south to north | 8 | 2 | Keep: plausible windy days |
| Humidity | 0 | 1 | Keep |
| Temperature, pressure, 7-day average | 0 | 0 | None found |

## Relationships

![Level or change](figures/level_or_change.png)

![Correlations](figures/correlations.png)

**Multicollinearity (VIF).** Three PM2.5 features overlap heavily: today (8.8), yesterday (12.3) and the 7-day average (12.9). Replacing the last two with "change since yesterday" and "difference from the 7-day average" brings every VIF to 4.5 or lower. The models use those versions.

**Categorical features.**

- Season varies enough to be useful, although post-monsoon has only 58 modelling days.
- Weekday shows no clear effect once the season is removed (Kruskal-Wallis p = 0.77), so it is left out.

## Baseline error by season

| Season | Days | Average error (µg/m³) |
|---|---|---|
| Pre-monsoon | 105 | 12.3 |
| Winter | 94 | 10.8 |
| Post-monsoon | 58 | 6.0 |
| Monsoon | 191 | 4.9 |

The baseline gets the AQI category right on 78% of days.

## Limitations

- KIAS uses a low-cost sensor. High humidity can affect its readings.
- October and most of November are covered in only one year.
- The correlations describe patterns and do not prove causes.

## Reproduce

```
python scripts/build_daily.py
python scripts/eda.py
```
