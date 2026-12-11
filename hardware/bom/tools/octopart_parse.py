#!/usr/bin/env python3
"""Parse saved Octopart search pages into a dated price/stock evidence file.

Octopart blocks scripted fetches from builder.mi (captcha), so the raw pages
are fetched with fetch_octopart.ps1 (plain HTTP GET, no parsing) and parsed
here, on builder.mi in Docker:

    docker run --rm -v "$PWD":/w -w /w python:3.12-slim \
        python hardware/bom/tools/octopart_parse.py <html_dir> <out.json>

For each <MPN>.html the script finds the search result whose MPN matches the
file name exactly (case-insensitive), keeps only offers from authorized
sellers, and records for each offer: seller, SKU, stock, MOQ, packaging,
offer timestamp and the unit price at the 10- and 100-piece breaks (the price
of the largest break <= the quantity). Only USD prices are used.
"""
import glob
import json
import os
import re
import sys

PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', re.S)


def unescape_chunks(html):
    out = []
    for m in PUSH_RE.finditer(html):
        try:
            out.append(json.loads('"' + m.group(1) + '"'))
        except json.JSONDecodeError:
            continue
    return "".join(out)


def find_results(text):
    dec = json.JSONDecoder()
    found = []
    for m in re.finditer(r'"search":\{"hits":', text):
        start = m.start() + len('"search":')
        try:
            obj, _ = dec.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        found.extend(obj.get("results") or [])
    return found


def price_at(prices, qty):
    best = None
    for p in prices:
        if p.get("currency") != "USD":
            continue
        if p["quantity"] <= qty and (best is None or p["quantity"] > best["quantity"]):
            best = p
    return None if best is None else best["price"]


def parse_findchips(path):
    """Fallback source: findchips rows (authorized-distributor sections only, USD only)."""
    import html as htmlmod
    mpn = os.path.basename(path)[: -len(".fc.html")].replace("__", "/")
    with open(path, encoding="utf-8", errors="replace") as f:
        page = f.read()
    offers = []
    # Each distributor section header says whether it is authorized.
    sections = re.split(r'<h2[^>]*class="[^"]*distributor-title', page)
    for sec in sections[1:]:
        authorized = "Authorized Distributor" in sec[:3000]
        for row in re.finditer(r'<tr data-id="\d+" ([^>]*)>', sec):
            attrs = dict(re.findall(r'data-([a-z_]+)="([^"]*)"', row.group(1)))
            if attrs.get("mfrpartnumber", "").upper() != mpn.upper() or not authorized:
                continue
            try:
                breaks = json.loads(htmlmod.unescape(attrs.get("price", "[]")))
            except json.JSONDecodeError:
                breaks = []
            prices = [{"quantity": int(b[0]), "currency": b[1], "price": float(b[2])}
                      for b in breaks if len(b) >= 3 and b[1] == "USD"]
            if not prices:
                continue
            # "N Partner Stock" is a third-party pool, not the distributor's own
            # stock, so it is counted as zero.
            raw = htmlmod.unescape(attrs.get("stock") or "0").strip()
            stock = int(raw) if raw.isdigit() else 0
            offers.append({"seller": attrs.get("distributor_name"), "sku": attrs.get("distino"),
                           "stock": stock, "moq": min((p["quantity"] for p in prices), default=None),
                           "packaging": None, "updated": None,
                           "p10": price_at(prices, 10), "p100": price_at(prices, 100)})
    if not offers:
        return {"mpn": mpn, "status": "no authorized USD offer (findchips)", "source": "findchips"}
    return finish(mpn, None, offers, None, "findchips")


def finish(mpn, manufacturer, offers, median, source):
    def best(key, qty):
        # Cheapest authorized offer that can ship qty from stock; if none can,
        # the cheapest priced offer is returned and flagged "no_stock".
        priced = [o for o in offers if o[key] is not None and (o["moq"] or 1) <= qty]
        stocked = [o for o in priced if (o["stock"] or 0) >= qty]
        pool = stocked or priced
        if not pool:
            return None
        o = dict(min(pool, key=lambda o: o[key]))
        o["no_stock"] = not stocked
        return o

    best10, best100 = best("p10", 10), best("p100", 100)
    keys = ("seller", "sku", "stock", "updated", "no_stock")
    return {
        "mpn": mpn,
        "manufacturer": manufacturer,
        "status": "ok",
        "source": source,
        "authorized_stock_total": sum((o["stock"] or 0) for o in offers if (o["stock"] or 0) > 0),
        "best_p10": best10 and dict({k: best10[k] for k in keys}, p10=best10["p10"]),
        "best_p100": best100 and dict({k: best100[k] for k in keys}, p100=best100["p100"]),
        "median_price_1000": median,
        "offers": offers,
    }


def parse(path):
    if path.endswith(".fc.html"):
        return parse_findchips(path)
    mpn = os.path.splitext(os.path.basename(path))[0].replace("__", "/")
    with open(path, encoding="utf-8", errors="replace") as f:
        html = f.read()
    if "px-captcha" in html:
        return {"mpn": mpn, "status": "blocked (captcha)"}
    results = find_results(unescape_chunks(html))
    parts = [r["part"] for r in results if r.get("part")]
    exact = [p for p in parts if p.get("mpn", "").upper() == mpn.upper()]
    if not exact:
        return {"mpn": mpn, "status": "no exact match",
                "candidates": sorted({p.get("mpn", "") for p in parts})[:10]}
    part = exact[0]
    offers = []
    for s in part.get("sellers") or []:
        if not s.get("is_authorized"):
            continue
        for o in s.get("offers") or []:
            prices = o.get("prices") or []
            offers.append({
                "seller": s["company"]["name"],
                "sku": o.get("sku"),
                "stock": o.get("inventory_level"),
                "moq": o.get("moq"),
                "packaging": o.get("packaging"),
                "updated": o.get("updated"),
                "p10": price_at(prices, 10),
                "p100": price_at(prices, 100),
            })
    median = (part.get("median_price_1000") or {}).get("converted_price")
    return finish(part.get("mpn"), (part.get("manufacturer") or {}).get("name"), offers, median, "octopart")


def main():
    src, out = sys.argv[1], sys.argv[2]
    rows = [parse(p) for p in sorted(glob.glob(os.path.join(src, "*.html")))]
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, sort_keys=True)
    for r in rows:
        if r["status"] != "ok":
            print(f'{r["mpn"]:28s} {r["status"]} {r.get("candidates", "")}')
            continue
        b10, b100 = r["best_p10"], r["best_p100"]
        ns = lambda b: "" if not b else ("*" if b["no_stock"] else "")
        print(f'{r["mpn"]:28s} {(r["manufacturer"] or r["source"])[:18]:18s} stock {r["authorized_stock_total"]:>8} '
              f'p10 {b10 and b10["p10"]!s:>8}{ns(b10)} ({b10 and b10["seller"]}) '
              f'p100 {b100 and b100["p100"]!s:>8}{ns(b100)} ({b100 and b100["seller"]}) '
              f'med1k {r["median_price_1000"]}')


if __name__ == "__main__":
    main()
