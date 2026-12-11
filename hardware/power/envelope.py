"""Gate 2a review-1 input envelope (F3, F4, F7). Stdlib only. Calculations, not measurements.
One model: capacitor-input bridge, sinusoidal source with series resistance, 2 x 0.8 V diodes,
R_S, C_bulk, constant-power load P/eta that switches on above the buck UVLO.
Every rail term is tagged [B] bounded by a datasheet max or a setpoint, or [E] estimate."""
import math, itertools
SQ2 = math.sqrt(2)

def run(vrms, f, C, Rs, Rsrc, P, eta, vc0=None, T=None, n=1000, vd=0.8, on_v=5.0, wins=()):
    """Integrate. If T is None: 40 cycles, stats over the last 10 (steady state).
    Returns dict: va, irms, vmin (bus), vterm_pk_min (lowest terminal half-cycle peak), ipk, and window VAs."""
    w = 2*math.pi*f; dt = 1/(f*n); R = Rs + Rsrc; Pin = P/eta
    steady = T is None
    cycles = 40 if steady else int(math.ceil(T*f))
    vc = (SQ2*vrms - 2*vd - 1.0) if vc0 is None else vc0
    s2 = 0.0; cnt = 0; vmin = 1e9; ipk = 0.0
    hp = 0.0; hp_min = 1e9; last_sign = 1
    wacc = {wd: [0.0, 0] for wd in wins}
    k0 = (cycles-10)*n if steady else 0
    for k in range(cycles*n):
        t = k*dt; vs = SQ2*vrms*math.sin(w*t)
        i = (abs(vs) - 2*vd - vc)/R
        if i < 0: i = 0.0
        il = Pin/vc if vc > on_v else 0.0
        vc += (i - il)*dt/C
        vt = abs(vs) - i*Rsrc
        sgn = 1 if vs >= 0 else -1
        if sgn != last_sign:
            if k >= k0 and hp > 0: hp_min = min(hp_min, hp)
            hp = 0.0; last_sign = sgn
        hp = max(hp, vt)
        for wd in wins:
            if t < wd: wacc[wd][0] += i*i; wacc[wd][1] += 1
        if k >= k0:
            s2 += i*i; cnt += 1; vmin = min(vmin, vc); ipk = max(ipk, i)
    out = dict(va=vrms*math.sqrt(s2/cnt), vmin=vmin, vterm_pk=hp_min, ipk=ipk)
    for wd in wins:
        a, c = wacc[wd]; out[f"va_{wd}"] = vrms*math.sqrt(a/c)
    return out

# ---------------- rail terms (W) ----------------
T = {  # name: (W, tag, source)
 "CPU":   (0.198, "E", "Gate 1 power-arch 2.2 (S31 same class, parts-selection 3.9.2)"),
 "SENS":  (0.033, "E", "Gate 1"),
 "TPSI":  (0.082, "E", "Gate 1 (2 x typ)"),
 "LOGIC": (0.010, "E", "Gate 1"),
 "PANEL": (0.247, "B", "NHD IDD 59 mA max x 3.3 V + CTP 0.052 W"),
 "RGB":   (0.080, "E", "estimate, RGB stream from PSRAM"),
 "CHG":   (0.176, "B", "ICHG 50 mA +20 % (SLVSFH6C ICHG_ACY) x VCHG 2.5 V / 0.85"),
 "TX":    (0.377*3.3*1.10, "E", "S31 11b 21 dBm 377 mA typ (v0.6 Table 5-5, 25 C, 3.3 V) + 10 % allowance"),
 "LED":   (0.140*6.8/0.85, "B", "140 mA rated x Vf max 6.8 V (NHD rev -) / 0.85 driver"),
}
def P(**over):
    tot = 0.0
    for k, (wv, _, _) in T.items():
        tot += over.get(k, wv)
    return tot
TX_mA = lambda mA: mA*3.3*1.10
LED_mA = lambda mA: mA*6.8/0.85/1000
STATES = [
 ("ENV: all max (LED 140 mA, TX 21 dBm, charging)",           P()),
 ("TX_CAP 18 (300 mA)",                                       P(TX=TX_mA(0.300))),
 ("TX_CAP 15 (265 mA)",                                       P(TX=TX_mA(0.265))),
 ("charge paused",                                            P(CHG=0)),
 ("TX_CAP 15 + charge paused",                                P(TX=TX_mA(0.265), CHG=0)),
 ("TX_CAP 15 + charge paused + backlight off (screen dark)",  P(TX=TX_mA(0.265), CHG=0, LED=0)),
 ("[cond.] LED 70.6 mA (needs through-cover evidence)",       P(LED=LED_mA(70.6))),
 ("[cond.] TX15 + paused + LED 70.6 mA",                      P(TX=TX_mA(0.265), CHG=0, LED=LED_mA(70.6))),
 ("Gate 1 calibration load",                                  1.946),
]

def worst_steady(Pw, C, volts=(24, 30), eta=0.80):
    r = max((run(v, f, c, rs, 0.5, Pw, eta)['va'] for v, f, c, rs in
             itertools.product(volts, (50, 60), (C*0.8, C, C*1.2), (8.2*0.95, 8.2, 8.2*1.05))))
    return r
def lowline(Pw, C, vrms=17.5, eta=0.80, freqs=(50, 60), rsrc=5.0):
    rs = [run(vrms, f, C*0.8, 8.2*1.05, rsrc, Pw, eta) for f in freqs]
    return min(x['vmin'] for x in rs), min(x['vterm_pk'] for x in rs)
def solve_vg(Pw, C, target):
    lo, hi = 17.5, 30.0
    if lowline(Pw, C, lo)[0] >= target: return lo
    for _ in range(18):
        m = (lo+hi)/2
        if lowline(Pw, C, m)[0] >= target: hi = m
        else: lo = m
    return hi
def ret(Pw, C, vrms=30, eta=0.80, freqs=(50, 60)):
    best = {}
    for f, c, rs in itertools.product(freqs, (C*0.8, C*1.2), (8.2*0.95,)):
        o = run(vrms, f, c, rs, 0.5, Pw, eta, vc0=0.0, T=10.0, n=400, wins=(0.2, 10.0))
        for k in ("va_0.2", "va_10.0"): best[k] = max(best.get(k, 0), o[k])
    return best

if __name__ == "__main__":
    print("## Rail terms\n\n| Term | W | Tag | Source |\n|---|---|---|---|")
    for k, (wv, tg, s) in T.items(): print(f"| {k} | {wv:.3f} | {tg} | {s} |")
    print(f"\nEnvelope rail power (all terms at max) = **{P():.3f} W**.\n")
    print("## Steady (no-return) VA, 200 ms and 10 s return windows; low-line bus\n")
    print("Corners: steady = worst of 24/30 VAC, 50/60 Hz, C +-20 %, R_S +-5 %, eta 0.80, 0.5 ohm source. Return = C_bulk from 0 V at 30 VAC, worst of 50/60 Hz and C -20/+20 %, R_S -5 %, window from the first sample. Low line = 17.5 VAC, C -20 %, R_S +5 %, 5 ohm source, worst of 50/60 Hz.\n")
    print("| State | Rail W | C_bulk | Steady VA | Return VA 200 ms | Return VA 10 s | V_bus min at 17.5 VAC | Terminal peak at 17.5 VAC (rms-equiv) | Lowest VAC for V_bus >= 13.91 V (PF max) | ... for >= 14.4 V (P1(g)) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, Pw in STATES:
        for C in (330e-6, 560e-6):
            st = worst_steady(Pw, C); rr = ret(Pw, C); vb, vt = lowline(Pw, C)
            g1 = solve_vg(Pw, C, 13.91); g2 = solve_vg(Pw, C, 14.4)
            print(f"| {name} | {Pw:.3f} | {C*1e6:.0f} | {st:.2f} | {rr['va_0.2']:.2f} | {rr['va_10.0']:.2f} | {vb:.2f} | {vt/SQ2:.2f} | {g1:.1f} | {g2:.1f} |", flush=True)