"""Library part catalog with sourcing evidence (milestone 2).

    python3 lib_catalog.py <lib_dir> [--check]

Enumerates every on-board, non-power symbol in the NATIVE library
``<lib_dir>/thermostat.kicad_sym`` (not the YAML sources, so a frozen,
hand-maintained library is covered the same way) and writes
``<lib_dir>/catalog.csv``: footprint, the JLC/LCSC row that matches the
named maker, its library class and stock at the evidence snapshot, the
authorised-distributor stock status, the single-source flag and the
alternate candidates.

``<lib_dir>/sourcing.yaml``:
  jlc_evidence        path (relative to lib_dir) of the jlc_fetch snapshot
  maker_aliases       {canonical maker: [exact names accepted in the
                      snapshot's manufacturer field]}; matching is exact
                      after normalising case and whitespace, never a prefix
  admitted_alternates {alternate MPN: {maker, lcsc, for: [primary MPNs],
                      evidence, approved}}; only these clear single_source.
                      approved is the literal boolean true (not "yes"),
                      every or entry is the exact MPN of a native
                      symbol, maker/lcsc/evidence are non-empty strings
  candidates          {MPN or MPN prefix ending in '*': text}: alternates
                      under evaluation (never clear single_source)

``--check`` (CI) regenerates in memory and fails with
  CATALOG_DRIFT     catalog.csv differs from a fresh build
  CATALOG_SNAPSHOT  snapshot metadata invalid: source; fetched_utc an
                    ISO-8601 Z timestamp that parses as a real date/time
                    and is not in the future; parts map whose values are a
                    row list or exactly {error: non-empty text}; each row
                    with library in {base, expand}, stock an integer >= 0
                    (not a bool, not a string), lcsc C<digits>
  CATALOG_COVERAGE  an on-board symbol without Manufacturer/MPN
  CATALOG_QUERY     the MPN has no successful query in the snapshot (key
                    absent or an {error} record): "not-listed" needs a
                    query that returned a list
  CATALOG_MAKER     the symbol's LCSC code is not a row from exactly the
                    named maker (or an alias); LCSC n/a while such a row
                    exists; a maker with no alias entry
  CATALOG_CLASS     the symbol's JLC_Class disagrees with the evidence
                    (base -> basic; expand with preferred true ->
                    preferred, false -> extended, flag absent -> unknown;
                    none -> not-listed).  Costing (bom_totals.py) charges
                    every placed part the extended fee, so unknown is
                    costed as Extended, the worst case.
  CATALOG_QTY       BOM_Qty_Per_Refdes (symbol field, default 1: parts per
                    reference designator, e.g. J2 = 9 single contacts on
                    one footprint) is not a positive integer, or is > 1 and
                    differs from the footprint's count of numbered plated
                    (thru_hole) pads
  CATALOG_ALT       the Alternates field names an MPN that is not an
                    admitted alternate for this part; an admitted_alternates
                    entry that is malformed (schema above)
  CATALOG_SUPPLY    the Supply field (default JLC: the assembler buys the
                    LCSC row) is not JLC or consigned.  The governed list
                    critical.yaml consigned: {MPN: {maker, distributor,
                    ruling}} decides, independently of the optional
                    fields: a listed part must say Supply consigned with a
                    non-placeholder Supply_Note quoting the ruling; a
                    consigned symbol not on the list, a listed MPN with no
                    symbol, or a malformed entry fails.  The catalog's
                    supply column comes from the list.
  CATALOG_YAML      a sourcing.yaml text value contains what looks like a
                    swallowed key ("<MPN>: >-" or "<MPN>: |" inside a folded
                    scalar: an indentation slip that merges one entry into
                    the previous one; 738580e review 4)
"""
from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import strictyaml  # noqa: E402
from kisexp import find, find_all, parse  # noqa: E402

CLASS = {"base": "basic", "expand": "extended"}
ISO_Z = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
# Authorised-distributor stock: Digi-Key (digikey.com/.ca) and Mouser
# returned 403 / captcha to both the laptop and builder.mi on 2026-12-14 PT
# and no API key is stored (open question Q-M2-1).  Recorded, not guessed.
AUTH = "not retrieved: Digi-Key 403 / Mouser captcha 2026-12-14 PT; Digi-Key API pending (Q-M2-1)"
COLS = ["symbol", "manufacturer", "mpn", "footprint", "hand_class", "lcsc", "lcsc_maker_ok",
        "jlc_library", "jlc_stock", "jlc_fetched_utc", "auth_stock", "single_source",
        "admitted_alternates", "alternate_candidates", "bom_qty_per_refdes", "supply", "flags"]
SUPPLY = ("JLC", "consigned")


def norm(s):
    return " ".join(str(s).lower().split())


def jlc_class(row):
    """lead ruling (#10, e9a27b4 review 2): the class is what the snapshot
    shows explicitly.  base -> basic; expand with preferred true -> preferred;
    expand with preferred false -> extended; expand without a boolean
    preferred flag (older snapshots) -> unknown.  Costing treats unknown as
    Extended, the worst case."""
    lib = row.get("library")
    if lib == "base":
        return "basic"
    if lib == "expand":
        pf = row.get("preferred")
        if pf is True:
            return "preferred"
        if pf is False:
            return "extended"
    return "unknown"


PLACEHOLDER = re.compile(r"(tbd|tbc|todo|fixme|xxx|n/?a|none|null|pending|unknown|\?+|-+|\.+)", re.I)


def placeholder(s):
    s = str(s or "").strip()
    return not s or PLACEHOLDER.fullmatch(s) is not None or re.search(r"\b(TBD|TODO|TBC)\b", s, re.I) is not None


RULING = re.compile(r"#\d+ \d{6,}")


def load_governed(lib, bad):
    """critical.yaml consigned: {MPN: {maker, distributor, ruling}} (e9a27b4
    review 1).  -> the valid entries; a malformed entry is a finding and is
    still governed (so its part cannot slip back to JLC)."""
    p = lib / "critical.yaml"
    d = strictyaml.load(p.read_text()) if p.exists() else None
    g = d.get("consigned") if isinstance(d, dict) else None
    if g is None:
        bad.append("CATALOG_SUPPLY: critical.yaml has no consigned: map (the governed consigned-supply list)")
        return {}
    if not isinstance(g, dict):
        bad.append("CATALOG_SUPPLY: critical.yaml consigned must be a map of MPN -> {maker, distributor, ruling}")
        return {}
    out = {}
    keys = {"status", "maker", "distributor", "ruling", "changes"}
    for mpn, e in g.items():
        e = e if isinstance(e, dict) else {}
        why = [k for k in ("maker", "distributor", "ruling") if placeholder(e.get(k))]
        if not why and not RULING.fullmatch(str(e["ruling"]).strip()):
            why.append(f"ruling {e['ruling']!r} is not '#<issue> <comment id>'")
        if set(e) - keys:
            why.append(f"unknown keys {sorted(set(e) - keys)}")
        if e.get("status") not in ("active", "removed"):
            why.append(f"status {e.get('status')!r} is not active or removed")
        if why:
            bad.append(f"CATALOG_SUPPLY: critical.yaml consigned {mpn}: missing/placeholder/invalid {why}")
        if e.get("status") == "removed":
            # an authorised removal (lib_check CONSIGN_POLICY verifies the
            # POLICY-CHANGE comment); the entry stays, the part is JLC again
            continue
        out[str(mpn)] = {k: str(e.get(k) or "").strip() for k in ("maker", "distributor", "ruling")}
    return out


def native_parts(lib, bad):
    tree = parse((lib / "thermostat.kicad_sym").read_text())
    for sym in find_all(tree, "symbol"):
        if find(sym, "power") is not None:
            continue
        ob = find(sym, "on_board")
        if ob is not None and str(ob[1]) == "no":
            continue
        pr = {str(p[1]): str(p[2]) for p in find_all(sym, "property")}
        name = str(sym[1])
        if not pr.get("MPN", "").strip() or not pr.get("Manufacturer", "").strip():
            bad.append(f"CATALOG_COVERAGE: {name}: on-board symbol without Manufacturer/MPN")
            continue
        yield name, pr


def row_ok(r):
    st = r.get("stock") if isinstance(r, dict) else None
    return (isinstance(r, dict) and r.get("library") in CLASS and type(st) is int and st >= 0
            and isinstance(r.get("lcsc"), str) and re.match(r"^C\d+$", r["lcsc"]) is not None
            and ("preferred" not in r or type(r["preferred"]) is bool)
            and isinstance(r.get("manufacturer"), str))


def check_snapshot(snap, ev, bad):
    ok = True
    if not isinstance(snap, dict) or not str(snap.get("source") or "").strip():
        bad.append(f"CATALOG_SNAPSHOT: {ev.name}: no source")
        ok = False
    fu = snap.get("fetched_utc") if isinstance(snap, dict) else None
    when = None
    if isinstance(fu, str) and ISO_Z.match(fu):
        try:
            when = datetime.datetime.strptime(fu, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            when = None
    if when is None:
        bad.append(f"CATALOG_SNAPSHOT: {ev.name}: fetched_utc {fu!r} is not a real ISO-8601 Z timestamp")
        ok = False
    elif when > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1):
        bad.append(f"CATALOG_SNAPSHOT: {ev.name}: fetched_utc {fu} is in the future")
        ok = False
    if not isinstance(snap, dict) or not isinstance(snap.get("parts"), dict):
        bad.append(f"CATALOG_SNAPSHOT: {ev.name}: no parts map")
        return False
    for mpn, rows in snap["parts"].items():
        if isinstance(rows, dict):
            if set(rows) != {"error"} or not isinstance(rows["error"], str) or not rows["error"].strip():
                bad.append(f"CATALOG_SNAPSHOT: {ev.name}: {mpn}: a non-list result must be exactly "
                           f"{{error: text}}, got {rows}")
                ok = False
            continue
        if not isinstance(rows, list):
            bad.append(f"CATALOG_SNAPSHOT: {ev.name}: {mpn}: result is {type(rows).__name__}, "
                       "not a row list or {error}")
            ok = False
            continue
        for r in rows:
            if not row_ok(r):
                bad.append(f"CATALOG_SNAPSHOT: {ev.name}: {mpn}: malformed row {r} (library base|expand, "
                           "stock int >= 0, lcsc C<digits>)")
                ok = False
    return ok


def check_admitted(admitted, native_mpns, bad):
    """admitted_alternates schema; -> {alt MPN: entry} of the valid ones"""
    good = {}
    if not isinstance(admitted, dict):
        bad.append("CATALOG_ALT: sourcing.yaml admitted_alternates must be a map")
        return good
    for alt, ent in admitted.items():
        why = []
        if not isinstance(ent, dict):
            why.append("entry is not a map")
            ent = {}
        if ent.get("approved") is not True:
            why.append(f"approved {ent.get('approved')!r} is not the boolean true")
        tgt = ent.get("for")
        if not isinstance(tgt, list) or not tgt or not all(isinstance(x, str) and x for x in tgt):
            why.append("for must be a non-empty list of exact primary MPNs")
        else:
            miss = [x for x in tgt if x not in native_mpns]
            if miss:
                why.append(f"for names {miss}, not the exact MPN of any native symbol")
        for k in ("maker", "lcsc", "evidence"):
            if not isinstance(ent.get(k), str) or not ent.get(k).strip():
                why.append(f"{k} missing or not text")
        if why:
            bad.append(f"CATALOG_ALT: admitted alternate {alt}: " + "; ".join(why))
        else:
            good[alt] = ent
    return good


def reconcile(rows):
    """31d91a0 review F3: rows merged from several spellings may carry the
    same LCSC code.  Rows that agree on maker, library class and stock are
    one row (deduplicated, first kept); rows that disagree on any of them are
    contradictory evidence: every row of that code is dropped and the code
    is returned as a conflict, so list order never decides the claim.
    -> (rows, [(lcsc, [(maker, library, stock), ...])])"""
    by = {}
    for r in rows:
        if row_ok(r):
            by.setdefault(r["lcsc"], []).append(r)
    bad = {}
    for code, rs in by.items():
        keys = {(norm(r["manufacturer"]), r["library"], r["stock"], r.get("preferred")) for r in rs}
        if len(keys) > 1:
            bad[code] = sorted(keys, key=str)
    out, kept = [], set()
    for r in rows:
        if not row_ok(r):
            out.append(r)  # never evidence (row_ok filters it later)
            continue
        if r["lcsc"] in bad or r["lcsc"] in kept:
            continue
        kept.add(r["lcsc"])
        out.append(r)
    return out, sorted(bad.items())


def plated_pads(lib, fp_field):
    """numbered thru_hole pads of thermostat:<name> (None if unreadable)"""
    lname, _, fname = fp_field.partition(":")
    p = lib / "thermostat.pretty" / f"{fname}.kicad_mod"
    if lname != "thermostat" or not p.exists():
        return None
    return sum(1 for pad in find_all(parse(p.read_text()), "pad")
               if len(pad) > 2 and str(pad[1]).strip() and str(pad[2]) == "thru_hole")


def bom_qty(lib, name, f, bad):
    """lead ruling (#10, J2): parts per refdes; > 1 only where one footprint
    carries that many single-contact parts, so it must equal the plated pads"""
    raw = f.get("BOM_Qty_Per_Refdes", "1").strip() or "1"
    if not re.fullmatch(r"[1-9]\d*", raw):
        bad.append(f"CATALOG_QTY: {name}: BOM_Qty_Per_Refdes {raw!r} is not a positive integer")
        return raw
    if int(raw) > 1:
        n = plated_pads(lib, f.get("Footprint", ""))
        if n != int(raw):
            bad.append(f"CATALOG_QTY: {name}: BOM_Qty_Per_Refdes {raw} but footprint {f.get('Footprint')} "
                       f"has {n} numbered plated contact pad(s)")
    return raw


SWALLOWED = re.compile(r"(?:^|\s)[A-Za-z0-9][\w.,*+/-]*:\s*[>|][-+]?(?=\s|$)")


def _texts(d, where=""):
    """every string value in the sourcing map with its key path"""
    if isinstance(d, dict):
        for k, v in d.items():
            yield from _texts(v, f"{where}.{k}" if where else str(k))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from _texts(v, f"{where}[{i}]")
    elif isinstance(d, str):
        yield where, d


def build(lib, src):
    bad = []
    ev = lib / src["jlc_evidence"]
    snap = json.loads(ev.read_text())
    check_snapshot(snap, ev, bad)
    parts_map = snap.get("parts") if isinstance(snap, dict) and isinstance(snap.get("parts"), dict) else {}
    aliases = {norm(k): {norm(x) for x in (v or [])} | {norm(k)} for k, v in (src.get("maker_aliases") or {}).items()}
    parts = list(native_parts(lib, bad))
    admitted = check_admitted(src.get("admitted_alternates") or {}, {f["MPN"] for _n, f in parts}, bad)
    governed = load_governed(lib, bad)
    for g in sorted(set(governed) - {f["MPN"] for _n, f in parts}):
        bad.append(f"CATALOG_SUPPLY: critical.yaml consigned lists {g}, which no native symbol carries")
    for where, text in _texts(src):
        m = SWALLOWED.search(text)
        if m:
            bad.append(f"CATALOG_YAML: sourcing.yaml {where}: the text contains {m.group(0)!r}, a key "
                       "swallowed into the folded value above it (re-indent it as its own entry)")
    cands = src.get("candidates") or {}
    # sourcing_risk {MPN: reason}: parts the lead put on the sourcing-risk
    # list (single source, low stock); shown in the catalog flags
    risk = src.get("sourcing_risk")
    if risk is None:
        risk = {}
    if not isinstance(risk, dict) or any(not isinstance(v, str) or placeholder(v) for v in risk.values()):
        bad.append("CATALOG_RISK: sourcing_risk must map a native MPN to a non-empty reason")
        risk = {}
    for k in sorted(set(risk) - {f["MPN"] for _n, f in parts}):
        bad.append(f"CATALOG_RISK: sourcing_risk lists {k}, which no native symbol carries")
    spellings = src.get("query_spellings") or {}
    native_mpns = {f["MPN"] for _n, f in parts}
    if not isinstance(spellings, dict) or any(
            k not in native_mpns or not isinstance(v, list) or not v
            or any(not isinstance(x, str) or norm(x.replace("-", "")) != norm(k.replace("-", "")) for x in v)
            for k, v in spellings.items()):
        bad.append("CATALOG_QUERY: query_spellings must map a native MPN to a list of the same MPN "
                   "spelt without/with hyphens (no other change)")
        spellings = {}
    rows = []
    for name, f in parts:
        mpn, maker, lcsc = f["MPN"], f["Manufacturer"], f.get("LCSC", "").strip()
        flags = []
        if norm(maker) not in aliases:
            bad.append(f"CATALOG_MAKER: {name}: maker {maker!r} has no maker_aliases entry in sourcing.yaml")
        names = aliases.get(norm(maker), {norm(maker)})
        q = parts_map.get(mpn)
        # distributor spelling of the same MPN (sourcing.yaml query_spellings,
        # e.g. LCSC lists ERJ-P08J103V as ERJP08J103V): the rows of every
        # spelling count, and a failed query of any spelling is a failure
        for alt in spellings.get(mpn, []):
            qa = parts_map.get(alt)
            if not isinstance(q, list):
                break
            if not isinstance(qa, list):
                q = qa
                break
            q = q + qa
        if not isinstance(q, list):
            bad.append(f"CATALOG_QUERY: {name}: no successful query for {mpn} in {ev.name} "
                       f"({'absent' if q is None else 'error record'})")
            q, queried = [], False
        else:
            queried = True
            q, conflicts = reconcile(q)
            for code, seen in conflicts:
                bad.append(f"CATALOG_QUERY: {name}: conflicting evidence for LCSC {code} across the "
                           f"queried spellings {[mpn] + spellings.get(mpn, [])}: {seen}; neither row is "
                           "evidence until the snapshot agrees")
        # a malformed row (CATALOG_SNAPSHOT) is never evidence for anything
        match = [r for r in q if row_ok(r) and norm(r["manufacturer"]) in names]
        row = next((r for r in match if r.get("lcsc") == lcsc), None)
        if not queried:
            lib_class = "unknown"
        elif lcsc.lower() == "n/a":
            if match:
                bad.append(f"CATALOG_MAKER: {name}: LCSC n/a but evidence has {maker} row(s) "
                           f"{[r['lcsc'] for r in match]}")
            lib_class = "not-listed"
        elif row is None:
            bad.append(f"CATALOG_MAKER: {name}: LCSC {lcsc} is not a {maker} row for {mpn} in {ev.name}")
            lib_class = "unknown"
        else:
            lib_class = jlc_class(row)
        if (row is not None or lib_class == "not-listed") and f.get("JLC_Class") != lib_class:
            bad.append(f"CATALOG_CLASS: {name}: JLC_Class {f.get('JLC_Class')!r} != evidence {lib_class!r}")
        stock = row["stock"] if row else ""
        if row is not None and stock < 100:
            flags.append(f"LCSC stock {stock} < 100")
        if row is not None and stock == 0:
            flags.append("no LCSC stock")
        alt_field = f.get("Alternates", "").strip()
        listed = [] if norm(alt_field) in ("", "none") else [a.strip() for a in alt_field.split(";") if a.strip()]
        ok_alts = []
        for a in listed:
            ent = admitted.get(a)
            if not isinstance(ent, dict) or mpn not in ent["for"] or ent.get("approved") is not True:
                bad.append(f"CATALOG_ALT: {name}: Alternates names {a!r}, not an admitted alternate for {mpn}")
            else:
                ok_alts.append(a)
        cand = cands.get(mpn) or next((v for k, v in cands.items()
                                       if k.endswith("*") and mpn.startswith(k[:-1])), "")
        supply = f.get("Supply", "").strip() or "JLC"
        note = f.get("Supply_Note", "").strip()
        gov = governed.get(mpn)
        if supply not in SUPPLY:
            bad.append(f"CATALOG_SUPPLY: {name}: Supply {supply!r} not in {SUPPLY}")
        elif gov is not None:
            # e9a27b4 review 1: the governed list decides, not the optional fields
            if supply != "consigned":
                bad.append(f"CATALOG_SUPPLY: {name}: {mpn} is on the governed consigned list "
                           f"(critical.yaml, {gov['ruling']}) but the symbol says Supply {supply!r}"
                           f"{' (field missing)' if not f.get('Supply', '').strip() else ''}")
            elif placeholder(note):
                bad.append(f"CATALOG_SUPPLY: {name}: consigned Supply_Note {note!r} is blank or a placeholder")
            elif gov["ruling"] not in note:
                bad.append(f"CATALOG_SUPPLY: {name}: Supply_Note does not quote the governing ruling "
                           f"{gov['ruling']!r} (critical.yaml consigned)")
        elif supply == "consigned":
            bad.append(f"CATALOG_SUPPLY: {name}: Supply consigned but {mpn} is not on the governed "
                       "consigned list (critical.yaml consigned; needs a lead ruling)")
        elif note:
            bad.append(f"CATALOG_SUPPLY: {name}: Supply_Note on a JLC-supplied part")
        if gov is not None and norm(gov["maker"]) not in names:
            bad.append(f"CATALOG_SUPPLY: {name}: governed maker {gov['maker']!r} is not the symbol maker {maker!r}")
        if mpn in risk:
            flags.append(f"sourcing risk: {' '.join(str(risk[mpn]).split())}")
        if gov is not None:
            flags.append("consigned")
            supply_col = f"consigned: {gov['maker']} via {gov['distributor']} ({gov['ruling']})"
        else:
            supply_col = "JLC"
        rows.append({
            "symbol": name, "manufacturer": maker, "mpn": mpn, "footprint": f.get("Footprint", ""),
            "hand_class": f.get("Hand_Class", ""), "lcsc": lcsc, "lcsc_maker_ok": "yes" if row else "n/a",
            "jlc_library": lib_class, "jlc_stock": stock, "jlc_fetched_utc": snap.get("fetched_utc", ""),
            "auth_stock": AUTH, "single_source": "no" if ok_alts else "yes",
            "admitted_alternates": "; ".join(ok_alts), "alternate_candidates": cand,
            "bom_qty_per_refdes": bom_qty(lib, name, f, bad),
            "supply": supply_col,
            "flags": "; ".join(flags)})
    rows.sort(key=lambda r: r["symbol"])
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
    src = strictyaml.load((lib / "sourcing.yaml").read_text())
    text, bad = build(lib, src)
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
