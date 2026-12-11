"""Per-unit cost roll-up for hardware/bom/bom-v0.csv.

Usage (builder.mi, Docker):
  docker run --rm -v "$PWD":/w -w /w python:3.12-slim \
      python hardware/bom/tools/bom_totals.py hardware/bom/bom-v0.csv

Parts prices come from the CSV (p10_usd / p100_usd; src = oct, jlc or est).
Fabrication and assembly are a cost MODEL, not a quote: every constant
below is an [estimate] from JLCPCB's published fee structure as Stefan's
team understands it. No quote was requested. Replace them with a real
quote before any order decision.
"""
import csv
import sys

# ---- fabrication / assembly model [estimate; no quote requested] ----------
FAB = {
    # order-level costs in USD, keyed by build quantity
    10: {"pcb_main_4l": 45.0,     # ~80x80 mm 4-layer ENIG, 10 pcs
         "pcb_plate_2l": 12.0,    # ~70x70 mm 2-layer, 10 pcs
         "pcba_setup": 50.0,      # two assembly jobs (main + plate)
         "stencil": 16.0,
         "shipping_duty": 70.0},
    100: {"pcb_main_4l": 160.0,
          "pcb_plate_2l": 45.0,
          "pcba_setup": 50.0,
          "stencil": 16.0,
          "shipping_duty": 220.0},
}
EXT_PART_FEE = 3.0         # per unique extended/global part per order
EXT_MISC_UNIQUE = 12       # unique extended parts hidden in MISC lines
SMT_JOINT = 0.0017         # per joint
SMT_JOINTS_PER_UNIT = {"s3": 650, "p4": 900}
THT_JOINT = 0.0173         # hand-solder per joint
THT_JOINTS_PER_UNIT = 30   # terminal, C_BULK, cell, R_S, PIR, (button if THT)
ATTRITION = 0.05           # extra parts bought for loss / MOQ rounding
GLOBAL_SOURCING_PER_UNIT = {10: 2.0, 100: 0.5}  # TI parts not stocked at LCSC
HAND_ASSEMBLY_PER_UNIT = 0.0  # display + cell fitting done by Stefan (labour not costed)
EXCLUDED = "enclosure (hw-mechanical #4), low-limit thermostat (site item), labour, tax"


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parts_cost(rows, variant, col):
    total, est = 0.0, 0.0
    for r in rows:
        if r["variant"] not in ("all", variant) or r["dnp"] == "yes":
            continue
        v = float(r[col]) * int(r["qty"])
        total += v
        if r["src10" if col == "p10_usd" else "src100"] == "est":
            est += v
    return total, est


def unique_extended(rows, variant):
    n = sum(1 for r in rows if r["variant"] in ("all", variant)
            and not r["ref"].startswith(("MISC", "DS", "J"))
            and r["dnp"] != "yes")
    return n + EXT_MISC_UNIQUE


def main():
    rows = load(sys.argv[1])
    print(f"BOM: {sys.argv[1]}   lines: {len(rows)}")
    print("Fab/assembly figures are a MODEL [estimate], not a quote.")
    print(f"Excluded: {EXCLUDED}\n")
    for variant, label in (("s3", "S3 baseline (placeholder panel; infeasible at 480x480, see parts-selection)"),
                           ("p4", "P4 + C6 with 4in 720x720 MIPI-DSI panel (recommended, conditional)")):
        print(f"== {label}")
        n_ext = unique_extended(rows, variant)
        for qty, col in ((10, "p10_usd"), (100, "p100_usd")):
            parts, est = parts_cost(rows, variant, col)
            parts_att = parts * (1 + ATTRITION)
            fab = FAB[qty]
            order_level = sum(fab.values()) + EXT_PART_FEE * n_ext
            per_unit_asm = (SMT_JOINT * SMT_JOINTS_PER_UNIT[variant]
                            + THT_JOINT * THT_JOINTS_PER_UNIT
                            + GLOBAL_SOURCING_PER_UNIT[qty] + HAND_ASSEMBLY_PER_UNIT)
            fab_unit = order_level / qty + per_unit_asm
            print(f"  qty {qty:>3}: parts {parts:7.2f} (of which estimates {est:6.2f}); "
                  f"+{ATTRITION:.0%} attrition {parts_att:7.2f}; "
                  f"fab+assembly {fab_unit:6.2f} (order-level {order_level:7.2f}, "
                  f"{n_ext} extended parts); TOTAL/unit {parts_att + fab_unit:7.2f}")
        print()
    print("== Top 12 parts contributors at qty 10 (P4 + C6 variant)")
    lines = [(float(r["p10_usd"]) * int(r["qty"]), r["ref"], r["mpn"][:40], r["src10"])
             for r in rows if r["variant"] in ("all", "p4")]
    for v, ref, mpn, src in sorted(lines, reverse=True)[:12]:
        print(f"  {v:6.2f}  {ref:10s} {mpn:40s} [{src}]")


if __name__ == "__main__":
    main()
