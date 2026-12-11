"""Gate 2a review-1 F4: PF timing, inrush stress and PTC hold/trip coordination for both C_bulk fits.
Stdlib only. Calculations, not measurements. Imports the bridge model from envelope.py."""
import math
from envelope import run, P, TX_mA

V_PF = (13.10, 13.91)          # PF threshold band, power-arch v7.4
HOLD_TRIP_MAX = 1.60           # s, power-arch 4
DECAY = 0.003                  # s, inductive decay allowance (power-arch 4; body_decay.py gives <= 3.12 ms)
BACKUP_BOUND = 2.603           # s, approved FM15 backup bound
FITS = {"330 uF (EEU-FR1J331)": 330e-6, "560 uF (EKZN630ELL561MK25S)": 560e-6}

def t_pf(C, V0, Vpf, Pin):
    return 0.5*C*(V0*V0 - Vpf*Vpf)/Pin

print("## 1. PF crossing time and FM15 backup bound (t = 1/2 C (V0^2 - V_PF^2) / P_in)\n")
print("Backup bound = t_PF + HOLD_TRIP 1.60 s + EN off 10 us + decay 3 ms. Approved bound 2.603 s.\n")
print("| Fit | C used | V0 | V_PF | P_in | t_PF | Backup bound | vs 2.603 s |")
print("|---|---|---|---|---|---|---|---|")
for name, C in FITS.items():
    for V0, lab in ((41.5, "30 VAC"), (45.9, "33 VAC")):
        for Pin in (0.31, 0.20):
            t = t_pf(C*1.2, V0, V_PF[0], Pin)
            b = t + HOLD_TRIP_MAX + 10e-6 + DECAY
            print(f"| {name} | {C*1.2e6:.0f} uF (+20 %) | {V0} V ({lab}) | {V_PF[0]} V | {Pin:.2f} W | {t:.2f} s | {b:.2f} s | {'ok' if b <= BACKUP_BOUND else '**exceeds**'} |")
print("\n**Minimum bus-side input power that keeps the approved 2.603 s bound** (t_PF <= 1.000 s, slow corner C +20 %, V_PF 13.10 V):\n")
print("| Fit | P_min at 41.5 V (30 VAC) | P_min at 45.9 V (33 VAC) |")
print("|---|---|---|")
for name, C in FITS.items():
    p30 = 0.5*C*1.2*(41.5**2 - V_PF[0]**2)/1.0
    p33 = 0.5*C*1.2*(45.9**2 - V_PF[0]**2)/1.0
    print(f"| {name} | {p30:.3f} W | {p33:.3f} W |")
print("\nFastest PF (nuisance side) is unchanged in kind: C -20 %, V0 at low line, highest load. See envelope.out.md for the low-line bus.\n")

print("## 2. Inrush (cold start or return at the crest), step-charge bound\n")
print("Step at the crest into an empty C through R = R_S(-5 %) + 0.5 ohm source. E_R = 1/2 C V^2 (step charge dissipates the stored energy); I2t = V^2 C / (2 R); I_pk = V/R; 5 tau.\n")
print("| Fit | C (+20 %) | V_pk | R | I_pk | E in R_S | I2t | 5 tau | Repeat every 1 s: mean P in R_S |")
print("|---|---|---|---|---|---|---|---|---|")
for name, C in FITS.items():
    Cm = C*1.2
    for Vac in (30.0, 33.0):
        V = Vac*math.sqrt(2) - 2*0.8
        R = 8.2*0.95 + 0.5
        E = 0.5*Cm*V*V; i2t = V*V*Cm/(2*R)
        print(f"| {name} | {Cm*1e6:.0f} uF | {V:.1f} V ({Vac:.0f} VAC) | {R:.2f} ohm | {V/R:.2f} A | {E:.3f} J | {i2t:.4f} A2s | {5*R*Cm*1e3:.1f} ms | {E:.2f} W |")

print("\n## 3. PTC hold requirement from the E input envelope (rms input current)\n")
print("I_rms = VA / V_rms from the same bridge model. Steady state, worst of 50/60 Hz, C -20 % (higher peak current), R_S -5 %.\n")
print("| State | Rail W | Supply | 330 uF I_rms | 560 uF I_rms |")
print("|---|---|---|---|---|")
states = [("ENV all max", P()), ("TX15 + charge paused", P(TX=TX_mA(0.265), CHG=0))]
for nm, Pw in states:
    for vrms, src in ((17.5, 5.0), (24.0, 0.5), (30.0, 0.5)):
        row = []
        for C in (330e-6, 560e-6):
            ir = max(run(vrms, f, C*0.8, 8.2*0.95, src, Pw, 0.80)['va']/vrms for f in (50, 60))
            row.append(ir)
        print(f"| {nm} | {Pw:.3f} | {vrms} VAC, {src} ohm source | {row[0]:.3f} A | {row[1]:.3f} A |")

print("\n**Coordination bound.** With trip/hold ratio r at 23 C and the Bourns MF-MSMF derating factors f(40 C) = 0.88, f(0 C) = 1.18 (Rev BE table),")
f40, f0 = 0.44/0.50, 0.59/0.50
for Ih40 in (0.35, 0.40, 0.45):
    rmax = 0.9/Ih40*f40/f0
    print(f"- hold >= {Ih40:.2f} A at 40 C and trip <= 0.90 A at 0 C need r <= {rmax:.2f}")
print("- MF-MSMF family r = 2.00 (e.g. 050/60X 0.50/1.00 A); trip at 0 C = 1.18 A for the 050/60X.")
