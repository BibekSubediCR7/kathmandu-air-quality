"""Download hourly PM2.5 history from OpenAQ's public archive (no key needed)."""
import csv
import gzip
import io
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BUCKET = "https://openaq-data-archive.s3.amazonaws.com/"
XML_NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
STATIONS = {
    "teku": 6093551,        # low-cost AirGradient sensor, live
    "us_embassy": 3459,     # US Embassy monitor, history only
}
OUT = Path("data/hourly")


def fetch(url):
    """Download a URL, retrying temporary failures."""
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code < 500 and error.code != 429:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(2 ** attempt)
    raise RuntimeError(f"Could not download {url}")


def list_keys(location_id):
    """List every daily file for a station."""
    params = {"list-type": 2,
              "prefix": f"records/csv.gz/locationid={location_id}/"}
    keys = []
    while True:
        root = ET.fromstring(fetch(BUCKET + "?" + urllib.parse.urlencode(params)))
        keys += [node.text for node in root.iter(f"{XML_NS}Key")]
        token = root.findtext(f"{XML_NS}NextContinuationToken")
        if not token:
            return keys
        params["continuation-token"] = token


def read_pm25(key):
    """Return the PM2.5 rows in one daily file."""
    text = gzip.decompress(fetch(BUCKET + urllib.parse.quote(key))).decode()
    return [(row["datetime"], row["sensors_id"], row["units"], row["value"])
            for row in csv.DictReader(io.StringIO(text))
            if row["parameter"] == "pm25"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, location_id in STATIONS.items():
        keys = list_keys(location_id)
        with ThreadPoolExecutor(16) as pool:
            rows = {row for rows in pool.map(read_pm25, keys) for row in rows}
        if not rows:
            sys.exit(f"No PM2.5 rows found for {name}")
        rows = sorted(rows)
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["datetime", "sensor_id", "units", "pm25"])
            writer.writerows(rows)
        print(f"{name}: {len(keys)} daily files, {len(rows)} readings, "
              f"{rows[0][0]} to {rows[-1][0]}")


if __name__ == "__main__":
    main()
