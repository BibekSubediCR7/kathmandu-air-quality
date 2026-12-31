# Kathmandu Air Quality

Forecasting tomorrow's average PM2.5 and its AQI in Kathmandu, and checking every forecast against real sensor readings.

**[Open the live dashboard](https://bibeksubedicr7.github.io/kathmandu-air-quality/)**

<!-- forecast:start -->
## Latest forecast

**31 December 2026: AQI 154 (Unhealthy)**, average PM2.5 60.2 µg/m³

Biggest influence: Gap from 7-day average (+10.9) µg/m³.

| Live results over 5 scored days | Average error (µg/m³) |
|---|---|
| Forecast | 24.8 |
| Baseline: same as the day before | 34.6 |

![Forecasts and actual values](reports/figures/forecast_vs_actual.png)

Every forecast is kept in [forecasts/log.csv](forecasts/log.csv).
<!-- forecast:end -->

## How it works

Shortly after midnight in Nepal, GitHub Actions:

1. downloads the newest sensor readings and weather forecast
2. scores the earlier forecasts against what really happened
3. retrains the model and forecasts the average PM2.5 for the day that has just begun, using only readings up to midnight
4. converts it to AQI and updates this page

On the 3rd of each month it also compares Ridge with the other models on all past months, including the newest one, to check that Ridge is still the right choice. See the [monthly review](reports/monthly_review.md).

## Results

The model is Ridge regression. It was tested on 306 days, each predicted using only earlier data.

| | Average error (µg/m³) |
|---|---|
| Same as the day before | 8.9 |
| Version 1 (live 26 to 31 December 2026) | 7.5 |
| **Version 2 (live from 1 January 2027)** | **6.6** |

Four non-linear models were also tested, and none did better.

- [Version 2: what changed and why](reports/model_v2.md)
- [Version 1: first model comparison](reports/model.md)
- [Exploratory analysis](reports/eda.md)
- [Station ranking](reports/stations.md)

![Daily PM2.5 at KIAS](reports/figures/timeline.png)

## Data

| Source | Used for |
|---|---|
| [OpenAQ](https://openaq.org): Kathmandu Institute of Applied Sciences (KIAS), AirGradient sensor (CC BY 4.0) | Live readings, main station |
| [OpenAQ](https://openaq.org): Golfutar, Ranibari, Gaushala and Teku, Green Decision Labs | Comparison and backup |
| [Open-Meteo](https://open-meteo.com) (CC BY 4.0) | Day-ahead weather forecasts |
| [OpenAQ](https://openaq.org): US Embassy Kathmandu | Training data from 2017 to June 2026 |
| [Department of Environment, Nepal](https://doenv.gov.np) | Checking KIAS against government stations |

KIAS was chosen from 37 live stations because it has the most usable days.

## Limitations

- AQI here covers PM2.5 only, using the US EPA 2024 breakpoints.
- KIAS uses a low-cost sensor, which can be less accurate than a government monitor, especially in humid weather.
- KIAS closely follows the government's Ratnapark station (correlation 0.975 on 167 days in 2025). It reads higher than the US Embassy monitor, about 8 km away.
- Every station has missing days. Gaps are left as gaps and never filled with invented values.
- One station describes its own neighbourhood, not the whole valley.

## Run it yourself

```
pip install -r requirements.txt
python -m pytest
python scripts/evaluate_v2.py
```

Fetching live readings needs a free OpenAQ key in the `OPENAQ_API_KEY` environment variable. Data updates and forecasts are committed automatically.

## Licence

The code is under the [MIT licence](LICENSE). The data keeps the licences of its sources.
