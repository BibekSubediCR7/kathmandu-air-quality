"""Rank live PM2.5 stations near central Kathmandu on OpenAQ."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API = "https://api.openaq.org/v3"
CENTER = "27.707014,85.31541"  # Ratnapark, Kathmandu
RADIUS_M = 12000
PM25_ID = 2           # OpenAQ parameter ID for PM2.5 in µg/m³
YEARS = 3             # how much history to check
MIN_COVERAGE = 75     # % of hours needed for a usable day
LIVE_DAYS = 3         # must have reported within this many days
REPORT = Path("reports/stations.md")


def get(path, **params):
    """Call OpenAQ, retrying on rate limits and temporary errors."""
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    headers = {"X-API-Key": os.environ["OPENAQ_API_KEY"],
               "User-Agent": "kathmandu-air-quality/0.1"}
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=60) as response:
                time.sleep(1.1)  # stay under 60 requests a minute
                return json.load(response)["results"]
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                sys.exit("OpenAQ rejected the key. Check OPENAQ_API_KEY.")
            if error.code != 429 and error.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"OpenAQ kept failing for {path}")


def get_all(path, **params):
    """Fetch every page of results."""
    rows, page = [], 1
    while True:
        batch = get(path, limit=1000, page=page, **params)
        rows += batch
        if len(batch) < 1000:
            return rows
        page += 1


def usable_days(sensor_id, start, today):
    """Return the dates with enough hours and a believable average."""
    days = set()
    for row in get_all(f"/sensors/{sensor_id}/days",
                       date_from=start, date_to=today):
        coverage = (row.get("coverage") or {}).get("percentComplete") or 0
        value = row.get("value")
        if coverage >= MIN_COVERAGE and value is not None and 0 < value < 1000:
            days.add(date.fromisoformat(
                row["period"]["datetimeFrom"]["local"][:10]))
    return days


def main():
    if not os.environ.get("OPENAQ_API_KEY"):
        sys.exit("OPENAQ_API_KEY is missing. Add it as a GitHub secret.")
    now = datetime.now(timezone.utc)
    today = now.date()
    start = today - timedelta(days=365 * YEARS)

    locations = get_all("/locations", coordinates=CENTER, radius=RADIUS_M,
                        parameters_id=PM25_ID)
    stations, failed, offline = [], [], 0
    for loc in locations:
        last = (loc.get("datetimeLast") or {}).get("utc")
        if not last or now - datetime.fromisoformat(
                last.replace("Z", "+00:00")) > timedelta(days=LIVE_DAYS):
            offline += 1
            continue
        best = None
        for sensor in loc["sensors"]:
            if sensor["parameter"]["id"] != PM25_ID:
                continue
            try:
                days = usable_days(sensor["id"], start, today)
            except (RuntimeError, urllib.error.HTTPError) as error:
                failed.append(f"{loc['name']} ({error})")
                continue
            if days and (best is None or len(days) > len(best[1])):
                best = (sensor["id"], days)
        if best is None:
            continue
        sensor_id, days = best
        if today - max(days) > timedelta(days=LIVE_DAYS):
            offline += 1  # the station is up, but its PM2.5 is not
            continue
        span = (max(days) - min(days)).days + 1
        stations.append({
            "name": (loc.get("name") or "Unnamed").replace("|", "/"),
            "type": "Reference" if loc.get("isMonitor") else "Low-cost",
            "days": len(days),
            "complete": 100 * len(days) / span,
            "first": min(days),
            "source": (loc.get("provider") or {}).get("name", "?"),
            "location": loc["id"],
            "sensor": sensor_id,
        })

    stations.sort(key=lambda s: (s["days"], s["complete"]), reverse=True)
    lines = [
        "# Kathmandu PM2.5 stations on OpenAQ", "",
        f"Checked {today}. Found {len(locations)} stations: "
        f"{len(stations)} live with usable data, {offline} offline.", "",
        f"A usable day has at least {MIN_COVERAGE}% of its hours. "
        f"History is checked for the last {YEARS} years.", "",
        "| Rank | Station | Type | Usable days | Complete | First day "
        "| Source | Location ID | Sensor ID |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for rank, s in enumerate(stations, 1):
        lines.append(
            f"| {rank} | {s['name']} | {s['type']} | {s['days']} "
            f"| {s['complete']:.0f}% | {s['first']} | {s['source']} "
            f"| {s['location']} | {s['sensor']} |")
    if failed:
        lines += ["", "Could not check: " + "; ".join(failed)]
    report = "\n".join(lines) + "\n"
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
