import math, itertools
from va import sim
def worstC(P,C,Rs):
    return max(sim(v,f,c,rs,0.5,P,0.80)[0] for v,f,c,rs in itertools.product((24,30),(50,60),(C*0.8,C,C*1.2),(Rs*0.95,Rs,Rs*1.05)))
def low(P,C,Rs): return min(sim(17.5,f,C*0.8,Rs*1.05,5.0,P,0.80)[1] for f in (50,60))
cases=[("Gate 1",1.946),("D",2.444),("E0",2.546),("E TX18",2.292),("E TX15",2.176),("E CHG_INH",2.376),("E TX18+CHG",2.122),("E TX15+CHG",2.006),("E TX18+CHG+BL300typ",1.977),("E TX18+CHG+BLhalf",1.881)]
print("| State | Rail W | V_bus min 17.5 VAC (C 330, R_S 8.2) |")
for n,P in cases: print(f"| {n} | {P:.3f} | {low(P,330e-6,8.2):.2f} |")
print()
print("| Hardware variant (E0 2.546 W) | V_bus min 17.5 VAC | Worst VA | inrush J at 42.4 V (C+20%) | peak inrush A |")
for C,Rs in ((330e-6,8.2),(470e-6,8.2),(560e-6,8.2),(680e-6,8.2),(330e-6,6.8),(470e-6,6.8),(560e-6,10)):
    P=2.546
    print(f"| C_bulk {C*1e6:.0f} uF, R_S {Rs} | {low(P,C,Rs):.2f} | {worstC(P,C,Rs):.2f} | {0.5*C*1.2*42.4**2:.2f} | {42.4/(Rs*0.95+0.5):.1f} |")
for C,Rs in ((470e-6,8.2),(560e-6,8.2)):
  for n,P in (("E TX18+CHG",2.122),("E TX15+CHG",2.006)):
    print(f"| C_bulk {C*1e6:.0f}, {n} | {low(P,C,Rs):.2f} | {worstC(P,C,Rs):.2f} | | |")