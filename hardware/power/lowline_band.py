from lowline_dyn import sim
from envelope import P
FULL=P(); SHED=P(LED=0,CHG=0)
for C in (330e-6,560e-6):
    w=min(sim(24.0,17.5,f,C*0.8,8.2*1.05,FULL,SHED,16.95,phase=ph)[0] for f in (50,60) for ph in range(0,360,30))
    print(f"| {C*1e6:.0f} uF | 16.95 V (band bottom of 18.0 V +-5.8 %) | {w:.2f} V | {w-13.91:+.2f} V |")