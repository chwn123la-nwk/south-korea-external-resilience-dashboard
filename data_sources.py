"""Five South Korea indicators from the public World Bank Indicators API.

Run ``python data_sources.py --save`` to update data/snapshot.json and the
blank independent-verification worksheet. No credentials are needed.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "https://api.worldbank.org/v2/country/KOR/indicator"
DATA_DIR = Path(__file__).resolve().parent / "data"
SNAPSHOT = DATA_DIR / "snapshot.json"
VERIFY = DATA_DIR / "verification.csv"
START_YEAR = 2000
TIMEOUT = 30

SERIES = {
    "fx": dict(title="Official exchange rate", code="PA.NUS.FCRF", units="KRW per USD", frequency="Annual", detail="Annual period-average official exchange rate, expressed in Korean won per US dollar (LCU per US$). An increase means won depreciation; a decrease means won appreciation. It is NOT a daily spot rate."),
    "gdp": dict(title="Real GDP growth", code="NY.GDP.MKTP.KD.ZG", units="% per year", frequency="Annual", detail="Real GDP annual percentage growth, as published by the World Bank; no additional growth-rate calculation."),
    "cpi": dict(title="CPI inflation", code="FP.CPI.TOTL.ZG", units="% per year", frequency="Annual", detail="Consumer price inflation, annual percentage change, as published by the World Bank; no additional inflation calculation."),
    "current_account": dict(title="Current account balance", code="BN.CAB.XOKA.GD.ZS", units="% of GDP", frequency="Annual", detail="Current account balance as a share of GDP. Positive values indicate a surplus and negative values a deficit."),
    "reserves": dict(title="Total reserves including gold", code="FI.RES.TOTL.CD", units="USD billions", frequency="Annual", detail="Total reserves INCLUDING gold, originally published in current US dollars. Divide by 1,000,000,000 to display USD billions; this is not the foreign-exchange-only reserve series."),
}

for _spec in SERIES.values():
    _spec["source"] = "World Bank, World Development Indicators"
    _spec["url"] = f"https://data.worldbank.org/indicator/{_spec['code']}?locations=KR"


def download_worldbank(session: requests.Session, code: str):
    """Return non-null annual observations from the official public JSON API."""
    url = f"{BASE}/{code}"
    params = {"format": "json", "per_page": 1000, "date": f"{START_YEAR}:{datetime.now(timezone.utc).year}"}
    response = session.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[0], dict) or not isinstance(payload[1], list):
        raise ValueError(f"{code}: unexpected World Bank API response")
    if int(payload[0].get("pages", 1)) != 1:
        raise ValueError(f"{code}: unexpected pagination; increase per_page")
    rows = []
    for item in payload[1]:
        if item.get("value") is None:
            continue
        if item.get("indicator", {}).get("id") != code or item.get("countryiso3code") != "KOR":
            raise ValueError(f"{code}: unexpected country or indicator")
        year = str(item.get("date", ""))
        if len(year) != 4 or not year.isdigit():
            raise ValueError(f"{code}: unexpected observation period: {year}")
        rows.append({"date": year, "value": float(item["value"])})
    return sorted(rows, key=lambda item: item["date"])


def validate_rows(key: str, rows: list[dict]):
    if len(rows) < 5:
        raise ValueError(f"{key}: fewer than five observations")
    periods = [r["date"] for r in rows]
    if periods != sorted(set(periods)):
        raise ValueError(f"{key}: duplicate or unsorted periods")
    if any(not math.isfinite(r["value"]) for r in rows):
        raise ValueError(f"{key}: nonfinite value")
    if key in ("fx", "reserves") and any(r["value"] <= 0 for r in rows):
        raise ValueError(f"{key}: nonpositive currency or reserve value")
    if datetime.now(timezone.utc).year - int(rows[-1]["date"]) > 5:
        raise ValueError(f"{key}: latest reported World Bank year is unusually old")


def retrieve_all():
    """A successful timestamp is created only after all five series validate."""
    result = {}
    with requests.Session() as session:
        for key, spec in SERIES.items():
            print(f"Downloading {key}: World Bank {spec['code']}", flush=True)
            rows = download_worldbank(session, spec["code"])
            if key == "reserves":
                for row in rows:
                    row["value"] /= 1_000_000_000
            validate_rows(key, rows)
            result[key] = {
                **spec,
                "observations": rows,
                "latest_observation_date": rows[-1]["date"],
                "latest_value": rows[-1]["value"],
            }
            print(f"  latest year: {rows[-1]['date']}", flush=True)
    return {
        "last_successful_refresh_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "series": result,
    }


def write_atomic(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def save_snapshot(data: dict):
    """Save successful observations and a blank comparison worksheet."""
    if set(data.get("series", {})) != set(SERIES):
        raise ValueError("Cannot save an incomplete five-indicator dataset")
    write_atomic(SNAPSHOT, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    columns = ["Indicator", "Code", "Observation year", "Dashboard value", "Units", "Original source value", "Match?", "Checked on", "Source URL", "Notes"]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for key in SERIES:
        s = data["series"][key]
        writer.writerow([s["title"], s["code"], s["latest_observation_date"], s["latest_value"], s["units"], "", "", "", s["url"], ""])
    write_atomic(VERIFY, buffer.getvalue())


def load_snapshot():
    if not SNAPSHOT.exists():
        return None
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    if set(data.get("series", {})) != set(SERIES):
        raise ValueError("Old or incomplete data snapshot. Run a fresh World Bank refresh.")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    dataset = retrieve_all()
    if args.save:
        save_snapshot(dataset)
    print(json.dumps({"result": "SUCCESS", "last_successful_refresh_utc": dataset["last_successful_refresh_utc"], "latest_observations": {key: series["latest_observation_date"] for key, series in dataset["series"].items()}}, indent=2))
