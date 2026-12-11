import math
# Series R-L load through AC switch; switch opens at t0; switch voltage clamps at +/-Vbr (TVS across switch, source in loop: worst).
def decay(Vrms,f,Irms,pf,Vcl,phase_steps=720):
    w=2*math.pi*f; Z=Vrms/Irms; R=Z*pf; X=Z*math.sqrt(1-pf*pf); L=X/w
    Vp=Vrms*math.sqrt(2); Ip=Irms*math.sqrt(2); phi=math.acos(pf)
    worst=0;wph=0
    for k in range(phase_steps):
        t0=k/phase_steps/f
        i=Ip*math.sin(w*t0-phi); t=t0; dt=1e-7
        if abs(i)<1e-6: continue
        s=1 if i>0 else -1
        while i*s>0:
            v=Vp*math.sin(w*t)
            di=(v - R*i - s*Vcl)/L
            i+=di*dt; t+=dt
            if t-t0>0.05: break
        if t-t0>worst: worst=t-t0; wph=k
    return worst, L
for (V,f,I,pf,Vcl,lab) in [(33,50,1.0,0.35,53.3,"FX-1A corner, TVS across switch (source in loop), VBR min"),
                            (33,60,1.0,0.35,53.3,"same, 60 Hz"),
                            (24,60,1.0,0.35,53.3,"24 VAC 60 Hz"),
                            (33,50,2.35,0.35,53.3,"R/C master corner 2.35 A")]:
    t,L=decay(V,f,I,pf,Vcl)
    print(f"| {lab} | {V} VAC {f} Hz {I} A PF {pf} | L = {L*1e3:.1f} mH | t_decay max = {t*1e3:.2f} ms |")