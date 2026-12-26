# Kathmandu Air Quality

Forecasting tomorrow's average PM2.5 and its AQI in Kathmandu, and checking every forecast against real sensor readings.

**Status:** data collected and explored. No model has been trained yet. Read the [exploratory analysis](reports/eda.md).

![Daily PM2.5 at KIAS](reports/figures/timeline.png)

## Plan

1. Rank the live PM2.5 stations near central Kathmandu.
2. Download past readings and explore them.
3. Compare Ridge regression, Random Forest and gradient boosting with a simple baseline: tomorrow will be the same as today.
4. Publish a forecast every day, along with the error of earlier ones.

## Data

| Source | Used for |
|---|---|
| [OpenAQ](https://openaq.org): Kathmandu Institute of Applied Sciences (KIAS), AirGradient sensor (CC BY 4.0) | Live readings, main station |
| [OpenAQ](https://openaq.org): Golfutar, Ranibari, Gaushala and Teku, Green Decision Labs | Comparison and backup |
| [Open-Meteo](https://open-meteo.com) (CC BY 4.0) | Day-ahead weather forecasts |
| [OpenAQ](https://openaq.org): US Embassy Kathmandu | Past seasons (ends June 2026) |

KIAS was chosen from 37 live stations because it has the most usable days. See the [station ranking](reports/stations.md).

## Limitations

- KIAS uses a low-cost sensor, which can be less accurate than a government monitor, especially in humid weather.
- On the days they share, it reads higher than the US Embassy monitor. The two sites are about 8 km apart, so location may explain part of this.
- Every station has missing days. Gaps are left as gaps and never filled with invented values.
- One station describes its own neighbourhood, not the whole valley.

## Automation

Data updates and forecasts are committed automatically by GitHub Actions.
