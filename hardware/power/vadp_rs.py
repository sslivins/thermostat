#!/usr/bin/env python3
"""H-VA-FAULT rev 11d: vadp.py with a series resistance between the bulk and the buck input (Q162 path, rs ohm).
CALCULATIONS, NOT MEASUREMENTS.

Only change against vadp.py (rev 10, kept unchanged for the earlier revisions): the bulk load current at bulk voltage v
for a buck input power p_in = P / eta drawn through rs is the physical root of rs i^2 - vv i + p_in = 0,
    i = (vv - sqrt(vv^2 - 4 rs p_in)) / (2 rs),   vv = max(v, VCL)
(rs = 0 gives p_in / vv as in vadp.py). The rs I^2 loss is therefore carried at every DP step, in every mode and in
forward(). If vv^2 < 4 rs p_in (never inside the modelled range: vv >= 5 V, rs <= 0.6 ohm, p_in <= 6 W gives
vv^2 >= 25 > 14.4) the maximum-power current vv / (2 rs) is used. With rs > 0 the dynamics are no longer affine in u;
the control ladder (FRAC) plus the boundary and grazing arcs stay the candidate set, and the ladder is the check.
Prob(..., rs=None) takes rs from the module global RS_SER (default 0.0) so callers that build Prob through
va_rev10.dp_prob need no signature change.

--- vadp.py docstring (rev 10) ---
H-VA-FAULT rev 10 (F2): dynamic-programming bound on the line VA of the averaged over-current trip.

Adversary (relaxation of every single branch fault). The sensed current is the total VBUCK current u(t) through R96
(branch + rest, radar island included, contract: the island sits downstream of R96). The adversary chooses u(t) at
every step, independently of any fault mechanism:
  PRE  branch off, not latched:  u in [ylo, r_max(k)]           r_max(k) = (REST_RX + P_RAD_PK + burst(k)) / VMAX
  ON   branch enabled:           u in [ylo, r_max(k) + I_OS max]
  TRIP latch set, branch still on for T_D: u = r_max(k) + I_OS max
  OFF  latch set (off >= t_IP min = 29 s, longer than the horizon): u = r_max(k)
The tau-filtered sensed current y is tracked in PRE and ON; y reaching I_th sets the latch (ON -> TRIP, PRE -> OFF).
PRE -> ON (an enable: boot, DU8, AC return or a retry) is allowed at any step. Nothing else is assumed about the
fault waveform, its phase or the enable time. The rest is billed at its scheduled maximum whenever that is worse.

Bulk model (rework.sim): ideal bridge 2 x VD, R = R_ext + R_S, bulk C, load current P / (ETA max(v, VCL)) (continuous,
monotone, over-states the load below VCL), PFB burden on the terminal voltage. N steps per 60 Hz cycle. Objective:
sum of the line current squared over the 200 ms window -> VA_emf = V_rms x I_rms (>= the terminal VA of rework.sim).
Backward DP over (mode, v, y), bilinear interpolation. Controls: the extreme points of the admissible set plus a
ladder and the boundary arc (u = y, which holds y); the dynamics are affine in u, so extreme points and the boundary
arc are the candidates for an optimum (the ladder is a check). The value at the history start is the MAXIMUM over
every grid state (any bulk voltage v in [vlo, vpk+0.2], any filter state y in [0, I_th), any mode in modes0), a
superset of the reachable states. ON -> PRE (firmware disable without a set) and PRE -> ON (any enable at or after
en_k0) are free at every step, so every firmware enable/disable pattern is covered.
Numerical sandwich: forward() re-simulates the stored policy on the continuous state (achievable => lower bound);
the DP value with grid refinement (N, dv, dy halved) brackets the interpolation error from above.

Monotonicity (stated in the plan): raising I_th or tau enlarges the admissible set (tau: the filter step response is
monotone in tau for a nonnegative input step), so the bound is taken at I_th max and tau max."""
import math
import numpy as np
from numba import njit, prange

F = 60.0
SQ2 = math.sqrt(2.0)
FRAC = np.array([0.0, 0.25, 0.5, 0.75, 0.9, 1.0])
RS_SER = 0.0          # ohm, series R bulk -> buck input (set by the caller, e.g. va_rev11d: Q162 billed hot)


class Prob:
    def __init__(self, vrms, rext, rb, C, N, ith, tau, ios, vmax, eta, vd, rpfb, vpfbd, rest_w, burst_w, phi_b,
                 T_hist=0.1, T_win=0.2, D_s=3.0e-3, phi_ac=0.0, src_on_k=0, vlo=3.0, nv_lo=60, dv_hi=0.05,
                 dy=2.0e-3, vhi=None, ylo=0.0, vcl=5.0, extra=None, en_k0=0, modes0=("PRE", "ON", "TRIP", "OFF"),
                 rs=None):
        self.__dict__.update(locals())
        del self.__dict__["self"]
        self.rs = RS_SER if rs is None else rs
        self.dt = 1.0 / (F * N)
        self.R = rext + rb
        self.K = int(round((T_hist + T_win) * F * N))
        self.kw0 = int(round(T_hist * F * N))
        self.Kw = int(round(T_win * F * N))
        self.D = max(1, int(round(D_s / self.dt)))
        self.a = math.exp(-self.dt / tau)
        vpk = SQ2 * vrms - 2 * vd
        if vhi is None:
            vhi = vpk + 0.2
        top = max(vlo + 1.0, vpk - 20.0)
        self.vg = np.unique(np.concatenate([np.linspace(vlo, top, nv_lo), np.arange(top, vhi + dv_hi, dv_hi)]))
        ny = int(math.ceil(ith / dy)) + 1
        self.yg = np.linspace(0.0, ith, ny)
        k = np.arange(self.K)
        t = k * self.dt
        ph = 2 * math.pi * F * (k - src_on_k) * self.dt + phi_ac
        self.absvs = np.where(k < src_on_k, 0.0, np.abs(SQ2 * vrms * np.sin(ph)))
        self.inwin = ((k >= self.kw0) & (k < self.kw0 + self.Kw)).astype(np.float64)
        x = np.mod(t - phi_b, 0.2)
        self.restw = rest_w + np.where(x < 0.010, burst_w, 0.0)
        if extra is not None:                 # extra scheduled rest load (W) per step, e.g. a radar frame
            self.restw = self.restw + extra(t)
        self.rmax = self.restw / vmax
        self.uhi = self.rmax + ios


@njit(cache=True)
def _loc(g, x):
    n = g.shape[0]
    if x <= g[0]:
        return 0, 0.0
    if x >= g[n - 1]:
        return n - 2, 1.0
    i = np.searchsorted(g, x) - 1
    if i < 0:
        i = 0
    if i > n - 2:
        i = n - 2
    return i, (x - g[i]) / (g[i + 1] - g[i])


@njit(cache=True)
def _il(v, P, eta, vcl, rs):
    vv = max(v, vcl)
    pin = P / eta
    if rs <= 0.0:
        return pin / vv
    d = vv * vv - 4.0 * rs * pin
    if d <= 0.0:
        return vv / (2.0 * rs)
    return (vv - math.sqrt(d)) / (2.0 * rs)


@njit(cache=True)
def _stepv(v, ib, P, eta, vcl, dtc, rs):
    return v + (ib - _il(v, P, eta, vcl, rs)) * dtc


@njit(cache=True)
def _i1(V, i, w):
    return (1 - w) * V[i] + w * V[i + 1]


@njit(cache=True)
def _i2(V, jv, wv, jy, wy):
    return ((1 - wv) * ((1 - wy) * V[jv, jy] + wy * V[jv, jy + 1])
            + wv * ((1 - wy) * V[jv + 1, jy] + wy * V[jv + 1, jy + 1]))


@njit(parallel=True, cache=True)
def solve_nb(vg, yg, absvs, inwin, restw, rmax, uhik, frac, vmax, eta, vcl, vd, R, rext, rpfb, vpfbd, dtc, a, D,
             ylo, keep, polbuf, enbuf, en_k0, swbuf, rs):
    Nv = vg.shape[0]
    Ny = yg.shape[0]
    K = absvs.shape[0]
    nF = frac.shape[0]
    ith = yg[Ny - 1]
    VO = np.zeros(Nv); VO_n = np.zeros(Nv)
    VT = np.zeros((D, Nv)); VT_n = np.zeros((D, Nv))
    VON = np.zeros((Nv, Ny)); VON_n = np.zeros((Nv, Ny))
    VP = np.zeros((Nv, Ny)); VP_n = np.zeros((Nv, Ny))
    ib = np.zeros(Nv)
    c2 = np.zeros(Nv)
    vmin_hit = 0
    for kk in range(K):
        k = K - 1 - kk
        av = absvs[k]
        for iv in range(Nv):
            b = (av - 2.0 * vd - vg[iv]) / R
            if b < 0.0:
                b = 0.0
            ib[iv] = b
            vt = av - b * rext
            ip = (vt - vpfbd) / rpfb if vt > vpfbd else 0.0
            c2[iv] = (b + ip) * (b + ip) * inwin[k]
        r = restw[k]
        rm = rmax[k]
        uh = uhik[k]
        for iv in prange(Nv):
            v = vg[iv]
            # OFF (latched): rest at its scheduled max
            i0, w = _loc(vg, _stepv(v, ib[iv], r, eta, vcl, dtc, rs))
            VO_n[iv] = c2[iv] + _i1(VO, i0, w)
            # TRIP: branch at I_OS max on top of the rest for T_D
            ih, wh = _loc(vg, _stepv(v, ib[iv], uh * vmax, eta, vcl, dtc, rs))
            for d in range(D - 1):
                VT_n[d, iv] = c2[iv] + _i1(VT[d + 1], ih, wh)
            VT_n[D - 1, iv] = c2[iv] + _i1(VO, ih, wh)
            for iy in range(Ny):
                VON_n[iv, iy] = -1.0
                VP_n[iv, iy] = -1.0
            # ON and PRE share the control loop; ON range [ylo, uh] (+ I_th), PRE range [ylo, rm]
            for mode in range(2):
                hi = uh if mode == 0 else rm
                for j in range(nF + 2):
                    if j < nF:
                        u = ylo + frac[j] * (hi - ylo)
                    elif j == nF:
                        u = min(ith, hi)
                    else:
                        break
                    if u < ylo:
                        continue
                    jv, wv = _loc(vg, _stepv(v, ib[iv], u * vmax, eta, vcl, dtc, rs))
                    vtr = _i1(VT[0], jv, wv) if mode == 0 else _i1(VO, jv, wv)
                    for iy in range(Ny):
                        yp = a * yg[iy] + (1 - a) * u
                        if yp >= ith:
                            val = vtr
                        else:
                            jy, wy = _loc(yg, yp)
                            val = _i2(VON, jv, wv, jy, wy) if mode == 0 else _i2(VP, jv, wv, jy, wy)
                        if mode == 0:
                            if val > VON_n[iv, iy]:
                                VON_n[iv, iy] = val
                                if keep:
                                    polbuf[k, iv, iy] = j
                        else:
                            if val > VP_n[iv, iy]:
                                VP_n[iv, iy] = val
                                if keep:
                                    enbuf[k, iv, iy] = j
                # boundary arc: u = y (y held)
                for iy in range(Ny):
                    u = yg[iy]
                    if u < ylo or u > hi:
                        continue
                    jv, wv = _loc(vg, _stepv(v, ib[iv], u * vmax, eta, vcl, dtc, rs))
                    if iy == Ny - 1:
                        val = _i1(VT[0], jv, wv) if mode == 0 else _i1(VO, jv, wv)
                    else:
                        val = (1 - wv) * (VON[jv, iy] if mode == 0 else VP[jv, iy]) + wv * (VON[jv + 1, iy] if mode == 0 else VP[jv + 1, iy])
                    if mode == 0:
                        if val > VON_n[iv, iy]:
                            VON_n[iv, iy] = val
                            if keep:
                                polbuf[k, iv, iy] = nF + 1
                    else:
                        if val > VP_n[iv, iy]:
                            VP_n[iv, iy] = val
                            if keep:
                                enbuf[k, iv, iy] = nF + 1
                # rev 11 (F2-VA): grazing arc u = (I_th (1 - 1e-9) - a y) / (1 - a), the largest u that does not set the latch
                for iy in range(Ny):
                    u = (ith * (1.0 - 1e-9) - a * yg[iy]) / (1.0 - a)
                    if u < ylo or u > hi:
                        continue
                    jv, wv = _loc(vg, _stepv(v, ib[iv], u * vmax, eta, vcl, dtc, rs))
                    yp = a * yg[iy] + (1 - a) * u
                    jy, wy = _loc(yg, yp)
                    val = _i2(VON, jv, wv, jy, wy) if mode == 0 else _i2(VP, jv, wv, jy, wy)
                    if mode == 0:
                        if val > VON_n[iv, iy]:
                            VON_n[iv, iy] = val
                            if keep:
                                polbuf[k, iv, iy] = nF + 2
                    else:
                        if val > VP_n[iv, iy]:
                            VP_n[iv, iy] = val
                            if keep:
                                enbuf[k, iv, iy] = nF + 2
            for iy in range(Ny):
                VON_n[iv, iy] += c2[iv]
                VP_n[iv, iy] += c2[iv]
                # PRE may enable at this step (the step is then an ON step), except before en_k0 (first-second hold)
                if k >= en_k0 and VON_n[iv, iy] > VP_n[iv, iy]:
                    VP_n[iv, iy] = VON_n[iv, iy]
                    if keep:
                        swbuf[k, iv, iy] = 1
                # ON may be disabled at any step without a set (firmware shed / DU8 / BL_EN): free ON -> PRE
                if VP_n[iv, iy] > VON_n[iv, iy]:
                    VON_n[iv, iy] = VP_n[iv, iy]
                    if keep:
                        swbuf[k, iv, iy] = 2
        if inwin[k] > 0.0:
            for iv in range(Nv):
                if _stepv(vg[iv], ib[iv], uh * vmax, eta, vcl, dtc, rs) < vg[0]:
                    vmin_hit += 1
        VO, VO_n = VO_n, VO
        VT, VT_n = VT_n, VT
        VON, VON_n = VON_n, VON
        VP, VP_n = VP_n, VP
    return VO, VT, VON, VP, vmin_hit


def run(p, keep=False):
    """Solve; the value at the history start is taken as the maximum over every grid state (any bulk voltage, any
    filter state y, any mode in p.modes0): a superset of the reachable states. 'low' reports the lowest-bulk row."""
    K = p.K
    polbuf = np.zeros((K, len(p.vg), len(p.yg)) if keep else (1, 1, 1), dtype=np.int8)
    enbuf = np.zeros((K, len(p.vg), len(p.yg)) if keep else (1, 1, 1), dtype=np.int8)
    swbuf = np.zeros((K, len(p.vg), len(p.yg)) if keep else (1, 1, 1), dtype=np.int8)
    VO, VT, VON, VP, vh = solve_nb(p.vg, p.yg, p.absvs, p.inwin, p.restw, p.rmax, p.uhi, FRAC, p.vmax, p.eta, p.vcl,
                                   p.vd, p.R, p.rext, p.rpfb, p.vpfbd, p.dt / p.C, p.a, p.D, p.ylo, keep, polbuf, enbuf,
                                   p.en_k0, swbuf, p.rs)
    arr = {"PRE": VP, "ON": VON}
    allc = {"PRE": float(VP.max()), "ON": float(VON.max()), "TRIP": float(VT.max()), "OFF": float(VO.max())}
    cand = {k: v for k, v in allc.items() if k in p.modes0}
    m = max(cand, key=cand.get)
    low = {"PRE": float(VP[0].max()), "ON": float(VON[0].max())}
    sc = lambda x: p.vrms * math.sqrt(max(x, 0.0) / p.Kw)
    va = {k: sc(v) for k, v in cand.items()}
    out = dict(va_emf=va[m], mode0=m, cand=va, va_low=max(sc(v) for k, v in low.items() if k in p.modes0),
               vmin_hit=int(vh), nv=len(p.vg), ny=len(p.yg))
    if m in arr:
        iv, iy = np.unravel_index(int(np.argmax(arr[m])), arr[m].shape)
        out["v0"], out["y0"] = float(p.vg[iv]), float(p.yg[iy])
    else:
        out["v0"], out["y0"] = float(p.vg[0]), 0.0
    if keep:
        out["pol"], out["enb"], out["sw"] = polbuf, enbuf, swbuf
    return out


def forward(p, res):
    """Re-simulate the stored policy from the arg-max start state on the continuous state (nearest-grid policy
    lookup): an achievable trajectory of the same model, so its VA is a lower bound of the DP value."""
    vg, yg = p.vg, p.yg
    pol, enb, sw = res["pol"], res["enb"], res["sw"]
    nF = len(FRAC)
    v, y, mode, d, s = res["v0"], res["y0"], res["mode0"], 0, 0.0
    ith = yg[-1]
    for k in range(p.K):
        av = p.absvs[k]
        ib = max(0.0, (av - 2 * p.vd - v) / p.R)
        vt = av - ib * p.rext
        ip = (vt - p.vpfbd) / p.rpfb if vt > p.vpfbd else 0.0
        if p.inwin[k] > 0:
            s += (ib + ip) ** 2
        iv = int(np.argmin(np.abs(vg - v)))
        iy = int(np.argmin(np.abs(yg - min(y, ith))))
        if mode == "PRE" and sw[k, iv, iy] == 1:
            mode = "ON"
        elif mode == "ON" and sw[k, iv, iy] == 2:
            mode = "PRE"
        if mode == "OFF":
            u = p.rmax[k]
        elif mode == "TRIP":
            u = p.uhi[k]
            d += 1
            if d >= p.D:
                mode = "OFF"
        else:
            hi = p.uhi[k] if mode == "ON" else p.rmax[k]
            j = int(pol[k, iv, iy] if mode == "ON" else enb[k, iv, iy])
            if j < nF:
                u = p.ylo + FRAC[j] * (hi - p.ylo)
            elif j == nF:
                u = min(ith, hi)
            elif j == nF + 1:
                u = min(max(y, p.ylo), hi)
            else:   # rev 11 grazing arc
                u = min(max((ith * (1 - 1e-9) - p.a * y) / (1 - p.a), p.ylo), hi)
            # the grid policy was computed at the nearest grid y; if it did not intend a set there but would set the
            # latch from the continuous y, clip u to hold y just below I_th (still an admissible control)
            intend = p.a * yg[iy] + (1 - p.a) * u >= ith
            if not intend and p.a * y + (1 - p.a) * u >= ith:
                u = max(p.ylo, (ith * (1 - 1e-9) - p.a * y) / (1 - p.a))
            y = p.a * y + (1 - p.a) * u
            if y >= ith - 1e-12:
                mode, d = ("TRIP" if mode == "ON" else "OFF"), 0
        v = v + (ib - _il(v, u * p.vmax, p.eta, p.vcl, p.rs)) * p.dt / p.C
    return p.vrms * math.sqrt(s / p.Kw)
