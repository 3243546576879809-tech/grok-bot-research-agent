# tools

Small, single-purpose CLIs. All free, no login, no key. All output is
JSON on stdout; on failure the JSON carries `ok: false` with the source
and the reason, and the exit code is 1. Nothing is fabricated: a missing
value is reported as missing.

## hkexnews.py — HKEX filings lookup

Queries the HKEXnews official title-search servlet (the same backend
the HKEXnews advanced search page uses) and filters by stock code
locally. The legacy stock-id endpoint returns an empty body, so the
tool pulls the market-wide result set in date chunks and filters
client-side; chunks split adaptively under the servlet's 10,000-row
response cap. Rows are deduped by news id and sorted by publication
time.

```
python3 hkexnews.py 00001 --from 2026-11-28 --to 2026-12-01
python3 hkexnews.py 00001 --from 2026-11-01 --to 2026-11-30 --json
python3 hkexnews.py 00001 --from 2026-11-01 --to 2026-11-30 --title ANNUAL
```

## qquote.py — unified quote pull

One CLI for the price data the monitoring watches need, including the
day high/low backfill. Sources (all free, no key):

- Futures snapshot and daily K-line (primary): Eastmoney. CZCE codes
  must use the exchange-native format (`SR2701` → `SR701`).
- Futures snapshot (fallback, also the night-close clock): Sina.
- Futures daily K-line (fallback): 10jqka.
- Stock daily K-line: Eastmoney; Sina snapshot as fallback when the
  Eastmoney history host is unreachable (covers today only).

Two field semantics that have bitten before, and are pinned in the code:

- Eastmoney snapshot field `f60` is the **previous close**, not the
  settlement. Settlement comes from the CZCE official daily file
  (column `今结算`), with the Sina snapshot's field 10 as fallback.
- During pre-open / call-auction windows the latest K-line row carries
  indicative auction values, not a completed day. Output flags this
  with `latest_is_today`.

```
python3 qquote.py futures SR2701 [--history N]
python3 qquote.py stock 00001.HK [--history N]
python3 qquote.py stock 600000.SH
```

## weather_dual_compare.py — dual-source weather check

For each site in a JSON config, computes the 72-hour minimum
temperature from Open-Meteo (keyless) and from a second hourly-forecast
CLI, over the same clock window, and appends one JSON line to a log.
The point is failover discipline: when the primary numerical source
hits a rate limit or returns nothing, the second source must produce
the same figures under unchanged thresholds, so a swap changes the
data source, not the decision rule.

```
python3 weather_dual_compare.py --sites config/demo/weather_sites.json
QWEATHER_CLI=/path/to/hourly-cli python3 weather_dual_compare.py
```

If `QWEATHER_CLI` is unset, the second leg is skipped and the record
says so; that is not a failure of the run. Sites come from
`config/demo/weather_sites.json` (override with `--sites` or the
`WEATHER_SITES` environment variable).

## What is not here

A previous version of the weather script hard-coded a private watchlist
of locations and the path of a credential-backed weather connector, so
it is not shipped as-is; the version here is the same logic with the
site list moved to config and the second source made optional. Tools
that exist only for one specific holding (single-name judges and
replay harnesses) are not shipped either — they encode private
positions, not reusable logic.
