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
"""
import json
import sys
import time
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


def query(mpn):
    body = json.dumps({"keyword": mpn, "currentPage": 1, "pageSize": 25,
                       "searchSource": "search"}).encode()
    req = urllib.request.Request(URL, data=body, headers=HDR, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    rows = ((data.get("data") or {}).get("componentPageInfo") or {}).get("list") or []
    out = []
    for c in rows:
        if (c.get("componentModelEn") or "").upper() != mpn.upper():
            continue
        out.append({
            "lcsc": c.get("componentCode"),
            "manufacturer": c.get("componentBrandEn"),
            "library": c.get("componentLibraryType"),
            "stock": c.get("stockCount"),
            "p10": price_at(c.get("componentPrices"), 10),
            "p100": price_at(c.get("componentPrices"), 100),
            "url": c.get("lcscGoodsUrl"),
        })
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    mpns = [l.strip() for l in open(src, encoding="utf-8") if l.strip() and not l.startswith("#")]
    result = {"source": "jlcpcb parts library (LCSC prices, USD)",
              "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "parts": {}}
    for mpn in mpns:
        try:
            result["parts"][mpn] = query(mpn)
        except Exception as e:  # recorded, not hidden
            result["parts"][mpn] = {"error": str(e)}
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
