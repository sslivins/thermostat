"""Library part catalog with sourcing evidence (milestone 2).

    python3 lib_catalog.py <lib_dir> [--check]

The JLC/LCSC snapshot is named in ``<lib_dir>/sourcing.yaml``
(``jlc_evidence``, a path relative to the library directory).

Writes ``<lib_dir>/catalog.csv``: one row per real part in
``<lib_dir>/symbols/*.yaml`` with the footprint, the JLC/LCSC row that
matches the named maker, its library class and stock at the evidence
snapshot, the authorised-distributor stock status and a single-source flag.

``--check`` (CI) regenerates in memory and fails with
  CATALOG_DRIFT   catalog.csv differs from a fresh build
  CATALOG_MAKER   the symbol's LCSC code is not a row from the named maker
                  in the evidence (second-source makers never count)
  CATALOG_CLASS   the symbol's JLC_Class disagrees with the evidence
                  (base -> basic, expand -> extended, absent -> not-listed)
Parts without an LCSC code (LCSC n/a + na_reason) must be absent from the
evidence or have no maker-matched row.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import pathlib
import sys

import yaml

CLASS = {"base": "basic", "expand": "extended"}
# Authorised-distributor stock: Digi-Key (digikey.com/.ca) and Mouser
# returned 403 / captcha to both the laptop and builder.mi on 2026-12-14 PT
# and no API key is stored (open question Q-M2-1).  Recorded, not guessed.
AUTH = "not retrieved: Digi-Key 403 / Mouser captcha 2026-12-14 PT; Digi-Key API pending (Q-M2-1)"
# Second sources: a drop-in made by another maker under its own MPN.  None
# is approved (plan §7.1); listing one only clears the single-source flag.
SECOND = {
    "SN74LVC1G": "74LVC1G (Nexperia, Diodes): same function; package and pinout unchecked; candidate, not approved",
    "SN74LVC1T45": "74LVC1T45 (Nexperia): same function; package and pinout unchecked; candidate, not approved",
}
COLS = ["symbol", "manufacturer", "mpn", "footprint", "hand_class", "lcsc", "lcsc_maker_ok",
        "jlc_library", "jlc_stock", "jlc_fetched_utc", "auth_stock", "single_source", "second_source",
        "flags"]


def parts(lib):
    for y in sorted((lib / "symbols").glob("*.yaml")):
        for d in yaml.safe_load(y.read_text()) or []:
            f = d.get("fields") or {}
            if d.get("template") in ("power", "flag", "stub") or not f.get("MPN"):
                continue
            yield d, f


def build(lib, ev):
    snap = json.loads(ev.read_text())
    rows, bad = [], []
    for d, f in parts(lib):
        mpn, maker, lcsc = f["MPN"], f["Manufacturer"], str(f.get("LCSC", ""))
        cands = snap["parts"].get(mpn) or []
        match = [r for r in cands if r.get("manufacturer", "").lower().startswith(maker.lower()[:8])]
        row = next((r for r in match if r["lcsc"] == lcsc), None)
        flags = []
        if lcsc.lower() == "n/a":
            if match:
                bad.append(f"CATALOG_MAKER: {d['name']}: LCSC n/a but evidence has {maker} row(s) "
                           f"{[r['lcsc'] for r in match]}")
            lib_class = "not-listed"
        elif row is None:
            bad.append(f"CATALOG_MAKER: {d['name']}: LCSC {lcsc} is not a {maker} row for {mpn} in {ev.name}")
            lib_class = "unknown"
        else:
            lib_class = CLASS.get(row["library"], row["library"])
        if f.get("JLC_Class") != lib_class and lib_class != "unknown":
            bad.append(f"CATALOG_CLASS: {d['name']}: JLC_Class {f.get('JLC_Class')!r} != evidence {lib_class!r}")
        stock = row["stock"] if row else ""
        if row is not None and stock < 100:
            flags.append(f"LCSC stock {stock} < 100")
        if row is not None and stock == 0:
            flags.append("no LCSC stock")
        second = next((v for k, v in SECOND.items() if mpn.startswith(k)), "")
        rows.append({
            "symbol": d["name"], "manufacturer": maker, "mpn": mpn, "footprint": d.get("footprint", ""),
            "hand_class": f.get("Hand_Class", ""), "lcsc": lcsc, "lcsc_maker_ok": "yes" if row else "n/a",
            "jlc_library": lib_class, "jlc_stock": stock, "jlc_fetched_utc": snap.get("fetched_utc", ""),
            "auth_stock": AUTH, "single_source": "no" if second else "yes", "second_source": second,
            "flags": "; ".join(flags)})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue(), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lib")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    lib = pathlib.Path(a.lib)
    src = yaml.safe_load((lib / "sourcing.yaml").read_text())
    text, bad = build(lib, lib / src["jlc_evidence"])
    out = lib / "catalog.csv"
    if a.check:
        if not out.exists() or out.read_text() != text:
            bad.append(f"CATALOG_DRIFT: {out} differs from lib_catalog.py output")
    else:
        out.write_text(text)
    for b in bad:
        print(b)
    print(f"lib_catalog: {text.count(chr(10)) - 1} part(s), {len(bad)} finding(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
