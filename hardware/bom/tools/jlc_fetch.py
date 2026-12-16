"""Query the JLCPCB parts library (LCSC stock and prices) for a list of MPNs.

Usage (builder.mi, Docker):
  docker run --rm -v "$PWD":/w -w /w python:3.12-slim \
      python hardware/bom/tools/jlc_fetch.py mpns.txt out.json

For each MPN, the JLC public search endpoint is queried and only rows whose
manufacturer part number matches exactly (case-insensitive) are kept. For each
match the script records the LCSC code, stock, JLC library type ("base" means
a basic part with no feeder fee; "expand" means an extended part with a
per-part loading fee) and the LCSC unit price at 10 and 100 pieces (USD).
Stdlib only. Read-only: no account, cart or order calls.

A failed query (HTTP error such as 403 or 429, timeout, connection error,
non-JSON body, or a JSON body without the search envelope
data.componentPageInfo, or with code != 200 / success != true) is recorded
as {"error": "..."}, never as an empty list: an empty list means the search
ran and no exact-MPN row exists ("not-listed").  lib_catalog relies on it.
Only an explicit, complete result counts: every page must carry an integer
total; zero hits is total 0 with a null or empty list (the live encoding,
checked 2026-12-14 PT); every row needs a non-blank LCSC code and model
string, and no code may repeat.  Anything else (no list key, no total, a
row without a model, duplicates, total 0 with rows, no rows for a positive
total) is an error.
The search is a keyword match, so every page is read (componentPageInfo
.total); a result that cannot be read in full (no total on any page,
more than MAX_PAGES pages, a short, empty or malformed page) is an error too.
Every page must report the same total; if it moves mid-read the whole read
restarts (RETRIES), then it is an error.
"""
import json
import sys
import time
import urllib.error
import urllib.request

URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
HDR = {"Content-Type": "application/json",
       "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}


def price_at(prices, qty):
    for p in prices or []:
        end = p.get("endNumber")
        if p["startNumber"] <= qty and (end in (-1, None) or qty <= end):
            return p["productPrice"]
    return None


class QueryError(Exception):
    pass


def envelope_rows(data):
    """The search result rows from a decoded response body, or QueryError
    if it is not a well-formed search envelope."""
    if not isinstance(data, dict):
        raise QueryError(f"body is {type(data).__name__}, not a JSON object")
    if "code" in data and data["code"] != 200:
        raise QueryError(f"envelope code {data['code']!r}: {str(data.get('message'))[:120]}")
    if "success" in data and data["success"] is not True:
        raise QueryError(f"envelope success {data['success']!r}")
    inner = data.get("data")
    if not isinstance(inner, dict) or not isinstance(inner.get("componentPageInfo"), dict):
        raise QueryError("no data.componentPageInfo in the response (not a search result)")
    cpi = inner["componentPageInfo"]
    if "list" not in cpi:
        raise QueryError("componentPageInfo has no list key (not a search result)")
    rows = cpi["list"]
    if rows is None:
        # the endpoint's zero-hit encoding; read_all() then demands an
        # explicit total 0, so a bare null list is never proof of absence
        rows = []
    if not isinstance(rows, list):
        raise QueryError(f"componentPageInfo.list is {type(rows).__name__}")
    return rows


PAGE = 25
MAX_PAGES = 40  # 1000 keyword hits; more is recorded as an error, never truncated
RETRIES = 3     # whole-result restarts when the hit count moves while paging
RETRY_WAIT = 2.0
PAGE_WAIT = 0.5


class TotalChanged(QueryError):
    pass


def page_total(data, n_rows):
    """the envelope's total hit count, or None when it gives none"""
    t = data["data"]["componentPageInfo"].get("total")
    if t is None:
        return None
    if not isinstance(t, int) or isinstance(t, bool) or t < n_rows:
        raise QueryError(f"componentPageInfo.total {t!r} is not an integer >= the rows returned")
    if t == 0 and n_rows:
        raise QueryError(f"total 0 with {n_rows} rows")
    return t


def fetch_page(mpn, page, opener):
    body = json.dumps({"keyword": mpn, "currentPage": page, "pageSize": PAGE,
                       "searchSource": "search"}).encode()
    req = urllib.request.Request(URL, data=body, headers=HDR, method="POST")
    with opener(req, timeout=60) as r:
        status = getattr(r, "status", None)
        if status != 200:
            raise QueryError(f"page {page}: HTTP {status}")
        raw = r.read()
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise QueryError(f"page {page}: non-JSON body ({e}): {raw[:80]!r}") from None
    try:
        rows = envelope_rows(data)
    except QueryError as e:
        raise QueryError(f"page {page}: {e}") from None
    for c in rows:
        if not isinstance(c, dict) or not isinstance(c.get("componentCode"), str) or not c["componentCode"].strip():
            raise QueryError(f"page {page}: malformed row {str(c)[:80]!r} (no componentCode)")
        m = c.get("componentModelEn")
        if not isinstance(m, str) or not m.strip():
            # the exact-MPN filter cannot judge a row with no model string
            raise QueryError(f"page {page}: row {c['componentCode']} has no model (componentModelEn {m!r})")
    codes = [c["componentCode"] for c in rows]
    if len(set(codes)) != len(codes):
        raise QueryError(f"page {page}: duplicate LCSC codes in one page")
    return rows, page_total(data, len(rows))


def read_all(mpn, opener):
    """one complete read of the keyword result.  Every page must carry the
    same total as page 1 (TotalChanged otherwise: the live result moved, so
    the page boundaries did too); every page but the last must be full."""
    rows, total = fetch_page(mpn, 1, opener)
    if total is None:
        # without a total neither completeness nor an empty result is proven
        raise QueryError(f"page 1 ({len(rows)} rows) without a total: completeness unknown")
    if total == 0:
        return []  # explicit, complete zero: total 0 and no rows
    if not rows:
        raise QueryError(f"total {total} but page 1 has no rows")
    pages = -(-total // PAGE)
    if pages > MAX_PAGES:
        raise QueryError(f"{total} keyword hits exceed {MAX_PAGES} pages of {PAGE}: not read in full")
    if pages > 1 and len(rows) != PAGE:
        raise QueryError(f"page 1 has {len(rows)} rows, not {PAGE}, with total {total}")
    for p in range(2, pages + 1):
        time.sleep(PAGE_WAIT)
        more, t = fetch_page(mpn, p, opener)
        if t is None:
            raise QueryError(f"page {p} of {pages}: no total")
        if t != total:
            raise TotalChanged(f"total {total} on page 1 became {t} on page {p}")
        want = PAGE if p < pages else total - PAGE * (pages - 1)
        if len(more) != want:
            raise QueryError(f"page {p} of {pages} has {len(more)} rows, expected {want} (total {total})")
        rows += more
    # a stable total with shifted contents still shows up as duplicates
    uniq = {c["componentCode"]: c for c in rows}
    if len(uniq) != len(rows) or len(uniq) != total:
        raise QueryError(f"read {len(uniq)} distinct of {len(rows)} rows for {total} keyword hits")
    return rows


def query(mpn, opener=urllib.request.urlopen):
    """Every keyword hit, all pages: the search is a keyword match, so the
    exact-MPN row can sit on page 2+ (SMBJ45CA had 89 hits on 2026-12-14 PT and
    Bourns was not on page 1).  The endpoint has no exact-MPN mode (searchType,
    componentModelEn, matchType tested 2026-12-14 PT: same keyword result), so
    the read is made consistent instead: if the total moves while paging the
    whole read restarts, up to RETRIES times, then it is an error.  A result
    that cannot be read in full is a QueryError, never a short list."""
    last = None
    for attempt in range(RETRIES):
        try:
            rows = read_all(mpn, opener)
            break
        except TotalChanged as e:
            last = e
            time.sleep(RETRY_WAIT)
    else:
        raise QueryError(f"keyword result kept changing while paging ({RETRIES} attempts): {last}")
    out = []
    for c in rows:
        if (c.get("componentModelEn") or "").upper() != mpn.upper():
            continue
        if not isinstance(c.get("stockCount"), int) or isinstance(c.get("stockCount"), bool):
            raise QueryError(f"row {c.get('componentCode')}: stockCount {c.get('stockCount')!r} is not an integer")
        out.append({
            "lcsc": c.get("componentCode"),
            "manufacturer": c.get("componentBrandEn"),
            "library": c.get("componentLibraryType"),
            "stock": c.get("stockCount"),
            "p10": price_at(c.get("componentPrices"), 10),
            "p100": price_at(c.get("componentPrices"), 100),
            "url": c.get("lcscGoodsUrl"),
        })
        # JLC marks Preferred Extended parts with preferredComponentFlag; the
        # flag is recorded only when the API returns a real boolean (absent ->
        # the catalog class stays unknown, costed as Extended)
        pf = c.get("preferredComponentFlag")
        if isinstance(pf, bool):
            out[-1]["preferred"] = pf
    return out

def fetch_one(mpn, opener=urllib.request.urlopen):
    """list of exact-MPN rows (possibly empty), or {"error": ...}"""
    try:
        return query(mpn, opener)
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code} {e.reason}"}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"error": f"{type(e).__name__}: {e}"}
    except QueryError as e:
        return {"error": str(e)}
    except Exception as e:  # recorded, not hidden; never an empty list
        return {"error": f"{type(e).__name__}: {e}"}


def main():
    src, dst = sys.argv[1], sys.argv[2]
    mpns = [l.strip() for l in open(src, encoding="utf-8") if l.strip() and not l.startswith("#")]
    result = {"source": "jlcpcb parts library (LCSC prices, USD)",
              "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "parts": {}}
    for mpn in mpns:
        result["parts"][mpn] = fetch_one(mpn)
        rows = result["parts"][mpn]
        if isinstance(rows, list) and rows:
            b = max(rows, key=lambda r: r["stock"] or 0)
            print(f'{mpn:28s} {b["lcsc"]:10s} {b["library"]:6s} stock {b["stock"]:>8} p10 {b["p10"]} p100 {b["p100"]}')
        else:
            print(f'{mpn:28s} {"none" if rows == [] else rows}')
        time.sleep(1.5)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
