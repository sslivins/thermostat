import math
# ---- item 1: TLV3012B OV cutoff
VREF = (1.223, 1.260); DT = 45.0; DRIFT = 100e-6; VOS = 9e-3; VHYS_INT = 8e-3 / 2
RT, RB, RH = 1.00e6, 23.2e3, 2.2e6; TR = 0.001 + 25e-6 * DT; TRH = 0.01 + 100e-6 * DT
VOH = (4.4 - 0.2, 5.0)
def rising(x, rt, rb, rh):
    rp = rb * rh / (rb + rh); return x * (rt + rp) / rp
def falling(x, rt, rb, rh, voh):
    return rt * (x / rb + (x - voh) / rh) + x
xmax = VREF[1] * (1 + DRIFT * DT) + VOS + VHYS_INT
xmin = VREF[0] * (1 - DRIFT * DT) - VOS - VHYS_INT
rmax = rising(xmax, RT * (1 + TR), RB * (1 - TR), RH * (1 - TRH))
rmin = rising(xmin, RT * (1 - TR), RB * (1 + TR), RH * (1 + TRH))
fmin = falling(xmin, RT * (1 - TR), RB * (1 + TR), RH * (1 - TRH), VOH[1])
fmax = falling(xmax, RT * (1 + TR), RB * (1 - TR), RH * (1 + TRH), VOH[0])
nom = rising(1.242, RT, RB, RH); fnom = falling(1.242, RT, RB, RH, 4.7)
VBUS = 77.4 - 2 * 0.5; RSMIN = 8.2 * 0.95; CMIN = 330e-6 * 0.8
dvdt = (VBUS - rmin) / RSMIN / CMIN
T_RESP = 50e-6 + 5e-6 + 5e-6
ovs = dvdt * T_RESP
print(f"OV rising nom {nom:.2f} min {rmin:.2f} max {rmax:.2f}; falling nom {fnom:.2f} min {fmin:.2f} max {fmax:.2f}; hyst min {rmin - fmax:.2f}")
print(f"dV/dt <= {dvdt/1e3:.2f} V/ms; response {T_RESP*1e6:.0f} us; overshoot {ovs:.2f} V; VIN max {rmax+ovs:.2f}; buck headroom {80-(rmax+ovs):+.2f}")
print(f"bulk at 36.3 VAC {math.sqrt(2)*36.3-2*0.5:.2f} vs rising min {rmin:.2f}; bulk 33 VAC {math.sqrt(2)*33-1.0:.2f} vs falling min {fmin:.2f}")
# Q164/Q165 drive
ib165 = (VOH[0] - 0.75) / (47e3 * 1.01) - 2 * 0.75 / (47e3 * 0.99) - 0.75 / (100e3 * 0.99)
ib164 = (rmin - 0.75 - 0.2) / (100e3 * 1.01) - 0.75 / (100e3 * 0.99)
print(f"Q165 I_B min {ib165*1e6:.0f} uA (1 of 3 inputs high); Q164 I_B min {ib164*1e3:.3f} mA -> I_C >= {50*ib164*1e3:.1f} mA (hFE 50); Q162 96 nC -> {96e-9/(50*ib164)*1e6:.1f} us")
# surge tie
VBR = (53.3, 58.9); VC, IPP = 77.4, 7.8; rd = (VC - VBR[1]) / IPP
for T in (25, 50, 70):
    vc = VC * (1 + 0.001 * (T - 25))
    print(f"SMBJ48CA at {T} C: V_C <= {vc:.1f} V (alpha 0.1 %/K [verify]); bus {vc-1.0:.1f}; 100 V parts {100-(vc-1.0):+.1f}")
print(f"R_dyn {rd:.2f} ohm")
# ---- item 5: bleeder
RBL = 4.53e3 * 1.01; CMAX = 330e-6 * 1.2
for vpf in (13.10, 13.91):
    print(f"H2 bleed 45.67 -> {vpf}: {RBL*CMAX*math.log(45.67/vpf):.2f} s (C max, R +1 %); from 23.3 V {RBL*CMAX*math.log(23.3/vpf):.2f} s")
print(f"bleeder peak {45.67**2/4.53e3*1.01:.3f} W, energy {0.5*CMAX*45.67**2:.3f} J; Q166 short continuous {46.67**2/(4.53e3*0.99):.3f} W")
# ---- item 2: counter
f = 60.6
print(f"T_conf 2048/{f} = {2048/f:.1f} s; 1024 -> {1024/f:.1f} s")
rdiv = 2 * 1.0309e6 * 1.001 / 2  # two dividers in parallel
c = 330e-6 * 1.2
tdec = rdiv * c * math.log((math.sqrt(2) * 17.5 - 2 * 0.5 - 0.0) / (math.sqrt(2) * 17.5 - 2 * 0.95 - 1.836 - 0.25))
print(f"unfed bulk decay to SD (dividers only, C max, 17.5 VAC) {tdec:.1f} s")
