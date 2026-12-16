"""Reference-level BOM builder (plan §7).  Fail-closed.

    python3 bom_build.py --raw main.csv[=board] ... [--stub stub.csv] --out DIR [--eligible]

Inputs are kicad-cli per-refdes BOM exports (gates.py --exports) and the
hand-kept provisional stub BOM (hardware/bom/bom-g2b-stub.csv).  Writes
DIR/bom-g2b-refs.csv (one row per refdes, all boards) and
DIR/bom-g2b-summary.json.

Each row carries qty = BOM_Qty_Per_Refdes (default 1): the parts one refdes
places (J2: 9 single contacts on one footprint); line quantity = qty x boards.

Codes:
  BOM_INPUT  an input file is missing or unreadable, lacks a required
             column, or has no data rows (a header-only census is not a
             census)
  BOM_FIELD  a fitted or DNP row lacks a field the schema needs
  BOM_STUB   a schematic row is a stub placeholder but no stub BOM was
             given, or the stub BOM rows are not provisional
  BOM_DUP    a refdes appears more than once across all inputs
  BOM_NA     a field is "n/a" without an na_reason (plan §5, §7)
  BOM_EVIDENCE a row claims State=verified but a fitted part has a
             placeholder maker/MPN (n/a, TBD, ...): verified means the MPN
             was checked, so the claim is false

Population rules: fitted rows need every NEED field and a real maker and
MPN before they can be verified; DNP rows need every NEED field, with
"n/a" allowed only with an na_reason; mechanical rows (excluded from the
BOM) need refdes and value only.

fab_candidate defaults to false.  It is true only when ALL hold: at least
one census row, every row verified, no findings, no stub placeholder and
no stub BOM, no failed prerequisite gate (--prereq-failed, passed by
ci.py), the fabrication schema complete (PENDING_SCHEMA empty), and
--eligible (passed by ci.py only when the library and every project are
frozen and no prerequisite failed).  Nothing else can set it.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys

COLS = ["refdes", "board", "population", "evidence", "manufacturer", "mpn", "value",
        "footprint", "side", "mount", "height_mm", "ratings", "lcsc", "jlc_class",
        "hand_class", "alternates", "datasheet", "ds_rev_access", "state", "na_reason", "source", "qty",
        "lib_pending"]
RAW_COLS = ["Reference", "Value", "Footprint", "Manufacturer", "MPN", "LCSC", "JLC_Class",
            "Height_mm", "Side", "Mount", "Ratings", "Alternates", "Hand_Class", "State",
            "DS_Rev", "Datasheet", "na_reason", "DNP", "EXCLUDE_FROM_BOM", "EXCLUDE_FROM_BOARD"]
# plan §7 columns this builder does not emit yet; while any remain, no BOM
# can be a fabrication candidate (cleared when the assembly-case columns land)
PENDING_SCHEMA = ["placement per case (a, b1, c', c)", "supply per case", "sheet", "variant"]
PLACEHOLDER = {"n/a", "na", "tbd", "tba", "unknown", "?", "-", "--", "none", "generic", "xxx", "todo"}
# fields every fitted/DNP row must carry (n/a is a value; empty is not)
NEED = ["value", "footprint", "manufacturer", "mpn", "lcsc", "jlc_class", "height_mm", "side",
        "mount", "ratings", "alternates", "hand_class", "datasheet", "ds_rev_access", "state"]
STUB_NEED = ["refdes", "board", "population", "manufacturer", "mpn", "value", "state"]
TRUE = ("yes", "1", "true", "dnp", "excluded from bom", "excluded from board")


def _read(p: pathlib.Path, need, findings):
    try:
        with p.open(newline="") as fh:
            rd = csv.DictReader(fh)
            hdr = rd.fieldnames or []
            rows = list(rd)
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        findings.append({"code": "BOM_INPUT", "msg": f"{p}: {type(e).__name__}: {e}"})
        return None
    miss = [c for c in need if c not in hdr]
    if miss:
        findings.append({"code": "BOM_INPUT", "msg": f"{p.name}: missing column(s) {miss}"})
        return None
    if not rows:
        findings.append({"code": "BOM_INPUT", "msg": f"{p.name}: header only, no rows"})
        return None
    return rows


def read_raw(p: pathlib.Path, board: str, findings):
    rows, stubs = [], []
    data = _read(p, RAW_COLS, findings)
    if data is None:
        return rows, stubs
    for r in data:
        refs = [x.strip() for x in (r.get("Reference") or "").split(",") if x.strip()]
        if not refs:
            findings.append({"code": "BOM_FIELD", "msg": f"{p.name}: row without Reference"})
        for ref in refs:
            if ref.startswith("#"):
                continue
            state = (r.get("State") or "").strip()
            if state == "stub":
                stubs.append(ref)  # placeholders are covered by the stub BOM
                continue
            dnp = (r.get("DNP") or "").strip().lower() in TRUE
            excl = (r.get("EXCLUDE_FROM_BOM") or "").strip().lower() in TRUE
            pop = "dnp" if dnp else ("mechanical" if excl else "fitted")
            row = {
                "refdes": ref, "board": board, "population": pop,
                "evidence": {"verified": "verified", "provisional": "provisional"}.get(state, "unknown"),
                "manufacturer": r["Manufacturer"], "mpn": r["MPN"], "value": r["Value"],
                "footprint": r["Footprint"], "side": r["Side"], "mount": r["Mount"],
                "height_mm": r["Height_mm"], "ratings": r["Ratings"], "lcsc": r["LCSC"],
                "jlc_class": r["JLC_Class"], "hand_class": r["Hand_Class"],
                "alternates": r["Alternates"], "datasheet": r["Datasheet"],
                "ds_rev_access": r["DS_Rev"], "state": state,
                "na_reason": (r.get("na_reason") or "").strip(), "source": p.name,
                "qty": (r.get("BOM_Qty_Per_Refdes") or "").strip() or "1",
                "lib_pending": (r.get("LIB_PENDING") or "").strip() == "1"}
            # parts per refdes (lead ruling, J2 = 9 contacts on one footprint;
            # lib_catalog CATALOG_QTY ties it to the plated pad count)
            if not row["qty"].isdigit() or int(row["qty"]) < 1:
                findings.append({"code": "BOM_FIELD", "msg": f"{board}/{ref}: BOM_Qty_Per_Refdes "
                                 f"{row['qty']!r} is not a positive integer"})
            if pop != "mechanical" and row["lib_pending"]:
                # a LIB_PENDING placeholder symbol (plan §2): the part is not
                # in the project library yet, so its sourcing fields do not
                # exist; it is counted and can never be verified
                if state == "verified":
                    findings.append({"code": "BOM_EVIDENCE", "msg": f"{board}/{ref}: LIB_PENDING "
                                     "placeholder cannot be State=verified"})
            elif pop != "mechanical":
                empty = [k for k in NEED if not str(row.get(k) or "").strip()]
                if empty:
                    findings.append({"code": "BOM_FIELD", "msg": f"{board}/{ref}: empty {empty}"})
                na = [k for k in NEED if str(row.get(k) or "").strip().lower() == "n/a"]
                if na and not row["na_reason"]:
                    findings.append({"code": "BOM_NA", "msg": f"{board}/{ref}: n/a in {na} without na_reason"})
            elif not row["value"].strip():
                findings.append({"code": "BOM_FIELD", "msg": f"{board}/{ref}: mechanical row without value"})
            if pop == "fitted" and state == "verified":
                ph = [k for k in ("manufacturer", "mpn")
                      if str(row.get(k) or "").strip().lower() in PLACEHOLDER]
                if ph:
                    findings.append({"code": "BOM_EVIDENCE", "msg": f"{board}/{ref}: State=verified but "
                                     f"{ph} = placeholder ({[row[k] for k in ph]}); a fitted part needs a real "
                                     "maker and MPN to be verified"})
            rows.append(row)
    return rows, stubs


def read_stub(p: pathlib.Path, findings):
    rows = []
    data = _read(p, STUB_NEED, findings)
    for r in data or []:
        row = {c: (r.get(c) or "") for c in COLS}
        if row["state"] not in ("provisional", "stub"):
            findings.append({"code": "BOM_STUB", "msg": f"{p.name}/{row['refdes']}: stub rows must be "
                             f"provisional, got {row['state']!r}"})
        empty = [k for k in STUB_NEED if not row[k].strip()]
        if empty:
            findings.append({"code": "BOM_FIELD", "msg": f"{p.name}/{row['refdes']}: empty {empty}"})
        row["evidence"] = "provisional"
        row["source"] = p.name
        rows.append(row)
    return rows


def build(raws, stub, out: pathlib.Path, eligible=False, prereq_failed=()):
    findings, rows, stub_refs = [], [], []
    if not raws:
        findings.append({"code": "BOM_INPUT", "msg": "no schematic BOM inputs"})
    for spec in raws:
        p, _, board = str(spec).partition("=")
        r, s = read_raw(pathlib.Path(p), board or pathlib.Path(p).stem, findings)
        rows += r
        stub_refs += s
    stub_rows = []
    if stub:
        stub_rows = read_stub(pathlib.Path(stub), findings)
    elif stub_refs:
        findings.append({"code": "BOM_STUB", "msg": f"stub placeholder(s) {sorted(stub_refs)} "
                         "but no stub BOM given"})
    for r in stub_rows:
        r.setdefault("qty", "1")
    rows += stub_rows
    seen = {}
    for r in rows:
        seen.setdefault(r["refdes"], []).append(f"{r['board']}:{r['source']}")
    for ref, srcs in sorted(seen.items()):
        if len(srcs) > 1:
            findings.append({"code": "BOM_DUP", "msg": f"{ref} appears {len(srcs)}x: {srcs}"})
    reasons = []
    if not rows:
        reasons.append("empty census")
    if findings:
        reasons.append(f"{len(findings)} finding(s)")
    if stub_refs or stub_rows or stub:
        reasons.append("stub placeholders remain")
    nv = [r["refdes"] for r in rows if r["evidence"] != "verified"]
    if nv:
        reasons.append(f"{len(nv)} row(s) not verified")
    lp = [r["refdes"] for r in rows if r.get("lib_pending") is True]
    if lp:
        reasons.append(f"{len(lp)} LIB_PENDING placeholder part(s)")
    if prereq_failed:
        reasons.append(f"prerequisite gate(s) failed: {', '.join(prereq_failed)}")
    if PENDING_SCHEMA:
        reasons.append(f"fabrication schema incomplete (pending: {'; '.join(PENDING_SCHEMA)})")
    if not eligible:
        reasons.append("not frozen-eligible (library and every project must be frozen, all gates clean)")
    fab = not reasons
    out.mkdir(parents=True, exist_ok=True)
    with (out / "bom-g2b-refs.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["board"], r["refdes"])):
            w.writerow(r)
    summary = {"fab_candidate": fab,
               "header": "" if fab else "NOT a fabrication candidate: " + "; ".join(reasons),
               "rows": len(rows),
               "by_evidence": {e: sum(r["evidence"] == e for r in rows)
                               for e in ("verified", "provisional", "unknown")},
               "lib_pending": len(lp),
               "lib_pending_refs": sorted(lp),
               "findings": findings}
    (out / "bom-g2b-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    return findings, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", nargs="+", required=True, help="csv[=board]")
    ap.add_argument("--stub")
    ap.add_argument("--out", required=True)
    ap.add_argument("--eligible", action="store_true")
    ap.add_argument("--prereq-failed", nargs="*", default=[])
    a = ap.parse_args()
    findings, s = build(a.raw, a.stub, pathlib.Path(a.out), a.eligible, a.prereq_failed)
    for x in findings:
        print(f"{x['code']}: {x['msg']}")
    print(f"bom_build: {s['rows']} rows, fab_candidate={s['fab_candidate']}, {len(findings)} finding(s)"
          + (f" [{s['header']}]" if s["header"] else ""))
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
