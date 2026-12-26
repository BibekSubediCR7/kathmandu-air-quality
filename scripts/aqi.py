"""Convert a 24-hour average PM2.5 value to the US EPA AQI (2024 breakpoints)."""
import math

BREAKPOINTS = [  # PM2.5 low, PM2.5 high, AQI low, AQI high, category
    (0.0, 9.0, 0, 50, "Good"),
    (9.1, 35.4, 51, 100, "Moderate"),
    (35.5, 55.4, 101, 150, "Unhealthy for sensitive groups"),
    (55.5, 125.4, 151, 200, "Unhealthy"),
    (125.5, 225.4, 201, 300, "Very unhealthy"),
    (225.5, 325.4, 301, 500, "Hazardous"),
]
CATEGORIES = [row[4] for row in BREAKPOINTS]


def pm25_to_aqi(pm25):
    """Return (AQI, category). Values past the table are capped at 500."""
    if pm25 is None or math.isnan(pm25) or pm25 < 0:
        raise ValueError(f"PM2.5 must be zero or more, got {pm25}")
    value = math.floor(round(pm25 * 10, 6)) / 10  # EPA truncates to 0.1
    for low, high, aqi_low, aqi_high, category in BREAKPOINTS:
        if value <= high:
            aqi = (aqi_high - aqi_low) / (high - low) * (value - low) + aqi_low
            return math.floor(aqi + 0.5), category
    return 500, "Hazardous"
