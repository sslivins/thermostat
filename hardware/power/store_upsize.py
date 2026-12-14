"""Energy-store upsizing study (issue #9). Calculated, not measured.

Offline model. Reads two files from this directory:
  buffer.out.md       floor net drain at V_BR at the 3.0 VA cap (section 5)
  store_prices.json   price/stock snapshot written by store_prices.py

Every input carries a tag:
  [C] calculated here or in buffer.py
  [S] sourced (distributor listing via findchips/TME, or a TI datasheet
      already cited in docs/energy-buffer.md)
  [U] unverified (no primary datasheet retrieved for this study; value
      from a distributor listing or a representative part)
  [E] engineering estimate / assumption

Run (stdlib only, python:3.12-slim):
  python store_upsize.py > store_upsize.out.md
"""
import json, math, re, os

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- baseline
def floor_drain():
    """Floor net drain W at V_BR, 3.0 VA row of buffer.out.md section 5 [C]."""
    txt = open(os.path.join(HERE, "buffer.out.md"), encoding="utf-8").read()
    m = re.search(r"^\| 3\.0 VA \| ([\d.]+) \| ([\d.]+) \| \*\*(\d+)\*\* \| [^|]+\| (\d+) \|", txt, re.M)
    if not m:
        raise SystemExit("buffer.out.md: 3.0 VA row not found")
    return float(m.group(2)), int(m.group(3)), int(m.group(4))

P_FLOOR, NEED_A_BUF, NEED_E_BUF = floor_drain()   # W, J, J  [C buffer.py]
T_A, T_E = 310, 600                               # s  (design points A, E)
TARGETS_MIN = (10, 20, 30)

ETA = 0.85               # boost/buck-boost efficiency store -> V_BR [E, as buffer.py ETA_BOOST]
V_BR_MIN_UNTHR = 3.335   # V, V_BR unthrottled min (charger supply) [C buffer.py]
I_CHG = (0.135, 0.150, 0.165)   # A, BQ25173 R_ISET 2.00 k [S SLUSDY6 7.5]
I_HEADROOM = 0.176       # A, dark headroom 0.228 A minus hold-up recharge 0.052 A [C buffer.out.md s5]
RON = 1.45               # Ohm, BQ25173 max [S SLUSDY6]
FB_TOL = 0.99 * 0.998    # FB -1 %, divider 0.1 % (min float factor) [S]
ETA_PRE = 0.90           # pre-regulator boost efficiency, LIC/LFP charge path [E]
V_PRE = 3.9              # V, pre-regulator output feeding the linear charger [E]

# ------------------------------------------------------------ geometry [mech e9716f2]
Z_AVAIL = 24.05 - 1.0    # mm, pocket floor z 1.0 to panel back z 24.05 [S mech e9716f2 s9.1 F7]
AIR = 1.0                # mm each side [E]
D_FREE = Z_AVAIL - 2 * AIR   # 21.05 mm can diameter with no added depth
L_NOW = 44.0             # mm body length, boss ring -30 to LED-zone limit +14 [S mech e9716f2]
L_O17 = 52.8             # mm with the O17 boss move to (+24,-35) [S mech e9716f2; needs mech check]
D_TOL = 0.5              # mm, can diameter tolerance / sleeve [E]
BACK_ZONE_H = 13.5       # mm, back tall-zone height limit (lie-flat cells only) [S]

# ------------------------------------------------------------ life model [E]
def life_years(L_h, T_rated, V_rated, V_float, T_store, dV):
    """Arrhenius x2 per 10 C, x2 per dV below rated voltage. Rule of thumb [E]."""
    return L_h * 2 ** ((T_rated - T_store) / 10) * 2 ** ((V_rated - V_float) / dV) / 8766

# ------------------------------------------------------------ parts
# kind: edlc | lic | lfp | lto.  tolC: (min, max) capacitance factor new.
# Sizes D x L mm. Ratings from listings [U] unless noted.
PARTS = {
 "HV1840-2R7606-R": dict(kind="edlc", mfr="Eaton", C=60, Vr=2.7, D=18.0, L=42.0, esr=18, Lh=1000, Tr=65,
     tol=(0.9, 1.3), trange="-40..65 C [U]", leads="radial, lies in slot (current S5)"),
 "HV1860-2R7107-R": dict(kind="edlc", mfr="Eaton", C=100, Vr=2.7, D=18.0, L=60.5, esr=12, Lh=1000, Tr=65,
     tol=(0.9, 1.3), trange="-40..65 C [U]", leads="radial"),
 "DGH107Q2R7": dict(kind="edlc", mfr="Knowles CDE", C=100, Vr=2.7, D=22.0, L=45.0, esr=None, Lh=1000, Tr=65,
     tol=(0.9, 1.3), trange="-40..65 C [U]", leads="snap-in: cannot lie flat on its pins; bracket + wires [E]"),
 "SCCX50B207SSB": dict(kind="edlc", mfr="Kyocera AVX", C=200, Vr=2.7, D=30.0, L=50.0, esr=None, Lh=1000, Tr=65,
     tol=(0.9, 1.3), trange="-40..65 C [U]", leads="snap-in [U]: bracket + wires [E]"),
 "TV1840-3R0606-R": dict(kind="edlc", mfr="Eaton", C=60, Vr=3.0, D=18.0, L=42.0, esr=13, Lh=1000, Tr=85,
     tol=(0.9, 1.3), trange="-40..85 C [U]", leads="radial [U], same body as HV1840 [U]"),
 "VEC3R0107QG": dict(kind="edlc", mfr="Vinatech", C=100, Vr=3.0, D=22.0, L=45.0, esr=None, Lh=1000, Tr=65,
     tol=(0.9, 1.3), trange="-40..65 C [U]", leads="snap-in [U]: bracket + wires [E]"),
 "HS1625-3R8227-R": dict(kind="lic", mfr="Eaton", C=220, Vr=3.8, D=16.5, L=27.0, esr=100, Lh=1000, Tr=70,
     tol=(0.8, 1.2), trange="-15..70 C [S TME listing]", leads="radial 7.5 mm"),
 "HSL1625-3R8227-R": dict(kind="lic", mfr="Eaton", C=220, Vr=3.8, D=16.5, L=27.0, esr=None, Lh=1000, Tr=70,
     tol=(0.8, 1.2), trange="low-temp variant of HS1625 [U]", leads="radial 7.5 mm [U]"),
 "HS1225-3R8127-R": dict(kind="lic", mfr="Eaton", C=120, Vr=3.8, D=12.9, L=27.0, esr=None, Lh=1000, Tr=70,
     tol=(0.8, 1.2), trange="-15..70 C [U]", leads="radial 5 mm"),
 "HS1016-3R8306-R": dict(kind="lic", mfr="Eaton", C=30, Vr=3.8, D=10.5, L=18.0, esr=None, Lh=1000, Tr=70,
     tol=(0.8, 1.2), trange="-15..70 C [U]", leads="radial"),
 "LIC1840Q3R8507": dict(kind="lic", mfr="Taiyo Yuden", C=500, Vr=3.8, D=18.0, L=40.0, esr=None, Lh=1000, Tr=70,
     tol=(0.8, 1.2), trange="-25..70 C [U]", leads="radial [U]"),
 "LFP 14500 600 mAh (representative)": dict(kind="lfp", mfr="various [U]", Ah=0.6, Vnom=3.2, D=14.0, L=50.0,
     trange="charge 0..45 C, discharge -20..60 C [U]", leads="tabbed [U]"),
 "LTO 18650 1.3 Ah (representative)": dict(kind="lto", mfr="various [U]", Ah=1.3, Vnom=2.4, D=18.0, L=65.0,
     trange="-30..60 C [U]", leads="tabbed [U]"),
}

# ------------------------------------------------------------ options
# (key, group, title, [(mpn, n)], float V, cut V, circuit, life (V_float for life), notes)
CUT_EDLC = 1.00          # BUF_LOW [S buffer.py V_CUT]
CUT_LIC = 2.40           # V, above the 2.2 V LIC minimum [E margin]
OPTS = [
 ("1a", 1, "S5 baseline: 1 x HV1840 60 F @ 2.50 V", [("HV1840-2R7606-R", 1)], 2.50, CUT_EDLC, "none (current design)"),
 ("1b", 1, "1 x DGH107Q2R7 100 F @ 2.50 V", [("DGH107Q2R7", 1)], 2.50, CUT_EDLC, "none electrical; store thresholds unchanged"),
 ("1c", 1, "1 x SCCX50B207SSB 200 F @ 2.50 V", [("SCCX50B207SSB", 1)], 2.50, CUT_EDLC, "none electrical"),
 ("1d", 1, "2 x HV1840 (120 F) @ 2.50 V", [("HV1840-2R7606-R", 2)], 2.50, CUT_EDLC, "none electrical; second slot needed"),
 ("1e", 1, "1 x HV1860 100 F @ 2.50 V", [("HV1860-2R7107-R", 1)], 2.50, CUT_EDLC, "none electrical"),
 ("2a", 2, "1 x HV1840 60 F @ 2.70 V (rated)", [("HV1840-2R7606-R", 1)], 2.70, CUT_EDLC, "BQ25173 FB divider only"),
 ("2b", 2, "1 x TV1840 3.0 V 60 F @ 2.85 V", [("TV1840-3R0606-R", 1)], 2.85, CUT_EDLC, "BQ25173 FB divider; TPS61021A VIN near VOUT [verify]"),
 ("2c", 2, "1 x VEC3R0107QG 3.0 V 100 F @ 2.70 V", [("VEC3R0107QG", 1)], 2.70, CUT_EDLC, "BQ25173 FB divider only"),
 ("2d", 2, "1 x VEC3R0107QG 3.0 V 100 F @ 2.85 V", [("VEC3R0107QG", 1)], 2.85, CUT_EDLC, "BQ25173 FB divider; TPS61021A VIN near VOUT [verify]"),
 ("3a", 3, "1 x HS1625 LIC 220 F, 3.00 -> 2.40 V", [("HS1625-3R8227-R", 1)], 3.00, CUT_LIC,
  "BQ25173 FB to 3.00 V (direct from V_BR, dropout-limited); buck-boost replaces TPS61021A; BUF_LOW/V_RES/STORE_OK to LIC window; low-leakage disconnect; cold-charge inhibit"),
 ("3b", 3, "1 x HS1625 LIC 220 F, 3.60 -> 2.40 V", [("HS1625-3R8227-R", 1)], 3.60, CUT_LIC,
  "boost pre-regulator (input <= 165 mA) ahead of BQ25173 set to 3.60 V; buck-boost replaces TPS61021A; thresholds to LIC window; disconnect; cold-charge inhibit"),
 ("3b-L", 3, "1 x HSL1625 LIC 220 F (low-temp variant [U]), 3.60 -> 2.40 V", [("HSL1625-3R8227-R", 1)], 3.60, CUT_LIC,
  "as 3b"),
 ("3c", 3, "HS1625 + HS1225 (340 F), 3.60 -> 2.40 V", [("HS1625-3R8227-R", 1), ("HS1225-3R8127-R", 1)], 3.60, CUT_LIC,
  "as 3b; two cells in parallel (second in a back tall zone)"),
 ("3d", 3, "2 x HS1625 (440 F), 3.60 -> 2.40 V", [("HS1625-3R8227-R", 2)], 3.60, CUT_LIC, "as 3b; two cells in parallel"),
 ("3e", 3, "1 x Taiyo Yuden LIC1840 500 F, 3.60 -> 2.40 V", [("LIC1840Q3R8507", 1)], 3.60, CUT_LIC, "as 3b; broker-only part"),
 ("4a", 4, "LFP 14500 600 mAh (comparison only)", [("LFP 14500 600 mAh (representative)", 1)], 3.55, 2.80,
  "boost pre-regulator + CC/CV 3.55 V charger, protection IC, NTC cold-charge inhibit (< 0 C), buck-boost"),
 ("4b", 4, "LTO 18650 1.3 Ah (comparison only)", [("LTO 18650 1.3 Ah (representative)", 1)], 2.70, 1.80,
  "BQ25173 FB to 2.70 V (direct), protection IC, TPS61021A kept (1.8-2.7 V in)"),
]

# ------------------------------------------------------------ energy
def v_top_min(vf):
    return vf * FB_TOL

def store(opt):
    key, grp, title, cells, vf, vc, circ = opt
    p0 = PARTS[cells[0][0]]
    kind = p0["kind"]
    vt = v_top_min(vf)
    if kind in ("edlc", "lic"):
        C_nom = sum(PARTS[m]["C"] * n for m, n in cells)
        tmin, tmax = p0["tol"]
        C_new, C_eol, C_max = C_nom * tmin, C_nom * tmin * 0.7, C_nom * tmax
        e = lambda C: ETA * 0.5 * C * (vt ** 2 - vc ** 2)
        E_new, E_eol = e(C_new), e(C_eol)
        Q_full = C_max * (vf - vc)             # C to recharge cut -> float (nominal float, max C)
    else:
        # Battery: usable window far exceeds the need; EOL = 80 % capacity [E].
        Ah = p0["Ah"] * cells[0][1]
        E_new = ETA * Ah * 3600 * p0["Vnom"] * 0.9   # 90 % DoD window [E]
        E_eol = E_new * 0.8
        C_nom = C_new = C_eol = C_max = None
        Q_full = Ah * 3600
    return dict(kind=kind, vt=vt, C_nom=C_nom, C_new=C_new, C_eol=C_eol, C_max=C_max,
                E_new=E_new, E_eol=E_eol, Q_full=Q_full)

def charge_current(kind, vf, i_in):
    """Store-side charge current for a given charger input current at V_BR."""
    if kind in ("edlc", "lto") or vf <= 3.05:
        return i_in                                    # linear BQ25173 straight from V_BR
    return i_in * V_BR_MIN_UNTHR * ETA_PRE / V_PRE     # pre-regulator boost then linear [E]

def recharge_min(opt, s, i_in):
    key, grp, title, cells, vf, vc, circ = opt
    i = charge_current(s["kind"], vf, i_in)
    if s["kind"] in ("edlc", "lic"):
        return s["Q_full"] / i / 60
    # batteries: time to restore one 30 min session (452 J at V_BR / ETA) [C]
    e = P_FLOOR * 1800 / ETA
    v_mid = PARTS[cells[0][0]]["Vnom"]
    return e / (i * v_mid) / 60

def session_restore_min(opt, s, minutes, i_in):
    """Time to put back `minutes` of screen-on use (energy-based; first-order) [C]."""
    key, grp, title, cells, vf, vc, circ = opt
    i = charge_current(s["kind"], vf, i_in)
    e_store = P_FLOOR * minutes * 60 / ETA
    v_avg = (s["vt"] + vc) / 2 if s["kind"] in ("edlc", "lic") else PARTS[cells[0][0]]["Vnom"]
    return e_store / (i * v_avg) / 60

# ------------------------------------------------------------ fit
def fit(opt):
    key, grp, title, cells, vf, vc, circ = opt
    out = []
    worst_extra, worst = 0.0, "fits current slot"
    ncell = sum(n for _, n in cells)
    for m, n in cells:
        p = PARTS[m]
        dmax = p["D"] + D_TOL
        extra = max(0.0, dmax - D_FREE)
        if p["L"] > L_O17:
            msg = f"L {p['L']} > {L_O17}: does not fit"
        elif p["L"] > L_NOW:
            msg = f"L {p['L']} needs O17 boss move (mech check)"
        else:
            msg = "length ok"
        out.append(f"{n} x {p['D']}x{p['L']}: {msg}; +{extra:.1f} mm depth; slot width {dmax + AIR:.1f}")
        worst_extra = max(worst_extra, extra)
    if ncell > 1:
        out.append("second cell: no free slot today (BT1 zone, antenna keepout, F1); mech check")
    return "; ".join(out), worst_extra

# ------------------------------------------------------------ life
def life(opt, T):
    key, grp, title, cells, vf, vc, circ = opt
    p = PARTS[cells[0][0]]
    if p["kind"] not in ("edlc", "lic"):
        return None
    return (life_years(p["Lh"], p["Tr"], p["Vr"], vf, T, 0.2), life_years(p["Lh"], p["Tr"], p["Vr"], vf, T, 0.1))

# ------------------------------------------------------------ cost
def load_prices():
    try:
        return json.load(open(os.path.join(HERE, "store_prices.json"), encoding="utf-8"))
    except FileNotFoundError:
        return {"fetched_utc": "n/a", "parts": {}}

PR = load_prices()

def unit_price(mpn, qty):
    """Cheapest authorised in-stock unit price at qty; else best authorised listing (no stock);
    else broker. Returns (price, tag)."""
    rows = PR["parts"].get(mpn, {}).get("rows", [])
    def price_at(r, q):
        br = [b for b in r["breaks"] if b[0] <= q]
        return br[-1][2] if br else None
    best = None
    for r in rows:
        if r["authorised"] and r["stock"] >= qty:
            p = price_at(r, qty)
            if p is not None and (best is None or p < best[0]):
                best = (p, f"{r['distributor']} stock {r['stock']}")
    if best:
        return best
    for r in rows:
        if r["authorised"]:
            p = price_at(r, qty)
            if p is not None and (best is None or p < best[0]):
                best = (p, f"{r['distributor']} 0 stock (lead time)")
    if best:
        return best
    for r in rows:
        if r["stock"] >= qty:
            p = price_at(r, qty)
            if p is not None and (best is None or p < best[0]):
                best = (p, f"BROKER {r['distributor']} stock {r['stock']}")
    return best or (None, "no price")

def stock_summary(mpn):
    rows = PR["parts"].get(mpn, {}).get("rows", [])
    a = sum(r["stock"] for r in rows if r["authorised"])
    b = sum(r["stock"] for r in rows if not r["authorised"])
    if not rows:
        return "no authorised listing found [U]"
    return f"authorised {a}, broker {b}"

# circuit-change BOM delta per group [E], USD at qty 100
CIRCUIT_DELTA = {1: 0.0, 2: 0.0, "3a": 1.5, 3: 2.5, "4a": 3.5, "4b": 1.0}
def circ_delta(key, grp):
    return CIRCUIT_DELTA.get(key, CIRCUIT_DELTA.get(grp, 0.0))

# H-VA-FAULT / first second
def va_effect(key, grp):
    if grp in (1, 2):
        return ("none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; "
                "store size does not enter the 5.081 VA / 16.67 VA figures")
    if key == "3a":
        return ("buck-boost input/output caps on V_BR add to the U90 enable inrush (1.38 mC today): re-run "
                "va_fault_plan.py / firstsec.py; charger current unchanged")
    if key == "4b":
        return "as group 2 (BQ25173 direct, TPS61021A kept) plus protection IC; no V_BR change [E]"
    return ("pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be "
            "limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today)")

SAFETY = {
 "edlc": "EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E]",
 "lic": "LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; "
        "lead's 'no lithium' ruling and specialist review apply; shipping class to check [U]",
 "lfp": "LiFePO4: UN38.3 / shipping class, protection IC required, no charging below 0 C [U]",
 "lto": "LTO: lithium, very robust; protection IC, UN38.3 [U]",
}

# ------------------------------------------------------------ report
def main():
    print("# Store upsize model (issue #9)\n")
    print("Calculated, not measured. Tags: [C] calculated, [S] sourced, [U] unverified, [E] estimate. "
          f"Prices: findchips snapshot {PR['fetched_utc']} UTC (store_prices.json).\n")
    print("## 1. Inputs\n")
    need = {m: P_FLOOR * m * 60 for m in TARGETS_MIN}
    print(f"- Floor net drain at V_BR, 3.0 VA: **{P_FLOOR} W** [C buffer.out.md s5].")
    print(f"- Cross-check: A {T_A} s -> {P_FLOOR*T_A:.0f} J (buffer.out.md {NEED_A_BUF} J); "
          f"E {T_E} s -> {P_FLOOR*T_E:.0f} J (buffer.out.md {NEED_E_BUF} J).")
    print("- Need at V_BR: " + ", ".join(f"{m} min {need[m]:.0f} J" for m in TARGETS_MIN) + " [C].")
    print(f"- Usable at V_BR = {ETA} x 0.5 x C x (V_top_min^2 - V_cut^2); V_top_min = float x {FB_TOL:.4f}; "
          "EDLC C new = 0.9 C, EOL = 0.9 x 0.7 C; LIC C new = 0.8 C, EOL = 0.8 x 0.7 C [E]; V_cut EDLC 1.00 V, LIC 2.40 V.")
    print(f"- Recharge = C_max x (float - cut) / I_store; I_store = I_CHG at V_BR (linear) or "
          f"I_in x {V_BR_MIN_UNTHR} x {ETA_PRE} / {V_PRE} via a pre-regulator [E]. I_CHG min {I_CHG[0]} A; "
          f"headroom case {I_HEADROOM} A.")
    print(f"- Fit: free can diameter {D_FREE:.2f} mm at body depth 29.4 mm; length <= {L_NOW} now, <= {L_O17} with the O17 boss move "
          f"[S mech e9716f2; check]. Diameter + {D_TOL} mm tolerance [E].")
    print("- Life: L = L_rated x 2^((T_r - T)/10) x 2^((V_r - V)/dV), dV 0.2 V (left) / 0.1 V (right) [E rule of thumb]; "
          "years to the rated end-of-life criterion (typ. -30 % C [U]).\n")

    rows = []
    for opt in OPTS:
        key, grp, title, cells, vf, vc, circ = opt
        s = store(opt)
        f, extra = fit(opt)
        r135 = recharge_min(opt, s, I_CHG[0])
        rhd = recharge_min(opt, s, I_HEADROOM)
        l35, l45 = life(opt, 35), life(opt, 45)
        cost = {}
        for q in (1, 10, 100):
            tot, tags = 0.0, []
            for m, n in cells:
                p, t = unit_price(m, q * n)
                if p is None:
                    tot = None; tags.append(t); break
                tot += p * n; tags.append(t)
            cost[q] = (tot, "; ".join(tags))
        rows.append(dict(key=key, grp=grp, title=title, cells=cells, vf=vf, vc=vc, circ=circ, s=s, fit=f,
                         extra=extra, r135=r135, rhd=rhd, l35=l35, l45=l45, cost=cost,
                         min_new=s["E_new"] / P_FLOOR / 60, min_eol=s["E_eol"] / P_FLOOR / 60))

    print("## 2. Energy and minutes at the 3.0 VA floor [C]\n")
    print("| Key | Option | C nom F | V_top_min | V_cut | J new | J EOL | min new | **min EOL** | A (78 J) | 10 | 20 | 30 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        s = r["s"]
        ok = lambda m: "pass" if s["E_eol"] >= need[m] else "fail"
        cn = f"{s['C_nom']:.0f}" if s["C_nom"] else "-"
        print(f"| {r['key']} | {r['title']} | {cn} | {s['vt']:.3f} | {r['vc']:.2f} | {s['E_new']:.0f} | {s['E_eol']:.0f} | "
              f"{r['min_new']:.1f} | **{r['min_eol']:.1f}** | {'pass' if s['E_eol'] >= P_FLOOR*T_A else 'fail'} | "
              f"{ok(10)} | {ok(20)} | {ok(30)} |")

    print("\n## 3. Recharge, fit and life [C/E]\n")
    print("| Key | Recharge cut->full @135 mA (min) | @176 mA headroom (min) | Restore 10 min of screen @135 mA (min) | Fit | Extra depth mm | Life 35 C (y, dV .2/.1) | Life 45 C (y) |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        s = r["s"]
        rest10 = session_restore_min((r['key'], r['grp'], r['title'], r['cells'], r['vf'], r['vc'], r['circ']), s, 10, I_CHG[0])
        yr = lambda y: f"{y:.1f}" if y <= 20 else "> 20 (outside rule)"
        l35 = f"{yr(r['l35'][0])} / {yr(r['l35'][1])}" if r["l35"] else "cycle/calendar [U]"
        l45 = f"{yr(r['l45'][0])} / {yr(r['l45'][1])}" if r["l45"] else "-"
        lab = "" if s["kind"] in ("edlc", "lic") else " (restore one 30 min session)"
        print(f"| {r['key']} | {r['r135']:.1f}{lab} | {r['rhd']:.1f} | {rest10:.1f} | {r['fit']} | {r['extra']:.1f} | {l35} | {l45} |")

    print("\n## 4. Cost, stock, temperature, safety [S/U/E]\n")
    print("Store cost = cheapest authorised in-stock unit price at the quantity x cells; if none, the authorised "
          "lead-time listing; brokers are flagged. Circuit delta is an estimate [E].\n")
    print("| Key | Store USD @1 | @10 | @100 | Circuit delta USD [E] | Stock | Temp range | Safety |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        c = r["cost"]
        f = lambda q: (f"{c[q][0]:.2f} ({c[q][1]})" if c[q][0] is not None else c[q][1])
        p0 = PARTS[r["cells"][0][0]]
        stock = "; ".join(f"{m}: {stock_summary(m)}" for m, _ in r["cells"])
        print(f"| {r['key']} | {f(1)} | {f(10)} | {f(100)} | {circ_delta(r['key'], r['grp']):.2f} | {stock} | "
              f"{p0['trange']} | {SAFETY[p0['kind']]} |")

    print("\n## 5. Circuit changes, H-VA-FAULT and first second\n")
    print("| Key | Circuit change | H-VA-FAULT / first-second effect |")
    print("|---|---|---|")
    for r in rows:
        print(f"| {r['key']} | {r['circ']} | {va_effect(r['key'], r['grp'])} |")

    print("\n## 6. Ranking by screen-on minutes at end of life (3.0 VA floor)\n")
    print("Feasible = fits today or with <= 2 mm extra depth / the O17 boss move, and an authorised listing exists.\n")
    def feasible(r):
        if r["grp"] == 4:
            return "comparison only"
        if "does not fit" in r["fit"]:
            return "no: length"
        if r["extra"] > 2.0:
            return f"needs +{r['extra']:.1f} mm depth"
        if "second cell" in r["fit"]:
            return "needs second slot (mech)"
        if all("BROKER" in r["cost"][q][1] or r["cost"][q][0] is None for q in (1, 10, 100)):
            return "broker only"
        return "yes" + (" (boss move)" if "boss move" in r["fit"] else "")
    def flags(r):
        f = []
        if r["r135"] > 30 and r["s"]["kind"] in ("edlc", "lic"):
            f.append(f"recharge {r['r135']:.0f} min > 30 (req C)")
        auth = sum(x["stock"] for m, _ in r["cells"] for x in PR["parts"].get(m, {}).get("rows", []) if x["authorised"])
        if r["s"]["kind"] in ("edlc", "lic") and auth < 100:
            f.append(f"authorised stock {auth} < 100")
        return "; ".join(f) or "-"
    print("| Rank | Key | min EOL | Fit / extra depth | Store USD @100 + circuit [E] | Feasible | Flags |")
    print("|---|---|---|---|---|---|---|")
    for i, r in enumerate(sorted(rows, key=lambda r: -r["min_eol"]), 1):
        c100 = r["cost"][100][0]
        tot = f"{c100 + circ_delta(r['key'], r['grp']):.2f}" if c100 is not None else "n/a"
        print(f"| {i} | {r['key']} | {r['min_eol']:.1f} | +{r['extra']:.1f} mm | {tot} | {feasible(r)} | {flags(r)} |")

    print("\n## 7. Minimum for each target among feasible options [C]\n")
    for m in TARGETS_MIN:
        ok = [r for r in rows if r["s"]["E_eol"] >= need[m] and feasible(r).startswith("yes")]
        if ok:
            best = min(ok, key=lambda r: (r["cost"][100][0] or 1e9) + circ_delta(r["key"], r["grp"]))
            print(f"- {m} min: cheapest feasible = **{best['key']}** ({best['title']}, {best['min_eol']:.1f} min EOL).")
        else:
            near = [r for r in rows if r["s"]["E_eol"] >= need[m]]
            print(f"- {m} min: no option feasible today; meeting it needs: "
                  + ", ".join(f"{r['key']} ({feasible(r)})" for r in near))

    # sensitivity: V_RES 1.06 V instead of 1.00 V for EDLCs
    print("\n## 8. Sensitivities [C]\n")
    for key in ("1a", "2c", "2d"):
        opt = next(o for o in OPTS if o[0] == key)
        s = store(opt)
        e106 = ETA * 0.5 * s["C_eol"] * (s["vt"] ** 2 - 1.06 ** 2)
        print(f"- {key}: cut at V_RES 1.06 V instead of 1.00 V: {e106:.0f} J EOL ({e106/P_FLOOR/60:.1f} min), "
              f"vs {s['E_eol']:.0f} J.")
    for key in ("3a", "3b"):
        opt = list(next(o for o in OPTS if o[0] == key))
        for vc in (2.2, 2.5):
            opt[5] = vc
            s = store(tuple(opt))
            print(f"- {key}: cut {vc} V: {s['E_eol']:.0f} J EOL ({s['E_eol']/P_FLOOR/60:.1f} min).")
    opt = list(next(o for o in OPTS if o[0] == "3b")); opt[4] = 3.70
    s = store(tuple(opt))
    print(f"- 3b at 3.70 V float: {s['E_eol']:.0f} J EOL ({s['E_eol']/P_FLOOR/60:.1f} min); life at 35 C "
          f"{life_years(1000, 70, 3.8, 3.70, 35, 0.2):.1f} / {life_years(1000, 70, 3.8, 3.70, 35, 0.1):.1f} y.")
    # LIC self-discharge while unpowered
    for ileak in (12e-6, 20e-6):
        t = 220 * 0.8 * (3.0 - 2.2) / ileak / 86400
        print(f"- HS1625 unpowered, {ileak*1e6:.0f} uA total drain (cell leakage [U] + circuit): 3.0 -> 2.2 V in {t:.0f} days "
              "(min C); below 2.2 V the cell is damaged [U] -> needs a disconnect.")


if __name__ == "__main__":
    main()
