# Version 2 of the model

Version 2 makes the live forecasts from 1 January 2027. It is still Ridge regression, with two changes:

1. **More training data.** US Embassy readings add 1,602 days from March 2017 to June 2026.
2. **Time of day.** New inputs describe how the night, morning, midday and last hour compared with the day's average, plus wind and temperature forecasts for each part of the day, and the time of year.

**Result:** on 306 days, the average error fell from 7.5 to 6.6 µg/m³ (12% lower). The baseline, "same as today", was off by 8.9.

## Is a linear model good enough?

Air pollution is not linear, so four non-linear models were tested with the same inputs. Each month was predicted by a model trained only on earlier days.

| Model | Dec 2025 to Nov 2026 (306 days) | 30 worst days | Dec 2026 (23 days) |
|---|---|---|---|
| Same as today | 8.9 | 19.6 | 17.3 |
| Version 1: Ridge, KIAS only | 7.5 | 16.5 | 11.5 |
| Version 1 inputs + US Embassy history | 7.0 | 15.5 | 11.1 |
| **Version 2: Ridge** | **6.6** | **13.8** | **10.5** |
| Curved Ridge (splines) | 6.8 | 14.0 | 10.9 |
| Support vector regression | 6.7 | 15.1 | 13.3 |
| Random Forest | 6.9 | 15.7 | 13.4 |
| Gradient boosting | 7.0 | 17.0 | 13.3 |

All numbers are average errors in µg/m³. The worst days are those with an average of 100 µg/m³ or more.

Ridge works well here for two reasons:

- It predicts the **change** from today, which is closer to linear than the pollution level itself.
- The curved daily and yearly patterns are already described by the inputs.

The non-linear models are close behind on the 306 days, so this does not show that pollution is linear. It shows that about 2,000 days are not enough for them to do better.

## How sure is this?

- The 95% interval for the improvement over version 1 is 0.4 to 1.6 µg/m³.
- Many combinations were tried on the same months, so the real gain may be smaller. The live forecasts are the fair test.
- The model still misses sudden changes. On 29 December 2026, PM2.5 fell from 170 to 77 and version 1 was off by 66.
- Weather for the Embassy years before 2024 is what happened (ERA5), not a forecast made the day before.

## A check against government data

Daily averages published by Nepal's Department of Environment were compared with KIAS. On 167 shared days in 2025, KIAS and the Ratnapark station had a correlation of 0.975, with averages of 32 and 30 µg/m³.

These files were not used for training. They have only daily averages, so they cannot provide the time-of-day inputs.

All numbers are in [model_v2_results.json](model_v2_results.json). Run `python scripts/evaluate_v2.py` to reproduce them.
