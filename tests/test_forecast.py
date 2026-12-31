import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import forecast
from build_daily import build, build_embassy
from model import usable
from monthly_review import review
from update_data import merge

NOW = datetime(2026, 12, 20, 20, 30, tzinfo=timezone.utc)  # 21 Dec in Nepal
DAY = pd.Timestamp("2026-12-21")
EMBASSY = usable(build_embassy())


def test_nepal_date():
    assert forecast.nepal_today(NOW) == DAY


def test_future_readings_do_not_change_the_forecast():
    table = build(extra_day=DAY)
    known = forecast.make_forecast(table, EMBASSY, DAY, NOW)
    changed = table.copy()
    changed.loc[changed.index >= DAY, :] = np.nan
    changed.loc[DAY - pd.Timedelta(days=1), "target_pm25"] = 9999
    assert forecast.make_forecast(changed, EMBASSY, DAY, NOW) == known
    assert known["method"] == forecast.MODEL_NAME


def test_missing_inputs():
    table = build(extra_day=DAY)
    before = DAY - pd.Timedelta(days=1)
    table.loc[before, "rain_tomorrow"] = np.nan
    assert forecast.make_forecast(table, EMBASSY, DAY, NOW)["method"] == "Same as today"
    table.loc[before, "pm25"] = np.nan
    assert forecast.make_forecast(table, EMBASSY, DAY, NOW) is None


def test_merge_updates_without_duplicates(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("time,v\n1,a\n2,b\n")
    assert merge(path, ["time", "v"], [("2", "new"), ("3", "c")]) == 1
    assert path.read_text().split() == ["time,v", "1,a", "2,new", "3,c"]


def test_monthly_review_ignores_the_current_month():
    data = usable(build())
    today = pd.Timestamp("2026-12-03")
    report = review(data, EMBASSY, today)
    changed = data.copy()
    changed.loc[changed.index >= "2026-11-30", "target_pm25"] = 9999
    assert review(changed, EMBASSY, today) == report
    assert "December 2025 to November 2026" in report
