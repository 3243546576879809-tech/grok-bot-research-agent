#!/usr/bin/env python3
"""HKEXnews （披露易） announcement lookup for one HK-listed stock.

Usage:
    python3 hkexnews.py 00001 --from 2026-11-28 --to 2026-12-01
    python3 hkexnews.py 00001 --from 2026-11-01 --to 2026-11-30 --json
    python3 hkexnews.py 00001 --from 2026-11-01 --to 2026-11-30 --title ANNUAL

Source: HKEXnews official title search servlet
(https://www1.hkexnews.hk/search/titleSearchServlet.do), the same backend the
HKEXnews advanced search page uses. No login, no key, free.

Design note (verified 2026-12-01): the legacy stock-id lookup endpoint
(prefix.do) returns an empty body, so a code cannot be resolved to the
servlet's internal stockId. This tool therefore queries the market-wide
result set (stockId=-1) in date chunks and filters by stock code locally.
The servlet caps one response at 10,000 rows, so chunks start at 5 days and
split adaptively if a chunk ever reaches the cap. Output rows are deduped by
NEWS_ID and sorted by publication time.

Output fields per announcement: datetime (HK time, as published), stock code,
stock name, category (LONG_TEXT), title, PDF URL, file size, news id.
Failures print {"ok": false, ...} and exit 1. Nothing is fabricated: an empty
result is reported as an empty result.
"""

import argparse
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.request
import urllib.error
import http.cookiejar

BASE = "https://www1.hkexnews.hk"
SERVLET = BASE + "/search/titleSearchServlet.do"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
ROW_CAP = 10000

_opener = None


def opener():
    global _opener
    if _opener is None:
        cj = http.cookiejar.CookieJar()
        _opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cj))
        # Warm up once so the servlet sees a normal session.
        try:
            _opener.open(urllib.request.Request(
                BASE + "/", headers={"User-Agent": UA}), timeout=25)
        except Exception:
            pass
    return _opener


def fetch_chunk(frm: dt.date, to: dt.date, lang: str) -> list:
    """One servlet call for [frm, to]; returns parsed result rows."""
    params = (
        "sortDir=0&sortByOptions=DateTime&category=0&market=SEHK&stockId=-1"
        "&documentType=-1"
        f"&fromDate={frm.strftime('%Y%m%d')}&toDate={to.strftime('%Y%m%d')}"
        "&title=&searchType=0&t1code=-2&t2Gcode=-2&t2code=-2"
        f"&rowRange={ROW_CAP}&lang={lang}"
    )
    url = SERVLET + "?" + params
    headers = {"User-Agent": UA, "Referer": BASE + "/index_c.htm"}
    last_err = None
    for attempt in range(3):
        try:
            resp = opener().open(urllib.request.Request(url, headers=headers),
                                 timeout=60)
            outer = json.loads(resp.read().decode("utf-8"))
            return json.loads(outer["result"])
        except Exception as e:  # transient egress flakiness: retry
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"servlet failed for {frm}..{to}: {last_err}")


def search_range(frm: dt.date, to: dt.date, lang: str) -> list:
    """All market-wide rows in [frm, to], chunking under the row cap."""
    rows = []
    cur = frm
    while cur <= to:
        end = min(cur + dt.timedelta(days=4), to)
        chunk = fetch_chunk(cur, end, lang)
        if len(chunk) >= ROW_CAP and cur < end:
            # Chunk hit the response cap: split into single days.
            d = cur
            while d <= end:
                rows.extend(fetch_chunk(d, d, lang))
                d += dt.timedelta(days=1)
        else:
            rows.extend(chunk)
        cur = end + dt.timedelta(days=1)
    return rows


def clean(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<br\s*/?>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def code_variants(cell: str) -> list:
    return [c.strip() for c in re.split(r"<br\s*/?>", cell or "") if c.strip()]


def parse_dt(s: str):
    try:
        return dt.datetime.strptime(s.strip(), "%d/%m/%Y %H:%M")
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="HKEXnews announcement lookup")
    ap.add_argument("code", help="stock code, e.g. 00001, 1 or 00001.HK")
    ap.add_argument("--from", dest="frm", help="start date YYYY-MM-DD")
    ap.add_argument("--to", dest="to", help="end date YYYY-MM-DD")
    ap.add_argument("--title", default="",
                    help="case-insensitive title keyword filter")
    ap.add_argument("--lang", default="chi", choices=["chi", "en"],
                    help="servlet language for category text (default chi)")
    ap.add_argument("--json", action="store_true", help="JSON output")
    args = ap.parse_args()

    raw_code = args.code.upper().replace(".HK", "").strip()
    if not raw_code.isdigit() or len(raw_code) > 5:
        print(json.dumps({"ok": False, "source": "HKEXnews",
                          "error": f"bad stock code: {args.code}"}))
        return 1
    code = raw_code.zfill(5)

    to = (dt.date.fromisoformat(args.to) if args.to
          else dt.date.today())
    frm = (dt.date.fromisoformat(args.frm) if args.frm
           else to - dt.timedelta(days=6))
    if frm > to:
        print(json.dumps({"ok": False, "source": "HKEXnews",
                          "error": "from date is after to date"}))
        return 1

    try:
        rows = search_range(frm, to, args.lang)
    except Exception as e:
        print(json.dumps({"ok": False, "source": "HKEXnews", "error": str(e)}))
        return 1

    seen = set()
    items = []
    for r in rows:
        if code not in code_variants(r.get("STOCK_CODE", "")):
            continue
        nid = r.get("NEWS_ID", "")
        if nid in seen:
            continue
        seen.add(nid)
        title = clean(r.get("TITLE", ""))
        if args.title and args.title.upper() not in title.upper():
            continue
        link = r.get("FILE_LINK", "")
        items.append({
            "datetime": r.get("DATE_TIME", "").strip(),
            "code": code,
            "name": clean(r.get("STOCK_NAME", "")),
            "category": clean(r.get("LONG_TEXT", "")),
            "title": title,
            "pdf_url": (BASE + link) if link.startswith("/") else link,
            "file_info": clean(r.get("FILE_INFO", "")),
            "news_id": nid,
            "_sort": parse_dt(r.get("DATE_TIME", "")) or dt.datetime.min,
        })
    items.sort(key=lambda x: x["_sort"])

    if args.json:
        for it in items:
            del it["_sort"]
        print(json.dumps({"ok": True, "source": "HKEXnews titleSearchServlet",
                          "code": code, "from": str(frm), "to": str(to),
                          "count": len(items), "items": items},
                         ensure_ascii=False, indent=1))
    else:
        print(f"# HKEXnews {code} {frm}..{to} — {len(items)} announcement(s)")
        for it in items:
            print(f"{it['datetime']} | {it['code']} {it['name']} | "
                  f"{it['category']} | {it['title']} | {it['pdf_url']} | "
                  f"{it['file_info']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
