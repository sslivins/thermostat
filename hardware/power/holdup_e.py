import math
Cw=8.98; Clow=8.2; ESR=0.15; ETA=0.85; V0=2.2725; VMIN=1.75
vreq=lambda v0: math.sqrt(VMIN**2+0.25*(v0**2-VMIN**2))
avail=lambda a,b: 0.5*Cw*(a*a-b*b)
def icell(P,ocv):  # cell current for cell power P at OCV with ESR
    d=ocv*ocv-4*ESR*P
    return (ocv-math.sqrt(d))/(2*ESR) if d>0 else float('nan')
def run(name,ride,fl,ha_base,ha_inc,t_ride=1.2):
    E_ride=ride*t_ride; E_fl=fl*0.6; E_p=fl*0.3; E_ha=ha_base*1.0+ha_inc*0.15
    g_rail=E_ride+E_fl+E_p; g_cell=g_rail/ETA
    g_av=avail(V0,vreq(V0)); gm=g_av/g_cell-1
    E_lb=max(0.15,0.09*(ha_base+ha_inc)/ETA)
    vstop=vreq(2.321)+0.020+E_lb/(Clow*1.75)
    early=vstop+ (ha_base/ETA/2.0)*ESR + 0.1*(ha_inc/ETA/2.0)*ESR + 0.020
    t_cell=(g_rail+E_ha)/ETA; t_av=avail(V0,early); tm=t_av/t_cell-1
    Cneed=t_cell/(0.5*(V0**2-early**2))
    # peaks
    ocv_end=math.sqrt(V0**2-2*(E_ride/ETA)/Cw)
    i_start=icell(ride/ETA,V0); i_end=icell(ride/ETA,ocv_end); i_floor=icell(fl/ETA,VMIN)
    vt_end=ocv_end-i_end*ESR; vt_floor=VMIN-i_floor*ESR
    iout=lambda vt:(vt*0.9/3.3)*1.7
    print(f"| {name} | {ride:.3f} / {fl:.3f} / {ha_base:.3f}+{ha_inc:.3f} | {g_rail:.3f} / {g_cell:.3f} | {g_av:.2f} J, **{gm*100:+.0f} %** | {E_lb:.3f} / {vstop:.3f} / {early:.3f} | {t_cell:.3f} vs {t_av:.3f} J, **{tm*100:+.1f} %** | {Cneed:.1f} F cold | {i_start:.2f} / {i_end:.2f} A (term {vt_end:.2f} V); floor {i_floor:.2f} A (term {vt_floor:.2f} V) | {iout(vt_end):.2f} / {iout(vt_floor):.2f} A |")
CPU,SEN,TPSI,LOG=0.198,0.033,0.082,0.010
PANEL=0.73; PL=0.247; RGB=0.08; LED=0.48
S3TX,S3RX=1.122,0.300; S31TX,S31RX,S31TX18=1.244,0.394,0.990
print("| Case | Rail W: ride / flash+persist / HA base+TX inc | Guaranteed rail / cell J | Persist guarantee: available, margin | E_lb J / V_STOP / earliest stop OCV | HA target: cell need vs available | C for HA target | Cell current ride start/end; at 1.75 V floor | TPS61094 boost IOUT(CL) at ride end / floor (1.7 A valley, no ripple credit) |")
print("|---|---|---|---|---|---|---|---|---|")
run("Gate 1 (check)",0.954+0.822,0.542+0.822,0.542,0.822)
run("D, real panel",CPU+PANEL+0.10+SEN+TPSI+LOG+S3TX,CPU+SEN+LOG+S3TX,CPU+SEN+LOG+S3RX,S3TX-S3RX)
run("E (i) panel+RGB stopped at AC_FAIL",CPU+PANEL+RGB+SEN+TPSI+LOG+S31TX,CPU+SEN+LOG+S31TX,CPU+SEN+LOG+S31RX,S31TX-S31RX)
run("E (ii) panel logic+RGB stay on",CPU+PANEL+RGB+SEN+TPSI+LOG+S31TX,CPU+SEN+LOG+S31TX+PL+RGB,CPU+SEN+LOG+S31RX+PL+RGB,S31TX-S31RX)
run("E (i) + TX18 cap",CPU+PANEL+RGB+SEN+TPSI+LOG+S31TX18,CPU+SEN+LOG+S31TX18,CPU+SEN+LOG+S31RX,S31TX18-S31RX)
run("E (i) + backlight off at AC_FAIL",CPU+PANEL-LED+RGB+SEN+TPSI+LOG+S31TX,CPU+SEN+LOG+S31TX,CPU+SEN+LOG+S31RX,S31TX-S31RX)
run("E (i) + TX18 + backlight off at AC_FAIL",CPU+PANEL-LED+RGB+SEN+TPSI+LOG+S31TX18,CPU+SEN+LOG+S31TX18,CPU+SEN+LOG+S31RX,S31TX18-S31RX)