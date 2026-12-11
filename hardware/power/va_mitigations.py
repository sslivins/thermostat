import math, itertools
from va import sim
def worst(P):
    return max(sim(v,f,c,rs,0.5,P,0.80)[0] for v,f,c,rs in itertools.product((24,30),(50,60),(264e-6,330e-6,396e-6),(8.2*0.95,8.2,8.2*1.05)))
def worst30(P):  # worst at 30 VAC (for one-return window)
    return max(sim(30,f,c,rs,0.5,P,0.80)[0] for f,c,rs in itertools.product((50,60),(264e-6,330e-6,396e-6),(8.2*0.95,8.2,8.2*1.05)))
def nom(P): return sim(24,60,330e-6,8.2,0.5,P,0.85)[0]
def low(P,rs): return min(sim(17.5,f,264e-6,rs,5.0,P,0.80)[1] for f in (50,))
def low60(P,rs): return sim(17.5,60,264e-6,rs,5.0,P,0.80)[1]
print("calib low-line Gate1 1.946 W: Rs8.2 50Hz %.2f 60Hz %.2f | Rs8.61 50Hz %.2f"%(low(1.946,8.2),low60(1.946,8.2),low(1.946,8.61)))
# rail terms (W)
CPU=0.198; SENS=0.033; TPSI=0.082; LOGIC=0.010; CHG=0.170
LED=lambda mA: mA*5.8/1000/0.85
PANEL_LOGIC=0.195+0.052
V=3.3
def bound(tx_mA, led_mA=70.6, chg=True, eng=0.08):
    return CPU+SENS+TPSI+LOGIC+(CHG if chg else 0)+PANEL_LOGIC+LED(led_mA)+eng+tx_mA*V/1000
gate1=1.946
rows=[
 ("Gate 1 bound (S3, 0.33 W panel)", gate1),
 ("D bound (S3 11b 340 mA, BT817, real panel 300 cd/m2 min)", bound(340,eng=0.10)),
 ("E0 bound: S31 11b 21 dBm 377 mA, no mitigation", bound(377)),
 ("E + TX cap 18 dBm, no 11b, BLE<=11, 15.4<=13 (300 mA)", bound(300)),
 ("E + TX cap 15 dBm (802.11ax MCS9 row 265 mA)", bound(265)),
 ("E + CHG_INH", bound(377,chg=False)),
 ("E + backlight 300 cd/m2 typ panel (49.4 mA)", bound(377,led_mA=49.4)),
 ("E + backlight half (35.3 mA: 150 min / 214 typ cd/m2)", bound(377,led_mA=35.3)),
 ("E + TX18 + CHG_INH", bound(300,chg=False)),
 ("E + TX15 + CHG_INH", bound(265,chg=False)),
 ("E + TX18 + CHG_INH + backlight 300 typ", bound(300,chg=False,led_mA=49.4)),
 ("E + TX18 + CHG_INH + backlight half", bound(300,chg=False,led_mA=35.3)),
 ("E + TX15 + CHG_INH + backlight 300 typ", bound(265,chg=False,led_mA=49.4)),
 ("E + TX15 + CHG_INH + backlight half", bound(265,chg=False,led_mA=35.3)),
 ("E at 400 cd/m2 min (94.1 mA), no mitigation", bound(377,led_mA=94.1)),
 ("E at full backlight 140 mA, no mitigation", bound(377,led_mA=140)),
]
print("\n| State | Rail W | Nominal VA | Worst VA | One-return 10 s window VA (30 VAC) | V_bus min 17.5 VAC 50 Hz |")
for n,P in rows:
    w30=worst30(P); i=w30/30; ret=30*math.sqrt(i*i+0.044/10)
    print(f"| {n} | {P:.3f} | {nom(P):.2f} | {worst(P):.2f} | {ret:.2f} | {low(P,8.2):.1f} |")