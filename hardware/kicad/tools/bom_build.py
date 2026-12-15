"""Reference-level BOM builder (plan §7).  Phase-1 skeleton.

    python3 bom_build.py --raw main.csv [plate.csv] [--stub stub.csv] --out DIR

Inputs are kicad-cli per-refdes BOM exports (gates.py --exports) and the
hand-kept provisional stub BOM.  Writes DIR/bom-g2b-refs.csv (one row per
refdes, all boards) and DIR/bom-g2b-summary.json.

Codes: BOM_DUP (a refdes appears more than once across all inputs),
BOM_FIELD (a fitted row lacks a field the schema needs).
fab_candidate is false while any row is provisional/unknown or any stub
remains; nothing overrides it.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys

COLS = ["refdes", "board", "population", "evidence", "manufacturer", "mpn", "value",
        "footprint", "side", "mount", "height_mm", "ratings", "lcsc", "jlc_class",
        "hand_class", "alternates", "datasheet", "ds_rev_access", "state", "source"]


def read_raw(p: pathlib.Path, board: str):
    rows = []
    with p.open(newline="") as fh:
        for r in csv.DictReader(fh):
            refs = [x.strip() for x in r.get("Reference", "").split(",") if x.strip()]
            for ref in refs:
                if ref.startswith("#"):
                    continue
                excl_bom = r.get("EXCLUDE_FROM_BOM", "").strip().lower() in ("excluded from bom", "yes", "1", "true")
                state = r.get("State", "").strip()
                dnp = r.get("DNP", "").strip().lower() in ("dnp", "yes", "1", "true")
                if state == "stub":
                    continue  # placeholders are covered by the stub BOM
                pop = "dnp" if dnp else ("mechanical" if excl_bom else "fitted")
                ev = {"verified": "verified", "provisional": "provisional"}.get(state, "unknown")
                rows.append({
                    "refdes": ref, "board": board, "population": pop, "evidence": ev,
                    "manufacturer": r.get("Manufacturer", ""), "mpn": r.get("MPN", ""),
                    "value": r.get("Value", ""), "footprint": r.get("Footprint", ""),
                    "side": r.get("Side", ""), "mount": r.get("Mount", ""),
                    "height_mm": r.get("Height_mm", ""), "ratings": r.get("Ratings", ""),
                    "lcsc": r.get("LCSC", ""), "jlc_class": r.get("JLC_Class", ""),
                    "hand_class": r.get("Hand_Class", ""), "alternates": r.get("Alternates", ""),
                    "datasheet": r.get("Datasheet", ""), "ds_rev_access": r.get("DS_Rev", ""),
                    "state": state, "source": p.name})
    return rows


def read_stub(p: pathlib.Path):
    rows = []
    with p.open(newline="") as fh:
        for r in csv.DictReader(fh):
            row = {c: r.get(c, "") for c in COLS}
            row["evidence"] = "provisional"
            row["source"] = p.name
            rows.append(row)
    return rows


def build(raws, stub, out: pathlib.Path):
    rows = []
    for spec in raws:
        p, _, board = spec.partition("=")
        rows += read_raw(pathlib.Path(p), board or pathlib.Path(p).stem)
    stubs_present = False
    if stub:
        rows += read_stub(pathlib.Path(stub))
        stubs_present = True
    findings = []
    seen = {}
    for r in rows:
        seen.setdefault(r["refdes"], []).append(r["source"])
    for ref, srcs in sorted(seen.items()):
        if len(srcs) > 1:
            findings.append({"code": "BOM_DUP", "msg": f"{ref} appears {len(srcs)}x: {srcs}"})
    fab = not stubs_present and all(r["evidence"] == "verified" for r in rows)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "bom-g2b-refs.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["board"], r["refdes"])):
            w.writerow(r)
    summary = {"fab_candidate": fab,
               "header": "" if fab else "NOT a fabrication candidate",
               "rows": len(rows),
               "by_evidence": {e: sum(r["evidence"] == e for r in rows)
                               for e in ("verified", "provisional", "unknown")},
               "findings": findings}
    (out / "bom-g2b-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    return findings, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", nargs="+", required=True, help="csv[=board]")
    ap.add_argument("--stub")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    findings, s = build(a.raw, a.stub, pathlib.Path(a.out))
    for x in findings:
        print(f"{x['code']}: {x['msg']}")
    print(f"bom_build: {s['rows']} rows, fab_candidate={s['fab_candidate']}, {len(findings)} finding(s)")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
