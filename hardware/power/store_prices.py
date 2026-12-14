"""Price and stock snapshot for the store-upsize study (issue #9).

Fetches findchips.com search pages (USD view, findchips' own currency
conversion) for each candidate MPN and records every distributor row:
distributor, authorised flag (from the findchips distributor header),
manufacturer, MPN, stock and price breaks. Output:

  store_prices.json     raw snapshot, read by store_upsize.py (offline)
  stdout                markdown summary (redirect to store_prices.out.md)

Stdlib only. Network required; the model (store_upsize.py) is not.
Prices and stock are SOURCED (findchips, timestamp in the JSON); they
are listings, not quotes. Broker rows are kept but flagged.

Run:  python store_prices.py > store_prices.out.md
"""
import html, json, re, sys, time, urllib.request, datetime

MPNS = [
    # Option 1: EDLC 2.7 V
    "HV1840-2R7606-R", "HV1860-2R7107-R", "DGH107Q2R7", "SCCX50B207SSB",
    # Option 2: EDLC 3.0 V
    "TV1840-3R0606-R", "VEC3R0107QG",
    # Option 3: LIC
    "HS1625-3R8227-R", "HSL1625-3R8227-R", "HS1225-3R8127-R", "HS1016-3R8306-R",
    "LIC1840Q3R8507", "LIC1235RS3R8406",
]

UA = "Mozilla/5.0 (X11; Linux x86_64) thermostat-store-upsize/1.0"


def fetch(mpn):
    url = f"https://www.findchips.com/search/{mpn}?currency=USD"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return url, r.read().decode("utf-8", "replace")


ROW = re.compile(r'<tr data-id="\d+" data-distributor_name="([^"]*)" data-mfr="([^"]*)" '
                 r'data-instock="[^"]*" data-stock="(\d*)" data-mfrpartnumber="([^"]*)" data-price="([^"]*)"')
BLOCK = re.compile(r'<div id="list\d+" class="distributor-results[^"]*"[^>]*data-distributor_name="([^"]*)"')


def parse(page):
    # Map distributor -> authorised flag from each results block header.
    auth = {}
    starts = [(m.start(), m.group(1)) for m in BLOCK.finditer(page)] + [(len(page), None)]
    for (s, name), (e, _) in zip(starts, starts[1:]):
        chunk = page[s:e]
        hdr = chunk[:6000]
        auth[html.unescape(name)] = "Authorized Distributor" in hdr
    rows = []
    for m in ROW.finditer(page):
        dist, mfr, stock, mpn, price = (html.unescape(g) for g in m.groups())
        try:
            breaks = sorted((int(q), cur, float(p)) for q, cur, p in json.loads(price))
        except Exception:
            breaks = []
        rows.append(dict(distributor=dist, authorised=auth.get(dist, False), mfr=mfr,
                         mpn=mpn, stock=int(stock or 0), breaks=breaks))
    return rows


def main():
    snap = {"fetched_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "source": "findchips.com search, ?currency=USD (findchips conversion)", "parts": {}}
    for mpn in MPNS:
        try:
            url, page = fetch(mpn)
            rows = [r for r in parse(page) if r["mpn"].upper().startswith(mpn.upper())]
            snap["parts"][mpn] = {"url": url, "rows": rows}
        except Exception as ex:  # keep going; record the failure
            snap["parts"][mpn] = {"error": repr(ex), "rows": []}
        time.sleep(3)
    with open("store_prices.json", "w") as f:
        json.dump(snap, f, indent=1)
    print(f"# Store price/stock snapshot (issue #9)\n\nSOURCED from {snap['source']}, fetched {snap['fetched_utc']} UTC. "
          "Listings, not quotes. A = authorised distributor per the findchips header; B = broker / not marked authorised.\n")
    print("| MPN | Distributor | A/B | Stock | Price breaks (qty: USD) |\n|---|---|---|---|---|")
    for mpn, d in snap["parts"].items():
        if d.get("error"):
            print(f"| {mpn} | fetch failed: {d['error']} | | | |")
            continue
        if not d["rows"]:
            print(f"| {mpn} | no listing | | | |")
        for r in d["rows"]:
            br = ", ".join(f"{q}: {p:.2f}" for q, _, p in r["breaks"][:7])
            print(f"| {r['mpn']} | {r['distributor']} | {'A' if r['authorised'] else 'B'} | {r['stock']} | {br} |")


if __name__ == "__main__":
    main()
