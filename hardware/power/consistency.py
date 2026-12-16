"""Gate 2a delta rounds 4-11: scripted consistency check (finding 6 of round 4, finding 4 of round 5, rounds 6-11).

What it checks (and only this; a PASS is not an engineering review):
  1. Gate 2b registers: contract §12a and parts-selection §18.11 are byte-identical.
  2. DU1-DU10 and HU1-HU14: unique IDs (word-boundary match, so DU10 never satisfies DU1), the
     contract §11b/§11c and parts §20.2/§20.3 rows are byte-identical.
  3. Bench linkage: every DU ID has a tagged clause in P-QB4 and every HU ID in P-VCELL2
     (HU11 -> P-CHGINH, HU12 -> P-PFB (f)).
  4. Semantic values per ID: a curated set of number+unit values per DU/HU row must appear in the
     contract row, the parts row and the bench clause; every number+unit in a bench clause must
     also appear in the contract row for that ID (or in a named, reasoned allow-list).
  5. DU3 traffic rule: the legal pattern set parsed from contract DU3 equals the set the bench DU3
     clause runs as legal; any "2 x 6" mention anywhere must be marked stress/not legal/bound.
  6. Operative envelope and CH1 values: key numbers present in contract §11/§11a, power delta,
     bench, parts §21/§22/§23 and the model outputs round5/6/7.out.md (round-7 O18 joint bound, H-RS-ST); CH1 arithmetic (16.62 + E_VBUS = 16.85,
     budget table sums to the stated linear sum).
  7. Withdrawn values absent as live text (a line whose row/paragraph marks it withdrawn or
     superseded is a record, not live text).
  8. Negative controls: planted contradictions must each make the check fail.

Not checked: free prose outside the named rows/sections, whether numbers are physically right,
units written in words, values in figures or CSV columns other than the named rows.

Run from the repo root (or with DOCS=<path to docs>):
    python hardware/power/consistency.py > hardware/power/consistency.out.md
"""
import cmath
import copy
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.environ.get("DOCS", os.path.join(HERE, "..", "..", "docs"))
F = {
    "contract": "interface-contract.md",
    "parts": "parts-selection.md",
    "power": "deltas/power-architecture-v7.9-rework-delta.md",
    "bench": "deltas/bench-plan-v8.9-rework-delta.md",
    "buffer": "energy-buffer.md",
    "bom": "../hardware/bom/bom-v0.csv",
    "model": "../hardware/power/round5.out.md",
    "model6": "../hardware/power/round6.out.md",
    "model7": "../hardware/power/round7.out.md",
    "model8": "../hardware/power/round8.out.md",
    "model9": "../hardware/power/round9.out.md",
    "model10": "../hardware/power/round10.out.md",
    "model11": "../hardware/power/round11.out.md",
    "cr1": "../hardware/power/cr1.out.md",
    "bench88": "deltas/bench-plan-v8.8-buffer-delta.md",
    "cr3doc": "cr3-radar.md",
    "cr3": "../hardware/power/cr3_radar.out.md",
    "bench90": "deltas/bench-plan-v9.0-cr3-radar-delta.md",
    "ux": "ux-direction.md",
    "ocplan": "cr3-va-fault-plan.md",
    "ocp": "../hardware/power/va_fault_plan.out.md",
}


def load():
    t = {}
    for k, f in F.items():
        with open(os.path.join(DOCS, f), encoding="utf-8") as fh:
            t[k] = fh.read().replace("\r\n", "\n").split("\n")
    return t


def section(lines, start_re, end_re):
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


def cells(row):
    # split on unescaped pipes
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def first_cell(row):
    c = cells(row)
    return c[0] if c else ""


QTY = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s?(ms|µs|mV|mA|µF|dBm|cd/m²|kΩ|Ω|°C|K/W|A²s|In|V|A|W|J|s|%)(?![A-Za-z0-9²])")


def qty(text):
    return {f"{n} {u}" for n, u in QTY.findall(text)}


def ctx_units(lines):
    """(line, context) pairs: a table row is its own context; prose uses its paragraph or list item."""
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
    return ctx


# ---- curated per-ID values (number + unit) that must appear in contract, parts and bench -------
REQ = {
    "DU1": {"1.06 V", "45 cd/m²", "90 %"},
    "DU2": set(),
    "DU3": {"10 ms", "200 ms", "5 ms", "6 ms", "50 ms", "95 ms", "2.70 V"},
    "DU4": {"340 mA"},
    "DU5": {"100 ms", "110 ms", "150 ms", "20 ms", "2.929 V", "120 ms", "130 ms"},
    "DU6": {"1.02 V"},
    "DU7": set(),
    "DU8": {"1 ms", "2.70 V", "2.798 V", "16.90 V", "100 ms", "373 ms", "713 ms", "800 ms", "816 ms"},
    "DU9": {"5 ms", "400 ms"},
    "DU10": set(),
    "HU1": set(),
    "HU2": {"100 ms"},
    "HU3": {"400 ms"},
    "HU4": set(),
    "HU5": {"100 ms", "1 ms", "60 mV", "600 s"},
    "HU6": {"10 s"},
    "HU7": {"1.60 s"},
    "HU8": {"10 s"},
    "HU9": set(),
    "HU10": {"10 s"},
    "HU11": {"17.0 V", "17.4 V", "1 s", "10 s"},
    "HU12": {"10.31 V", "0.53 V", "100 ms", "63 ms", "1666 ms", "1841 ms", "183 ms", "175 ms", "10 ms", "1786 ms", "15 ms"},
    "HU13": {"10 s", "60 mV"},
    "HU14": {"2.3 s", "10 s"},
}
# exact phrases (where a bare number+unit is not specific enough) required in contract, parts and bench
REQP = {"HU13": ["origin + 10 s"], "DU8": ["≤ 1 ms"], "DU5": ["≤ 110 ms", "≤ 150 ms", "late-ready"], "HU7": ["1.30–1.60 s"]}
# bench values that legitimately do not appear in the contract row (test conditions, other rows)
ALLOW = {
    "DU1": {"20 µs", "2 %", "1 s", "1 ms", "15 min", "0 V", "17.5 VAC"},  # DU8 pulse cost; averaging windows
    "DU3": {"6 ms"},
    "DU5": {"0 V", "10 ms", "1.232 W", "1.30 W", "1.300 W", "30 ms"},  # set-up; poll tolerance; stale-sample hook
    "DU6": {"2.70 V", "300 ms", "10 s"},  # V_BR floor from DU7; forcing pattern
    "DU7": {"0 V"},
    "DU8": {"470 µF", "20 %", "17.5 VAC", "30 ms", "1.02 V", "16.85 V", "60 ms", "3 s", "16 ms", "5 ms"},  # CR-1 re-arm test set-up; store floor
    "DU10": {"1.30 W", "1.232 W"},
    "HU3": {"1.10 V", "1.031 V", "2.420 V"},
    "HU4": {"2.338 V"},
    "HU5": {"750 kΩ"},
    "HU7": {"0.5 s", "1.30 s"},
    "HU14": {"10 s"},
    "HU12": {"16 ms", "14 ms"},  # Q-FW-54 missed-poll test gaps either side of the 15 ms rule
}


def tagged_segments(row, tag):
    """Map ID -> text of every **ID:** / **ID** clause in a bench row, cut at the next tag or cell end."""
    out = {}
    for cell in cells(row):
        ms = list(re.finditer(r"\*\*(" + tag + r"\d+):?\*\*", cell))
        for i, m in enumerate(ms):
            end = ms[i + 1].start() if i + 1 < len(ms) else len(cell)
            out.setdefault(m.group(1), []).append(cell[m.end():end])
    return {k: " ".join(v) for k, v in out.items()}


def legal_set(text):
    return {re.sub(r"\s+", " ", m) for m in re.findall(r"\d\s?×\s?\d|\d\s?\+\s?\d", text)}


STALE = ["265 s", "τ ≈ 19 ms", "≥ 150 ms", "4.17 In", "25.8 A", "carries no current", "R_S carries 0",
         "without starting the timer", "does not start the timer", "V_BR ≥ 3.16", "0.68 W bound",
         "reads 0 V within", "no BT1 debit", "3.81 A", "I_r >= 1 A", "16.2 A rms", "I_r ≥ 1 A",
         "45.7 J", "5.97 W", "4.52 In", "100 kΩ pull-down", "100 k PFB_OK pull-down", "≤ 12 ms per 200 ms",
         "16.72 V", "HU1–HU12", "≥ 800 µF sheds",
         "29.5 A", "23.5 A", "τ_T ≤ 20 s", "T_m > 162 °C", "110 °C fallback",
         "HDT ≥ 130 °C", "T_m ≥ 190 °C", "fires above 4.32 In",
         "T_m ≥ 200 °C", "PL1 ≤ 117.6 °C", "68.5 J", "0 if the window completed",
         "proven maximum", "Proven in-scope residual maximum", "and any transition:",
         "I_F1 ≥ 2.773 In pointwise", "floor I_F1 ≥ 2.773 In",
         "LL_OK has been high", "Valid while Q_CELL stays open", "stays valid while Q_CELL stays open",
         "22 sheds at the 293 ms re-arm bound", "9 worst-case sheds with the DU8 retry", "a pending read-back is awaited", "≤ 831 ms"]
MARK = re.compile(r"withdrawn|superseded|supersedes|→|~~|was |replaces|replaced|instead of|not \"|no longer|"
                  r"\(now |rev 5: |v0\.9c: HU1–HU14|historical", re.I)


def stale_units(ln, cx):
    """A table row is judged per sentence/clause (a marker elsewhere in a long row does not excuse a live value);
    prose keeps its paragraph or list item as context."""
    if ln.strip().startswith("|"):
        return [(c, c) for c in re.split(r"(?<=[.;])\s+|\s\|\s", ln)]
    return [(ln, cx)]


def run_checks(T):
    res = []

    def check(name, ok, detail=""):
        res.append((name, bool(ok), detail))

    C = "\n".join(T["contract"])
    # 1. registers
    c12a = table_rows(section(T["contract"], r"^## 12a\.", r"^## "))
    p1811 = table_rows(section(T["parts"], r"^### 18\.11 ", r"^##+ "))
    check("1a register keys equal (contract §12a vs parts §18.11)",
          [first_cell(r) for r in c12a] == [first_cell(r) for r in p1811], f"{len(c12a)} rows")
    diff = [first_cell(a) for a, b in zip(c12a, p1811) if a != b]
    check("1b register rows byte-identical", not diff and len(c12a) == len(p1811), f"differing: {diff}")
    keys_c = [first_cell(r) for r in c12a]
    for must in ["H-RS", "H-RS-ST", "H-RS-PULSE", "H-L5a", "H-L5b", "H-L5c", "H-PFBIO", "O16", "O17", "O19", "O21", "O22",
                 "H-RAD", "H-RAD-REG", "H-CR3-ISO", "H-CR3-FS", "H-CR3-ABS"]:
        check(f"1c register contains {must}", any(must in k for k in keys_c))

    # 2. DU/HU tables: unique IDs, counts, identical copies
    rows = {}
    for tag, cre, pre, n in [("DU", r"^## 11b\.", r"^### 20\.2 ", 10), ("HU", r"^## 11c\.", r"^### 20\.3 ", 14)]:
        idre = re.compile(r"^\|\s*\**(" + tag + r"\d+)\b")
        cr = [r for r in table_rows(section(T["contract"], cre, r"^##+ ")) if idre.match(r)]
        pr = [r for r in table_rows(section(T["parts"], pre, r"^##+ ")) if idre.match(r)]
        ids = [idre.match(r).group(1) for r in cr]
        want = [f"{tag}{i}" for i in range(1, n + 1)]
        check(f"2a {tag} IDs unique and complete (contract)", ids == want and len(set(ids)) == len(ids), f"ids {ids}")
        check(f"2b {tag} rows identical (contract vs parts)", cr == pr, f"contract {len(cr)}, parts {len(pr)}")
        for r in cr:
            rows.setdefault(idre.match(r).group(1), {})["contract"] = r
        for r in pr:
            rows.setdefault(idre.match(r).group(1), {})["parts"] = r

    # 3. bench linkage
    qb4 = next((l for l in T["bench"] if l.startswith("| P-QB4")), "")
    vc2 = next((l for l in T["bench"] if l.startswith("| **P-VCELL2**")), "")
    chg = next((l for l in T["bench"] if l.startswith("| **P-CHGINH**")), "")
    pfb = next((l for l in T["bench"] if l.startswith("| **P-PFB**")), "")
    seg = tagged_segments(qb4, "DU")
    seg.update(tagged_segments(vc2, "HU"))
    tag_only = dict(seg)   # the tagged clauses alone (used for the bench-subset-of-contract rule)
    seg["HU11"] = seg.get("HU11", "") + " " + chg
    seg["HU12"] = seg.get("HU12", "") + " " + pfb[pfb.find("(f, rev 4"):]
    for i in list(range(1, 11)):
        check(f"3 P-QB4 has a tagged clause for DU{i}", f"DU{i}" in seg and seg[f"DU{i}"].strip())
    for i in list(range(1, 15)):
        check(f"3 P-VCELL2 has a tagged clause for HU{i}", f"HU{i}" in seg and seg[f"HU{i}"].strip())
    for row, tag, n, nm in ((qb4, "DU", 10, "P-QB4"), (vc2, "HU", 14, "P-VCELL2")):
        cl = cells(row)
        proc, pas = (cl[2], cl[3]) if len(cl) > 3 else ("", "")
        for i in range(1, n + 1):
            if (tag, i) in (("HU", 11), ("HU", 12)):
                continue
            t = rf"\*\*{tag}{i}:?\*\*"
            check(f"3 {nm} {tag}{i} tagged in both the procedure and the pass cell",
                  re.search(t, proc) and re.search(t, pas))
    check("3 P-PFB (f) carries HU12", "HU12" in pfb and "(f, rev 4" in pfb)

    # 4. semantic values per ID
    for id_, req in REQ.items():
        r = rows.get(id_, {})
        cq, pq, bq = qty(r.get("contract", "")), qty(r.get("parts", "")), qty(seg.get(id_, ""))
        miss = {d: sorted(req - q) for d, q in (("contract", cq), ("parts", pq), ("bench", bq)) if req - q}
        check(f"4a {id_} required values in contract, parts and bench", not miss, f"missing {miss}" if miss else
              f"{sorted(req)}")
        for ph in REQP.get(id_, []):
            where = [d for d, s in (("contract", r.get("contract", "")), ("parts", r.get("parts", "")),
                                    ("bench", seg.get(id_, ""))) if ph not in s]
            check(f"4c {id_} phrase {ph!r} in contract, parts and bench", not where, f"missing in {where}")
        extra = sorted(qty(tag_only.get(id_, "")) - cq - ALLOW.get(id_, set()))
        check(f"4b {id_} bench values all stated in the contract row", not extra, f"bench-only {extra}")

    # 5. DU3 traffic rule
    du3 = rows.get("DU3", {}).get("contract", "")
    m = re.search(r"Legal set(.*?)2 × 6 ms is never legal", du3)
    cset = legal_set(m.group(1)) if m else set()
    b3 = " ".join(s for s in re.split(r"(?<=[.;])\s", seg.get("DU3", "")) if not re.search(r"stress", s, re.I))
    bset = legal_set(b3)
    check("5a DU3 legal set: bench == contract", cset and bset == cset, f"contract {sorted(cset)}, bench {sorted(bset)}")
    check("5b 2 × 6 not in the legal set", "2 × 6" not in cset and "2 × 6" not in bset)
    hits = []
    for name in ("contract", "parts", "power", "bench", "buffer"):
        for ln, cx in ctx_units(T[name]):
            for mm in re.finditer(r"2\s?×\s?6\b", ln):
                if not re.search(r"stress|not legal|never legal|bound|superseded|withdrawn", cx, re.I):
                    hits.append(f"{name}: {ln.strip()[:80]}")
    check("5c every 2 × 6 mention is marked stress / not legal", not hits, "; ".join(hits[:4]))

    # 6. operative envelope and CH1
    fault = next((l for l in T["contract"] if l.startswith("| **Fault protection")), "")
    r13 = next((l for l in T["power"] if l.startswith("| R13 |")), "")
    pfuse = next((l for l in T["bench"] if l.startswith("| **P-FUSE**")), "")
    prs = next((l for l in T["bench"] if l.startswith("| **P-RS**")), "")
    p21 = "\n".join(section(T["parts"], r"^## 21\. ", r"^## "))
    p22 = "\n".join(section(T["parts"], r"^## 22\. ", r"^## "))
    model = "\n".join(T["model"])
    model6 = "\n".join(T["model6"])
    model7 = "\n".join(T["model7"])
    p23 = "\n".join(section(T["parts"], r"^## 23\. ", r"^## "))
    p24 = "\n".join(section(T["parts"], r"^## 24\. ", r"^## "))
    model8 = "\n".join(T["model8"])
    p25 = "\n".join(section(T["parts"], r"^## 25\. ", r"^## "))
    model9 = "\n".join(T["model9"])
    p26 = "\n".join(section(T["parts"], r"^## 26\. ", r"^## "))
    model10 = "\n".join(T["model10"])
    p27 = "\n".join(section(T["parts"], r"^## 27\. ", r"^## "))
    model11 = "\n".join(T["model11"])
    env = ["3.55 In", "4.32 In", "49.5 J", "87.0 J", "383 °C", "219 °C", "210 °C", "110.6 °C", "0.379", "123 °C",
           "138 °C", "main-bridge diode short", "9.24 W", "double fault", "τ_T ≤ 10 s", "H-RS-ST"]
    for nm, txt, keys in (("contract §11 fault row", fault, env), ("power R13", r13, env),
                          ("parts §21 + §22 + §23 + §24", p21 + "\n" + p22 + "\n" + p23 + "\n" + p24, env + ["31.0 A", "1786 ms"]),
                          ("model round8.out.md", model8, ["87.0", "383 degC", "219 degC", "210 degC", "110.6 degC",
                                                           "0.379", "main-bridge diode short", "1786", "102.5 degC", "107.7 degC"]),
                          ("model round7.out.md", model7, ["351 degC", "208 degC", "200 degC", "117.6 degC", "123 degC",
                                                           "1841 ms", "183 ms", "late-ready", "85.6 J"]),
                          ("model round6.out.md", model6, ["61.9", "314 degC", "197 degC", "190 degC", "113 degC",
                                                           "tau_T <= 10 s", "31.00 A", "H-RS-ST", "315.14"]),
                          ("bench P-FUSE", pfuse, ["3.55 In", "4.32 In", "49.5 J", "44.7 A"]),
                          ("bench P-RS", prs, ["τ_T ≤ 10 s", "115 °C", "118 °C", "TP-PL1 ≤ 118 °C on T2 (calc ≤ 107.7 °C)", "138 °C", "110.6 °C", "107.7 °C", "102.5 °C", "0.379", "210 °C", "+52.8", "no flame", "T2 + main-bridge diode short", "H-RS-ST", "TP-PL1", "TP-PL4", "70 °C", "RTI − 10 K", "HDT(0.45 MPa) − 15 K"]),
                          ("model round5.out.md", model, ["4.32 In", "3.55 In", "49.5 J", "E_VBUS"])):
        miss = [k for k in keys if k not in txt]
        check(f"6a envelope values in {nm}", not miss, f"missing {miss}")
    c11a = "\n".join(section(T["contract"], r"^## 11a\.", r"^## "))
    r19 = next((l for l in T["power"] if l.startswith("| R19 |")), "")
    for nm, txt, keys in (("contract §11a", c11a, ["E_VBUS = 0.23 V", "16.85 V", "105 kΩ / 5.00 kΩ", "FW-VBUS-BURST"]),
                          ("power R19", r19, ["E_VBUS 0.23 V", "16.85 V", "105 kΩ / 5.00 kΩ"]),
                          ("bench P-CHGINH", chg, ["0.23 V", "16.85 V", "16.70 V", "17.0 V"]),
                          ("parts §21", p21, ["E_VBUS", "0.23 V", "16.85 V"])):
        miss = [k for k in keys if k not in txt]
        check(f"6b CH1 values in {nm}", not miss, f"missing {miss}")
    r20 = next((l for l in T["power"] if l.startswith("| R20 |")), "")
    hu12 = rows.get("HU12", {}).get("contract", "")
    for nm, txt, keys in (("contract HU12", hu12, ["1786 ms", "first enabled poll at or after AC return + 1666 ms", "max(one poll"]),
                          ("bench P-PFB (i)", pfb, ["1786 ms", "first enabled poll at or after AC return + 1666 ms", "max(one poll", "offsets 0 and 6 ms"]),
                          ("power R20", r20, ["1786 ms", "max(one poll"])):
        miss = [k for k in keys if k not in txt]
        check(f"6g HU12 off-grid resume in {nm}", not miss, f"missing {miss}")
    hu12p = rows.get("HU12", {}).get("parts", "")
    for nm, txt, keys in (("contract HU12", hu12, ["Q-FW-54", "gap > 15 ms", "restarts the disagreement dwell"]),
                          ("parts HU12", hu12p, ["Q-FW-54", "gap > 15 ms", "restarts the disagreement dwell"]),
                          ("bench P-PFB (i)", pfb, ["Q-FW-54", "poll gap to 16 ms", "in a second run to 14 ms", "the 16 ms gap (> 15 ms) restarts the dwell", "the 14 ms gap does not restart"])):
        miss = [k for k in keys if k not in txt]
        check(f"6g Q-FW-54 missed-poll rule in {nm}", not miss, f"missing {miss}")
    geo = "\n".join(section(T["contract"], r"^## 6\.", r"^## ")) + "\n" + "\n".join(section(T["contract"], r"^## 7\.", r"^## "))
    miss = [k for k in ["y +37.5 … +47.5", "y +33.0 … +48.0", "y +36.5 … +49", "y +20.0 … +30.0", "≤ y +18.0", "0.3 mm", "≤ 0.379", "+52.8"] if k not in geo]
    check("6h fallback (C) geometry in contract §6/§7", not miss, f"missing {miss}")
    miss = [nm for nm, txt in (("contract fault row", fault), ("parts §24", p24), ("power R13", r13))
            if not re.search(r"PL1/(?:surface-)?rise ≤ 0\.379", txt) or re.search(r"PL1/(?:surface-)?rise ≤ 0\.4\d\d(?![^.;]*supersed)", txt)]
    check("6i bound condition PL1/rise ≤ 0.379 (no live 0.4xx ratio)", not miss, f"wrong in {miss}")
    k9 = ["71.2 J", "4.727 A²s", "2.773 In", "Q-R9-1", "per-cycle"]
    for nm, txt, keys in (("contract §11 fault row", fault, k9 + ["5.908 A²s", "87.0 J", "6.409 A²s", "3.318 A", "τ ≥ 0.43 s", "0.992", "2.48 ×"]),
                          ("power R13", r13, k9 + ["87.0 J", "6.3 J"]),
                          ("parts §26", p26, k9 + ["3.318 A", "6.3 J", "τ ≥ 0.43 s", "0.992", "107.2", "201.0", "110.6", "2.48 ×"]),
                          ("model round10.out.md", model10, ["71.2 J", "6.3 J", "3.318 A", "0.43 s", "107.2", "201.0", "110.6",
                                                             "All ratios <= 1 (before k_F 1.25): yes", "<= carried 87.0 J: yes"]),
                          ("parts §25", p25, ["64.8 J", "4.727 A²s", "2.773 In", "Q-R9-1", "5.908 A²s", "6.409 A²s", "105.9", "110.6", "121.2 J", "2.63", "Superseded in part by §26.1"]),
                          ("bench P-RS", prs, ["5.908 A²s", "Q-R9-1", "interrupted-clearing", "71.2 J", "Σ I_rms,k² T", "H-RS-PULSE",
                                                "pulse train (release blocker, H-RS-PULSE): TP-PL1 ≤ 118 °C and T_TCO1 body ≤ 210 °C, and the unit ends safe"]),
                          ("model round9.out.md", model9, ["**64.8 J**", "4.727 A^2 s", "2.773 In", "Q-R9-1", "6.409 A^2 s",
                                                           "5.908 A^2 s", "105.9", "110.6", "121.2 J", "2.63 x"])):
        miss = [k for k in keys if k not in txt]
        check(f"6j round-9 cumulative bound keys in {nm}", not miss, f"missing {miss}")
    m = re.search(r"E_RS ≤ (\d+\.\d+) Ω × (\d+\.\d+) A²s \+ 2 × 2 × (\d+\.\d+) ms × (\d+\.\d+) Ω × \((\d+\.\d+) A\)² \+ "
                  r"(\d+\.\d+) W × (\d+\.\d+) s = (\d+\.\d+) \+ (\d+\.\d+) \+ (\d+\.\d+) = (\d+\.\d+) J", fault)
    mm = re.search(r"\*\*Cumulative bound \(per-cycle form\): [^*]*= (\d+\.\d) J\*\*", model10)
    mq = re.search(r"≤ \(2\.75 In\)² × 10 s = (\d+\.\d+) A²s[^=]*= (\d+\.\d+) A²s", fault)
    ok = bool(m and mm and mq)
    if ok:
        a, b, tc, r2, ipk, c, d, e1, ep, e2, e = (float(x) for x in m.groups())
        ok = (abs(a * b - e1) < 0.06 and abs(4 * tc / 1000 * r2 * ipk ** 2 - ep) < 0.06 and abs(c * d - e2) < 0.06
              and abs(a * b + 4 * tc / 1000 * r2 * ipk ** 2 + c * d - e) < 0.06 and abs(ipk - (3.5 / 7.79 + 0.5 / 7.79 * 44.7)) < 0.002
              and abs(float(mm.group(1)) - e) < 0.05 and abs((2.75 * 0.25) ** 2 * 10 - float(mq.group(1))) < 0.002
              and abs(1.25 * float(mq.group(1)) - b) < 0.002 and e <= 87.0)
    check("6k round-10 arithmetic: R_S,max × k_F·Q + partial cycles + arc = E_cum = model value ≤ carried 87.0 J", ok,
          (m.group(0) if m else "fault-row formula not found") + (f" / model {mm.group(1)} J" if mm else " / model value not found"))
    k11 = ["1.056", "67.7 J", "0.988", "87.0 J", "τ ≥ 0.43 s"]
    for nm, txt, keys in (("contract §11 fault row", fault, k11 + ["covered by the carried 87.0 J", "1.184", "106.5 °C", "199.1 °C", "R_hot/R_cold ≤ 5.2"]),
                          ("power R13", r13, ["1.056", "67.7 J", "covered by the carried 87.0 J", "rev 11"]),
                          ("parts §27", p27, k11 + ["covered by the carried 87.0 J", "1.184", "106.5", "199.1", "110.6", "209.5",
                                                    "no first-order kernel meets the FST gates", "Q-FW-54", "R_hot/R_cold ≤ 5.2"]),
                          ("bench rev 11 note", "\n".join(section(T["bench"], r"^\*\*Revision 11 ", r"^\s*$")), ["67.7 J", "1.056", "Q-FW-54"]),
                          ("model round11.out.md", model11, ["**Worst admitted r = 1.0560**", "covered by the carried 87.0 J", "**67.7 J**",
                                                             "| 106.5 |", "| 199.1 |", "1.184", "both <= the bound"])):
        miss = [k for k in keys if k not in txt]
        check(f"6l round-11 kernel-class bound keys in {nm}", not miss, f"missing {miss}")
    m = re.search(r"E_RS ≤ (\d+\.\d+) Ω × (\d+\.\d+) × (\d+\.\d+) × (\d+\.\d+) A²s \+ (\d+\.\d+) J = (\d+\.\d+) J", fault)
    mm = re.search(r"\*\*Worst admitted r = (\d+\.\d+)\*\*", model11)
    mm2 = re.search(r"\+ arc (\d+\.\d+) J = \*\*(\d+\.\d+) J\*\*", model11)
    ok = bool(m and mm and mm2)
    if ok:
        rs, kf, r, q, arc, e = (float(x) for x in m.groups())
        ok = (abs(rs * kf * r * q + arc - e) < 0.06 and abs(round(float(mm.group(1)), 3) - r) < 0.0006
              and abs(float(mm2.group(2)) - e) < 0.05 and kf == 1.25 and abs(q - 4.727) < 0.001 and r <= 1.25 and e <= 87.0)
    check("6m round-11 arithmetic: R_S,max × k_F × r × Q + arc = E_dir = model value; r ≤ 1.25 and E_dir ≤ carried 87.0 J", ok,
          (m.group(0) if m else "fault-row formula not found") + (f" / model r {mm.group(1)}" if mm else " / model r not found"))
    # 6n/6o/6p (PIR MPN and envelope, F6 PIR coordinates and exposure, option S) were retired at the CR-3 apply
    #     (contract v0.9, issue #8 7678378510): the PIR is removed. F6 ±31 stays, with the radar at +31.
    # 6o'. F6 ±31 coordinates with the A121 radar at +31 (contract v0.9)
    row = lambda key, start: next((l for l in T[key] if l.startswith(start)), "")
    p30 = section(T["parts"], r"^## 30\. ", r"^## ")
    xy = {"contract F-table B3": (row("contract", "| B3 (P40) | Button tab"), ["**x −32**", "SW1", "pinhole", "**ALS centre x −31**"]),
          "contract F-table B17": (row("contract", "| B17 | Radar tab"), ["**x +25 … +37, from", "**A121 (U110) centre (+31, −45.1 ± 0.1)**"]),
          "contract §6 B3": (row("contract", "| Button tab B3"), ["at **x −32**", "at **x −31**", "pinhole at x −32"]),
          "contract §6 B17": (row("contract", "| Radar tab B17"), ["**x +25 … +37, down to y −50.3**", "**A121 centre (+31, −45.1 ± 0.1)**",
                                                                 "**t 1.48 mm**", "**d1 7.90 mm (7.34–8.43)**", "≥ 15.5 (x) × 13.3 (y) mm",
                                                                 "Ø 18 mm", "**Tab ≤ 10 mW**", "**0.771–0.899 mm**", "**tab-back parts ≤ 0.6 mm**",
                                                                 "H-RAD-REG"]),
          "contract §6 B18": (row("contract", "| ALS B18"), ["**centre x −31**", "chin window centred on the ALS (x −31", "pinhole at x −32",
                                                             "mirror of the radar tab"]),
          "parts §30 ALS": (next((l for l in p30 if l.startswith("| ALS U-ALS")), ""), ["| **−31** |"]),
          "parts §30 window": (next((l for l in p30 if l.startswith("| ALS chin window")), ""), ["| **−31** |"]),
          "parts §30 SW1": (next((l for l in p30 if l.startswith("| SW1 and the underside pinhole")), ""), ["| **−32** |", "unchanged"]),
          "parts §1 ALS row": (row("parts", "| Ambient light | ALS |"), ["centre x −31"]),
          "parts §1 radar row": (row("parts", "| Presence / occupancy and approach wake"), ["(+31, −45.1)", "**Acconeer A121-001-T&R**",
                                                                                          "**ST STM32L431CBU6**"])}
    stale_xy = re.compile(r"\+24 … \+36|\(\+30, −46\.05\)|centre \+30\b|ALS[^|]{0,30}x −32\b|\(\+31, −46\.05\)")
    for nm, (txt, keys) in xy.items():
        miss = [k for k in keys if k not in txt]
        live = [txt[max(0, m.start() - 40):m.end()] for m in stale_xy.finditer(txt)
                if not re.search(r"was |superseded|history", txt[max(0, m.start() - 40):m.end() + 40], re.I)]
        check(f"6o' F6 ±31 coordinates (radar at +31) in {nm}", txt and not miss and not live, f"missing {miss}; live old coordinate {live}")
    # 6p'. CR-3 applied (contract v0.9): signals, holds, BOM rows, bench rows, cost, and no live PIR in operative scopes
    c11a_rows = section(T["contract"], r"^\*\*MCU status inputs", r"^## ")
    sig = {"contract §11a RADAR_EN": (next((l for l in c11a_rows if l.startswith("| **RADAR_EN** (v0.9, CR-3)")), ""),
                                      ["S31 **GPIO56** output, 10 kΩ pull-down", "EN_LDO = RADAR_EN ∧ RADAR_ARM ∧ RADAR_LATCH"]),
           "contract §11a RADAR_WAKE": (next((l for l in c11a_rows if l.startswith("| **RADAR_WAKE** (v0.9, CR-3)")), ""),
                                        ["U114 SN74LVC1T45", "**74HC165 byte 1 bit 7**", "100 kΩ to GND"]),
           "contract §12 status bits": (C, ["**bit 7\n  RADAR_WAKE (v0.9, CR-3; via U114, 100 kΩ to GND)**", "**GPIO56 =\n  RADAR_EN**"]),
           "contract §11 radar row": (row("contract", "| **Radar island (v0.9, CR-3)** |"),
                                      ["**DARK 17.18 mW, AWAKE 2.96 mW**", "**AWAKE 3.174 / 5.737 VA, DARK 3.171 / 5.691 VA**", "**FW-RADAR-VA**", "overlap 3.649 / 6.301 VA", "**H-VA-FAULT**", "argument is withdrawn", "t_D 1.24–4.75 s", "≤ 7.18 mJ",
                                       "≤ 19.90 mJ", "**V_RL 1.16 V**", "headroom ≥ 3.49 ms", "15.01 ≤ 16", "H-CR3-FS"]),
           "parts §3.9.3 / §14.7 GPIO56": ("\n".join(l for l in T["parts"] if l.startswith("| 56 / 57 |")),
                                           ["| 56 / 57 | **RADAR_EN** (v0.9, CR-3) / RECOVERY_BTN | out / in | 10 k down / 10 k up | RADAR_EN",
                                            "| 56 / 57 | **RADAR_EN** (v0.9, CR-3) / RECOVERY_BTN | out / in | 10 k down / 10 k up | — |"]),
           "parts §4 D fallback": (row("parts", "| 39 |"), ["**RADAR_EN** (v0.9 D fallback policy", "RADAR_WAKE on a spare 165 bit"])}
    for nm, (txt, keys) in sig.items():
        miss = [k for k in keys if k not in txt]
        check(f"6p' CR-3 signal and limits in {nm}", txt and not miss, f"missing {miss}")
    check("6p' contract header v0.9 (CR-3 applied)", T["contract"][0].startswith("# Interface contract v0.9-draft")
          and "**CR-3: radar in, PIR out**" in C and "#8 7678378510" in C)
    check("6p' parts header v0.9n with §31", T["parts"][0].startswith("# Parts selection v0.9n")
          and any(l.startswith("## 31. CR-3 radar, applied") for l in T["parts"]))
    # BOM: radar rows present with MPNs, U116/U117 on the shared lines, no U36 / EKMB / PIR anywhere
    bom = T["bom"]
    want = {"U110": "A121-001-T&R", "U111": "STM32L431CBU6", "U112": "TLV75518PDBVR", "U113": "TCA9803DGKR",
            "U114": "SN74LVC1T45DBVR", "U115": "TPS3808G01DBVR", "Y110": "ECS-240-8-36-RWN-TR", "MISC30": "", "MISC31": "JCS-Next"}
    miss = [r for r, mpn in want.items() if not any(l.split(",")[1:2] == [r] and mpn in l for l in bom)]
    shared = (any(l.startswith('30,"U67-U73,U80,U66,U116",10,') for l in bom) and any(l.startswith('28,"U15-U20,U117",7,') for l in bom))
    live = [l[:60] for l in bom if re.search(r"\bU36\b|EKMB|\bPIR\b", l)]
    check("6p' BOM radar rows U110–U115, Y110, MISC30/31; U116 on line 30 (qty 10), U117 on line 28 (qty 7); no U36/EKMB/PIR",
          not miss and shared and not live, f"missing {miss}; shared {shared}; live {live}")
    # bench v9.0 delta: every radar row, and P-PIR1 superseded in v8.8
    b90 = "\n".join(T["bench90"])
    ids = ([f"| P-RAD{i} |" for i in range(1, 7)] + ["| TH-RAD |"] + [f"| RAD4-S{i} " for i in range(1, 9)]
           + ["| QB4-R1 ", "| **QB4-R2 ", "| QB4-R3 "] + [f"| BUF5-R{i} " for i in range(1, 5)])
    miss = [k for k in ids if k not in b90]
    check("6p' bench v9.0 delta carries P-RAD1–6, TH-RAD, RAD4-S1…S8, QB4-R1…R3, BUF5-R1…R4; replaces P-PIR1; H-RAD-REG first",
          not miss and "These replace **P-PIR1**" in b90 and "before H-RAD-REG closes" in b90, f"missing {miss}")
    pp = row("bench88", "| P-PIR1 |")
    check("6p' bench v8.8 P-PIR1 row superseded by CR-3", "**Superseded by CR-3" in pp and "EKMB" not in pp, pp[:80])
    # cost: parts §31 equals the cr3 out (live BOM through the frozen estimator, self-check PASS)
    p31 = "\n".join(section(T["parts"], r"^## 31\. ", r"^## "))
    kv3 = {m.group(1): m.group(2).strip() for m in (re.match(r"- (CR3-[A-Z0-9-]+) = (.*)$", l) for l in T["cr3"]) if m}
    allin = kv3.get("CR3-ALLIN", "")
    a = allin.split(" / ")
    ok = (kv3.get("CR3-APPLY-SELFCHECK") == "PASS" and len(a) == 4
          and all(f"**{v}**" in p31 for v in a) and kv3.get("CR3-BASE") == "1020.86 / 603.19 / 394.03 / 295.39"
          and all(f"+{v}" in p31 for v in kv3.get("CR3-DELTA", "x").replace("+", "").split(" / ")))
    check("6p' parts §31 all-in and delta equal cr3_radar.out.md (live BOM, frozen estimator, CR3-APPLY-SELFCHECK = PASS)", ok,
          f"ALLIN {allin}; DELTA {kv3.get('CR3-DELTA')}; SELFCHECK {kv3.get('CR3-APPLY-SELFCHECK')}")
    # no live PIR text in operative scopes (a line marked history / superseded / removed / CR-3 / was is a record)
    oper = {"contract body": section(T["contract"], r"^## 1\. ", r"(?!x)x"),
            "parts §1": section(T["parts"], r"^## 1\. ", r"^## "),
            "parts GPIO maps": [l for l in T["parts"] if l.startswith("| 56 / 57 |") or l.startswith("| 39 |")],
            "parts §10": section(T["parts"], r"^## 10\. ", r"^## "),
            "parts §18.11": section(T["parts"], r"^### 18\.11 ", r"^##+ "),
            "parts §31": section(T["parts"], r"^## 31\. ", r"^## "),
            "bench v9.0": T["bench90"]}
    rec = re.compile(r"history|superseded|removed|CR-3|\bwas\b|replaces? \*\*P-PIR1", re.I)
    for nm, lines in oper.items():
        live = [l.strip()[:70] for l in lines if re.search(r"\bPIR\b|EKMB|option S\b", l) and not rec.search(l)]
        check(f"6p' no live PIR / EKMB / option S in {nm}", not live, "; ".join(live[:3]))
    # 6t. CR-3 apply review r1 (#8 7678661179): U117 exact part and wiring, hold rules per the lead rulings
    #     (#8 7677786378), H-RAD requires P-CAP4-R, live PIR outside the marked history, fallback D priced not buildable
    u117 = {"contract changelog": (C, ["U117 **SN74LVC1G74DCUR** (VSSOP-8 on V_SYS; D = PRE̅ = V_SYS,\n  CLK = RADAR_EN, CLR̅ = BRANCH_ON"]),
            "contract §11a RADAR_EN": (next((l for l in c11a_rows if l.startswith("| **RADAR_EN** (v0.9, CR-3)")), ""),
                                       ["U117 SN74LVC1G74DCUR CLK (D = PRE̅ = V_SYS, CLR̅ = BRANCH_ON)"]),
            "parts §31 U117": (next((l for l in p31.split("\n") if l.startswith("| U117 |")), ""),
                               ["SN74LVC1G74DCUR (VSSOP-8, on V_SYS; D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON)"]),
            "BOM line 28": (next((l for l in bom if l.startswith('28,"U15-U20,U117",7,')), ""),
                            ["SN74LVC1G74DCUR", "D = PRE = V_SYS, CLK = RADAR_EN, CLR = BRANCH_ON"])}
    for nm, (txt, keys) in u117.items():
        miss = [k for k in keys if k not in txt]
        check(f"6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in {nm}", txt and not miss, f"missing {miss}")
    u117_lines = ([l for l in T["contract"] if "U117" in l] + [l for l in C.split("\n\n") if "U117" in l]
                  + [l for l in T["parts"] if "U117" in l] + [l for l in bom if "U117" in l] + [l for l in T["cr3doc"] if "U117" in l])
    subs = sorted({m.group(0) for l in u117_lines for m in re.finditer(r"\w*(?:2G74|1G79|1G175|1G80|LVC74)\w*", l)
                   if not re.search(r"removed|withdrawn", l[max(0, m.start() - 40):m.end() + 40])})
    check("6t no other flip-flop named for U117 (contract, parts, BOM, CR-3 record)", not subs, f"substitutes {subs}")
    reg = {first_cell(r): r for r in table_rows(section(T["contract"], r"^## 12a\.", r"^## "))}
    hk = {"H-RAD": (["**P-CAP4-R** (normal) **and P-CAP3-R** (single fault)", "**≤ 19 ms**", "**first second ≤ 16 VA, ≤ 3.25 VA from 1 s**",
                  "**first second ≤ 17 VA, ≤ 5.1 VA from 1 s**", "are not acceptance", "P-RAD2 (Path N, or Path F under H-CR3-ISO)", "H-RAD-REG closes",
                  "RAD-VA1…VA5", "H-VA-FAULT must close first"],
                 ["≤ 17 VA single fault; ≤ 3.25"]),
          "H-RAD-REG": (["**Owner sign-off (Stefan) before first RF operation of own boards**", "#8 7678969413", "the team does no regulatory analysis",
                         "recorded on the issue", "FW-RADAR-REG"], ["qualified", "determination by", "test path", "FCC", "ISED", "permits"]),
          "H-CR3-ISO": (["#8 7677786378", "**If either limit is not met, the only fallback is a tighter wake rule**", "minimum wake range 0.5 m and/or approach plus dwell",
                         "**No hardware change**", "no acceptance of rear wake", "**Path N (nominal):**", "**Path F.**", "recorded on the issue as a miss",
                         "**0 rear or through-wall screen wakes**", "within **0.5 s + T_c (≤ 0.8 s)**", "PRESENCE through walls stays allowed",
                         "**Path F entry (apply r3):**", "a (b)-only miss with (a) met included", "does not enter Path F", "T_c ≤ 0.30 s"],
                        ["lead rules on the fallback", "accept wake through", "within **0.8 s**"]),
          "H-VA-FAULT": (["reviewer #8 7679269420 finding 1; lead decision pending", "**5.712 VA from 1 s with no radar**", "5.737 VA with the radar",
                          "are withdrawn", "No enforceable exclusion exists", "**O1**", "**O2**", "**O3**", "320 mA normal need"],
                         ["≤ 5.1 VA from 1 s (4.996)", "closed"]),
          "H-CR3-FS": (["#8 7677786378", "**a Gate 2b schematic item**", "≤ 16 VA (≤ 17 VA single fault)"], ["required at apply", "apply commit"]),
          "H-CR3-ABS": (["#8 7677786378", "UL 94 **V-0**", "moved outside the enclosure-wall flame argument", "explicit flame-boundary evidence",
                         "a Laird quote fixes the ordering code and price", "No other fallback."], ["MMI", "V-1", "lead accepts the fallback"])}
    for h, (must, never) in hk.items():
        r = next((v for k, v in reg.items() if k == f"**{h}**"), "")
        miss = [k for k in must if k not in r]
        bad = [k for k in never if k in r]
        check(f"6t contract §12a {h} closure matches the lead ruling", r and not miss and not bad, f"missing {miss}; forbidden {bad}")
    rec_q = {q: next((l for l in T["cr3doc"] if l.startswith(f"| **{q}** (lead)")), "") for q in ("Q-R10", "Q-R11", "Q-R12")}
    check("6t CR-3 record Q-R10/11/12 marked ruled (#8 7677786378); no 'required at apply'",
          all("**ruled (#8 7677786378):**" in v for v in rec_q.values()) and not any("required at apply" in l for l in T["cr3doc"]),
          f"{ {k: v[-60:] for k, v in rec_q.items()} }")
    cap = next((l for l in T["bench90"] if l.startswith("| **P-CAP4-R radar running, normal** |")), "")
    cap3 = next((l for l in T["bench90"] if l.startswith("| **P-CAP3-R radar running, single fault** |")), "")
    miss = ([k for k in ["**Normal runs only (no fault injected).**", "throttle settles **≤ 19 ms** after each radar load step", "**first second ≤ 16 VA**",
                         "**≤ 3.25 VA from 1 s**", "sliding 200 ms window", "R117", "FW-RADAR-VA", "**Pass (normal):**",
                         "**Stop (abort the run; not acceptance):** > 17 VA in any first-second window or > 3.4 VA",
                         "with continuous Wi-Fi RX and FW-TX1 TX bursts allowed (5 %)", "panel load measured off ≥ 20 ms before the first DARK frame"] if k not in cap]
            + [k for k in ["**Fault runs only.**", "Q90 and Q90B D-S linked; OPA388 output forced low; TPS2553 held at I_OS", "**Pass (single fault):**",
                           "**first second ≤ 17 VA**", "**≤ 5.1 VA from 1 s**", "**Stop (abort the run; not acceptance):** the P-CAP3 (v8.9) safe stop limits, and > 5.5 VA",
                           "with continuous Wi-Fi RX and FW-TX1 TX bursts allowed (5 %)", "**modelled 16.90 / 5.737 VA AWAKE, 16.88 / 5.691 VA DARK",
                           "hold H-VA-FAULT; this row cannot pass until the lead rules"]
               if k not in cap3])
    mixed = [k for k in ["≤ 17 VA", "5.1 VA", "Fail: settling"] if k in cap.split("**Stop")[0].split("| **Pass (normal):**")[-1]]
    check("6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, "
          "own stop) are separate rows; H-RAD needs both",
          cap and cap3 and not miss and not mixed and "**including P-CAP4-R (normal) and P-CAP3-R (single fault)**" in b90, f"missing {miss}; fault limit in normal pass {mixed}")
    # A121 package datum (#8 7679169822): 5.20 (X, columns) along board x, 5.50 (Y, rows) along y; body extents from the centre
    b6 = row("contract", "| Radar tab B17 (v0.9, CR-3) |")
    pk = row("cr3doc", "| A121 package |")
    cx, cy = 31.0, -45.1
    ext = f"x +{cx - 2.60:.2f} … +{cx + 2.60:.2f}, y {cy + 2.75:.2f} … {cy - 2.75:.2f}".replace("-", "−")
    cov = f"x +{cx - 2.75 - 2.5:.2f} … +{cx + 2.75 - 0.0 + 2.5:.2f}"
    miss = ([k for k in ["**package 5.20 (X, columns 1–10, Rx–Tx) ∥ x, 5.50 (Y, rows A–K) ∥ y**", ext, "x +25.75 … +36.25, y −39.70 … −50.50",
                         "stack **1.46–1.76 mm**"] if k not in b6]
            + [k for k in ["5.20 (X, columns 1–10, Rx–Tx) ∥ board x; 5.50 (Y, rows A–K) ∥ board y", ext] if k not in pk])
    swapped = [s for s in (b6, pk) if re.search(r"5\.5\d? (?:mm )?(?:\([^)]*\) )?∥ (?:board )?x|5\.20? (?:mm )?(?:\([^)]*\) )?∥ (?:board )?y", s)]
    check("6t A121 package datum: 5.20 along x, 5.50 along y, body extents = centre ± (2.60, 2.75), ABS-P stack and coverage "
          "(contract §6 B17 = CR-3 §2.4)", b6 and pk and not miss and not swapped and cov == "x +25.75 … +36.25",
          f"missing {miss}; swapped {len(swapped)}; ext {ext}")
    alt = [l[:50] for l in bom if l.startswith("RD9,") and "MMI" in l] + [l[:50] for l in p31.split("\n") if l.startswith("| MISC31 |") and "MMI" in l]
    check("6t no non-V-0 absorber alternate (MMI) in the BOM or parts §31", not alt, f"{alt}")
    # live PIR in the whole parts doc (outside the changelog head and the superseded §28–§30), energy-buffer outside §9, ux §3.3
    pl = T["parts"]
    i1 = next(i for i, l in enumerate(pl) if l.startswith("## 1. "))
    i28 = next(i for i, l in enumerate(pl) if l.startswith("## 28. "))
    i31 = next(i for i, l in enumerate(pl) if l.startswith("## 31. "))
    eb = T["buffer"]
    j9 = next(i for i, l in enumerate(eb) if l.startswith("## 9. "))
    j10 = next(i for i, l in enumerate(eb) if l.startswith("## 10. "))
    wide = {"parts (outside the head and §28–§30)": pl[i1:i28] + pl[i31:],
            "energy-buffer (outside §9)": eb[:j9] + eb[j10:],
            "ux-direction §3.3": section(T["ux"], r"^### 3\.3 ", r"^##+ ")}
    for nm, lines in wide.items():
        paras, cur = [], []
        for l in lines + [""]:
            if cur and l.startswith("- "):
                paras.append(" ".join(cur))
                cur = []
            if l.strip() and not l.startswith("|"):
                cur.append(l)
                continue
            if cur:
                paras.append(" ".join(cur))
                cur = []
            if l.startswith("|"):
                paras.append(l)
        live = [p.strip()[:70] for p in paras if re.search(r"\bPIR\b|EKMB|EKMC", p) and not rec.search(p)]
        check(f"6t no live PIR in {nm} (each mention marked history/superseded/CR-3)", not live, "; ".join(live[:3]))
    p1 = row("bench90", "| P-RAD1 |")
    p2 = row("bench90", "| P-RAD2 |")
    miss = ([k for k in ["**plus a dye-black, carbon-free PC coupon set**", "tried before any natural or white insert",
                         "not an approved fallback and needs a lead decision"] if k not in p1]
            + [k for k in ["T7 side approach along the wall 0.5 m out", "T8 pet-height trajectory", "T7 and T8 are reported, with no pass limit"] if k not in p2]
            + [k for k in ["**Bevel coupon (Q-ID-R1):**", "1.2 mm bottom bevel", "**E/H axis cut (apply r3;", "differ by ≥ 6° [E]",
                           "the axis stays [verify] and goes to the lead"] if k not in p1]
            + [k for k in ["**Path N (nominal acceptance):**", "**Path F (ruled wake-rule fallback, H-CR3-ISO):** **Path F entry (apply r3):**",
                           "**recorded on the issue as a miss**", "Path F does not re-score (a)", "**0 rear or through-wall screen wakes**",
                           "front WAKE ≥ 48/50 within **0.5 s + T_c (≤ 0.8 s)** (approach) or 2.0 s (dwell)", "PRESENCE through the wall stays allowed",
                           "**T_c ≤ 0.30 s**", "adds no latency",
                           "rear wake is never accepted", "No front-only claim before Path N or Path F passes"] if k not in p2])
    check("6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height",
          p1 and p2 and not miss and p1 == row("cr3doc", "| P-RAD1 |") and p2 == row("cr3doc", "| P-RAD2 |"), f"missing {miss}")
    # apply r3 (#8 7679269420) and Q-R15 (#8 7679422389)
    ent = re.compile(r"\*\*Path F entry \(apply r3\):\*\*.*?goes to the lead\.")
    ents = {nm: (ent.search(t) or [None])[0] for nm, t in (("bench P-RAD2", p2), ("contract H-CR3-ISO", reg.get("**H-CR3-ISO**", "")),
                                                          ("parts H-CR3-ISO", row("parts", "| **H-CR3-ISO** |")))}
    check("6u Path F entry text identical in bench P-RAD2 and both H-CR3-ISO copies ((b)-only miss enters Path F)",
          all(ents.values()) and len(set(ents.values())) == 1 and "a (b)-only miss with (a) met included" in (ents["bench P-RAD2"] or ""),
          f"{ {k: (v or '')[-60:] for k, v in ents.items()} }")
    absx = [nm for nm, t in (("contract", C), ("cr3doc", "\n".join(T["cr3doc"]))) if re.search(r"is a coverage exception|coverage exception (?:that rides|on P-RAD2)", t)]
    vf = "[verify: Acconeer, or the P-RAD1 E/H cut]"
    check("6u ABS-P: no coverage exception (Q-R14) in contract B17 and CR-3 §2.3/§2.4; 53° E-plane stays [verify] in both",
          not absx and "**no coverage exception**" in b6 and "**No coverage exception**" in row("cr3doc", "| **ABS-P** (required)")
          and "**no coverage exception**" in row("cr3doc", "| ABS-P |") and vf in b6 and vf in row("cr3doc", "| A121 centre |"), f"exception text in {absx}")
    rv = [k for k in ["**FW-RADAR-VA sequences (apply r3).**", "| RAD-VA1 wake, ACK in time |", "| RAD-VA2 wake, ACK missed |",
                      "| RAD-VA3 companion reset, panel on |", "| RAD-VA4 recovery and commanded reboot, panel on |", "| RAD-VA5 going dark |",
                      "panel up ≤ 51 ms after the request", "companion returns in IDLE"] if k not in b90]
    check("6u bench v9.0 RAD-VA1…VA5 (FW-RADAR-VA through missed ACK, companion reset, recovery, commanded reboot, going dark)", not rv, f"missing {rv}")
    lc = row("contract", "| **Line cap (operative, L1–L3)** |")
    fv = (["5.712 VA from 1 s (was 4.996)", "hold H-VA-FAULT"], lc), (["**Single fault from 1 s is not closed (apply r3, hold H-VA-FAULT).**", "0.612 VA predates"], "\n".join(T["cr3doc"])), \
         (["**5.712 VA > 5.1 (not met; hold H-VA-FAULT, §18.11)**", "| Fault | from 1 s | **5.712 (r3; exceeds, H-VA-FAULT)** | 5.1 |"], "\n".join(T["parts"]))
    miss = [k for keys, t in fv for k in keys if k not in t]
    stale = ([k for k in ["**5.003 VA ≤ 5.1**", "(4.90 VA modelled). The"] if k in "\n".join(T["buffer"])]
             + [k for k in ["| **5.003 ≤ 5.1** |", "| Fault | from 1 s | 4.996 |", "| TPS2553 | G: 5.003 VA |"] if k in "\n".join(T["parts"])]
             + [k for k in ["(4.996), ≤ 17 VA", "0.079 VA (was 0.104"] if k in C + "\n".join(T["cr3doc"])])
    check("6u single-fault VA corrected (continuous RX): 5.712 VA from 1 s reported as not met under H-VA-FAULT; no live 4.996 / 5.003 claim",
          not miss and not stale, f"missing {miss}; stale {stale}")
    f5 = [l for l in T["contract"] if l.startswith("| F5 |") or l.startswith("| Back, general (F5) |")]
    old = [m.group(0) for m in re.finditer(r"[^\n]{0,6}\(±38, −37\)", C) if "was " not in m.group(0)]
    check("6u Q-R15 anchors at (±41.5, −37) in both F5 rows; no live (±38, −37)",
          len(f5) == 2 and all("(±41.5, −37)" in l for l in f5) and not old and "#8 7679422389" in f5[1], f"f5 {len(f5)}; old {old}")
    p316 = "\n".join(section(T["parts"], r"^### 31\.6 ", r"^##+ "))
    d39 = row("parts", "| 39 | **RADAR_EN** (v0.9 D fallback policy")
    rd3 = next((l for l in bom if l.startswith("RD3,U112,")), "")
    ok = (all(k in p316 for k in ["**for pricing only**", "**E-only**", "**D revival is\nheld**", "power evidence are written and reviewed"])
          and "**D revival is held (§31.6)**" in d39 and "pin reservation only" in d39
          and "D not buildable until parts-selection 31.6 review" in rd3)
    check("6t fallback D: radar rows priced in all variants, D not buildable, revival held until supply/off-path/power review", ok)
    for nm, txt, keys in (("contract §11a", c11a, ["8.37 V min, 8.90 V nom, 9.78 V max", "E_VAC = 0.53 V",
                                                   "7.84–10.31 V", "V_AC_pk = 22 × V_CH0,max + 1.475 V"]),
                          ("contract HU12", hu12, ["7.84–10.31 V", "8.37–9.78 V", "E_VAC 0.53 V"]),
                          ("power R20", r20, ["8.37–9.78 V", "E_VAC 0.53 V", "7.84–10.31 V", "1.475 V"]),
                          ("bench P-PFB (h)", pfb, ["8.37–9.78 V", "7.84–10.31 V", "E_VAC 0.53 V"]),
                          ("parts §21", p21, ["8.37–9.78 V", "E_VAC 0.53 V", "7.84–10.31 V"]),
                          ("model round5.out.md", model, ["8.37 V min", "9.78 V max", "E_VAC = 0.53 V", "7.84-10.31 V"])):
        miss = [k for k in keys if k not in txt]
        check(f"6e PFB band / CH0 dead-band values in {nm}", not miss, f"missing {miss}")
    m7 = re.search(r"PFB band (\d+\.\d+)-(\d+\.\d+) V widened by E_VAC (\d+\.\d+) V", model)
    m7b = re.search(r"dead band on the measured V_AC_pk: (\d+\.\d+)-(\d+\.\d+) V", model)
    check("6f dead band = PFB band ± E_VAC (model arithmetic)",
          m7 and m7b and abs(float(m7.group(1)) - float(m7.group(3)) - float(m7b.group(1))) < 0.006
          and abs(float(m7.group(2)) + float(m7.group(3)) - float(m7b.group(2))) < 0.006,
          f"{m7.group(0) if m7 else "?"} / {m7b.group(0) if m7b else "?"}")
    m = re.search(r"CC_V_BUS_ABOVE_LL = (\d+\.\d+) \+ (\d+\.\d+) = (\d+\.\d+) V", c11a)
    check("6c CH1 arithmetic V_LL band top + E_VBUS = CC_V_BUS_ABOVE_LL",
          m and abs(float(m.group(1)) + float(m.group(2)) - float(m.group(3))) < 0.005, m.group(0) if m else "not found")
    bt = section(T["contract"], r"^\| Term \| Basis \| mV at V_bus", r"^\s*$")
    vals = [float(cells(r)[2]) for r in table_rows(bt) if re.match(r"^\d+(\.\d+)?$", cells(r)[2] if len(cells(r)) > 2 else "")]
    tot = re.search(r"\*\*(\d+) → E_VBUS = (\d\.\d+) V\*\*", c11a)
    check("6d CH1 budget terms sum to the stated linear sum and E_VBUS",
          tot and vals and abs(sum(vals) - float(tot.group(1))) <= 1.0 and abs(float(tot.group(1)) / 1000 - float(tot.group(2))) < 0.005,
          f"sum {sum(vals):.1f} mV over {len(vals)} terms vs {tot.group(1) if tot else '?'}")

    # 6q. Contract v0.8m CR-1 / CR-2 (lead #5 7665626318): DU8 re-arm on CH1 above CC_V_BUS_REARM with an LL_SHED
    #     read-back, the level proven to imply LL_OK (cr1.out); HU5 validity, HU13 (e) LL_SHED, HU14 recovery.
    cr1 = "\n".join(T["cr1"])
    m = re.search(r"Smallest CH1 level that implies LL_OK under the full stack: \*\*(\d+\.\d+) V\*\*", cr1)
    lvl = re.findall(r"CC_V_BUS_REARM = (\d+\.\d+) V", C + "\n" + "\n".join(T["parts"]) + "\n" + "\n".join(T["bench"]))
    du8 = rows.get("DU8", {}).get("contract", "")
    check("6q CR-1 CC_V_BUS_REARM single value, at or above the cr1 proven minimum, cr1 PASS",
          m and lvl and len(set(lvl)) == 1 and float(lvl[0]) >= float(m.group(1)) and "**Result: PASS.**" in cr1
          and "CC_V_BUS_REARM = 16.90 V" in c11a,
          f"cr1 minimum {m.group(1) if m else None}; stated {sorted(set(lvl))}")
    miss = [k for k in ["CC_V_BUS_REARM = 16.90 V", "continuously for 100 ms", "LL_SHED (74HC165 byte 1 bit 3) is read",
                        "qualification restarts", "≤ 373 ms per shed"] if k not in du8]
    check("6q CR-1 DU8 restated on CH1 with the LL_SHED read-back", du8 and not miss, f"missing {miss}")
    # v0.8m-r1 (#3 7665751699): 373 ms / 17 scoped to clean recovery; retries capped and accounted; persistent shed
    du6 = rows.get("DU6", {}).get("contract", "")
    m = re.search(r"Worst shed 373 \+ (\d+) x (\d+) = \*\*(\d+) ms\*\*, \*\*(\d+\.\d+) J\*\*", cr1)
    calc_ok = m and int(m.group(1)) * int(m.group(2)) + 373 == int(m.group(3)) and int(m.group(3)) <= 1000
    miss = [k for k in ["**Clean recovery**", "≤ 373 ms per shed", "**N_R = 1**", "≤ 713 ms", "0.0861 J",
                        "UI_SHED_PERSIST", "BL_EN low (boost off, no store load)", "The read-back is never skipped",
                        "not a new shed"] if k not in du8]
    miss += [k for k in ["17 clean-recovery sheds", "7 worst-case sheds at the DU8 T_BL_MAX deadline (≤ 816 ms, 0.0986 J; one MCU hang at 0.2223 J plus 5 sheds)"] if k not in du6]
    miss += [k for k in ["clean recovery:", "retry:", "persistent:", "≤ 713 ms after the step"] if k not in qb4]
    check("6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed",
          calc_ok and m.group(3) == "713" and m.group(4) == "0.0861" and not miss,
          f"cr1 {m.groups() if m else None}; missing {miss}")
    # v0.8m-r2 (#3 7665800275): absolute backlight-on deadline bounds a stalled qualification
    m2 = re.search(r"T_BL_MAX = (\d+) ms\*\* from detection.*?= \*\*(\d+) ms\*\*, \*\*(\d+\.\d+) J\*\* worst per shed"
                   r".*?covers \*\*(\d+\.\d+)\*\* worst-case sheds.*?finish before the deadline \(yes", cr1, re.S)
    dl_ok = (m2 and m2.group(1) == "800" and m2.group(2) == "816" and m2.group(3) == "0.0986"
             and int(m2.group(2)) <= 1000 and int(m2.group(1)) >= 713 and float(m2.group(4)) >= 7.0)
    miss = [k for k in ["**T_BL_MAX = 800 ms** from shed detection", "not extended by qualification restarts",
                        "a pending, missing or stale read-back counts as SHED = 1", "**SHED is never declared clear without a valid fresh read-back.**",
                        "**poll watchdog**", "drives BL_EN low from the ISR with no pulse", "SHED is treated as possibly set",
                        "the failed retry, a missed poll or the deadline", "≤ 816 ms", "0.0986 J", "≤ 1.84 s", "0.2223 J"] if k not in du8]
    miss += [k for k in ["(stalled)", "stalled: BL_EN low ≤ 816 ms after the LL_SHED set edge",
                         "no re-arm pulse after the deadline", "(missed-poll, detection)", "(missed-poll, deadline)",
                         "(missed-poll, read-back)", "missed-poll (detection): BL_EN low ≤ 16 ms after the last valid poll with no pulse",
                         "missed-poll (deadline): BL_EN low at the deadline", "SHED never declared clear", "MCU halt: BL_EN_out low at WDO ≤ 1.84 s"] if k not in qb4]
    m3 = re.search(r"poll watchdog darks the backlight by (\d+) ms.*?\(c\).*?Worst backlight-on time (\d+) ms, \*\*(\d+\.\d+) J\*\*.*?one hang plus \*\*(\d+\.\d+)\*\*", cr1, re.S)
    dl_ok = dl_ok and m3 and m3.group(1) == "16" and m3.group(3) == "0.2223" and float(m3.group(4)) >= 5.0
    check("6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4",
          dl_ok and not miss, f"cr1 {m2.groups() if m2 else None} {m3.groups() if m3 else None}; missing {miss}")
    hu = {k: rows.get(k, {}).get("contract", "") for k in ("HU5", "HU13", "HU14")}
    cr2 = {"HU5": ["**Validity (CR-2", "taken with Q_CELL closed", "until the first expiry case (a)–(d)",
                   "CHG_INH released and LL_SHED = 0"],
           "HU13": ["hardware LL_SHED = 1", "XC_BLOCKED_INH"],
           "HU14": ["SHED cleared by the DU8 re-arm"]}
    miss = {k: [x for x in v if x not in hu[k]] for k, v in cr2.items() if any(x not in hu[k] for x in v)}
    check("6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery", not miss, f"missing {miss}")
    check("6q contract header v0.9 (from v0.8m) with the CR-1 and CR-2 changelog kept",
          T["contract"][0].startswith("# Interface contract v0.9") and "**CR-1 (Q-FW-56, DU8):**" in C
          and "**CR-2 (Q-FW-57, Q-FW-59;" in C)
    # 6s. CR-3 radar proposal, revision 4 (issue #8; not applied to the frozen contract): the doc values equal
    #     cr3_radar.out.md; budgets recomputed independently; pin/bit and free ref-des; hardware hold-off; regulatory
    #     gate; radar-only scope and the two-output rule
    D3 = "\n".join(T["cr3doc"])
    O3 = "\n".join(T["cr3"])
    key = lambda k: (re.search(rf"^- {k} = (.+)$", O3, re.M) or [None, None])[1]
    names = ("CR3-DARK-MW", "CR3-AWAKE-MW", "CR3-TAB-MW", "CR3-PEAK-W", "CR3-HOLDOFF-S", "CR3-ACFAIL-MJ", "CR3-LR-DB",
             "CR3-FB-DB", "CR3-FB-NOWALL-DB", "CR3-D1-MM", "CR3-DELTA", "CR3-BASE", "CR3-XFER-MS", "CR3-VMODE-V",
             "CR3-CBULK-MIN-UF", "CR3-HOLDOFF-MAX-S", "CR3-ACK-S", "CR3-VMODE-BENCH-V",
             "CR3-TRIG", "CR3-RECOVERY", "CR3-VA-AWAKE", "CR3-VA-DARK", "CR3-VA-OVERLAP", "CR3-VA-OK",
             "CR3-VA-FAULT-OK", "CR3-VA-FAULT-SHORT")
    kv = {k: key(k) for k in names}
    nokey = [k for k, v in kv.items() if v is None]
    check("6s CR-3 cr3_radar.out.md summary keys present", not nokey, f"missing {nokey}")
    if not nokey:
        ac = kv["CR3-ACFAIL-MJ"].split(" / ")
        d1 = re.match(r"(\S+) \((\S+)-(\S+)\)$", kv["CR3-D1-MM"])
        need = {"DARK": f"| DARK | **{kv['CR3-DARK-MW']} mW**", "AWAKE": f"| AWAKE | **{kv['CR3-AWAKE-MW']} mW**",
                "tab": f"**{kv['CR3-TAB-MW']} mW** | ruled tab cap 10 mW", "peak": f"**{kv['CR3-PEAK-W']} W**",
                "hold-off": f"**≥ {kv['CR3-HOLDOFF-S']} s**",
                "ACF normal": f"| Normal (ACS working) | OK or faulted | LOWPK 22.08 ms + 1 ms | **{ac[0]} mJ** |",
                "ACF ACS stuck": f"| ACS stuck | OK or faulted | PFB 63 ms + 1 ms (PF earlier when it comes first) | "
                                 f"**{ac[1]} mJ** |",
                "P-RAD4 ACF": f"energy ≤ {ac[0]} / {ac[1]} mJ**",
                "xfer": f"6.0 V floor is **{kv['CR3-XFER-MS']} ms ≥ 1.0 ms**",
                "Q-R9 xfer": f"headroom ≥ {kv['CR3-XFER-MS']} ms vs 1.0 ms",
                "vmode": f"V_bus at MODE **≥ {kv['CR3-VMODE-V']} V**",
                "cbulk": f"**Minimum usable C_bulk for the transfer: {kv['CR3-CBULK-MIN-UF']} µF**",
                "ack": f"The companion must ACK within **{kv['CR3-ACK-S']} s of the edge** = max hardware hold-off {kv['CR3-HOLDOFF-MAX-S']} s",
                "ack §1.2": f"companion boot (**{kv['CR3-ACK-S']} s from each edge**",
                "vmode bench": f"the limit stays 0.1 ms), V_bus at MODE ≥ {kv['CR3-VMODE-BENCH-V']} V",
                "vmode §4.5": f"on V_bus at MODE is **≥ {kv['CR3-VMODE-BENCH-V']} V**",
                "L_R": f"**L_R = {kv['CR3-LR-DB']} dB two-way**",
                "P-RAD1 L_R": f"**≤ L_R {kv['CR3-LR-DB']} dB**",
                "FB wall": f"| **≥ {kv['CR3-FB-DB']} dB two-way** |",
                "FB no wall": f"| **≥ {kv['CR3-FB-NOWALL-DB']} dB two-way** |",
                "P-RAD2 wall": f"**with-wall ≥ {kv['CR3-FB-DB']} dB**",
                "P-RAD2 no wall": f"**no-wall ≥ {kv['CR3-FB-NOWALL-DB']} dB**",
                "d1": f"**d1 = {d1.group(1)} mm ({d1.group(2)}–{d1.group(3)})**" if d1 else "d1 key unparsed",
                "VA AWAKE": f"AWAKE (panel on, radar AWAKE window 12.9 mW) **{kv['CR3-VA-AWAKE']} VA**",
                "VA DARK": f"(panel off, radar at peak) **{kv['CR3-VA-DARK']} VA**",
                "VA overlap": f"Panel on with the radar at peak gives **{kv['CR3-VA-OVERLAP']} VA**",
                "P-RAD3 DARK": f"DARK **≤ {kv['CR3-DARK-MW']} mW**", "P-RAD3 AWAKE": f"AWAKE **≤ {kv['CR3-AWAKE-MW']} mW**"}
        for q, d in zip((1, 2, 10, 100), kv["CR3-DELTA"].split(" / ")):
            m = re.search(rf"^\| {q} \| ([\d.]+) \| ([\d.]+) \| \*\*([+\-][\d.]+)\*\* \|", O3, re.M)
            need[f"cost @{q}"] = f"| {q} | {m.group(1)} | {m.group(2)} | **{d}** |" if m and m.group(3) == d else f"out row @{q}"
        miss = [k for k, s in need.items() if s not in D3]
        check("6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values "
              "equal cr3_radar.out.md", not miss, f"out keys {kv}; doc missing {miss}")
        # independent recomputation
        def slab(t, er, td, f):
            n = cmath.sqrt(er * (1 - 1j * td))
            r = (1 - n) / (1 + n)
            e2 = cmath.exp(-2j * 2 * math.pi * n * t * f / 299.792458)
            den = 1 - r * r * e2
            return abs(r * (1 - e2) / den), abs((1 - r * r) * cmath.sqrt(e2) / den)
        one = max(-20 * math.log10(tr) + 20 * math.log10(1 + g)
                  for t in (1.43, 1.48, 1.53) for er in (2.7, 2.8, 3.0) for td in (0.005, 0.01, 0.03)
                  for f in [57.0 + 0.5 * k for k in range(15)] for g, tr in [slab(t, er, td, f)])
        lr = round(2 * one, 1)
        nowall = 40 * math.log10(1.5 / 0.4) + lr + 3.0 + 6.0
        p = 88e-3 * 3.533
        efw, ehw = p * (0.02208 + 0.001) * 1e3, p * 0.064 * 1e3
        # Q-R9: full coincident bulk draw, latest PF, 0.1 ms PF -> MODE, 264 uF, 6.0 V floor, 1.0 ms requirement
        pb = (2.019 + 0.180 + 0.392 * 3.509 + p) / 0.80
        vpf, vfl, cmin = 13.10 * 0.99, 6.0, 264e-6
        vm = math.sqrt(vpf ** 2 - 2 * pb * 1e-4 / cmin)
        head = 0.5 * cmin * (vm ** 2 - vfl ** 2) / pb * 1e3
        creq = 2 * pb * 1e-3 / (vpf ** 2 - vfl ** 2) * 1e6
        xfer_ok = (abs(float(kv["CR3-XFER-MS"]) - head) < 0.006 and head >= 1.0
                   and abs(float(kv["CR3-VMODE-V"]) - vm) < 0.006 and abs(float(kv["CR3-CBULK-MIN-UF"]) - creq) < 0.6)
        hold = 470 / 175 * (0.62 / 1.03) * 0.90 * 0.85
        hmax = 470 / 175 * (1.44 / 1.03) * 1.10 * 1.15
        ack = hmax + 0.20 + 0.05
        vtest = math.sqrt(vpf ** 2 - 2 * pb * 1e-4 / 220e-6)
        vbench = math.floor((vtest - 0.10) * 100) / 100
        hb = 0.5 * 220e-6 * (vbench ** 2 - vfl ** 2) / pb * 1e3
        tg = dict(re.findall(r"(PF|LOWPK|PFB) ([\d.]+ ms / [\d.]+ V)", kv["CR3-TRIG"]))
        tv = {k: re.match(r"([\d.]+) ms / ([\d.]+) V", v).groups() for k, v in tg.items()}
        for k, org in (("PF", "V_bus crossing the PF trip"), ("LOWPK", "last qualifying peak"), ("PFB", "last qualifying peak")):
            need[f"trig {k}"] = f"| {k} | {org} | {tv[k][0]} ms | {tv[k][1]} V |" if k in tv else f"trig {k} missing"
        need["BUF5 LOWPK"] = f"**LOWPK-triggered:** last qualifying peak → MODE ≤ {tv.get('LOWPK', ('?',))[0]} ms"
        need["BUF5 PFB"] = f"**PFB-triggered:** last qualifying peak → MODE ≤ {tv.get('PFB', ('?',))[0]} ms"
        need["BUF5-R2 PFB"] = f"**PFB at {tv.get('PFB', ('?', '?'))[0]} ms (V_bus {tv.get('PFB', ('?', '?'))[1]} V at MODE"
        rec = re.match(r"low (\d+) ms, deadline ([\d.]+) s, max (\d+) per rolling hour$", kv["CR3-RECOVERY"])
        need["recovery"] = (f"**RADAR_EN low ≥ {rec.group(1)} ms, then a fresh edge with a new {rec.group(2)} s deadline**"
                            if rec else "recovery key unparsed")
        need["recovery limit"] = f"At most **{rec.group(3)} recoveries per rolling hour**" if rec else "recovery key unparsed"
        trig_ok = (set(tv) == {"PF", "LOWPK", "PFB"} and tv["PF"][0] == "0.10" and tv["PF"][1] == kv["CR3-VMODE-V"]
                   and tv["LOWPK"][0] == "22.08" and tv["PFB"][0] == "63.00"
                   and min(float(v[1]) for v in tv.values()) == float(kv["CR3-VMODE-V"])
                   and bool(rec) and rec.group(2) == kv["CR3-ACK-S"] and int(rec.group(1)) >= 10 and int(rec.group(3)) == 3)
        miss2 = [k for k in need if k.startswith(("trig ", "BUF5", "recovery")) and need[k] not in D3]
        check("6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal "
              "cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour",
              trig_ok and not miss2, f"trig {tv}; recovery {kv['CR3-RECOVERY']}; doc missing {miss2}")
        ack_ok = (abs(float(kv["CR3-HOLDOFF-MAX-S"]) - hmax) < 0.006 and abs(float(kv["CR3-ACK-S"]) - ack) < 0.006
                  and ack >= hmax + 0.20 and abs(float(kv["CR3-VMODE-BENCH-V"]) - vbench) < 0.006
                  and vbench < vpf and vbench <= vm and hb >= 1.0)
        base_ok = kv["CR3-BASE"] == "1020.86 / 603.19 / 394.03 / 295.39"
        vaa, vad, vao = ([float(x) for x in kv[k].split(" / ")] for k in ("CR3-VA-AWAKE", "CR3-VA-DARK", "CR3-VA-OVERLAP"))
        va_ok = (kv["CR3-VA-OK"] == "PASS" and vaa[0] <= 3.25 and vad[0] <= 3.25 and (vao[0] > 3.25 or vao[1] > 5.1)
                 and kv["CR3-VA-FAULT-OK"] == ("PASS" if max(vaa[1], vad[1]) <= 5.1 else "FAIL")
                 and abs(float(kv["CR3-VA-FAULT-SHORT"]) - round(max(vaa[1], vad[1]) - 5.1, 3)) < 0.002)
        ok = (abs(float(kv["CR3-LR-DB"]) - lr) < 0.06 and abs(float(kv["CR3-FB-NOWALL-DB"]) - nowall) < 0.06
              and abs(float(kv["CR3-FB-DB"]) - (nowall - 9.8)) < 0.06
              and abs(float(ac[0]) - efw) < 0.01 and abs(float(ac[1]) - ehw) < 0.01
              and abs(float(kv["CR3-HOLDOFF-S"]) - hold) < 0.006 and hold >= 1.0
              and va_ok and float(kv["CR3-TAB-MW"]) <= 10.0 and float(kv["CR3-AWAKE-MW"]) <= 5.2
              and base_ok and xfer_ok and ack_ok)
        check("6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = "
              "40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer "
              "headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, "
              "line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off "
              "+ 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms)", ok,
              f"recomputed L_R {lr}, no-wall {nowall:.2f}, ACF {efw:.2f}/{ehw:.2f} mJ, headroom {head:.2f} ms, "
              f"V_MODE {vm:.2f} V, C_min {creq:.1f} uF, hold-off {hold:.3f}–{hmax:.3f} s, ACK {ack:.3f} s, "
              f"bench V_MODE {vbench:.2f} V (headroom {hb:.2f} ms at 220 uF), "
              f"VA {vaa}/{vad}/{vao}, base_ok {base_ok}; out {kv}")
    pins = ["| **GPIO56** | PIR_OUT (in) | **RADAR_EN** (out) | out, **10 k pull-down**",
            "| **165 byte 1 bit 7** | spare | **RADAR_WAKE** |", "| Spare GPIO | 0 | **0** |", "companion address **0x52**",
            "| U110 | **Acconeer A121-001-T&R** |", "| U115 | TI TPS3808G01DBVR |",
            "| U117 | SN74LVC1G74DCUR (radar enable latch) | existing BOM line 28, qty 6 → 7 |"]
    miss = [k for k in pins if k not in D3]
    reuse = re.findall(r"^\| (U10[0-6]|Y100|MISC2[01])\b[^|]*\|", D3, re.M)
    check("6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ "
          "(no reuse of U100–U106, Y100, MISC20/21)", not miss and not reuse, f"missing {miss}; reused {reuse}")
    hw = ["EN_LDO = RADAR_EN ∧ RADAR_ARM ∧ RADAR_LATCH", "CLK = RADAR_EN, CLR̅ = BRANCH_ON", "MR̅ = RUN_ON_AC",
          "**10 kΩ pull-down**", "**DU8 clearing SHED makes no edge.**", "**RADAR_WAKE latch.**", "holds it **≥ 40 ms**",
          "centred at (+31, −45.1 ± 0.1)", "**E-plane is vertical**", "**W1F is accepted**",
          "**Gate H-RAD-REG:** before **any** RF operation", "**Owner sign-off (Stefan's decision, #8 7678969413).**",
          "the team does no\n  regulatory analysis", "| FW-RADAR-VA | **Invariant (apply r3):**", "**fresh AWAKE-applied ACK**", "**T_VA_ACK 50 ms** [E]",
          "**Companion safe start:**", "boots in **IDLE**", "wait ≥ **20 ms** [E]", "RAD-VA1…VA5", "is offered to the lead, not applied",
          "**decided (#8 7678969413):** pets count as presence, no pet classification",
          "| FW-RADAR-REG | RADAR_EN compiled out until H-RAD-REG closes", "| FW-RADAR-ACF | RADAR_EN low ≤ 22 ms after AC_FAIL",
          "**live P-PIR1 row** (line 30, consistency key bench88)", "**D fallback policy:**",
          "**P-RAD (acceptance, chip-down assembly):**", "**F-RAD (feasibility, XE125, optional):**",
          "| **QB4-R2 stuck-high through DU8** |", "**no further LL_SHED**", "| QB4-R3 edge while shed |",
          "| BUF5-R1 transfer, low line |", "| BUF5-R3 reverse block |", "| BUF5-R4 reserve |",
          "**Arm sequence (U117 latch):**", "Defence in depth only: the AC-fail bound (§4.5) credits the hardware path",
          "**closed by analysis (revision 3, §4.5):**", "BT1 debit from the radar = 0 J, conditional on",
          "**Brownout rule (revision 4, one rule everywhere).**", "a brownout does **not** clear it",
          "| RAD4-S1 cold power-up |", "| RAD4-S4 edge late in hold-off |", "| RAD4-S5 brownout while running |",
          "NACK while the island is off is expected and not a fault",
          "PF trip ≥ 12.97 V on V_bus (slow falling ramp", "**I²C slave answering at 0x52 within 0.20 s of island power-up**",
          "**Common to every trigger:**", "| RAD4-S6 brownout during a pending ACK |", "| RAD4-S7 commanded reboot |",
          "| RAD4-S8 recovery limit |", "**0 recoveries counted**", "record the expected boot count (current + 1) as the new baseline",
          "the next trigger raises **RADAR_FAULT** to HA", "**full interval from V_bus crossing that measured PF trip to MODE ≤ 0.1 ms**",
          "**Bounded reboot wait (revision 6):**", "NACKs and timeouts at 0x52 are ignored for up to **5.00 s**",
          "outside a bounded reboot wait", "0x52 polled every 50 ms through each outage", "**Pending-ACK fixture (revision 7):**",
          "**held low through the injection; released ≥ 10 ms after the dip ends**", "open-drain pull-down on the companion NRST test pad",
          "the original edge and its deadline are lost with the reset and are not scored", "the boot count in the first ACK after that boot becomes the baseline", "sets presence to **unknown** (thermostat control unaffected)"]
    miss = [k for k in hw if k not in D3]
    edge = [m.group(0) for m in re.finditer(r"[^\n]{0,40}(no edge requirement|ACK at 0x52 within 50 ms|brownout the latch is clear|MODE rises with V_bus ≥|\*\*two separate points:\*\*|one low → high retry|3 times an hour|\*\*PF → MODE ≤ 0\.1 ms\*\*|PF output falling)[^\n]{0,40}", D3)]
    check("6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 "
          "rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 "
          "and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed",
          not miss and not edge, f"missing {miss}; superseded text (level enable, 50 ms ACK, brownout clear, PF-at-MODE) {edge}")
    rules = ["**radar only: the PIR is removed entirely, with no footprint and no fallback**",
             "**no footprint, no fallback** (EKMB1107112 dropped)", "pets are real presence", "no ceiling fans",
             "**presence / home-away**", "**screen wake**", "**It has no angle of arrival.**", "Range window 0.4 … 1.5 m",
             "**Radar OFF in L5 sessions.**", "nominal direct debit **0 J**", "**No front-only wake claim is made"]
    miss = [k for k in rules if k not in D3]
    live = [m.group(0) for m in re.finditer(r"[^\n]{0,40}(EKMB1107112|EKMC1603111)[^\n]{0,40}", D3)
            if "dropped" not in m.group(0)]
    check("6s CR-3 radar-only scope (no PIR fallback), two-output rule, Stefan's clarification, L5 off, DU6 nominal 0 J, "
          "no front-only claim before P-RAD2", not miss and not live, f"missing {miss}; live PIR fallback {live}")
    # 6v. H-VA-FAULT O2 plan rev 8 (plan only, not applied)
    P = "\n".join(T["ocplan"])
    O = "\n".join(T["ocp"])
    S1 = "\n".join(section(T["ocplan"], r"^## 1\. ", r"^## "))
    kvo = {m.group(1): m.group(2).strip() for m in (re.match(r"- (OCP-[A-Z0-9-]+): (.*)$", l) for l in T["ocp"]) if m}
    need = {"OCP-TRIP-MA": "**562 / 592 / 623 mA**", "OCP-TAU-MS": "**28.7 / 30.2 / 31.7 ms**",
            "OCP-NORM-PK-MA": "**526.4 mA**", "OCP-NORM-MARGIN": "**+6.8 %**", "OCP-VA-1S": "**5.081 VA**",
            "OCP-FS-FAULT-VA": "**16.67 VA**", "OCP-REP-O2": "**0.474 W**",
            "OCP-REP-PRE": "**0.977 W**", "OCP-DU6-MJ": "STARVE 111 ms = **11.92 mJ**", "OCP-R96-MV": "**≤ 24.0 mV**",
            "OCP-VSYS-MIN": "**3.176 V**", "OCP-FS-NORM-VA": "**15.84 VA**",
            "OCP-IL3-VA": "**3.669 VA**", "OCP-DU6-MARGIN": "margin **+89.1 mJ (11.4 %)**",
            "OCP-DU6-PCT": "margin **+89.1 mJ (11.4 %)**", "OCP-DU6-PLED-MW": "P_LED 107.4 mW",
            "OCP-DU6-PLED-MAX10": "P_LED_MAX10 109.2 mW",
            "OCP-DU6-RF-MJ": "LEGAL-RF **10.74**", "OCP-DU6-RST-MJ": "RST **13.10 mJ**",
            "OCP-DU6-ALLOC": "**0.6541 J**", "OCP-D7-WORST": "worst **3.21005 VA**",
            "OCP-D7-BOUND-VA": "sampling bound **3.2115 VA**", "OCP-D7-MARGIN-MVA": "margin **38.5 mVA**",
            "OCP-D7-BEXT6": "without the cap 3.24472",
            "OCP-IL9-RADAR-MS": "radar off ≤ 49 ms",
            "OCP-TARM-NEED": "(≥ 1.297 s;", "OCP-NOPP": "≤ 5 inside ARMING",
            "OCP-FS-NORMFR-VA": "**15.91 / 3.203 VA**", "OCP-TARM": "T_ARM **1.35 s**",
            "OCP-FCLR": "a force at the clear 0.246 s (0.19 ms pulse",
            "OCP-VA-LATE": "late set 10 ms ≤ 4.904 VA",
            "OCP-IL5-F4C": "0 under-booked of 237168, worst 91 ms"}
    need_digits = {"OCP-VA-LATE": ["4.904"], "OCP-FCLR": ["0.246", "0.19"], "OCP-IL3-VA": ["3.669"],
                   "OCP-NOPP": ["5 (1 initial + 4 retries"], "OCP-DU6-PCT": ["11.4"], "OCP-DU6-PLED-MW": ["107.4"],
                   "OCP-D7-WORST": ["3.21005"], "OCP-D7-BEXT6": ["3.24472"], "OCP-DU6-MARGIN": ["+89.1"],
                   "OCP-IL9-RADAR-MS": ["49"], "OCP-DU6-MJ": ["11.92"], "OCP-IL5-F4C": ["rev7 0 lost of 237168", "91.0"]}
    il9r7 = {"A": ("533", "1323"), "B": ("0", "2205"), "C": ("393", "3528"), "A0": ("4", "16")}
    bad = []
    if "| No frames (Wi-Fi δ sweep) | 3.2340 |" not in O:
        bad.append("state D no-frame 3.2340 not in out §6")
    if "*5.296*" not in P or kvo.get("OCP-VA-DOUBLE") != "5.296":
        bad.append("double fault 5.296 not in plan §3.2")
    try:
        cex = dict(re.findall(r"(legal|in-zone) ([0-9.]+)", kvo.get("OCP-D-CEX-VA", "")))
        if float(kvo.get("OCP-D-ENV-VA", "9")) > 3.25 or float(kvo.get("OCP-D-FORBID-VA", "0")) <= 3.25 \
                or float(cex.get("legal", "9")) > 3.25 or float(cex.get("in-zone", "0")) <= 3.25:
            bad.append("state D: reachable ≤ 3.25, forbidden and in-zone counterexample > 3.25, legal counterexample ≤ 3.25")
        if float(kvo.get("OCP-VA-1S", "9")) > 5.1 or float(kvo.get("OCP-DU6-MARGIN", "-1")) <= 0:
            bad.append("single fault ≤ 5.1 and DU6 margin > 0")
        il5 = kvo.get("OCP-IL5", "")
        if not re.search(r"\b0 lost\b", il5) or not re.search(r"\b0 over bound\b", il5):
            bad.append(f"IL5 lost or over bound: {il5!r}")
        if float(kvo.get("OCP-D7-MARGIN-MVA", "0")) < 32 or float(kvo.get("OCP-D7-WORST", "9 ").split()[0]) > 3.25:
            bad.append("state D rev 7 margin < 32 mVA")
        if float(kvo.get("OCP-DU6-PCT", "0")) < 10:
            bad.append("DU6 margin < 10 %")
        if float(kvo.get("OCP-TARM", "0")) - float(kvo.get("OCP-TARM-NEED", "9")) < 0.050 - 1e-9:
            bad.append("T_ARM margin < 50 ms")
        if kvo.get("OCP-IL9-R7-OK") != "pass":
            bad.append("IL9 rev 7 fresh enables")
        # rev 8: late radar starts (TX-cap window), atomic poll strobe, short-pulse discharge
        d8b_, d8m_ = kvo.get("OCP-D8-BOUND-VA", "9"), kvo.get("OCP-D8-MARGIN-MVA", "0")
        if float(d8m_) < 32 or float(d8b_) > 3.25 or float(kvo.get("OCP-D8-WORST", "9 ").split()[0]) > float(d8b_):
            bad.append(f"state D rev 8 bound {d8b_} / margin {d8m_} mVA (< 32)")
        if f"bound **{d8b_} VA**, margin **{d8m_} mVA**" not in S1 or f"state D **{d8m_} mVA** (≥ 32)" not in P.split("### 0.2 ")[0]:
            bad.append("state D rev 8 bound/margin not in §1 and §0.1")
        l8_ = kvo.get("OCP-D8-LIFT", "9 ").split()[0]
        if float(l8_) + float(kvo.get("OCP-D8-ADJ-MVA", "99")) / 1e3 > float(d8b_) or f"lift 3.20813 (+ 1.28 mVA = 3.2094)" not in P \
                or l8_ != "3.20813":
            bad.append(f"state D rev 8: lift (rule broken) {l8_} must stay under the bound and match §3.3")
        f4d_ = kvo.get("OCP-IL5-F4D", "")
        if not re.fullmatch(r"rev7 [1-9][0-9]* / rev8 0 lost of 8713170, worst 91\.0 ms", f4d_) \
                or "**8713170 cases; the rev 7 rule under-books 219108" not in P or "rev 8 under-books 0**" not in P:
            bad.append(f"IL5 F4d: {f4d_!r}")
        a2_ = kvo.get("OCP-IL9-A2", "")
        if not a2_.endswith(": pass") or "min from release 462.4 ms" not in a2_ or "**462.4 ms = T_off\n  min**" not in P \
                or "≥ 462.4 ms" not in S1:
            bad.append(f"IL9 A2: {a2_!r}")
        for fam_, (r6_, n_) in il9r7.items():
            if kvo.get(f"OCP-IL9-R7-{fam_}") != f"rev6 {r6_} / rev7 0 of {n_}" or f"{fam_} {r6_} → **0**" not in S1:
                bad.append(f"IL9 rev 7 {fam_}: {kvo.get(f'OCP-IL9-R7-{fam_}')!r}")
    except ValueError:
        bad.append("state D / VA keys not numeric")
    for k, s in need.items():
        v = kvo.get(k, "")
        num = need_digits.get(k) or re.findall(r"[0-9]+(?:\.[0-9]+)?", s)
        if not v or s not in S1 or not all(n in v for n in num):
            bad.append(f"{k}: out {v!r} vs plan {s!r}")
    if "**0.462–1.199 s**" not in S1 or "| T_off min | **0.462 s**" not in O or "| T_off max | **1.199 s**" not in O:
        bad.append("T_off")
    cost = kvo.get("OCP-COST", "")
    pc = "**" + " / ".join(re.findall(r"[+-][0-9.]+", cost)) + "**"
    if pc not in S1 or [x for x in re.findall(r"[+-][0-9.]+", cost)] != re.findall(r"[+-][0-9.]+", pc):
        bad.append(f"cost out {cost!r} vs plan {pc!r}")
    if kvo.get("OCP-G-WORSE") != "0" or "no worse than baseline (0 rows)" not in S1 \
            or "without the lock: 8 of 64" not in kvo.get("OCP-G-NOLOCK", "") or "without the lock 8 of 64 rows worse" not in S1 \
            or "P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0" not in kvo.get("OCP-G-PHASE", ""):
        bad.append("state G / heating path")
    if not re.search(r"I_OS \*\*360 / 406 / 459 mA\*\*", P) or "360 / 406 / 459" not in kvo.get("OCP-RILIM", ""):
        bad.append("RILIM")
    check("6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA "
          "from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and "
          "with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and "
          "margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline "
          "through unlock by phase, RILIM)", not bad, "; ".join(bad))
    st = ["**Status: plan — not applied; awaiting parts and UX review of rev 8.**", "| New S31 pins | **none**", "**0 new gates**",
          "**zero line-VA credit**", "**Q-R18 (lead): ruled**", "**Q-R19 (lead): ruled**", "**Fail-safe power-up default = locked.**", "Lead rulings on the two conflicts", "#### 2.6.2 FW-UI-LOCK rev 8 state machine",
          "#### 2.6.4 FW-UI-STARVE rev 7 (rev 4 parts finding 3, UX item 3; rev 5, rev 6 and rev 7 parts finding 3)",
          "#### 2.6.3 Reset classes (rev 4 parts finding 2; rev 5 parts finding 2; rev 6 parts finding 2; rev 7 parts finding 2)",
          "D       = ¬(OC_OK ∨ T_UPA)", "T_UPA   = T_UP ∧ CLR_ARM                    U134B", "SUP_AC_OK = SUP_OK ∧ RUN_ON_AC                U134A", "CLK     = ¬STAT_LD", "CLR̅ = V_SYS (tied high, rev 6)", "| U133 | **SN74LVC1G14DBVR**",
          "**FW-POLL-LEDGER**", "**0 re-enables** with the polls stopped (clocked clear)",
          "no GPIO43 falling edge and no GPIO23 rising edge from reset assertion to the first app poll", "radar island off **≤ 49 ms**",
          "### 0.1 Rev 8: parts review #8 7690896855, UX #8 7690354862 and lead ruling #8 7690907755", "### 0.2 Rev 7: parts review #8 7688104373", "### 0.3 Rev 6: parts review #8 7685933074 (kept for the record)",
          "**FW-WIFI-TXCAP-WIN rev 8**", "**FW-POLL-LEDGER rev 8: atomic `poll_strobe()`", "**SUPPLY_SEEN witness (U136 SN74LVC1G74):**", "| 0xFF | SUPPLY_SEEN = 1",
          "**F-R8-1 (release-blocking, lead ruling #8 7690907755)**", "**F-R8-2**", "**F-R8-3**", "**F-R8-4 (UX)**", "**F-R8-5**", "**F-R8-6**",
          "**rev 8 (lead ruling #8 7690907755, mandatory and release-blocking):**", "**(rev 8) late radar starts:**", "**A2: T_UP < 0.447 s from the release write**",
          "**low_line** (a 10-in-10-min SUPPLY_WAIT run with at least one witnessed entry, UX B1)", "**Supply return and the screen (rev 8, UX B2).**",
          "**Touches while dark (rev 8, UX nit; ux-wake-buffer v1.9 §6.1.5 @ b62ba4e).**", "**CLR_ARM confirmation (rev 8, parts F2).**",
          "| U136 SUPPLY_SEEN stuck 1 (rev 8) |", "| U136 SUPPLY_SEEN stuck 0 (rev 8) |", "SN74LVC1G74 quantity **+4 incl. U135 and U136 (rev 8)**", "**Cap or budget (lead question): budget.**",
          "**F-R7-1 (UX)**", "**F-R7-2**", "**F-R7-3**", "**F-R7-4**", "**F-R7-5**", "**F-R7-6**", "**F-R7-7**", "**F-R6-1**", "**F-R6-2 (lead)**", "**F-R6-3**", "**F-R6-4**", "**F-R6-5**", "**F-R6-6**", "**F-R6-7**",
          "**User-facing FW-UI-LOCK behaviour is unchanged in rev 6.**", "IL5 (viii) stays a gate stop",
          "FORCE   = ¬(SUP_AC_OK ∧ PANEL_RST_out ∧ POLL_ALLOW)", "POLL_ALLOW = U132 Q", "**No-nuisance analysis (UX item 3; rev 5 change in bold).**",
          "**FW-RADAR-BOOT-QUIET (companion, new).**", "**FW-DU8-GAP (S31, new).**",
          "| RAD-VA6 state D with real frames and TX (rev 7; rev 8 late-start cases; release-blocking) |", "**(rev 7) directed worst alignment:**", "**(rev 7) TX cap:**", "**FW-WIFI-TXCAP-WIN**", "| **L-DEG degraded-session ceiling", "worded \"≤ T_ARM + one frame\" (ruling A1)", "**\"degraded session\"**, never \"hold-up\"",
          "**(rev 6) paced DU1 ledger subtest:**",
          "first frame ≥ 235 ms after the EN rise (FW-RADAR-BOOT-QUIET)", "~~FW-RADAR-EN-HOLD~~ (rev 4) **withdrawn in rev 5**",
          "| IL9 reset classes and supply return (rev 5: scored from reset assertion; rev 6: reset-at-clear cases; rev 7: AC return) |", "| U132 | **SN74LVC1G123DCUR**",
          "PANEL_RST pull-down 10 k → **4.7 k** (value change, lead ruling)", "**ARMING hang ≤ 5 enables**",
          "sampled; bound ≤ 5.09 VA, margin ≥ 10 mVA (F-R7-8).**", "**F-R7-8**", "**F-R5-1**", "**F-R5-2 (UX)**", "**F-R5-3 (lead + UX)**",
          "**F-R5-4 (UX)**", "**F-R5-6**", "### 0.4 Rev 5: parts review #8 7684593122 (kept for the record)",
          "### 0.5 Rev 5: UX review #8 7684333837 (APPROVED rev 4)", "| IL5 store draw (STARVE ledgers, rev 7) and re-enable cap |", "| IL10 lock FSM, counter and ARMING (UX) |", "**An off time ≥ 4.3 s guarantees a cold start**",
          "labelled exception to the ≤ 300 ms dark-touch", "| retry_limit | UI_BRANCH_FAULT (retry_limit) |",
          "- **Confirmed write (rev 4).**", "**0 starve locks**", "| IL3 S31 ordering error (forbidden radar state) |", "| P-OC3 no nuisance |",
          "| P-OC6 replica and heating path through unlock |", "| **IL7 I²C lock path** |", "| IL8 LED shutoff path |",
          "**TPS61169 CTRL = BL_PWM ∧ BL_EN_out**", "PRE̅     = ¬(TRIP ∨ FORCE)",
          "**T_ARM 1.30 s**", "| STUCK_OFF | ARMING timeout; a poll-gap drop in READY (rev 5); an unwitnessed READY drop (rev 8); SUPPLY_WAIT limits (rev 8) | 0 | **rev 8 carries a cause:**", "low_line** (a 10-in-10-min SUPPLY_WAIT run with at least one witnessed entry, UX B1); **not counted**, no hold-off doubling",
          "**≤ 17 VA first second and ≤ 5.1 VA sliding 200 ms from 1 s** (single fault, Q-R18)", "**the branch is never\n  permitted**", "**F-R3-3**", "Q-FW-61/62", "**H-VA-FAULT stays open**", "P-CAP3-R is kept",
          "**Permit truth table (deterministic across reset, power-up and hang):**"]
    miss = [s for s in st if s not in P]
    if P.count("**zero line-VA credit**") < 2 or re.search(r"(full|partial) line-VA credit", P):
        miss.append("interlock VA credit (zero in §0 and §2.5)")
    applied = [m.group(0) for m in re.finditer(
        r"[^\n]{0,40}(BRANCH_ON′|OC_OK|BL_PERMIT|U118|INA186A3|UI_ALLOW|U127|PCA9536|FW-UI-LOCK)[^\n]{0,40}",
        "\n".join(T["contract"] + T["parts"]))]
    rv = [l for l in T["bench90"] if l.startswith("| RAD-VA3 ")]
    rv3 = rv[0] if rv else ""
    rv_bad = (not rv3) or "or re-commands AWAKE only" in rv3 or "does **not** re-command AWAKE" not in rv3 \
        or "no stale ACK" not in rv3
    check("6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, "
          "bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command)",
          not miss and not applied and not rv_bad, f"missing {miss}; applied early {applied[:3]}; RAD-VA3 {rv3[:80]!r}")    # 7. stale strings
    scopes = {"contract": T["contract"], "power": T["power"], "bench": T["bench"], "buffer": T["buffer"],
              "parts §18.11": section(T["parts"], r"^### 18\.11 ", r"^##+ "),
              "parts §20": section(T["parts"], r"^## 20\. ", r"^## "),
              "parts §21": section(T["parts"], r"^## 21\. ", r"^## "),
              "parts §22": section(T["parts"], r"^## 22\. ", r"^## "),
              "parts §23": section(T["parts"], r"^## 23\. ", r"^## "),
              "parts §24": section(T["parts"], r"^## 24\. ", r"^## "),
              "parts §25": section(T["parts"], r"^## 25\. ", r"^## "),
              "parts §26": section(T["parts"], r"^## 26\. ", r"^## "),
              "parts §27": section(T["parts"], r"^## 27\. ", r"^## "),
              "parts §28": section(T["parts"], r"^## 28\. ", r"^## "),
              "parts §29": section(T["parts"], r"^## 29\. ", r"^## "),
              "parts §30": section(T["parts"], r"^## 30\. ", r"^## ")}
    for name, lines in scopes.items():
        hits = [f"{s!r}: {u.strip()[:80]}" for ln, cx in ctx_units(lines) for u, ux in stale_units(ln, cx)
                for s in STALE if s in u and not MARK.search(ux)]
        check(f"7 no live withdrawn values in {name}", not hits, "; ".join(hits[:4]))
    hits = [f"{s!r}: {ln[:60]}" for ln in T["bom"] for s in STALE if s in ln and not MARK.search(ln)]
    check("7 no live withdrawn values in bom", not hits, "; ".join(hits[:4]))
    return res


def plant(T, key, start, old, new):
    T2 = copy.deepcopy(T)
    for i, ln in enumerate(T2[key]):
        if ln.startswith(start) and old in ln:
            T2[key][i] = ln.replace(old, new)
            return T2
    raise SystemExit(f"negative control could not plant: {key} {start} {old!r}")


def dup_row(T, key, start):
    T2 = copy.deepcopy(T)
    i = next(i for i, ln in enumerate(T2[key]) if ln.startswith(start))
    T2[key].insert(i + 1, T2[key][i])
    return T2


def main():
    T = load()
    res = run_checks(T)
    print("# consistency.py output (Gate 2a delta rounds 5-11, contract v0.8m CR-1/CR-2, r1 retry scope, r2 backlight deadline, r3 fail-dark status, CR-3 radar proposal; CR-3 applied as contract v0.9: PIR checks 6n/6o/6p retired, radar checks 6o'/6p' live; apply review r1 checks 6t)\n")
    print("Coverage (honest): exact-copy checks for the Gate 2b register and the DU/HU tables; per-ID semantic "
          "number+unit checks between the contract row, the parts copy and the tagged bench clause (curated required "
          "values plus a bench-subset-of-contract rule with a named allow-list); the DU3 legal set parsed and compared; "
          "envelope (round-8 O18 analytic residual and joint bound, round-10 per-cycle cumulative band-change bound with its arithmetic (incl. the partial-cycle term) tied to the model output, round-11 kernel-class direct bound (worst r, E_dir arithmetic tied to round11.out.md, r ≤ 1.25 and E_dir ≤ 87.0 J), fallback (C) ratio 0.379, FR-PC HDT 138 °C, H-RS-ST), fallback (C) geometry and CH1 numbers matched in the contract, power delta, bench, parts "
          "§21–§27 and the model outputs; DU5 late-ready and HU12 deadlines including the off-grid resume and the Q-FW-54 missed-poll rule; the F6 ±31 coordinates (A121 radar at +31, −45.1; ALS, ALS window, SW1/pinhole at −31/−32) in the contract F-table and §6 rows, parts §1 and §30, with no live superseded coordinate; CR-3 applied (contract v0.9): RADAR_EN/RADAR_WAKE pin and bit, the §11 radar limits, the §6 B17 radome and height keys, GPIO maps, BOM radar rows and no U36/EKMB/PIR, the bench v9.0 rows, parts §31 cost equal to cr3_radar.out.md (live BOM through the frozen estimator), the five new holds, and no live PIR text in operative scopes; CH1 "
          "arithmetic; withdrawn values as live text. **Not covered:** prose outside these rows and sections, values "
          "written in words, whether any number is physically right (that is the model and the review), and "
          "documents not listed in F. A PASS is not an engineering review.\n")
    print("| # | Check | Result | Detail |\n|---|---|---|---|")
    for i, (n, ok, d) in enumerate(res, 1):
        print(f"| {i} | {n} | {'PASS' if ok else 'FAIL'} | {str(d).replace('|', '/')} |")
    nf = sum(1 for _, ok, _ in res if not ok)
    print(f"\n**{len(res) - nf} PASS, {nf} FAIL.**\n")

    print("## Negative controls (planted contradictions; each must FAIL)\n")
    NEG = [
        ("DU3-style: bench runs 2 × 6 ms as legal", plant(T, "bench", "| P-QB4", "**DU3:** run each pattern of the DU3 legal set (",
                                                         "**DU3:** run each pattern of the DU3 legal set (2 × 6 ms, ")),
        ("bench DU8 gap 3 ms vs contract 1 ms", plant(T, "bench", "| P-QB4", "**DU8:** EN gap ≤ 1 ms", "**DU8:** EN gap ≤ 3 ms")),
        ("bench DU5 service bound 150 ms", plant(T, "bench", "| P-QB4", "≥ 100 ms and ≤ 110 ms", "≥ 100 ms and ≤ 160 ms")),
        ("DU7 tag removed from bench", plant(T, "bench", "| P-QB4", "**DU7:** repeat", "repeat")),
        ("duplicate HU3 row in the contract", dup_row(T, "contract", "| HU3 |")),
        ("DU10 present but DU1 missing", plant(T, "contract", "| DU1 |", "| DU1 |", "| DUx |")),
        ("contract HU13 deadline 20 s", plant(T, "contract", "| HU13 |", "origin + 10 s**", "origin + 20 s**")),
        ("live 45.7 J in the contract §11 residual clause (row also carries a withdrawn note)",
         plant(T, "contract", "| **Fault protection", "full-wave fired 49.5 J (round5)", "full-wave fired 45.7 J (round5)")),
        ("live T_m ≥ 190 °C in the contract H-RS register row", plant(T, "contract", "| **H-RS**", "T_m ≥ 210 °C (v0.9f", "T_m ≥ 190 °C (v0.9f")),
        ("live T_m ≥ 200 °C in the contract H-RS register row", plant(T, "contract", "| **H-RS**", "T_m ≥ 210 °C (v0.9f", "T_m ≥ 200 °C (v0.9f")),
        ("CH1 16.72 V in contract §11a", plant(T, "contract", "| 1 | V_bus", "= 16.85 V", "= 16.72 V")),
        ("HU12 dead band 8.37–9.78 V without E_VAC", plant(T, "contract", "| HU12 |", "dead band 7.84–10.31 V", "dead band 8.37–9.78 V")),
        ("HU13 deadline 20 s in contract and parts (bench left at 10 s)",
         plant(plant(T, "contract", "| HU13 |", "origin + 10 s", "origin + 20 s"), "parts", "| HU13 |", "origin + 10 s", "origin + 20 s")),
        ("parts register copy drifts", plant(T, "parts", "| **H-RS**", "τ_T ≤ 10 s", "τ_T ≤ 30 s")),
        ("HU12 resume 2666 ms in contract", plant(T, "contract", "| HU12 |", "or 1666 ms", "or 2666 ms")),
        ("bench DU5 timeout cap 200 ms", plant(T, "bench", "| P-QB4", "≤ 150 ms cap),", "≤ 200 ms cap),")),
        ("power R13 PL1 114.6 °C", plant(T, "power", "| R13 |", "PL1 ≤ 110.6 °C", "PL1 ≤ 114.6 °C")),
        ("bench P-RS (g) reverted to T2 + half-wave", plant(T, "bench", "| **P-RS**", "T2 + main-bridge diode short", "T2 + half-wave")),
        ("contract HU12 off-grid deadline 1776 ms", plant(T, "contract", "| HU12 |", "**1786 ms**", "**1776 ms**")),
        ("contract fault row shield ratio 0.446", plant(T, "contract", "| **Fault protection", "PL1/surface-rise ≤ 0.379", "PL1/surface-rise ≤ 0.446")),
        ("contract §6 C_bulk back at y +20.5 … +30.5", plant(plant(T, "contract", "- **v0.8f: C_bulk**", "y +20.0 … +30.0", "y +20.5 … +30.5"), "contract", "| Back, right", "y +20.0 … +30.0", "y +20.5 … +30.5")),
        ("live 68.5 J bound in power R13", plant(T, "power", "| R13 |", "analytic residual bound 87.0 J", "residual bound 68.5 J")),
        ("late-ready case dropped from bench P-QB4", plant(T, "bench", "| P-QB4", "(v) **late-ready:**", "(v) **late:**")),
        ("bench P-PFB HU12 deadline 1766 ms", plant(T, "bench", "| **P-PFB**", "≤ 1841 ms", "≤ 1766 ms")),
        ("contract fault row HDT 130 °C", plant(T, "contract", "| **Fault protection", "≥ 138 °C − 15 K", "≥ 130 °C − 15 K")),
        ("bench P-RS (g) blocker 125 °C", plant(T, "bench", "| **P-RS**", "TP-PL1 ≤ 118 °C", "TP-PL1 ≤ 125 °C")),
        ("live τ_T ≤ 20 s in the contract fault row", plant(T, "contract", "| **Fault protection", "τ_T ≤ 10 s", "τ_T ≤ 20 s")),
        ("H-RS-PULSE register key renamed in contract §12a", plant(T, "contract", "| **H-RS-PULSE**", "| **H-RS-PULSE**", "| **H-RS-PLS**")),
        ("P-RS pulse-train release blocker dropped", plant(T, "bench", "| **P-RS**", "pulse train (release blocker, H-RS-PULSE): TP-PL1 ≤ 118 °C", "pulse train (logged): TP-PL1 ≤ 118 °C")),
        ("contract partial-cycle term dropped (64.8 J)", plant(T, "contract", "| **Fault protection", "= 50.9 + 6.3 + 14.0 = 71.2 J", "= 50.9 + 14.0 = 64.8 J")),
        ("model round10 per-cycle bound 61.2 J (docs say 71.2 J)", plant(T, "model10", "**Cumulative bound (per-cycle form)", "= 71.2 J**", "= 61.2 J**")),
        ("instantaneous floor reinstated in the contract fault row", plant(T, "contract", "| **Fault protection", "so the **per-cycle floor** is I_rms,k ≥ 2.773 In", "so I_F1 ≥ 2.773 In pointwise")),
        ("model round9 cumulative 94.8 J (docs say 64.8 J)", plant(T, "model9", "**Cumulative bound.**", "= **64.8 J**", "= **94.8 J**")),
        ("live 'proven maximum' fixed-band claim back in the contract fault row",
         plant(T, "contract", "| **Fault protection", "; these per-band products bound fixed-band clearing", "; proven maximum **87.0 J**")),
        ("power R13 floor 2.37 In", plant(T, "power", "| R13 |", "per-cycle floor 2.773 In", "per-cycle floor 2.37 In")),
        ("bench P-RS F1 ∫i² limit dropped", plant(T, "bench", "| **P-RS**", "≤ 5.908 A²s on every fired clearing", "≤ the lemma bound on every fired clearing")),
        ("contract k_F 1.25 applied wrongly (5.000 A²s)", plant(T, "contract", "| **Fault protection", "8.61 Ω × 5.908 A²s", "8.61 Ω × 5.000 A²s")),
        ("contract HU12 missed-poll gap > 25 ms", plant(T, "contract", "| HU12 |", "gap > 15 ms", "gap > 25 ms")),
        ("model round11 worst r 1.3560 (docs say 1.056)", plant(T, "model11", "**Worst admitted r", "r = 1.0560**", "r = 1.3560**")),
        ("contract fault row direct residual 61.7 J", plant(T, "contract", "| **Fault protection", "+ 14.0 J = 67.7 J", "+ 14.0 J = 61.7 J")),
        ("bench Q-FW-54 14 ms case dropped", plant(T, "bench", "| **P-PFB**", "and in a second run to 14 ms", "")),
        ("parts §27 claims r closes at ≤ 1.0", plant(T, "parts", "per the lead\u0027s direction it is **covered by the carried 87.0 J**", "covered by the carried 87.0 J", "closed at r ≤ 1.0")),
        ("contract F-table ALS at x −32", plant(T, "contract", "| B3 (P40) | Button tab", "**ALS centre x −31**", "**ALS centre x −32**")),
        ("contract ALS window centred on the pinhole x −32", plant(T, "contract", "| ALS B18", "chin window centred on the ALS (x −31", "chin window centred on the pinhole (x −32")),
        ("CR-1 re-arm level 16.85 V in contract and parts DU8 (below the cr1 minimum)",
         plant(plant(T, "contract", "| DU8 |", "CC_V_BUS_REARM = 16.90 V", "CC_V_BUS_REARM = 16.85 V"),
               "parts", "| DU8 |", "CC_V_BUS_REARM = 16.90 V", "CC_V_BUS_REARM = 16.85 V")),
        ("CR-1 backlight deadline extended by restarts (both copies)",
         plant(plant(T, "contract", "| DU8 |", "not extended by qualification restarts", "restarted by each qualification restart"),
               "parts", "| DU8 |", "not extended by qualification restarts", "restarted by each qualification restart")),
        ("CR-1 stalled-qualification bench case dropped",
         plant(T, "bench", "| P-QB4", "stalled: BL_EN low ≤ 816 ms after the LL_SHED set edge", "stalled: recorded")),
        ("CR-1 stale read-back treated as clear (both copies)",
         plant(plant(T, "contract", "| DU8 |", "a pending, missing or stale read-back counts as SHED = 1", "a pending read-back counts as SHED = 0"),
               "parts", "| DU8 |", "a pending, missing or stale read-back counts as SHED = 1", "a pending read-back counts as SHED = 0")),
        ("CR-1 missed-poll bench cases dropped",
         plant(T, "bench", "| P-QB4", "missed-poll (detection): BL_EN low ≤ 16 ms after the last valid poll with no pulse", "missed-poll (detection): recorded")),
        ("CR-1 retry cap removed from DU8 (both copies)",
         plant(plant(T, "contract", "| DU8 |", "**N_R = 1** retry with the backlight on", "unlimited retries with the backlight on"),
               "parts", "| DU8 |", "**N_R = 1** retry with the backlight on", "unlimited retries with the backlight on")),
        ("CR-1 DU6 17 sheds unscoped (both copies)",
         plant(plant(T, "contract", "| DU6 |", "17 clean-recovery sheds", "17 sheds"),
               "parts", "| DU6 |", "17 clean-recovery sheds", "17 sheds")),
        ("CR-1 LL_SHED read-back dropped from DU8 (both copies)",
         plant(plant(T, "contract", "| DU8 |", "LL_SHED (74HC165 byte 1 bit 3) is read", "SHED is assumed clear"),
               "parts", "| DU8 |", "LL_SHED (74HC165 byte 1 bit 3) is read", "SHED is assumed clear")),
        ("CR-3 r1: contract names U117 as 74LVC2G74", plant(T, "contract", "  RADAR_ARM ∧ RADAR_LATCH**); enable latch U117", "U117 **SN74LVC1G74DCUR**", "U117 **74LVC2G74**")),
        ("CR-3 r1: contract §11a U117 clear on RUN_ON_AC", plant(T, "contract", "| **RADAR_EN** (v0.9, CR-3)", "CLR̅ = BRANCH_ON)", "CLR̅ = RUN_ON_AC)")),
        ("CR-3 r1: BOM line 28 U117 wiring dropped", plant(T, "bom", '28,"U15-U20,U117",7,', "D = PRE = V_SYS, CLK = RADAR_EN, CLR = BRANCH_ON", "CLK = RADAR_EN")),
        ("CR-3 r1: H-CR3-ISO allows a hardware fallback (both copies)",
         plant(plant(T, "contract", "| **H-CR3-ISO** |", "**No hardware change**", "ABS-T may be added"), "parts", "| **H-CR3-ISO** |", "**No hardware change**", "ABS-T may be added")),
        ("CR-3 r1: H-CR3-ABS V-1 fallback (both copies)",
         plant(plant(T, "contract", "| **H-CR3-ABS** |", "No other fallback.", "Fallback: Eccosorb MMI (V-1)."), "parts", "| **H-CR3-ABS** |", "No other fallback.", "Fallback: Eccosorb MMI (V-1).")),
        ("CR-3 r1: H-CR3-FS required at apply (both copies)",
         plant(plant(T, "contract", "| **H-CR3-FS** |", "**a Gate 2b schematic item**, not apply work", "required at apply"), "parts", "| **H-CR3-FS** |", "**a Gate 2b schematic item**, not apply work", "required at apply")),
        ("CR-3 r1: H-RAD closes without P-CAP3-R (both copies)",
         plant(plant(T, "contract", "| **H-RAD** |", " **and P-CAP3-R** (single fault)", ""), "parts", "| **H-RAD** |", " **and P-CAP3-R** (single fault)", "")),
        ("CR-3 r1: bench P-CAP4-R settling 50 ms", plant(T, "bench90", "| **P-CAP4-R radar running, normal** |", "throttle settles **≤ 19 ms**", "throttle settles **≤ 50 ms**")),
        ("CR-3 r2: P-CAP4-R normal pass allows the fault 17 VA", plant(T, "bench90", "| **P-CAP4-R radar running, normal** |", "**first second ≤ 16 VA** and", "**first second ≤ 16 VA** (≤ 17 VA with a fault) and")),
        ("CR-3 r2: P-CAP3-R from-1 s limit 5.5 VA", plant(T, "bench90", "| **P-CAP3-R radar running, single fault** |", "**≤ 5.1 VA from 1 s**", "**≤ 5.5 VA from 1 s**")),
        ("CR-3 r2: P-CAP3-R row dropped", plant(T, "bench90", "| **P-CAP3-R radar running, single fault** |", "| **P-CAP3-R radar running, single fault** |", "| P-CAP3 note |")),
        ("CR-3 r2: H-RAD fault limit 5.5 VA (both copies)",
         plant(plant(T, "contract", "| **H-RAD** |", "≤ 5.1 VA from 1 s**", "≤ 5.5 VA from 1 s**"), "parts", "| **H-RAD** |", "≤ 5.1 VA from 1 s**", "≤ 5.5 VA from 1 s**")),
        ("CR-3 r2: P-RAD2 Path F accepts a rear wake", plant(T, "bench90", "| P-RAD2 |", "**0 rear or through-wall screen wakes**", "≤ 1 rear screen wake")),
        ("CR-3 r2: P-RAD2 Path F re-scores the dB miss", plant(T, "bench90", "| P-RAD2 |", "Path F does not re-score (a)", "Path F re-scores (a)")),
        ("CR-3 r2: P-RAD2 Path F front 2.0 s approach", plant(T, "bench90", "| P-RAD2 |", "within **0.5 s + T_c (≤ 0.8 s)** (approach)", "within **2.0 s** (approach)")),
        ("CR-3 r2: cr3doc P-RAD2 row differs from the bench", plant(T, "cr3doc", "| P-RAD2 |", "**Path F (ruled", "**Path F (")),
        ("CR-3 r2: H-CR3-ISO Path F missing (both copies)",
         plant(plant(T, "contract", "| **H-CR3-ISO** |", "**Path F.**", ""), "parts", "| **H-CR3-ISO** |", "**Path F.**", "")),
        ("CR-3 r2: H-CR3-ISO forbids through-wall presence (both copies)",
         plant(plant(T, "contract", "| **H-CR3-ISO** |", "PRESENCE through walls stays allowed", "PRESENCE through walls is a fail"), "parts", "| **H-CR3-ISO** |", "PRESENCE through walls stays allowed", "PRESENCE through walls is a fail")),
        ("CR-3 r2: H-RAD-REG keeps a team FCC determination (both copies)",
         plant(plant(T, "contract", "| **H-RAD-REG** |", "the team does no regulatory analysis", "a qualified FCC/ISED determination is required"), "parts", "| **H-RAD-REG** |", "the team does no regulatory analysis", "a qualified FCC/ISED determination is required")),
        ("CR-3 r2: H-RAD-REG not an owner sign-off (both copies)",
         plant(plant(T, "contract", "| **H-RAD-REG** |", "**Owner sign-off (Stefan) before first RF operation of own boards**", "**FCC/ISED gate**"), "parts", "| **H-RAD-REG** |", "**Owner sign-off (Stefan) before first RF operation of own boards**", "**FCC/ISED gate**")),
        ("CR-3 r2: P-RAD1 bevel coupon dropped", plant(T, "bench90", "| P-RAD1 |", "**Bevel coupon (Q-ID-R1):**", "")),
        ("CR-3 r2: contract radar row VA DARK edited", plant(T, "contract", "| **Radar island (v0.9, CR-3)** |", "DARK 3.171 / 5.691 VA", "DARK 3.171 / 4.975 VA")),
        ("CR-3 r2: A121 package axes swapped in the contract", plant(T, "contract", "| Radar tab B17 (v0.9, CR-3) |",
                                                                     "**package 5.20 (X, columns 1–10, Rx–Tx) ∥ x, 5.50 (Y, rows A–K) ∥ y**",
                                                                     "**package 5.50 (Y, rows A–K) ∥ x, 5.20 (X, columns 1–10, Rx–Tx) ∥ y**")),
        ("CR-3 r2: A121 body extent edited in the CR-3 record", plant(T, "cr3doc", "| A121 package |", "x +28.40 … +33.60", "x +28.25 … +33.75")),
        ("CR-3 r2: FW-RADAR-VA dropped from the record", plant(T, "cr3doc", "| FW-RADAR-VA |", "| FW-RADAR-VA |", "| FW-RADAR-XX |")),
        ("CR-3 r3: Path F entry drops the (b)-only case in the parts copy", plant(T, "parts", "| **H-CR3-ISO** |", " (a (b)-only miss with (a) met included)", "")),
        ("CR-3 r3: ABS-P coverage exception restored in the contract", plant(T, "contract", "| Radar tab B17 (v0.9, CR-3) |",
                                                                              "(**no coverage exception**, lead ruling Q-R14, #8 7679236047: a notch or relief that would intrude is moved or removed)",
                                                                              "(a cut into it is a coverage exception on P-RAD2, lead ruling)")),
        ("CR-3 r3: E-plane [verify] dropped from the CR-3 record", plant(T, "cr3doc", "| A121 centre |", " [verify: Acconeer, or the P-RAD1 E/H cut]", "")),
        ("CR-3 r3: P-RAD1 E/H cut dropped (bench)", plant(T, "bench90", "| P-RAD1 |", "**E/H axis cut (apply r3;", "**Axis note (")),
        ("CR-3 r3: contract line cap back to 4.996 VA", plant(T, "contract", "| **Line cap (operative, L1–L3)** |", "gives 5.712 VA from 1 s (was 4.996)", "gives 4.996 VA from 1 s")),
        ("CR-3 r3: energy-buffer 5.003 VA claim live again", plant(T, "buffer", "| #6-2 single fault |", "~~5.003 VA ≤ 5.1~~ **superseded", "**5.003 VA ≤ 5.1** **superseded")),
        ("O2 plan: status changed to applied", plant(T, "ocplan", "**Status: plan", "plan — not applied; awaiting parts and UX review", "applied")),
        ("O2 plan: trip max 653 mA (out says 623)", plant(T, "ocplan", "| Trip current", "**562 / 592 / 623 mA**", "**562 / 592 / 653 mA**")),
        ("O2 plan: interlock needs a new S31 pin", plant(T, "ocplan", "| Interlock |", "**0 new gates**", "one new gate")),
        ("O2 out: VA from 1 s 5.212", plant(T, "ocp", "- OCP-VA-1S:", "5.081", "5.212")),
        ("O2 plan: qty-10 cost +5.36", plant(T, "ocplan", "| Cost Δ per unit", "+12.60", "+5.36")),
        ("O2 plan r3: IL3 drops the 17 VA first-second limit", plant(T, "ocplan", "| IL3 S31 ordering error", "**≤ 17 VA first second and ≤ 5.1 VA", "**≤ 5.1 VA")),
        ("O2 plan r3: ARMING timeout counted as a trip", plant(T, "ocplan", "| STUCK_OFF | ARMING timeout;", "**not counted**", "counted")),
        ("O2 plan r7: DU6 STARVE back to the rev 6 13.41 mJ (out says 11.92)", plant(T, "ocplan", "| DU6 debit |", "**11.92 mJ**", "**13.41 mJ**")),
        ("O2 plan r7: DU6 margin back to +2.9 mJ", plant(T, "ocplan", "| DU6 debit |", "margin **+89.1 mJ (11.4 %)**", "margin **+2.9 mJ (0.4 %)**")),
        ("O2 plan r6: level clear restored (CLR̅ = ¬(T_UP ∧ PRE̅))", plant(T, "ocplan", "D       = ¬(OC_OK ∨ T_UPA)", "D       = ¬(OC_OK ∨ T_UPA)", "CLR̅     = ¬(T_UP ∧ PRE̅)")),
        ("O2 plan r6: P-OC4 polls-stopped back to ≤ 1", plant(T, "ocplan", "| P-OC4", "**0 re-enables** with the polls stopped", "**≤ 1** with the polls stopped")),
        ("O2 plan r6: IL9 radar off back to 46 ms", plant(T, "ocplan", "| IL9 reset classes", "radar island off **≤ 49 ms**", "radar island off **≤ 46 ms**")),
        ("O2 plan r6: U133 swapped to a plain 1G04", plant(T, "ocplan", "| U133 |", "**SN74LVC1G14DBVR**", "SN74LVC1G04DBVR")),
        ("O2 out r7: IL9 rev 7 family A fresh enables 12", plant(T, "ocp", "- OCP-IL9-R7-A:", "rev7 0 of", "rev7 12 of")),
        ("O2 out r7: state D margin 28.5 mVA", plant(T, "ocp", "- OCP-D7-MARGIN-MVA:", "38.5", "28.5")),
        ("O2 out r8: state D rev 8 margin negative", plant(T, "ocp", "- OCP-D8-MARGIN-MVA:", "- OCP-D8-MARGIN-MVA: ", "- OCP-D8-MARGIN-MVA: -")),
        ("O2 out r8: IL5 F4d rev 8 under-books 12", plant(T, "ocp", "- OCP-IL5-F4D:", "rev8 0 lost", "rev8 12 lost")),
        ("O2 out r8: IL9 A2 min from release 300.0 ms", plant(T, "ocp", "- OCP-IL9-A2:", "min from release 462.4", "min from release 300.0")),
        ("O2 plan r8: SUPPLY_SEEN witness dropped", plant(T, "ocplan", "| F4 |", "**SUPPLY_SEEN witness (U136 SN74LVC1G74):**", "**SUP_OK read:**")),
        ("O2 plan r8: low_line STUCK_OFF cause dropped", plant(T, "ocplan", "| STUCK_OFF |", "**low_line** (a 10-in-10-min", "**branch_not_ready** (a 10-in-10-min")),
        ("O2 out r6: IL5 3 cases over the DU6 term", plant(T, "ocp", "- OCP-IL5:", "0 over bound", "3 over bound")),
        ("O2 out r6: T_ARM need 1.312 s", plant(T, "ocp", "- OCP-TARM-NEED:", "1.297", "1.312")),
        ("O2 plan r6: budget decision dropped", plant(T, "ocplan", "**Cap or budget (lead question): budget.**", "budget.**", "cap.**")),
        ("O2 plan r5: FORCE back on UI_ALLOW", plant(T, "ocplan", "FORCE   = ¬(SUP_AC_OK", "POLL_ALLOW)", "UI_ALLOW)")),
        ("O2 out r5: enable opportunities back to 4", plant(T, "ocp", "- OCP-NOPP:", "5 (1 initial", "4 (1 initial")),
        ("O2 plan r5: PANEL_RST pull-down back to 10 k", plant(T, "ocplan", "| MISC32 |", "10 k → **4.7 k** (value change", "10 k (value change")),
        ("O2 plan r7: §3.2 bound back to 4.992", plant(T, "ocplan", "sampled; bound ≤ 5.09 VA", "5.09 VA, margin ≥ 10 mVA", "4.992 VA, margin ≥ 108 mVA")),
        ("O2 plan r5: RAD-VA6 boot-quiet criterion dropped", plant(T, "ocplan", "| RAD-VA6 state D", "first frame ≥ 235 ms after the EN rise", "first frame after the EN rise")),
        ("O2 out r5: IL5 ledger lost a case", plant(T, "ocp", "- OCP-IL5:", " 0 lost", " 3 lost")),
        ("O2 out r5: in-zone counterexample passes", plant(T, "ocp", "- OCP-D-CEX-VA:", "in-zone 3.2538", "in-zone 3.2438")),
        ("O2 out r4: T_off max back to 1.188 s", plant(T, "ocp", "| T_off max |", "**1.199 s**", "**1.188 s**")),
        ("O2 out r5: state D reachable 3.2595", plant(T, "ocp", "- OCP-D-ENV-VA:", "3.2399", "3.2599")),
        ("O2 plan r4: FORCE back on WDO", plant(T, "ocplan", "FORCE   = ¬(SUP_AC_OK", "PANEL_RST_out", "WDO")),
        ("O2 plan r4: no-nuisance IL5 row dropped", plant(T, "ocplan", "| IL5 store draw", "**0 starve locks**", "few starve locks")),
        ("O2 out r3: G origins lost in the unlock trial", plant(T, "ocp", "- OCP-G-PHASE:", "P3 unlock trial 0", "P3 unlock trial 4")),
        ("O2 plan r7: state D 3.2635 in the summary", plant(T, "ocplan", "| State D from 1 s", "**3.2115 VA**", "**3.2635 VA**")),
        ("O2 plan r7: supply preset dropped (SUP_AC_OK without RUN_ON_AC)", plant(T, "ocplan", "SUP_AC_OK = SUP_OK ∧ RUN_ON_AC", "∧ RUN_ON_AC", "")),
        ("O2 plan r7: armed clear dropped (T_UPA = T_UP)", plant(T, "ocplan", "T_UPA   = T_UP ∧ CLR_ARM", "T_UP ∧ CLR_ARM", "T_UP")),
        ("O2 out r7: DU6 margin 8.9 %", plant(T, "ocp", "- OCP-DU6-PCT:", "11.4", "8.9")),
        ("O2 plan: G vs baseline 2 corners worse", plant(T, "ocp", "- OCP-G-WORSE:", "0", "2")),
        ("RAD-VA3: AWAKE re-command restored", plant(T, "bench90", "| RAD-VA3 ", "does **not** re-command AWAKE", "or re-commands AWAKE only")),
        ("O2 plan: UI_ALLOW applied early in the contract", plant(T, "contract", "| DU8 ", "Re-arm at minimum C", "Re-arm at minimum C, UI_ALLOW")),
        ("O2 plan: interlock VA credit claimed", plant(T, "ocplan", "| 2 | Physical LED shutoff", "**zero line-VA credit**", "full line-VA credit")),
        ("O2 applied early: OC_OK in the contract", plant(T, "contract", "# Interface contract v0.9-draft", "v0.9-draft", "v0.9-draft OC_OK")),        ("CR-3 r3: H-VA-FAULT dropped from the contract register", plant(T, "contract", "| **H-VA-FAULT** |", "| **H-VA-FAULT** |", "| **H-VAF** |")),
        ("CR-3 r3: H-VA-FAULT claims closed (both copies)",
         plant(plant(T, "contract", "| **H-VA-FAULT** |", "No enforceable exclusion exists", "closed by exclusion; no enforceable exclusion exists"),
               "parts", "| **H-VA-FAULT** |", "No enforceable exclusion exists", "closed by exclusion; no enforceable exclusion exists")),
        ("CR-3 r3: FW-RADAR-VA companion safe start dropped", plant(T, "cr3doc", "| FW-RADAR-VA |", "**Companion safe start:**", "**Companion start:**")),
        ("CR-3 r3: bench RAD-VA2 row dropped", plant(T, "bench90", "| RAD-VA2 wake, ACK missed |", "| RAD-VA2 wake, ACK missed |", "| RAD-VAx |")),
        ("CR-3 r3: P-CAP3-R loses the H-VA-FAULT note", plant(T, "bench90", "| **P-CAP3-R radar running, single fault** |", "hold H-VA-FAULT; this row cannot pass until the lead rules", "passes")),
        ("CR-3 r3 Q-R15: contract §7 anchors back at (±38, −37)", plant(T, "contract", "| Back, general (F5) |", "the anchors (±41.5, −37)**", "the anchors (±38, −37)**")),
        ("CR-3 r3 Q-R15: contract F5 table anchors back at (±38, −37)", plant(T, "contract", "| F5 |", "**(±41.5, −37)** (anchors", "**(±38, −37)** (anchors")),
        ("CR-3 r3: cr3 out fault reported PASS at 5.737", plant(T, "cr3", "- CR3-VA-FAULT-OK", "FAIL", "PASS")),
        ("CR-3 r1: CR-3 record Q-R11 back to required at apply", plant(T, "cr3doc", "| **Q-R11** (lead)", "**ruled (#8 7677786378):** Gate 2b schematic item", "open; required at apply")),
        ("CR-3 r1: BOM MISC31 alternate back to MMI", plant(T, "bom", "RD9,MISC31", "none approved: V-0 required", "Eccosorb MMI (UL 94 V-1)")),
        ("CR-3 r1: parts §7 PIR cost row live", plant(T, "parts", "| 5.83 | PIR", "PIR (history; superseded by CR-3, no PIR in any variant; radar cost in §31.2)", "PIR")),
        ("CR-3 r1: parts §3 expander carries a live PIR", plant(T, "parts", "reset with external pull-downs) carries", "PIR (history; superseded by CR-3, no PIR in any variant, §31)", "PIR")),
        ("CR-3 r1: ux §3.3 approach rule unmarked", plant(plant(T, "ux", "- **Approach** at 1–2 m", "**Superseded by", "**Note:"), "ux", "  CR-3 (interface contract v0.9)", "CR-3 (interface contract v0.9): the PIR is removed;", "v0.9:")),
        ("CR-3 r1: P-RAD1 dye-black coupon dropped", plant(T, "bench90", "| P-RAD1 |", "**plus a dye-black, carbon-free PC coupon set**", "**plus a natural PC coupon set**")),
        ("CR-3 r1: P-RAD2 T7 side approach dropped", plant(T, "bench90", "| P-RAD2 |", "T7 side approach along the wall 0.5 m out", "T7 omitted")),
        ("CR-3 r1: BOM U117 named SN74LVC2G74", plant(T, "bom", '28,"U15-U20,U117",7,', "v0.9 CR-3 U117 radar enable latch (", "v0.9 CR-3 U117 SN74LVC2G74 radar enable latch (")),        ("CR-3 r1: fallback D revival not held", plant(T, "parts", "| 39 | **RADAR_EN** (v0.9 D fallback policy", "pin reservation only: **D revival is held (§31.6)**", "if D is revived:")),
        ("CR-3 applied: contract §6 B17 radar centre back at (+31, −46.05)", plant(T, "contract", "| Radar tab B17", "**A121 centre (+31, −45.1 ± 0.1)**", "**A121 centre (+31, −46.05)**")),
        ("CR-3 applied: contract F-table B17 back at x +24 … +36", plant(T, "contract", "| B17 | Radar tab", "**x +25 … +37, from", "**x +24 … +36, from")),
        ("CR-3 applied: contract W1F window 1.20 mm", plant(T, "contract", "| Radar tab B17", "**t 1.48 mm**", "**t 1.20 mm**")),
        ("CR-3 applied: contract §11a RADAR_EN on GPIO57", plant(T, "contract", "| **RADAR_EN** (v0.9, CR-3)", "S31 **GPIO56** output", "S31 **GPIO57** output")),
        ("CR-3 applied: contract §11a RADAR_WAKE on bit 5", plant(T, "contract", "| **RADAR_WAKE** (v0.9, CR-3)", "**74HC165 byte 1 bit 7**", "**74HC165 byte 1 bit 5**")),
        ("CR-3 applied: contract §11 radar DARK 15.18 mW", plant(T, "contract", "| **Radar island (v0.9, CR-3)**", "**DARK 17.18 mW, AWAKE 2.96 mW**", "**DARK 15.18 mW, AWAKE 2.96 mW**")),
        ("CR-3 applied: H-RAD-REG missing from the parts register copy", plant(T, "parts", "| **H-RAD-REG** |", "| **H-RAD-REG** |", "| **H-RADREG** |")),
        ("CR-3 applied: H-CR3-ABS dropped from both registers",
         plant(plant(T, "contract", "| **H-CR3-ABS** |", "| **H-CR3-ABS** |", "| **H-ABS** |"), "parts", "| **H-CR3-ABS** |", "| **H-CR3-ABS** |", "| **H-ABS** |")),
        ("CR-3 applied: parts §14.7 GPIO56 back to PIR_OUT", plant(T, "parts", "| 56 / 57 | **RADAR_EN**", "**RADAR_EN** (v0.9, CR-3) / RECOVERY_BTN | out / in | 10 k down / 10 k up | — |", "PIR_OUT / RECOVERY_BTN | in | — / 10 k up | — |")),
        ("CR-3 applied: BOM U36 PIR row reinstated", plant(T, "bom", "RD1,U110", "RD1,U110,", "RD1,U36,")),
        ("CR-3 applied: BOM U111 MPN drift to STM32L431KBU6", plant(T, "bom", "RD2,U111", "STM32L431CBU6", "STM32L431KBU6")),
        ("CR-3 applied: BOM U116 not on the AND3 line (qty 9)", plant(T, "bom", '30,"U67-U73,U80,U66,U116",10,', '30,"U67-U73,U80,U66,U116",10,', '30,"U67-U73,U80,U66",9,')),
        ("CR-3 applied: bench v9.0 BUF5-R3 row dropped", plant(T, "bench90", "| BUF5-R3 reverse block", "| BUF5-R3 reverse block", "| BUF5-RX reverse block")),
        ("CR-3 applied: bench v8.8 P-PIR1 live again", plant(T, "bench88", "| P-PIR1 |", "**Superseded by CR-3 (contract v0.9): the PIR is removed.**", "PIR walk test, EKMB1207112.")),
        ("CR-3 applied: parts §31 qty-10 all-in 398.24 (out says 400.24)", plant(T, "parts", "| 10 | 394.03 | **400.24**", "**400.24**", "**398.24**")),
        ("CR-3 applied: cr3 out self-check FAIL", plant(T, "cr3", "- CR3-APPLY-SELFCHECK", "PASS", "FAIL")),
        ("CR-3 applied: live PIR text in contract §8", plant(T, "contract", "- **v0.9 (CR-3): A121 60 GHz radar (U110)**", "- **v0.9 (CR-3): A121 60 GHz radar (U110)**", "- **PIR wake:")),
        ("CR-3 applied: contract header back to v0.8m", plant(T, "contract", "# Interface contract v0.9-draft", "v0.9-draft", "v0.8m-draft")),
        ("CR-3 doc DARK power 15.18 mW (out says 17.18)", plant(T, "cr3doc", "| DARK |", "**17.18 mW**", "**15.18 mW**")),
        ("CR-3 radar enable on GPIO57", plant(T, "cr3doc", "| **GPIO56** |", "| **GPIO56** |", "| **GPIO57** |")),
        ("CR-3 PIR fallback reinstated", plant(T, "cr3doc", "| **removed** U36", "**no footprint, no fallback** (EKMB1107112 dropped)", "fallback EKMB1107112 kept")),
        ("CR-3 out radome loss back to 1.0 dB (not the worst-phase 4.9)", plant(T, "cr3", "- CR3-LR-DB", "4.9", "1.0")),
        ("CR-3 A121 reuses U100 (UI charger inhibit)", plant(T, "cr3doc", "| U110 |", "| U110 |", "| U100 |")),
        ("CR-3 P-RAD2 no-wall limit dropped", plant(T, "cr3doc", "| P-RAD2 |", "**no-wall ≥ 36.9 dB** and ", "")),
        ("CR-3 regulatory gate only before sale", plant(T, "cr3doc", "  regulatory analysis. **Gate H-RAD-REG:**", "before **any** RF operation", "before any sale")),
        ("CR-3 A121 left at y −46.05", plant(T, "cr3doc", "- **The A121 takes over", "(+31, −45.1 ± 0.1)", "(+31, −46.05)")),
        ("CR-3 out hold-off 0.84 s (under the 1 s first second)", plant(T, "cr3", "- CR3-HOLDOFF-S", "1.24", "0.84")),
        ("CR-3 doc ACS-stuck AC-fail path without the 1 ms tail", plant(T, "cr3doc", "| ACS stuck | OK or faulted", "**19.90 mJ**", "**19.59 mJ**")),
        ("CR-3 enable back to a level gate on BRANCH_ON (no latch)", plant(T, "cr3doc", "EN_LDO = RADAR_EN", "RADAR_LATCH", "BRANCH_ON")),
        ("CR-3 P-QB4 stuck-high case loses the no-further-shed criterion", plant(T, "cr3doc", "| **QB4-R2", "**no further LL_SHED**", "LL_SHED allowed")),
        ("CR-3 out transfer headroom 0.49 ms (below the 1.0 ms requirement)", plant(T, "cr3", "- CR3-XFER-MS", "3.49", "0.49")),
        ("CR-3 doc C_bulk minimum 37 uF", plant(T, "cr3doc", "- **Minimum usable C_bulk", "73 µF", "37 µF")),
        ("CR-3 Q-R9 still open on the 103.6 mJ allowance", plant(T, "cr3doc", "| Q-R9 |", "**closed by analysis (revision 3, §4.5):**", "open:")),
        ("CR-3 out ACK deadline 0.80 s (inside the max hold-off)", plant(T, "cr3", "- CR3-ACK-S", "5.00", "0.80")),
        ("CR-3 FW-RADAR-EN back to a 50 ms ACK from the edge", plant(T, "cr3doc", "| FW-RADAR-EN |", "**ACK deadline (revision 4):**", "expect the companion ACK at 0x52 within 50 ms;")),
        ("CR-3 brownout claimed to clear U117", plant(T, "cr3doc", "    is U117's **only** clear input", "a brownout does **not** clear it", "a brownout clears it")),
        ("CR-3 BUF5-R1 back to PF trip at MODE", plant(T, "cr3doc", "| BUF5-R1 transfer", "**Trigger-specific timing", "MODE rises with V_bus ≥ 12.97 V; **Trigger-specific timing")),
        ("CR-3 BUF5-R1 PF -> MODE 0.1 ms applied to every trigger (PFB limit dropped)", plant(T, "cr3doc", "| BUF5-R1 transfer", "**PFB-triggered:** last qualifying peak → MODE ≤ 63.00 ms", "**PFB-triggered:** PF → MODE ≤ 0.1 ms")),
        ("CR-3 out PFB trigger at 33.00 ms", plant(T, "cr3", "- CR3-TRIG", "PFB 63.00 ms", "PFB 33.00 ms")),
        ("CR-3 radar recovery limit 5 per hour", plant(T, "cr3doc", "| FW-RADAR-EN |", "At most **3 recoveries per rolling hour**", "At most **5 recoveries per rolling hour**")),
        ("CR-3 commanded reboot without a boot-count baseline", plant(T, "cr3doc", "| FW-RADAR-UPD |", "record the expected boot count (current + 1) as the new baseline", "reboot the companion")),
        ("CR-3 PF timing origin back to the PF_OK edge", plant(T, "cr3doc", "| PF |", "| V_bus crossing the PF trip |", "| PF output falling |")),
        ("CR-3 BUF5-R1 PF interval measured from PF_OK (RC excluded)", plant(T, "cr3doc", "| BUF5-R1 transfer", "**full interval from V_bus crossing that measured PF trip to MODE ≤ 0.1 ms**", "**PF → MODE ≤ 0.1 ms**")),
        ("CR-3 commanded reboot wait unbounded", plant(T, "cr3doc", "| FW-RADAR-EN |", "NACKs and timeouts at 0x52 are ignored for up to **5.00 s**", "NACKs and timeouts at 0x52 are ignored")),
        ("CR-3 RAD4-S7 without polling through the outage", plant(T, "cr3doc", "| RAD4-S7", "0x52 polled every 50 ms through each outage", "0x52 not polled during the outage")),
        ("CR-3 RAD4-S6 NRST released before the injection (ACK not pending)", plant(T, "cr3doc", "| RAD4-S6", "**held low through the injection; released ≥ 10 ms after the dip ends**", "**released 1 s after the edge**")),
        ("CR-3 RAD4-S6 S31-reset trials scored from the lost deadline", plant(T, "cr3doc", "| RAD4-S6", "the original edge and its deadline are lost with the reset and are not scored", "the original 5.00 s deadline is scored")),
        ("CR-3 out bench V_bus at MODE 12.97 V (the PF trip)", plant(T, "cr3", "- CR3-VMODE-BENCH-V", "12.69", "12.97")),
        ("CR-2 HU13 (e) without hardware LL_SHED (both copies)",
         plant(plant(T, "contract", "| HU13 |", "or hardware LL_SHED = 1", "or a degraded block"),
               "parts", "| HU13 |", "or hardware LL_SHED = 1", "or a degraded block")),
        ("CR-2 HU5 reverted to valid while Q_CELL stays open (both copies)",
         plant(plant(T, "contract", "| HU5 |", "**Validity (CR-2, v0.8m):** a passed cross-check is taken with Q_CELL closed and stays valid from acquisition, whether Q_CELL then stays closed or opens, until the first expiry case (a)–(d) below; nothing else expires it", "Valid while Q_CELL stays open with no MODE = 1"),
               "parts", "| HU5 |", "**Validity (CR-2, v0.8m):** a passed cross-check is taken with Q_CELL closed and stays valid from acquisition, whether Q_CELL then stays closed or opens, until the first expiry case (a)–(d) below; nothing else expires it", "Valid while Q_CELL stays open with no MODE = 1")),
    ]
    print("| Control | Checks failing | Caught |\n|---|---|---|")
    ok_all = True
    for nm, T2 in NEG:
        f = [n for n, ok, _ in run_checks(T2) if not ok]
        caught = bool(f)
        ok_all &= caught
        print(f"| {nm} | {'; '.join(f[:3]) or 'none'} | {'yes' if caught else '**NO**'} |")
    print(f"\n**Negative controls: {'all caught' if ok_all else 'NOT all caught'}.**")
    sys.exit(1 if (nf or not ok_all) else 0)


if __name__ == "__main__":
    main()
