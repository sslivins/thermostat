"""Per-unit cost roll-up for hardware/bom/bom-v0.csv, at qty 1, 2, 10 and 100.

Usage (builder.mi, Docker):
  docker run --rm -v "$PWD":/w -w /w python:3.12-slim \
      python hardware/bom/tools/bom_totals.py hardware/bom/bom-v0.csv

Parts prices come from the CSV (p10_usd / p100_usd; src = oct, jlc, mfr or
est). The `variant` column is "all" or a "|"-separated list of the display
options a, b, c, d, e (docs/parts-selection.md section 3).

Fabrication and assembly are a cost MODEL, not a quote: every constant below
is an [estimate] from JLCPCB's published fee structure as the team
understands it. No quote was requested. Replace them with a real quote
before any order decision.
"""
import csv
import sys

VARIANTS = (
    ("a", "A: ESP32-P4 + C6, Newhaven 4in 480x480 MIPI-DSI"),
    ("b", "B: ESP32-S3 N16R8 + 4in 480x480 RGB (RGB444 compromise)"),
    ("c", "C: ESP32-S3 + small QSPI panel (placeholder; fails UX)"),
    ("d", "D: ESP32-S3 + BT817 EVE + 4in 480x480 RGB (documented fallback)"),
    ("e", "E: ESP32-S31 WROOM-1U + 4in 480x480 RGB direct (BASELINE; module price is an estimate)"),
)
QTYS = (1, 2, 10, 100)

# ---- fabrication / assembly model [estimate; no quote requested] ----------
FAB = {
    # order-level costs in USD, keyed by build quantity
    1: {"pcb_main_4l": 25.0,      # JLC minimum 5 boards, ~95x83 mm 4-layer ENIG
        "pcb_plate_2l": 5.0,      # minimum 5 boards, 52x30 mm 2-layer
        "pcba_setup": 50.0,       # two assembly jobs (main + plate)
        "stencil": 16.0,
        "shipping_duty": 40.0},
    10: {"pcb_main_4l": 45.0,
         "pcb_plate_2l": 8.0,
         "pcba_setup": 50.0,
         "stencil": 16.0,
         "shipping_duty": 70.0},
    2: {"pcb_main_4l": 25.0,      # same order as qty 1; both assembled boards used
        "pcb_plate_2l": 5.0,
        "pcba_setup": 50.0,
        "stencil": 16.0,
        "shipping_duty": 45.0},
    100: {"pcb_main_4l": 160.0,
          "pcb_plate_2l": 30.0,
          "pcba_setup": 50.0,
          "stencil": 16.0,
          "shipping_duty": 220.0},
}
QTY1_ASSEMBLED_MIN = 2      # JLC PCBA minimum; the second board is a spare
QTY1_PRICE_PREMIUM = 1.15   # qty-1 vs qty-10 unit price, small-quantity breaks
HAND_FIT_PREFIXES = ("DS", "ANT")  # bought once per unit, not per assembled board
EXT_PART_FEE = 3.0          # per unique extended/global part per order
EXT_MISC_UNIQUE = 12        # unique extended parts hidden in MISC lines
SMT_JOINT = 0.0017          # per joint
# v0.9 (CR-3, issue #8): +190 SMT joints in every variant for the radar rows (variant "all"); E 660 -> 850.
SMT_JOINTS_PER_UNIT = {"a": 1090, "b": 890, "c": 840, "d": 920, "e": 850}
THT_JOINT = 0.0173          # hand-solder per joint
THT_JOINTS_PER_UNIT = 27    # terminal, C_BULK, cell, R_S (v0.9 CR-3: the 3 PIR leads removed, 30 -> 27)
ATTRITION = 0.05            # extra parts bought for loss / MOQ rounding
# maker-direct / non-LCSC parts (Newhaven, Mill-Max, Taoglas, TI): per order
GLOBAL_SOURCING_ORDER = {1: 35.0, 2: 35.0, 10: 40.0, 100: 60.0}
# all-in items that are not on the BOM (Stefan's "all-in", issue #3)
ALL_IN = {
    "enclosure_print": {1: 40.0, 2: 40.0, 10: 20.0, 100: 10.0},   # [estimate; hw-mechanical to confirm]
    "low_limit_thermostat": {1: 80.0, 2: 80.0, 10: 80.0, 100: 70.0},  # [unverified; section 6]
}


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def in_variant(r, v):
    return r["variant"] == "all" or v in r["variant"].split("|")


def parts_cost(rows, v, col, src):
    total, est = 0.0, 0.0
    for r in rows:
        if not in_variant(r, v) or r["dnp"] == "yes":
            continue
        x = float(r[col]) * int(r["qty"])
        total += x
        if r[src] == "est":
            est += x
    return total, est


def parts_cost_small(rows, v, units):
    """Parts for a small build of `units` complete units (1 or 2).

    The PCBA minimum is QTY1_ASSEMBLED_MIN boards, so that many sets of board
    parts are bought; hand-fit parts (panel, antenna) are bought once per unit.
    Priced at p10 x QTY1_PRICE_PREMIUM. Returns the TOTAL for the build.
    """
    total, est = 0.0, 0.0
    boards = max(units, QTY1_ASSEMBLED_MIN)
    for r in rows:
        if not in_variant(r, v) or r["dnp"] == "yes":
            continue
        n = units if r["ref"].startswith(HAND_FIT_PREFIXES) else boards
        x = float(r["p10_usd"]) * int(r["qty"]) * n * QTY1_PRICE_PREMIUM
        total += x
        if r["src10"] == "est":
            est += x
    return total, est


def unique_extended(rows, v):
    n = sum(1 for r in rows if in_variant(r, v)
            and not r["ref"].startswith(("MISC", "DS", "ANT"))
            and r["dnp"] != "yes")
    return n + EXT_MISC_UNIQUE


def main():
    rows = load(sys.argv[1])
    print(f"BOM: {sys.argv[1]}   lines: {len(rows)}")
    print("Fab/assembly and all-in figures are a MODEL [estimate], not a quote.\n")
    hdr = (f"  {'qty':>3} | {'parts':>7} {'(est)':>7} | {'+attr':>7} | {'fab+asm':>7} | "
           f"{'BOARD/unit':>10} | {'encl':>5} {'lowlim':>6} | {'ALL-IN/unit':>11}")
    for v, label in VARIANTS:
        print(f"== {label}")
        print(hdr)
        n_ext = unique_extended(rows, v)
        smt = SMT_JOINT * SMT_JOINTS_PER_UNIT[v]
        tht = THT_JOINT * THT_JOINTS_PER_UNIT
        for qty in QTYS:
            fab = FAB[qty]
            order_level = sum(fab.values()) + EXT_PART_FEE * n_ext + GLOBAL_SOURCING_ORDER[qty]
            if qty in (1, 2):
                # per-unit figures: the whole small build divided by the units it yields
                parts, est = parts_cost_small(rows, v, qty)
                parts, est = parts / qty, est / qty
                parts_att = parts  # attrition is inside the 2-board buy
                fab_unit = (order_level + (smt + tht) * QTY1_ASSEMBLED_MIN) / qty
            else:
                col, src = ("p10_usd", "src10") if qty == 10 else ("p100_usd", "src100")
                parts, est = parts_cost(rows, v, col, src)
                parts_att = parts * (1 + ATTRITION)
                fab_unit = order_level / qty + smt + tht
            board = parts_att + fab_unit
            encl = ALL_IN["enclosure_print"][qty]
            ll = ALL_IN["low_limit_thermostat"][qty]
            print(f"  {qty:>3} | {parts:7.2f} {est:7.2f} | {parts_att:7.2f} | {fab_unit:7.2f} | "
                  f"{board:10.2f} | {encl:5.0f} {ll:6.0f} | {board + encl + ll:11.2f}")
        print(f"  ({n_ext} unique extended parts; order-level fees spread over qty)\n")
    for v in ("d", "e"):
        print(f"== Top 12 parts contributors at qty 10 (variant {v})")
        lines = [(float(r["p10_usd"]) * int(r["qty"]), r["ref"], r["mpn"][:40], r["src10"])
                 for r in rows if in_variant(r, v) and r["dnp"] != "yes"]
        for x, ref, mpn, src in sorted(lines, reverse=True)[:12]:
            print(f"  {x:6.2f}  {ref:10s} {mpn:40s} [{src}]")
    print("\n== BOM delta E vs D at qty 10 / 100 (lines in one variant only)")
    for r in rows:
        d, e = in_variant(r, "d"), in_variant(r, "e")
        if d != e and r["dnp"] != "yes":
            sign = "+" if e else "-"
            print(f"  {sign} {r['ref']:8s} {r['mpn'][:40]:40s} "
                  f"{float(r['p10_usd']) * int(r['qty']):6.2f} / {float(r['p100_usd']) * int(r['qty']):6.2f} [{r['src10']}]")


if __name__ == "__main__":
    main()
