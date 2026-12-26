# Kathmandu Air Quality

Forecasting tomorrow's average PM2.5 in Kathmandu, and checking every forecast against real sensor readings.

**Status:** collecting data. No model has been trained yet.

## Plan

1. Rank the live PM2.5 stations near central Kathmandu.
2. Download past readings and explore them.
3. Compare Ridge regression, Random Forest and gradient boosting with a simple baseline: tomorrow will be the same as today.
4. Publish a forecast every day, along with the error of earlier ones.

## Data

| Source | Used for |
|---|---|
| [OpenAQ](https://openaq.org): Teku Ward 12, Green Decision Labs (CC BY 4.0) | Live readings |
| [OpenAQ](https://openaq.org): US Embassy Kathmandu | Past seasons |

## Limitations

- The Teku station is a low-cost sensor, which can be less accurate than a government monitor, especially in humid weather.
- Both stations have missing days. Gaps are left as gaps and never filled with invented values.
- One station describes its own neighbourhood, not the whole valley.

## Automation

Data updates and forecasts are committed automatically by GitHub Actions.
