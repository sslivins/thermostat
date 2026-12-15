#!/usr/bin/env python3
"""LCSC / JLCPCB stock and price snapshot for the round-10 store protection candidates (#9).

Network script (stdlib only). Writes store_stock.json and store_stock.out.md next to this file.
Sources, per part:
  - JLCPCB parts API (POST .../smtGood/selectSmtComponentList, keyword = LCSC code): JLC assembly stock, tier prices.
  - LCSC product page (https://www.lcsc.com/product-detail/<code>.html): embedded JSON "stockNumber" and the
    schema.org "inventoryLevel" (LCSC warehouse stock).
Both are listings, not quotes, and both change daily. The fetch time is recorded in UTC and Pacific.
Run on builder.mi in Docker: docker run --rm --name elec-store-stock -v $PWD:/w -w /w python:3.12-slim python store_stock.py
"""
import datetime, json, re, sys, time, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

# (LCSC code, MPN, role, threshold-fit note).  Fit notes are checked against the datasheet tables in the study.
PARTS = [
    # ---- layer A protector candidates (need OV <= 3.80 V, UV >= 2.20 V, OC, SC)
    ("C3682295", "S-82A1ABT-I6T1U", "integrated protector (cand. 1)", "VCU 3.715-3.777 / VDL 2.340-2.455: fits; no stock"),
    ("C22375648", "HY2112-HB", "integrated protector (cand. 2)", "VCU 3.625-3.675 / VDL 2.45-2.55: fits OV; VDL truncates reserve; no stock"),
    ("C2876297", "BQ29706DSER", "integrated protector (cand. 3)", "OVP 3.85 V > 3.80 V rated: fails"),
    ("C168763", "HY2112-AB", "LFP protector (ref.)", "VDL 2.05-2.15 V < 2.20 V: fails"),
    ("C168764", "HY2112-CB", "LFP protector (ref.)", "VDL 2.05-2.15 V < 2.20 V: fails"),
    ("C47326420", "HT2122ARTZ", "LFP protector (ref.)", "OV 3.65 / UV 2.0 V < 2.20 V: fails"),
    # ---- resistor-set window comparators (selected: TPS3700 = layer A, TLV6700 = layer B)
    ("C33002", "TPS3700DDCR", "layer A window (selected)", "resistor-set; VIT+ 396-404 mV; fits by design"),
    ("C2868382", "TLV6700DDCR", "layer B window (selected)", "resistor-set; VIT+ 396-404 mV; fits by design"),
    # ---- FET pairs and gate drive
    ("C21426", "AO8810", "FET pair A and B (selected)", "20 V common-drain dual N, 20 mOhm @ 4.5 V"),
    ("C2830320", "FS8205A", "FET pair alternate", "20 V common-drain dual N"),
    ("C96676", "DMG1013T-7", "CHG level shift P-FET", "VGS(th) -0.5..-1.0 V"),
    ("C20512", "DMG1012T-7", "CHG level shift N / Q_CE / interlock", "VGS(th) 0.5..1.0 V"),
    # ---- charger, port, converter (kept)
    ("C2942216", "BQ25173DSGR", "charger (kept)", "CV <= 3.411 V by FB; OCP 0.9-1.1 A latched"),
    ("C7587833", "TPS22950CDDCR", "discharge port (kept)", ""),
    ("C2845237", "TPS63802DLAR", "store converter (kept)", ""),
    ("C2867856", "TLV7042DDFR", "NTC window (kept)", ""),
    ("C255493", "RS8907XF", "NTC window, LCSC-stocked alternate [U]", "not datasheet-checked"),
    ("C209896", "B57861S0103F040", "NTC (kept)", ""),
    ("C37593", "ADS1115IDGSR", "readback ADC (kept)", ""),
    # ---- permit pump parts
    ("C47546", "BAT54S,215", "permit pump", ""),
    ("C37704", "BAT54C,215", "WDO clamp", ""),
    # ---- fuse, TCO
    ("C3166327", "3403.0168.11", "F1 pack fuse (selected)", "1.6 A T, 200 A @ 63 V"),
    ("C2692009", "S6125-H-1.6A", "F1 LCSC-stocked alternate [U]", "50 A @ 125 V; I2t not checked"),
    ("C22396318", "SETfuse B0", "TCO1/TCO2 (selected)", "opens 73 +-2 C, Th 53 C, 3 A"),
    ("C3032532", "SETfuse B18", "TCO alternate", "opens 81 +-2 C: above the 70 C cell rating"),
]


def get(url, data=None, ctype=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept-Language": "en-US"})
    if ctype:
        req.add_header("Content-Type", ctype)
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 + 3*k)
    raise err


def jlc(code):
    body = json.dumps({"keyword": code, "currentPage": 1, "pageSize": 10, "searchType": 2}).encode()
    d = json.loads(get("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList",
                       body, "application/json"))
    for it in (d.get("data") or {}).get("componentPageInfo", {}).get("list") or []:
        if it.get("componentCode") == code:
            pr = sorted(it.get("componentPrices") or [], key=lambda p: p["startNumber"])
            return dict(jlc_stock=it.get("stockCount"), jlc_mpn=it.get("componentModelEn"),
                        brand=it.get("componentBrandEn"), lcsc_url=it.get("lcscGoodsUrl"),
                        jlc_prices=[(p["startNumber"], p["productPrice"]) for p in pr])
    return dict(jlc_stock=None)


def lcsc(code, url=None):
    page = get(url or f"https://www.lcsc.com/product-detail/{code}.html")
    m = re.search(r'"stockNumber":(\d+)', page)
    inv = re.search(r'"inventoryLevel":(\d+)', page)
    prices = re.findall(r'"ladder":(\d+),"productPrice":"?([\d.]+)', page)
    return dict(lcsc_stock=int(inv.group(1)) if inv else (int(m.group(1)) if m else None),
                lcsc_prices=[(int(a), float(b)) for a, b in prices[:6]])


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    pt = now.astimezone(datetime.timezone(datetime.timedelta(hours=-8)))
    rows = []
    for code, mpn, role, fit in PARTS:
        r = dict(code=code, mpn=mpn, role=role, fit=fit)
        try:
            r.update(jlc(code))
        except Exception as e:  # noqa: BLE001
            r["jlc_err"] = str(e)[:80]
        try:
            r.update(lcsc(code, r.get("lcsc_url")))
        except Exception as e:  # noqa: BLE001
            r["lcsc_err"] = str(e)[:80]
        rows.append(r)
        time.sleep(1.5)
    snap = dict(fetched_utc=now.strftime("%Y-%m-%d %H:%M"), fetched_pt=pt.strftime("%Y-%m-%d %H:%M"), rows=rows)
    with open("store_stock.json", "w") as f:
        json.dump(snap, f, indent=1)
    out = [f"# store_stock.out.md: LCSC / JLC snapshot, {snap['fetched_pt']} Pacific ({snap['fetched_utc']} UTC)\n",
           "Listings, not quotes. LCSC = LCSC warehouse (product page stockNumber); JLC = JLCPCB assembly stock "
           "(parts API). Prices in USD, first tiers.\n",
           "| LCSC | MPN | Role | LCSC stock | JLC stock | LCSC price (qty: USD) | Fit note |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        pr = ", ".join(f"{q}: {p:.3f}" for q, p in (r.get("lcsc_prices") or r.get("jlc_prices") or [])[:3]) or "—"
        out.append(f"| {r['code']} | {r['mpn']} | {r['role']} | {r.get('lcsc_stock', r.get('lcsc_err', '?'))} | "
                   f"{r.get('jlc_stock', r.get('jlc_err', '?'))} | {pr} | {r['fit']} |")
    with open("store_stock.out.md", "w") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
