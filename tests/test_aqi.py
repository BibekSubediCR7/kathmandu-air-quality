import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from aqi import pm25_to_aqi


@pytest.mark.parametrize("pm25, aqi, category", [
    (0, 0, "Good"),
    (9.0, 50, "Good"),
    (9.09, 50, "Good"),          # truncated, not rounded
    (9.1, 51, "Moderate"),
    (35.4, 100, "Moderate"),
    (55.4, 150, "Unhealthy for sensitive groups"),
    (60, 154, "Unhealthy"),
    (125.4, 200, "Unhealthy"),
    (225.4, 300, "Very unhealthy"),
    (400, 500, "Hazardous"),
])
def test_known_values(pm25, aqi, category):
    assert pm25_to_aqi(pm25) == (aqi, category)


def test_rejects_bad_values():
    for bad in (-1, float("nan"), None):
        with pytest.raises(ValueError):
            pm25_to_aqi(bad)
