#!/usr/bin/env python3
"""Unified quote pull (T-2, tech-support zone).

One CLI for the price data the monitoring watches need, including the
day high/low backfill that fixes the earlier price-fetch gap.

Sources (all free, no key, no login):
  - Futures snapshot and daily K-line (primary): Eastmoney. CZCE codes
    must use the exchange-native format: SR2701 -> SR701 (secid
    115.SR701). Snapshot push2.eastmoney.com/api/qt/stock/get carries
    f60, the previous close (昨收 — not the settlement). K-line
    push2his needs the ut
    parameter and a Referer header. Verified 2026-11-30 for SR701:
    555 daily bars from the 2026-01-19 listing, MA60 identical to the
    10jqka computation.
  - Futures snapshot (fallback, also the night-close clock): Sina
    hq.sinajs.cn, code nf_<CODE>, Referer header required.
  - Futures daily K-line (fallback): 10jqka
    d.10jqka.com.cn/v2/line/qh_<CODE>/01/last.js (JSONP, latest 140
    daily rows). Note its deep history is a continuous splice; only
    recent rows are the named contract.
  - Stock daily K-line: Eastmoney push2his.eastmoney.com, secid mapping
    .SH -> 1, .SZ -> 0, .HK -> 116. Verified 2026-11-30 for A-share (.SH) and H-share (.HK)
    daily K-lines.

Notes:
  - Querying Eastmoney with the four-digit code SR2701 returns
    rc:100 data:null, because the code does not exist in that form.
    Always map CZCE codes first (see czce_em_code).
  - Eastmoney snapshot field f60 is the PREVIOUS CLOSE (昨收）, not
    the settlement. Do not call it a settlement: on 2026-11-27 the
    close was 5,217 and the settlement 5,205, and f60 reported 5,217.
  - Settlement comes from the CZCE daily file (see czce_daily):
    the official FutureDataDaily.txt, column 今结算. Fallback is the
    Sina snapshot's field [10] (昨结算）, verified against the CZCE
    file for 2026-11-27 (5,205 on both).
  - Sina's own daily K-line service stopped updating in 2024-07 and
    was dropped; see qquote-README.md.

Usage:
  qquote.py futures SR2701 [--history N]   # snapshot + MA60 + optional rows
  qquote.py stock 00001.HK [--history N]   # latest daily rows + day H/L
  qquote.py stock 600000.SH
Output is JSON on stdout. On a source failure the JSON carries
ok:false with the source and the reason, and the exit code is 1.
Nothing is fabricated: a missing value is reported as missing.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Safari/537.36"}
SINA_REFERER = "https://finance.sina.com.cn"


def fetch(url, headers=None, timeout=15, tries=5):
    # Eastmoney's history host drops connections intermittently, so
    # retry with backoff instead of failing on the first drop.
    last_err = None
    for attempt in range(tries):
        req = urllib.request.Request(url, headers=headers or UA)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            time.sleep(2 ** attempt)
    raise last_err


def fail(source, reason):
    print(json.dumps({"ok": False, "source": source, "error": str(reason)},
                     ensure_ascii=False))
    sys.exit(1)


def parse_args(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    code = argv[2] if len(argv) > 2 else ""
    history = 0
    if "--history" in argv:
        try:
            history = int(argv[argv.index("--history") + 1])
        except (ValueError, IndexError):
            history = 0
    settle_date = ""
    if "--settle-date" in argv:
        try:
            settle_date = argv[argv.index("--settle-date") + 1]
        except IndexError:
            settle_date = ""
    return cmd, code, history, settle_date


# ---------------------------------------------------------------- futures
EM_UT = "fa5fd1943c7b386f172d6893dbfba10b"
EM_REFERER = "https://quote.eastmoney.com/"


def czce_em_code(code):
    """Map a four-digit CZCE code (SR2701) to the exchange-native
    three-digit form Eastmoney uses (SR701). Non-matching codes are
    returned unchanged."""
    m = re.fullmatch(r"([A-Za-z]+)(\d)(\d)(\d{2})", code)
    if not m:
        return code
    return f"{m.group(1)}{m.group(3)}{m.group(4)}"


def em_futures_snapshot(code):
    """Eastmoney snapshot for a CZCE contract. Returns None on failure
    so the caller can fall back to Sina; the push2 host drops
    connections intermittently."""
    secid = "115." + czce_em_code(code)
    url = ("https://push2.eastmoney.com/api/qt/stock/get"
           f"?secid={secid}&ut={EM_UT}"
           "&fields=f43,f44,f45,f46,f47,f48,f57,f58,f59,f60")
    try:
        raw = fetch(url, headers=dict(UA, Referer=EM_REFERER), tries=3)
        d = json.loads(raw.decode("utf-8"))
    except Exception:
        return None
    data = d.get("data")
    if d.get("rc") != 0 or not data:
        return None
    scale = 10 ** int(data.get("f59") or 0)

    def val(key):
        v = data.get(key)
        return None if v in (None, "-") else float(v) / scale

    return {
        "name": data.get("f58"),
        "last": val("f43"),
        "high": val("f44"),
        "low": val("f45"),
        "open": val("f46"),
        "volume": data.get("f47"),
        # f60 is the previous CLOSE (昨收）, not the settlement.
        "prev_close": val("f60"),
    }


def czce_daily(code, date):
    """CZCE official daily table for one trading day (YYYYMMDD).
    Returns the row for the requested contract (native 3-digit code),
    or None on failure. Columns: 合约代码|昨结算|今开盘|最高价|
    最低价|今收盘|今结算|涨跌1|涨跌2|成交量|持仓量|增减量|成交额|..."""
    url = (f"http://www.czce.com.cn/cn/DFSStaticFiles/Future/"
           f"{date[:4]}/{date}/FutureDataDaily.txt")
    try:
        raw = fetch(url, tries=3)
    except Exception:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("gbk", "ignore")
    target = czce_em_code(code)
    for line in text.splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 7 or parts[0] != target:
            continue
        num = lambda s: float(s.replace(",", "")) if s else None
        return {
            "date": date,
            "prev_settlement": num(parts[1]),
            "open": num(parts[2]),
            "high": num(parts[3]),
            "low": num(parts[4]),
            "close": num(parts[5]),
            "settlement": num(parts[6]),
            "volume": int(float(parts[9].replace(",", "")))
            if parts[9] else None,
            "open_interest": int(float(parts[10].replace(",", "")))
            if parts[10] else None,
        }
    return None


def em_futures_daily(code):
    """Eastmoney daily K-line for a CZCE contract (contract-pure
    history from its listing). Raises on failure."""
    secid = "115." + czce_em_code(code)
    url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get"
           f"?secid={secid}&klt=101&fqt=1&beg=19900101&end=20500101"
           f"&ut={EM_UT}"
           "&fields1=f1,f2,f3,f4,f5&fields2=f51,f52,f53,f54,f55,f56,f57")
    raw = fetch(url, headers=dict(UA, Referer=EM_REFERER))
    d = json.loads(raw.decode("utf-8"))
    if d.get("rc") != 0 or not d.get("data") or not d["data"].get("klines"):
        raise ValueError(f"no EM K-line data for {code} (rc={d.get('rc')})")
    rows = []
    for line in d["data"]["klines"]:
        # EM kline order: date, open, close, high, low, volume, turnover
        c = line.split(",")
        rows.append({
            "date": c[0].replace("-", ""),
            "open": float(c[1]),
            "close": float(c[2]),
            "high": float(c[3]),
            "low": float(c[4]),
            "volume": int(float(c[5])) if c[5] else None,
        })
    return d["data"].get("name"), rows


def sina_snapshot(code):
    url = f"http://hq.sinajs.cn/list=nf_{code}"
    headers = dict(UA, Referer=SINA_REFERER)
    try:
        raw = fetch(url, headers=headers)
    except Exception as e:
        fail("sina-nf", e)
    text = raw.decode("gbk", "ignore")
    m = re.search(rf'var hq_str_nf_{code}="([^"]*)";', text)
    if not m or not m.group(1):
        fail("sina-nf", f"empty quote for nf_{code}")
    f = m.group(1).split(",")
    if len(f) < 18:
        fail("sina-nf", f"unexpected field count {len(f)} for nf_{code}")
    # Field mapping verified 2026-11-30 against 10jqka ground truth,
    # and [10] re-verified 2026-11-30 against the CZCE daily file:
    # [0] name [1] time HHMMSS [2] open [3] high [4] low [6] last
    # [10] prev settlement (昨结算） [13] open interest [14] volume
    # [15] exchange [16] variety [17] date [28] VWAP-ish
    # Fields [5], [7], [8], [9] are not labelled here on purpose.
    return {
        "name": f[0],
        "date": f[17],
        "time": f[1],
        "open": float(f[2]),
        "high": float(f[3]),
        "low": float(f[4]),
        "last": float(f[6]),
        "prev_settlement": float(f[10]) if f[10] else None,
        "open_interest": int(float(f[13])) if f[13] else None,
        "volume": int(float(f[14])) if f[14] else None,
        "exchange": f[15],
        "variety": f[16],
    }


def jqka_daily(code):
    url = f"http://d.10jqka.com.cn/v2/line/qh_{code}/01/last.js"
    try:
        raw = fetch(url)
    except Exception as e:
        fail("10jqka-daily", e)
    text = raw.decode("utf-8", "ignore")
    start, end = text.find("("), text.rfind(")")
    if start < 0 or end < 0:
        fail("10jqka-daily", "not a JSONP response")
    try:
        d = json.loads(text[start + 1:end])
    except json.JSONDecodeError as e:
        fail("10jqka-daily", e)
    rows = []
    for part in d.get("data", "").split(";"):
        if not part:
            continue
        c = part.split(",")
        if len(c) < 6:
            continue
        rows.append({
            "date": c[0],
            "open": float(c[1]),
            "high": float(c[2]),
            "low": float(c[3]),
            "close": float(c[4]),
            "volume": int(float(c[5])) if c[5] else None,
        })
    if not rows:
        fail("10jqka-daily", "no daily rows returned")
    return d.get("name"), d.get("today"), rows


def cmd_futures(code, history, settle_date=""):
    # Snapshot: Eastmoney first (it carries the previous close), Sina
    # as fallback and for the night-session clock.
    em_snap = em_futures_snapshot(code)
    try:
        sina_snap = sina_snapshot(code)
    except SystemExit:
        sina_snap = None
    if em_snap is None and sina_snap is None:
        fail("futures-snapshot", "both Eastmoney and Sina failed")
    # Daily K-line: Eastmoney first (contract-pure history), 10jqka
    # as fallback.
    daily_source = "eastmoney"
    today = None
    try:
        name, rows = em_futures_daily(code)
        today = time.strftime("%Y%m%d")
    except Exception:
        daily_source = "10jqka-fallback"
        name, today, rows = jqka_daily(code)
    # The latest row is partial while its trading day is still open.
    latest = rows[-1]
    partial = latest["date"] == today
    final_rows = rows[:-1] if partial else rows
    closes60 = [r["close"] for r in final_rows[-60:]]
    ma60 = (round(sum(closes60) / len(closes60), 2)
            if len(closes60) == 60 else None)
    closes60_inc = [r["close"] for r in rows[-60:]]
    ma60_inc = (round(sum(closes60_inc) / len(closes60_inc), 2)
                if len(closes60_inc) == 60 else None)
    # Is this contract the current main contract? Sina's SR0 quote is
    # the main continuous contract; equal last prices mean it matches.
    is_main = None
    if sina_snap is not None:
        try:
            main = sina_snapshot("SR0") if code != "SR0" else sina_snap
            is_main = (main["last"] == sina_snap["last"]
                       and main["date"] == sina_snap["date"])
        except SystemExit:
            is_main = None
    # Settlement: the CZCE daily file for the last completed trading
    # day (column 今结算）. Fallback is the Sina snapshot's field [10]
    # (昨结算）, verified against the CZCE file for 2026-11-27.
    settle_day = settle_date or final_rows[-1]["date"]
    czce_row = czce_daily(code, settle_day)
    if czce_row is not None:
        prev_settlement = czce_row["settlement"]
        settlement_source = f"czce-daily-file {settle_day}"
    elif sina_snap is not None:
        prev_settlement = sina_snap.get("prev_settlement")
        settlement_source = ("sina-nf-field10 (prev settlement, "
                             "verified vs CZCE 2026-11-27)")
    else:
        prev_settlement = None
        settlement_source = None
    out = {
        "ok": True,
        "type": "futures",
        "code": code,
        "em_code": czce_em_code(code),
        "contract_name": name,
        "is_main_contract": is_main,
        "snapshot_source": "eastmoney" if em_snap else "sina-fallback",
        "snapshot": em_snap if em_snap else sina_snap,
        "sina_snapshot": sina_snap,
        "prev_close": em_snap["prev_close"] if em_snap else None,
        "prev_close_source": ("eastmoney-f60 (prev close)"
                              if em_snap else None),
        "prev_settlement": prev_settlement,
        "prev_settlement_source": settlement_source,
        "settlement_date": settle_day,
        "czce_daily_row": czce_row,
        "night_close": (sina_snap["last"]
                        if sina_snap and sina_snap["time"] == "230000"
                        else None),
        "daily_source": daily_source,
        "latest_daily_row": latest,
        "latest_row_partial": partial,
        "ma60_final": ma60,
        "ma60_final_rows": len(closes60),
        "ma60_incl_today": ma60_inc,
    }
    if history:
        out["history"] = rows[-history:]
    print(json.dumps(out, ensure_ascii=False, indent=1))


# ------------------------------------------------------------------ stocks
EM_MARKETS = {".SH": "1", ".SZ": "0", ".HK": "116"}


def em_kline(code, limit):
    suffix = None
    for sfx in EM_MARKETS:
        if code.upper().endswith(sfx):
            suffix = sfx
            break
    if not suffix:
        fail("eastmoney-kline", "code must end .SH, .SZ or .HK")
    secid = EM_MARKETS[suffix] + "." + code[:-len(suffix)]
    url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get"
           f"?secid={secid}&klt=101&fqt=1&end=20500101&lmt={limit}"
           "&fields1=f1,f2,f3,f4,f5&fields2=f51,f52,f53,f54,f55,f56,f57")
    try:
        raw = fetch(url)
    except Exception as e:
        raise RuntimeError(f"eastmoney-kline: {e}")
    try:
        d = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as e:
        raise RuntimeError(f"eastmoney-kline: {e}")
    if d.get("rc") != 0 or not d.get("data") or not d["data"].get("klines"):
        raise RuntimeError(f"eastmoney-kline: no K-line data for {code} (rc={d.get('rc')})")
    rows = []
    for line in d["data"]["klines"]:
        # EM kline order: date, open, close, high, low, volume, turnover
        c = line.split(",")
        rows.append({
            "date": c[0],
            "open": float(c[1]),
            "close": float(c[2]),
            "high": float(c[3]),
            "low": float(c[4]),
            "volume": int(float(c[5])) if c[5] else None,
        })
    return d["data"].get("name"), rows


def sina_stock(code):
    # Fallback for the stock path when Eastmoney push2his is down.
    # Added 2026-12-02 (incident: push2his drops connections from every
    # egress tested; see qquote-README.md). Sina snapshot gives today's
    # OHLC + prev close only, no multi-day history.
    suffix = None
    for sfx in EM_MARKETS:
        if code.upper().endswith(sfx):
            suffix = sfx
            break
    if not suffix:
        fail("sina-stock", "code must end .SH, .SZ or .HK")
    num = code[:-len(suffix)]
    if suffix == ".HK":
        var = f"rt_hk{num}"
        is_hk = True
    else:
        var = ("sh" if suffix == ".SH" else "sz") + num
        is_hk = False
    url = f"https://hq.sinajs.cn/list={var}"
    try:
        raw = fetch(url, headers=dict(UA, Referer=SINA_REFERER))
    except Exception as e:
        fail("sina-stock", e)
    text = raw.decode("gbk", "ignore")
    m = re.search(rf'var hq_str_{re.escape(var)}="([^"]*)";', text)
    if not m or not m.group(1):
        fail("sina-stock", f"empty quote for {var}")
    f = m.group(1).split(",")
    if is_hk:
        # [0] en name [1] zh name [2] open [3] prev close [4] high
        # [5] low [6] last [12] volume [17] date YYYY/MM/DD
        if len(f) < 19:
            fail("sina-stock", f"unexpected field count {len(f)} for {var}")
        name = f[1]
        date = f[17].replace("/", "-")
        row = {"date": date, "open": float(f[2]), "close": float(f[6]),
               "high": float(f[4]), "low": float(f[5]),
               "volume": int(float(f[12])) if f[12] else None}
    else:
        # [0] name [1] open [2] prev close [3] last [4] high [5] low
        # [8] volume [30] date YYYY-MM-DD
        if len(f) < 32:
            fail("sina-stock", f"unexpected field count {len(f)} for {var}")
        name = f[0]
        date = f[30]
        row = {"date": date, "open": float(f[1]), "close": float(f[3]),
               "high": float(f[4]), "low": float(f[5]),
               "volume": int(float(f[8])) if f[8] else None}
    return name, [row]


def cmd_stock(code, history):
    source = "eastmoney-kline"
    try:
        name, rows = em_kline(code, max(history, 2) if history else 2)
    except Exception:
        # Eastmoney down (e.g. 2026-12-02 incident); fall back to Sina.
        name, rows = sina_stock(code)
        source = "sina-fallback"
    latest = rows[-1]
    out = {
        "ok": True,
        "type": "stock",
        "code": code,
        "name": name,
        "source": source,
        "latest": latest,
        # During pre-open / call-auction windows the latest row dated
        # today carries indicative auction values (often high == low
        # == close), not a completed day. Callers needing the last
        # completed close must check this flag.
        "latest_is_today": latest["date"] == time.strftime("%Y-%m-%d"),
        "day_high_low_backfill": {
            "date": latest["date"],
            "high": latest["high"],
            "low": latest["low"],
        },
    }
    if history:
        out["history"] = rows[-history:]
    if source == "sina-fallback":
        out["fallback_note"] = ("Eastmoney push2his unreachable; "
                                "Sina snapshot covers today only, "
                                "no multi-day history")
    print(json.dumps(out, ensure_ascii=False, indent=1))


def main(argv):
    cmd, code, history, settle_date = parse_args(argv)
    if cmd == "futures" and code:
        cmd_futures(code, history, settle_date)
    elif cmd == "stock" and code:
        cmd_stock(code, history)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv)
