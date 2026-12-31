# Model comparison (version 1)

This is the first model. See [version 2](model_v2.md) for the one running now.

The model predicts the next day's average PM2.5 at KIAS, which is then converted to AQI.

**Result:** Ridge regression was chosen. In the final test it was off by 5.2 µg/m³ on average, against 6.5 for "same as today", which is 20% lower.

## How it was tested

- Models predict the change from today's PM2.5, not the level.
- Each month was predicted by a model trained only on earlier days.
- Features and the model were chosen on December 2025 to August 2026 (219 days).
- September to December 2026 (102 days) was held back and tested once. The earlier exploratory analysis did cover these months, so they were not completely unseen.
- Weather inputs are forecasts made a day ahead, as they would be in real use.

## Results

Average error (MAE) in µg/m³. Lower is better.

| Model | Development | Final test | Training error |
|---|---|---|---|
| Same as today (baseline) | 10.2 | 6.5 | |
| **Ridge** | **8.6** | 5.2 | 6.5 |
| Random Forest | 9.1 | 5.0 | 5.5 |
| Gradient boosting | 9.1 | 4.9 | 5.7 |

Ridge was picked because it was best in development. The tree models did slightly better in the final test, but switching after seeing that result would make the test unfair. Ridge is also the easiest to explain.

| Final test | AQI error (points) | Correct AQI category |
|---|---|---|
| Same as today | 10.7 | 85% |
| Ridge | 9.2 | 83% |

Ridge is closer on the number, but slightly worse at naming the category.

The 95% interval for Ridge's improvement in the final test is 0.1 to 2.5 µg/m³, so the gain is probably real, but its size is uncertain.

| Season (final test) | Days | Ridge | Same as today |
|---|---|---|---|
| Monsoon (September) | 29 | 3.8 | 4.9 |
| Post-monsoon | 58 | 5.2 | 6.0 |
| Winter (December) | 15 | 7.8 | 11.8 |

## What helps

| Ridge inputs | Development error |
|---|---|
| PM2.5 history only | 10.1 |
| + evening pollution | 9.1 |
| + weather changes | 8.6 |

If the evening is dirtier than the day as a whole, tomorrow tends to be worse. Changes in temperature and humidity also matter. The exploratory analysis found that the weather level says little about tomorrow's change. How much the weather is about to change is more useful.

## Checks

| Check | Result |
|---|---|
| Multicollinearity (VIF) | 2.2 or lower for 10 of 12 features. The two evening features overlap (8.0 and 8.4), so their effects should be read together. Ridge copes with this. |
| Overfitting | Training error is lower than development error for all models, and the gap is largest for the tree models. |
| Residual average | 0 |
| Residual autocorrelation | Little (Durbin-Watson 1.90) |
| Residual size | Grows with pollution (rank correlation 0.39), so forecasts are less certain on dirty days. |
| Residual shape | Skewed (1.10): sudden pollution jumps are underestimated. |

## Limitations

- There is only one full winter of data.
- Sudden events such as fires cannot be seen in advance.
- KIAS is a low-cost sensor and represents one location.

All numbers are in [model_results.json](model_results.json). Run `python scripts/evaluate.py` to reproduce them.
