# Monthly model review

Each month is predicted by models trained on all the data before it. The newest month is added at every review.

**Decision:** Keep Ridge: it has the lowest error over all months.

## All months: December 2025 to November 2026 (306 days)

| Model | PM2.5 error (µg/m³) | AQI error (points) | Correct AQI category |
|---|---|---|---|
| Same as today | 8.9 | 11.7 | 80% |
| Ridge | 7.5 | 10.1 | 82% |
| Random Forest | 7.7 | 9.9 | 81% |
| Gradient boosting | 7.8 | 10.1 | 81% |

## Latest 3 months (87 days)

| Model | PM2.5 error (µg/m³) | AQI error (points) | Correct AQI category |
|---|---|---|---|
| Same as today | 5.6 | 11.1 | 83% |
| Ridge | 4.8 | 9.9 | 80% |
| Random Forest | 4.3 | 9.0 | 80% |
| Gradient boosting | 4.4 | 9.1 | 82% |

The decision uses all months. The latest months are shown to spot a model that is getting worse. Ridge and its inputs were chosen using December 2025 to August 2026, which may favour it slightly in the first table.
