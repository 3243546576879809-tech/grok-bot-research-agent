#!/usr/bin/env python3
"""Dual-source weather comparison: Open-Meteo vs a second hourly source.

For each site listed in a JSON config file, compute each source's 72h
minimum temperature over the same clock window (current hour floor ..
+72h) and append one JSON line to a comparison log. The pattern is a
failover check: when the primary numerical source hits a rate limit or
returns nothing, the second source must be able to produce the same
three figures (72h minimum temperature, 72h cumulative precipitation,
7-day minimum temperature) under unchanged thresholds, so a swap
changes the data source, not the decision rule.

Primary source: Open-Meteo (keyless, no registration).
Second source: any hourly-forecast CLI that prints JSON with an
"hourly" array of {"fxTime", "temp"} objects, pointed to by the
QWEATHER_CLI environment variable. If it is unset, the second leg is
skipped and the record notes that it was not configured.

Usage:
    weather_dual_compare.py [log-path] [--sites config/demo/weather_sites.json]
Exit 0 on success (line appended), 1 if the primary source failed (a
line with an "error" field is still appended for the record).
"""

import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

QWEATHER = os.environ.get("QWEATHER_CLI", "")
DEFAULT_LOG = "./logs/weather_dual_compare.jsonl"
CST = timezone(timedelta(hours=8))


def load_sites(path):
    """Site list: [{"name": str, "lat": float, "lon": float}, ...]."""
    with open(path, encoding="utf-8") as f:
        sites = json.load(f)
    return [(s["name"], float(s["lat"]), float(s["lon"])) for s in sites]


SITES = load_sites(os.environ.get(
    "WEATHER_SITES", "config/demo/weather_sites.json"))


def om_min72():
    lats = ",".join(str(s[1]) for s in SITES)
    lons = ",".join(str(s[2]) for s in SITES)
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lons}"
        "&hourly=temperature_2m,precipitation,precipitation_probability"
        "&forecast_days=7&timezone=Asia%2FShanghai"
    )
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    now = datetime.now(CST).replace(minute=0, second=0, microsecond=0)
    out = {}
    for site, loc in zip(SITES, data):
        times = loc["hourly"]["time"]
        temps = loc["hourly"]["temperature_2m"]
        vals = [
            t
            for ts, t in zip(times, temps)
            if now <= datetime.fromisoformat(ts).replace(tzinfo=CST) < now + timedelta(hours=72)
        ]
        out[site[0]] = min(vals) if vals else None
    return out


def qw_min72():
    if not QWEATHER:
        raise RuntimeError("second source not configured "
                           "(set QWEATHER_CLI to an hourly-forecast CLI)")
    now = datetime.now(CST).replace(minute=0, second=0, microsecond=0)
    out = {}
    for name, lat, lon in SITES:
        proc = subprocess.run(
            ["python3", QWEATHER, "hourly168", f"{lat},{lon}"],
            capture_output=True, text=True, timeout=60,
        )
        d = json.loads(proc.stdout)
        if d.get("code") != "200":
            raise RuntimeError(f"qweather {name}: code {d.get('code')}")
        vals = [
            float(h["temp"])
            for h in d["hourly"]
            if now <= datetime.fromisoformat(h["fxTime"]) < now + timedelta(hours=72)
        ]
        out[name] = min(vals) if vals else None
    return out


def main():
    global SITES
    argv = sys.argv[1:]
    positional = []
    i = 0
    while i < len(argv):
        if argv[i] == "--sites" and i + 1 < len(argv):
            SITES = load_sites(argv[i + 1])
            i += 2
        else:
            positional.append(argv[i])
            i += 1
    log_path = positional[0] if positional else DEFAULT_LOG
    rec = {"ts": datetime.now(CST).isoformat(timespec="minutes")}
    ok = True
    try:
        om = om_min72()
        rec["openmeteo"] = om
    except Exception as e:  # noqa: BLE001 - record and continue
        rec["openmeteo_error"] = str(e)
        ok = False
    try:
        qw = qw_min72()
        rec["second_source"] = qw
    except Exception as e:  # noqa: BLE001
        rec["second_source_error"] = str(e)
        if QWEATHER:
            ok = False  # configured source failed: record it
        # unconfigured second source is not a failure of this run
    if "openmeteo" in rec and "second_source" in rec:
        diffs = {
            name: round(rec["second_source"][name] - rec["openmeteo"][name], 2)
            for name, _, _ in SITES
            if rec["openmeteo"][name] is not None and rec["second_source"][name] is not None
        }
        rec["diff_second_minus_openmeteo"] = diffs
        if diffs:
            rec["max_abs_diff"] = max(abs(v) for v in diffs.values())
            rec["mean_diff"] = round(sum(diffs.values()) / len(diffs), 2)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
