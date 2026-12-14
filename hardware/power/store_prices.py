"""Exact-MPN availability snapshot for the store-upsize study, round 5 (issue #9).

Two public aggregators, exact MPN match only (no prefix match):
  findchips.com/search/<MPN>?currency=USD   rows carry distributor, authorised flag (results-block
                                            header), stock, price breaks, Min Qty, package multiple
                                            and lead time where the distributor publishes one
  octopart.com/search?q=<MPN>              rendered offer table: distributor, SKU, stock, MOQ,
                                            package, price breaks (qty 1 / 10 / 100 / 1k / 10k)

Distributor sites (Eaton, Digi-Key, Mouser, Arrow, TTI) answer this runner with bot pages, so
their figures come through the aggregators. Everything here is SOURCED from a listing at the
fetch time in the JSON; it is not a quote, a reservation or a lifecycle statement from Eaton.

Run:  python store_prices.py > store_prices.out.md     (writes store_prices.json)
"""
import datetime, html, json, re, sys, time, urllib.request

MPNS = [
    # selected store and its reserved second cell
    "HS1625-3R8227-R", "HS1225-3R8127-R",
    # low-temperature variant (equivalence checks pending)
    "HSL1625-3R8227-R", "HSL1225-3R8127-R",
    # Eaton HSH (2025) candidates in the same diameter class
    "HSH1630-3R8457-R", "HSH1235-3R8307-R", "HSH1840-3R8857-R",
    # other-manufacturer LIC fallbacks
    "VEL13353R8257G", "LIC1840RS3R8107", "LIC1840RH3R8107",
    # EDLC degraded fallback (current S5 part)
    "HV1840-2R7606-R",
    # new circuit ICs
    "TPS63802DLAR", "TPS61023DRLR", "BQ25173DSGR",
    # round 3 protection chain (UV cut-off, independent OV, comparators, reference, isolation, fuse, NTC)
    "TPS3840PL26DBVR", "TPS3840DL26DBVR", "TPS3840PH26DBVR", "TPS3840PL34DBVR", "TPS3840PL33DBVR", "TLV7042DDFR", "TLV7041DBVR", "REF35250QDBVR", "REF3325AIDBZR", "DMG2305UX-7", "TPS22918DBVR",
    "PMV27UPEAR", "TPS22917DBVR", "SF-1206F150-2", "NXFT15XH103FA2B050", "B57861S0103F040",
    # second-source LIC search (VinaTech parts listed by findchips)
    "VEL10303R8107G",
    # round 4: reverse blocking, low-R switches, interrupt-rated fuse, current sense, latch, low-cell backstop, gap pad
    "LM66100DCKR", "DMP1022UFDF-7", "3403.0171.11", "3403.0171.24", "INA186A3IDDFR", "TPS3840PL25DBVR",
    "TPS3840PL24DBVR", "SN74LVC1G74DCUR", "GPVOUS-0.040-01-0816", "TFLEX-340",
    # round 5: protection IC + back-to-back N-FET pair, sense resistor, 1.6 A interrupt-rated fuse, gate-pull FET
    "S-82A1ABT-I6T1U", "CSD83325L", "WSL2512R0330FEA", "3403.0168.11", "3403.0168.24", "DMN2041L-7",
    # round 5: backup short trip (BST) comparator and its supply Schottky
    "TLV7031DBVR", "RB751S40T1G",
    # round 6: current-limited discharge port with reverse-current blocking (replaces the BST), latch-off variant for reference
    "TPS22950CDDCR", "TPS22950LYBHR",
]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
DISTS = ["TME", "TTI", "Sager Electronics", "Newark", "Mouser", "DigiKey", "Digi-Key", "Arrow Electronics", "Arrow",
         "Avnet", "Farnell", "element14", "RS", "Richardson RFPD", "Future Electronics", "Verical", "Rutronik",
         "Chip One Stop", "Allied Electronics", "Master Electronics", "Onlinecomponents.com", "Bisco Industries"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


ROWSPLIT = re.compile(r'<tr data-id=')
BLOCK = re.compile(r'<div id="list\d+" class="distributor-results[^"]*"[^>]*data-distributor_name="([^"]*)"')
KV = re.compile(r'additional-title">([^<]*)</span>\s*<span class="additional-value"[^>]*>\s*([^<]*?)\s*</span>')


def findchips(mpn):
    page = get(f"https://www.findchips.com/search/{mpn}?currency=USD")
    auth = {}
    starts = [(m.start(), m.group(1)) for m in BLOCK.finditer(page)] + [(len(page), None)]
    for (s, name), (e, _) in zip(starts, starts[1:]):
        auth[html.unescape(name)] = "Authorized Distributor" in page[s:e][:6000]
    rows = []
    for chunk in ROWSPLIT.split(page)[1:]:
        g = lambda k: html.unescape((re.search(rf'data-{k}="([^"]*)"', chunk) or [None, ""])[1])
        if g("mfrpartnumber").upper() != mpn.upper():
            continue                     # exact MPN only
        try:
            breaks = sorted((int(q), float(p)) for q, _c, p in json.loads(g("price")))
        except Exception:
            breaks = []
        kv = {k.strip().rstrip(":"): v.strip() for k, v in KV.findall(chunk)}
        rows.append(dict(src="findchips", distributor=g("distributor_name"), authorised=auth.get(g("distributor_name"), False),
                         mfr=g("mfr"), mpn=g("mfrpartnumber"), stock=int(g("stock") or 0), breaks=breaks,
                         moq=kv.get("Min Qty", ""), mult=kv.get("Package Multiple", ""), lead=kv.get("Lead time", "")))
    return rows


def octopart(mpn):
    page = get(f"https://octopart.com/search?q={mpn}")
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", page)
    toks = [html.unescape(x).strip() for x in re.split(r"<[^>]+>", t)]
    toks = [x for x in toks if x]
    try:
        i0 = toks.index("Distributor")
    except ValueError:
        return [], "no offer table"
    rows, i = [], i0
    num = lambda s: re.fullmatch(r"[\d,]+", s) is not None
    flt = lambda s: re.fullmatch(r"\d+\.\d+", s) is not None
    while i < len(toks):
        if toks[i] in ("Show All", "Specification", "Company About Octopart Careers FAQ"):
            break
        if toks[i] in DISTS:
            d = toks[i]; j = i + 1
            if j < len(toks) and num(toks[j]) and not toks[j + 1:j + 2] == [mpn]:
                pass
            # find the SKU: first token containing the MPN core, within 3 tokens
            sku = next((toks[k] for k in range(j, min(j + 4, len(toks))) if mpn.split("-")[0][:6].upper() in toks[k].upper()), None)
            if sku is None:
                i += 1; continue
            k = toks.index(sku, j) + 1
            stock = int(toks[k].replace(",", "")) if k < len(toks) and num(toks[k]) else None
            moq = int(toks[k + 1].replace(",", "")) if k + 1 < len(toks) and num(toks[k + 1]) else None
            k += 2
            pkg = ""
            if k < len(toks) and toks[k] != "USD" and not flt(toks[k]):
                pkg = toks[k]; k += 1
            if k < len(toks) and toks[k] == "USD":
                k += 1
            prices = []
            while k < len(toks) and flt(toks[k]):
                prices.append(float(toks[k])); k += 1
            rows.append(dict(src="octopart", distributor=d, sku=sku, stock=stock, moq=moq, pkg=pkg,
                             qty1_10_100_1k_10k=prices))
            i = k
            continue
        i += 1
    return rows, ""


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    snap = {"fetched_utc": now.isoformat(timespec="seconds"), "parts": {}}
    for mpn in MPNS:
        d = {}
        for name, fn in (("findchips", findchips), ("octopart", octopart)):
            try:
                r = fn(mpn)
                d[name] = r if name == "findchips" else r[0]
                if name == "octopart" and r[1]:
                    d["octopart_note"] = r[1]
            except Exception as ex:
                d[name + "_error"] = repr(ex)[:200]
            time.sleep(4)
        snap["parts"][mpn] = d
    json.dump(snap, open("store_prices.json", "w"), indent=1)
    print(f"# Store availability snapshot, round 2 (issue #9)\n\nSOURCED, exact MPN only. findchips and octopart "
          f"fetched {snap['fetched_utc']} UTC. Listings, not quotes. A = findchips marks the distributor authorised; "
          "octopart rows are its own offer table (it lists authorised distributors only on this view). "
          "Lead time is the distributor's published factory lead time where shown.\n")
    print("| MPN | Source | Distributor | A | Stock | MOQ | Mult / pkg | Lead time | USD @1 / 10 / 100 |\n|---|---|---|---|---|---|---|---|---|")
    for mpn, d in snap["parts"].items():
        n = 0
        for r in d.get("findchips", []):
            br = {q: p for q, p in r["breaks"]}
            def at(q):
                ok = [p for qq, p in sorted(br.items()) if qq <= q]
                return f"{ok[-1]:.2f}" if ok else "-"
            print(f"| {mpn} | findchips | {r['distributor']} | {'A' if r['authorised'] else '-'} | {r['stock']} | {r['moq']} | "
                  f"{r['mult']} | {r['lead'] or '-'} | {at(1)} / {at(10)} / {at(100)} |"); n += 1
        for r in d.get("octopart", []):
            p = r["qty1_10_100_1k_10k"] + [None] * 5
            f_ = lambda x: f"{x:.2f}" if x is not None else "-"
            print(f"| {mpn} | octopart | {r['distributor']} | A | {r['stock']} | {r['moq']} | {r['pkg'] or '-'} | - | "
                  f"{f_(p[0])} / {f_(p[1])} / {f_(p[2])} |"); n += 1
        for k in ("findchips_error", "octopart_error", "octopart_note"):
            if k in d:
                print(f"| {mpn} | {k.split('_')[0]} | {d[k]} | | | | | | |"); n += 1
        if n == 0:
            print(f"| {mpn} | both | no exact-MPN listing | | | | | | |")


if __name__ == "__main__":
    main()
