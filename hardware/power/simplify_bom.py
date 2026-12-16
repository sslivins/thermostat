"""Issue #17: per-block placed-part and parts-cost roll-up for the simplified
architecture, with a reconciliation against the 553-part rev 11f baseline.

Run (builder.mi only):
  docker run --rm -v /tmp/elec-simplify:/w -w /w --name elec-simplify-bom \
      python:3.12-slim python simplify_bom.py simplify-bom.csv simplify-baseline.csv

Parts cost only (no fabrication, assembly or fees). Prices from bom-v0 where
the part is on it, otherwise [E]. No pricing study.
"""
import csv
import sys
from collections import OrderedDict

BASELINE_TOTAL = 553          # rev 11f placed parts [C]: option E pinned 437 + 116
BASELINE_COST = (301.77, 243.63)  # USD p10 / p100 [C]: 238.62 + 63.15 / 203.29 + 40.34


def main(bom_path, base_path):
    rows = list(csv.DictReader(open(bom_path, newline="", encoding="utf-8")))
    blocks = OrderedDict()
    extra = {"clip": [0, 0.0, 0.0], "nonplaced": [0, 0.0, 0.0], "option": []}
    for r in rows:
        q = int(r["qty"])
        p10, p100 = float(r["p10_usd"]), float(r["p100_usd"])
        if r["kind"] == "placed":
            b = blocks.setdefault(r["block"], [0, 0.0, 0.0])
            b[0] += q
            b[1] += q * p10
            b[2] += q * p100
        elif r["kind"] in ("clip", "nonplaced"):
            e = extra[r["kind"]]
            e[0] += q
            e[1] += q * p10
            e[2] += q * p100
        else:
            extra["option"].append(r)
    print("# simplify_bom.py output (issue #17)\n")
    print("| Block | Placed parts | Parts $ qty 10 | Parts $ qty 100 |")
    print("|---|---|---|---|")
    tot = [0, 0.0, 0.0]
    for k, (n, c10, c100) in blocks.items():
        print(f"| {k} | {n} | {c10:.2f} | {c100:.2f} |")
        tot = [tot[0] + n, tot[1] + c10, tot[2] + c100]
    print(f"| **placed total** | **{tot[0]}** | **{tot[1]:.2f}** | **{tot[2]:.2f}** |")
    c = extra["clip"]
    n = extra["nonplaced"]
    print(f"| fuse clips (separate) | {c[0]} | {c[1]:.2f} | {c[2]:.2f} |")
    print(f"| non-placed (absorber) | {n[0]} | {n[1]:.2f} | {n[2]:.2f} |")
    print(f"| **unit parts cost incl. clips and absorber** | | **{tot[1]+c[1]+n[1]:.2f}** | "
          f"**{tot[2]+c[2]+n[2]:.2f}** |")
    print("| DNP | 0 | | |\n")
    print("Options not fitted by default: " + "; ".join(r["mpn"] + " - " + r["notes"] for r in extra["option"]) + "\n")

    base = list(csv.DictReader(open(base_path, newline="", encoding="utf-8")))
    s = sum(int(b["today_parts"]) for b in base)
    print("## Reconciliation to the 553-part baseline\n")
    print("| Proposed block | Today parts (from baseline rows) | Proposed parts | Delta |")
    print("|---|---|---|---|")
    today = OrderedDict()
    for b in base:
        today[b["maps_to"]] = today.get(b["maps_to"], 0) + int(b["today_parts"])
    for k in list(blocks.keys()) + ["removed"]:
        t = today.get(k, 0)
        p = blocks.get(k, [0])[0]
        print(f"| {k} | {t} | {p} | {p - t:+d} |")
    print(f"| **total** | **{s}** | **{tot[0]}** | **{tot[0]-s:+d}** |\n")
    print(f"Baseline rows sum to {s}; rev 11f total is {BASELINE_TOTAL} [C]; "
          f"{'reconciled' if s == BASELINE_TOTAL else 'MISMATCH ' + str(s - BASELINE_TOTAL)}. "
          "The #9 LIC store is not built and is not subtracted.\n")
    print(f"Parts cost: baseline ${BASELINE_COST[0]:.2f} / ${BASELINE_COST[1]:.2f} -> proposed "
          f"${tot[1]+c[1]+n[1]:.2f} / ${tot[2]+c[2]+n[2]:.2f} (qty 10 / qty 100); delta "
          f"${tot[1]+c[1]+n[1]-BASELINE_COST[0]:+.2f} / ${tot[2]+c[2]+n[2]-BASELINE_COST[1]:+.2f}.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
