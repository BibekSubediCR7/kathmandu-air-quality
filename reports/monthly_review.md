# Monthly model review

Each month is predicted by models trained on all the data before it. The newest month is added at every review.

**Decision:** Keep Ridge: it has the lowest error over all months.

## All months: December 2025 to November 2026 (306 days)

| Model | PM2.5 error (µg/m³) | AQI error (points) | Correct AQI category |
|---|---|---|---|
| Same as today | 8.9 | 11.7 | 80% |
| Ridge | 6.6 | 8.8 | 84% |
| Random Forest | 6.9 | 8.9 | 85% |
| Gradient boosting | 7.0 | 9.2 | 83% |

## Latest 3 months (87 days)

| Model | PM2.5 error (µg/m³) | AQI error (points) | Correct AQI category |
|---|---|---|---|
| Same as today | 5.6 | 11.1 | 83% |
| Ridge | 4.5 | 9.1 | 84% |
| Random Forest | 4.2 | 8.4 | 83% |
| Gradient boosting | 4.6 | 9.4 | 85% |

The decision uses all months. The latest months are shown to spot a model that is getting worse. Ridge and its inputs were chosen using some of these months, which may favour it slightly in the first table.
