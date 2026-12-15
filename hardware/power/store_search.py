#!/usr/bin/env python3
"""Keyword search of the JLCPCB parts API (round 10a candidate discovery for #9; stdlib, network).

Prints LCSC code, MPN, brand, JLC stock and description for each keyword. Discovery aid only: the selected
parts are then snapshotted by store_stock.py. Run on builder.mi:
  docker run --rm --name elec-store-search -v $PWD:/w -w /w python:3.12-slim python store_search.py KW1 KW2 ...
"""
import json, sys, time, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"


def search(kw, n=8):
    body = json.dumps({"keyword": kw, "currentPage": 1, "pageSize": n, "searchType": 2}).encode()
    req = urllib.request.Request(URL, data=body, headers={"User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    return (d.get("data") or {}).get("componentPageInfo", {}).get("list") or []


for kw in sys.argv[1:]:
    print(f"## {kw}")
    try:
        for it in search(kw):
            print(f"  {it.get('componentCode')} | {it.get('componentModelEn')} | {it.get('componentBrandEn')} | "
                  f"stock {it.get('stockCount')} | {(it.get('describe') or it.get('componentSpecificationEn') or '')[:90]}")
    except Exception as e:  # noqa: BLE001
        print("  ERR", e)
    time.sleep(1.2)
