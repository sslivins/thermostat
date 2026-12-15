import contextlib, io, time, os
with contextlib.redirect_stdout(io.StringIO()):
    import store_r10i as I
D, C, R = I.D, I.C, I.R
VNEED = 2.3818
DA0 = D.DA["w"] - (I.R.CELL_VMAX/((I.UVA["r1"] + I.UVA["r2"] + I.UVA["r3"])*(1 - I.T_)))*D.R_RET_MAX
E192 = [100,101,102,104,105,106,107,109,110,111,113,114,115,117,118,120,121,123,124,126,127,129,130,132,133,135,137,138,140,
        142,143,145,147,149,150,152,154,156,158,160,162,164,165,167,169,172,174,176,178,180,182,184,187,189,191,193,196,198,
        200,203,205,208,210,213,215,218,221,223,226,229,232,234,237,240,243,246,249,252,255,258,261,264,267,271,274,277,280,
        284,287,291,294,298,301,305,309,312,316,320,324,328,332,336,340,344,348,352,357,361,365,370,374,379,383,388,392,397,
        402,407,412,417,422,427,432,437,442,448,453,459,464,470,475,481,487,493,499,505,511,517,523,530,536,542,549,556,562,
        569,576,583,590,597,604,612,619,626,634,642,649,657,665,673,681,690,698,706,715,723,732,741,750,759,768,777,787,796,
        806,816,825,835,845,856,866,876,887,898,909,920,931,942,953,965,976,988]
E96 = E192[::2]
def rng(lo, hi, ser):
    out = []
    for dec in (1e1, 1e2, 1e3, 1e4):
        out += [m*dec for m in ser if lo <= m*dec <= hi]
    return sorted(set(out))
kd = I.KD_A; rth = I.RTH_A
C.KD = kd
res = []
t0 = time.time()
r1s = rng(150e3, 500e3, E192)
rfbs = sorted(set(list(R.RFB_SET) + rng(1.2e6, 3.0e6, E96)))
rfbs = [x for x in rfbs if 1.2e6 <= x <= 3.0e6]
for r3 in rng(20e3, 45e3, E192):
    for r2 in rng(0.40*r3, 0.55*r3, E192):
        for rfb in rfbs:
            for r1 in r1s:
                uvn = C.solve_nom("a", R.WIN["vitn"][1], r1, r2, r3, rfb, True, rth)
                if uvn < 2.430:
                    continue
                if uvn > 2.448:
                    break
                bd = C.bands10b(r1, r2, r3, rfb, rth=rth, leak=C.LEAK_A)
                if bd["uv_rel"][0] < bd["uv"][2] + 0.20 or bd["uv_rel"][2] > 2.80:
                    continue
                if bd["ov"][0] < R.V_FLOAT_MAX + 0.15 or bd["ov"][2] > 3.72:
                    continue
                da = DA0 + I.R.CELL_VMAX/((r1 + r2 + r3)*(1 - I.T_))*D.R_RET_MAX
                m = min(bd["uv"][0] - VNEED, 2.500 - da - bd["uv"][2])
                res.append((m, r1, r2, r3, rfb, da, bd))
res.sort(key=lambda x: -x[0])
print(f"n {len(res)} {time.time()-t0:.0f}s DA0 {DA0*1e3:.3f}")
for m, r1, r2, r3, rfb, da, bd in res[:12]:
    print(f"m {m*1e3:+.2f} mV r1 {r1:.0f} r2 {r2:.0f} r3 {r3:.0f} rfb {rfb:.0f} dA {da*1e3:.3f} gap {(bd['uv_rel'][0]-bd['uv'][2])*1e3:.1f}",
          {k: tuple(round(x, 4) for x in v) for k, v in bd.items()})