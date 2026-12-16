import math, itertools
def sim(vrms,f,C,Rs,Rsrc,P,eta,vd=0.8,cycles=40,n=4000):
    w=2*math.pi*f; dt=1/(f*n); R=Rs+Rsrc; Pin=P/eta
    vc=math.sqrt(2)*vrms-2*vd-1.0; si=0; s2=0; vmin=1e9
    for k in range(cycles*n):
        t=k*dt; vs=math.sqrt(2)*vrms*math.sin(w*t)
        i=(abs(vs)-2*vd-vc)/R
        if i<0: i=0
        il=Pin/vc if vc>1 else 0
        vc+= (i-il)*dt/C
        if k>=(cycles-10)*n:
            s2+=i*i; si+=1; vmin=min(vmin,vc)
    irms=math.sqrt(s2/si)
    return vrms*irms, vmin
def worst(P):
    best=0
    for v,f,c,rs in itertools.product((24,30),(50,60),(264e-6,330e-6,396e-6),(8.2*0.95,8.2,8.2*1.05)):
        va,_=sim(v,f,c,rs,0.5,P,0.80); best=max(best,va)
    return best
def nom(P): return sim(24,60,330e-6,8.2,0.5,P,0.85)[0]
def lowline(P):
    return min(sim(17.5,f,264e-6,8.2,8.2+5,P,0.80)[1] for f in (50,60)) # placeholder
if __name__=="__main__":
 for P in (0.954,1.124,1.371,1.946):
     print(f"P={P:.3f} nom={nom(P):.2f} worst={worst(P):.2f}")