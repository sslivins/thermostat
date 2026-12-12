"""Gate 2a delta round 4, finding 6: scripted consistency check.

String/key matching only. It does not judge engineering content; it
proves that the operative registers, tables and limits are stated the
same way everywhere and that withdrawn values do not appear as live text.

Run from the repo root (or with DOCS=<path to docs>):
    python hardware/power/consistency.py > hardware/power/consistency.out.md
"""
import os
import re
import sys

DOCS = os.environ.get("DOCS", os.path.join(os.path.dirname(__file__), "..", "..", "docs"))
F = {
    "contract": "interface-contract.md",
    "parts": "parts-selection.md",
    "power": "deltas/power-architecture-v7.9-rework-delta.md",
    "bench": "deltas/bench-plan-v8.9-rework-delta.md",
    "buffer": "energy-buffer.md",
    "bom": "../hardware/bom/bom-v0.csv",
}
TXT = {}
for k, f in F.items():
    with open(os.path.join(DOCS, f), encoding="utf-8") as fh:
        TXT[k] = fh.read().replace("\r\n", "\n").split("\n")

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))


def section(lines, start_re, end_re):
    """Lines after the heading matching start_re up to the next heading matching end_re."""
    out, on = [], False
    for ln in lines:
        if on and re.match(end_re, ln):
            break
        if on:
            out.append(ln)
        if not on and re.match(start_re, ln):
            on = True
    return out


def table_rows(lines):
    return [ln.strip() for ln in lines if ln.strip().startswith("|")]


def first_cell(row):
    c = [x.strip() for x in row.strip("|").split("|")]
    return c[0] if c else ""


# 1. Gate 2b registers: contract §12a == parts-selection §18.11 (table rows, by key and full row)
c12a = table_rows(section(TXT["contract"], r"^## 12a\.", r"^## "))
p1811 = table_rows(section(TXT["parts"], r"^### 18\.11 ", r"^##+ "))
keys_c = [first_cell(r) for r in c12a]
keys_p = [first_cell(r) for r in p1811]
check("1a register keys equal (contract §12a vs parts §18.11)", keys_c == keys_p,
      f"{len(keys_c)} rows; only-contract={sorted(set(keys_c)-set(keys_p))} only-parts={sorted(set(keys_p)-set(keys_c))}")
diff = [first_cell(a) for a, b in zip(c12a, p1811) if a != b]
check("1b register rows byte-identical", not diff and len(c12a) == len(p1811), f"differing rows: {diff}")
for must in ["H-RS", "H-L5a", "H-L5b", "H-L5c", "H-PFBIO", "O16", "O17", "O19", "O21", "O22"]:
    check(f"1c register contains {must}", any(k.startswith(must) or must in k for k in keys_c))

# 2. DU / HU tables identical in contract §11b/§11c and parts §20.2/§20.3
for tag, cre, pre, n in [("DU", r"^## 11b\.", r"^### 20\.2 ", 10), ("HU", r"^## 11c\.", r"^### 20\.3 ", 12)]:
    cr = [r for r in table_rows(section(TXT["contract"], cre, r"^##+ ")) if re.match(r"\|\s*\**" + tag + r"\d", r)]
    pr = [r for r in table_rows(section(TXT["parts"], pre, r"^##+ ")) if re.match(r"\|\s*\**" + tag + r"\d", r)]
    ids = [re.search(tag + r"\d+", first_cell(r)).group(0) for r in cr]
    check(f"2 {tag} rows identical (contract vs parts)", cr == pr and len(cr) == n,
          f"contract {len(cr)} rows, parts {len(pr)} rows, ids {ids}")

# 3. Bench delta cites every DU in P-QB4 and HU in P-VCELL2; contract §11 and the power delta point at them
bench = "\n".join(TXT["bench"])
qb4 = "\n".join(l for l in TXT["bench"] if "P-QB4" in l)
vc2 = "\n".join(l for l in TXT["bench"] if "P-VCELL2" in l)
check("3a P-QB4 cites DU1–DU10 and the DU cases", "DU1–DU10" in qb4 and all(f"DU{i}" in qb4 for i in (2, 3, 5, 7, 8)))
check("3b P-VCELL2 cites HU1–HU12 and the HU cases", "HU1–HU12" in vc2 and all(f"HU{i}" in vc2 for i in (3, 5, 6, 7, 8)))
c11 = "\n".join(section(TXT["contract"], r"^## 11\. ", r"^## "))
check("3c contract §11 points to §11b and §11c", "§11b" in c11 and "§11c" in c11)
pw = "\n".join(TXT["power"])
check("3d power delta points to DU and HU tables", "DU" in pw and "HU" in pw and "§11b" in pw and "§11c" in pw)
eb = "\n".join(TXT["buffer"])
check("3e energy-buffer points to DU1–DU10 and HU1–HU12", "DU1–DU10" in eb and "HU1–HU12" in eb)
pfb = "\n".join(l for l in TXT["bench"] if l.startswith("| **P-PFB**"))
check("3f P-PFB (f) tests HU12 (PFB_OK MCU read)", "HU12" in pfb and "(f, rev 4" in pfb)

# 4. Operative key values present where they must be
KEYS = {
    "contract": ["HOLD_TRIP", "= MODE", "3.55 In", "44.7 A", "45.7 J", "400 ms", "2.420", "2.338",
                 "≥ 258 s", "≥ 310 s", "FW-L5-WAKE", "17 dBm", "45 cd/m²", "16 VA", "17 VA", "3.25 VA",
                 "≤ 37.3", "2.70 V", "PFB_OK", "U101", "H-PFBIO", "HU12"],
    "power": ["HOLD_TRIP", "MODE", "3.55 In", "44.7 A", "45.7 J", "400 ms", "≥ 258 s", "≥ 310 s",
              "FW-L5-WAKE", "2.70 V"],
    "bench": ["3.55 In", "44.7 A", "45.7 J", "400 ms", "2.420", "2.338", "TP-PL1", "TP-PL2", "TP-PL3",
              "TP-PL4", "(+20, +39)", "≤ 37.3", "1.87 s", "3.06 s", "HOLD_TRIP charges on MODE"],
    "parts20": ["HOLD_TRIP", "3.55 In", "44.7 A", "45.7 J", "400 ms", "2.420", "2.338", "FW-L5-WAKE",
                "≤ 37.3", "2.70 V", "1.87 s", "3.06 s", "U101", "H-PFBIO", "HU12"],
    "bom": ["U101", "SN74LVC1G17DBVR", "44.7 A", "I_r >= 2.5 A", "4.24 A"],
}
p20 = section(TXT["parts"], r"^## 20\. ", r"^## ")
src = {"bom": "\n".join(TXT["bom"]), "contract": "\n".join(TXT["contract"]), "power": pw, "bench": bench, "parts20": "\n".join(p20)}
for doc, keys in KEYS.items():
    miss = [k for k in keys if k not in src[doc]]
    check(f"4 key values present in {doc}", not miss, f"missing {miss}")

# 5. Stale strings absent as live text. A line that also says it is withdrawn/superseded,
#    or shows an old → new change, is a record, not live text.
STALE = ["265 s", "τ ≈ 19 ms", "≥ 150 ms", "4.17 In", "25.8 A", "carries no current", "R_S carries 0",
         "without starting the timer", "does not start the timer", "V_BR ≥ 3.16", "0.68 W bound",
         "reads 0 V within", "no BT1 debit", "3.81 A", "I_r >= 1 A", "16.2 A rms", "I_r ≥ 1 A"]
MARK = re.compile(r"withdrawn|superseded|supersedes|→|~~|was |replaces|replaced|instead of|not \"|no longer|\(now ", re.I)
scopes = {
    "contract": TXT["contract"],
    "power": TXT["power"],
    "bench": TXT["bench"],
    "buffer": TXT["buffer"],
    "bom": TXT["bom"],
    "parts §18.11": section(TXT["parts"], r"^### 18\.11 ", r"^##+ "),
    "parts §20": p20,
}
for name, lines in scopes.items():
    hits = []
    # Context: a table row is its own context; prose uses its whole paragraph
    # (blank-line or list-item delimited), so a withdrawal note spanning lines counts.
    ctx, para = [], []
    for ln in lines + [""]:
        row = ln.strip().startswith("|")
        item = re.match(r"\s*([-*]|\d+\.) ", ln) is not None
        if row or not ln.strip() or item:
            ctx.extend((p, " ".join(para)) for p in para)
            para = []
            if row:
                ctx.append((ln, ln))
            elif item:
                para = [ln]
        else:
            para.append(ln)
    if name == "bom":  # CSV: each row is its own context
        ctx = [(ln, ln) for ln in lines]
    for ln, context in ctx:
        for s in STALE:
            if s in ln and not MARK.search(context):
                hits.append(f"{s!r}: {ln.strip()[:90]}")
    check(f"5 no live stale strings in {name}", not hits, "; ".join(hits[:6]))

# report
print("# consistency.py output (Gate 2a delta round 4, finding 6)\n")
print("String/key checks only; a PASS is not an engineering review.\n")
print("| # | Check | Result | Detail |\n|---|---|---|---|")
for i, (n, ok, d) in enumerate(results, 1):
    print(f"| {i} | {n} | {'PASS' if ok else 'FAIL'} | {d.replace('|', '/')} |")
nf = sum(1 for _, ok, _ in results if not ok)
print(f"\n**{len(results) - nf} PASS, {nf} FAIL.**")
sys.exit(1 if nf else 0)
