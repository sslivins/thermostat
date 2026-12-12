"""Round 11 (reviewer #3 7645666647, blocker; lead direction #3 7656848271: last O18 analytic round).

Finding: calibrating a cycle-averaged surrogate at the AC 2.75 In / 10 s point was not shown to be conservative; the
round-10 kernel checks were samples, not a bound.

Approach: a DIRECT, phase-resolved bound on the true (instantaneous, zero crossings included) element response, for
every kernel in an explicitly admitted class, each calibrated to the AC point. No cycle averaging is used.

Admitted kernel class (lead direction):
  Element temperature theta (normalised, melt at theta = 1), Joule heating p = c i(t)^2 (1 + gamma theta):
    theta = z_1 + z_2,  dz_j/dt = -z_j / tau_j + a_j p,  a_j >= 0      (Foster form at the element node)
  - first order (a_2 = 0) and two-body (element + body/end caps: any passive two-node RC network seen at the element
    node has this driving-point form with a_j > 0);
  - tau_j >= 0.43 s (round-10 floor [E]); the upper end is whatever the FST curve admits (gates below);
  - gamma = 0 (constant R) or 0 < gamma <= 4.2 (R rising with temperature; R_hot/R_cold = 1 + gamma at melt;
    4.2 = copper from 23 degC to its 1085 degC melting point at 0.0039/K, the largest of Cu, Ag, Sn).
  - Calibration: c = the SMALLEST gain at which a 2.75 In AC sine melts within 10 s at every switching phase (IEC
    60127-2 sheet 3 maximum: the slowest admissible fuse; a larger c only melts earlier).
  - Admission gates (FST 0034.3111 / IEC 60127-2 sheet 3, AC sine, same instantaneous model): 2.1 In melts <= 120 s;
    4 In melts in 0.15-3 s; 10 In melts in 0.02-0.3 s; 1.5 In does not melt (cycle-mean steady state < 1: ignores
    ripple, so it admits MORE kernels than the true test: conservative).

Admitted waveforms: every history of one crowbar-held event with i(t)^2 >= g(t) at EVERY instant, g = (max(|e(t)| -
12 V, 0) / 10.9 ohm)^2 the reviewer-accepted pointwise floor envelope (17.5 VAC, 60 Hz) at start phase phi; extra
x = i^2 - g >= 0 is arbitrary (any mixed-band history, any band order, any end phase) and any pre-heat z_j(0) >= 0.

Bound (proof). z^g = response to g alone from cold, theta^g = sum z^g, Q_g(t) = integral_0^t g. The system is
cooperative (a_j >= 0, p non-decreasing in theta), so z_j >= z^g_j. With d_j = z_j - z^g_j >= 0:
   dd_j/dt = -d_j/tau_j + a_j c gamma g(t) sum_k d_k + a_j c x (1 + gamma theta)
           >= -d_j/tau_j + a_j c gamma g(t) sum_k d_k + a_j c x (1 + gamma theta^g)
a cooperative LINEAR time-varying system with input >= c x (1 + gamma theta^g). Hence
   theta(t) - theta^g(t) >= c integral Phi(t,s) (1 + gamma theta^g(s)) x(s) ds >= c m(t) integral_0^t x,
   Phi(t,s) = 1' Psi(t,s) a > 0 (Psi its transition matrix),  m(t) = min_{s<=t} Phi(t,s) (1 + gamma theta^g(s)).
At the melt instant t* <= T_g (melt of g alone, by monotonicity), theta(t*) = 1, so
   integral_0^{t*} i^2  <=  F(t*) = Q_g(t*) + (1 - theta^g(t*)) / (c m(t*)),   and   integral i^2 <= max_{t<=T_g} F.
Phi(t_n, .) for node times t_n is computed exactly (for the discrete model) by the adjoint recursion backwards from
t_n. Between nodes, Phi(t_n,s) = lambda(t)' Psi(t,s) a <= Lambda Phi(t,s) with Lambda = max_j lambda_j over
[t_{n-1}, t_n], so for t in (t_{n-1}, t_n]:  F(t) <= Q_g(t_n) + (1 - min theta^g) / (c m(t_n) / Lambda).
gamma = 0 reduces to Phi(t,s) = h(t - s). The result r = max F / ((2.75 In)^2 x 10 s) bounds the actual integral of
i^2 at clearing / the lemma bound for EVERY admitted waveform of that kernel and start phase. The model is evaluated as
its exact-exponential discrete map (64 steps per 60 Hz cycle); the kernel parameters and start phase are swept.
"""
import math
import numpy as np
import round6 as r6
import round7 as r7
import round8 as r8
import round9 as r9

IN, RS_HI = r8.IN, r8.RS_HI
EM, LINE = r6.EM, r8.LINE
RATIO = 0.379
P_E, T_ARC, K_F = r9.P_E, r9.T_ARC, r9.K_F
Q_REF = (r9.G_C * IN) ** 2 * r9.T_C          # 4.727 A^2 s
F_LINE = 60.0
T_CYC = 1.0 / F_LINE
NSTEP = 64
DT = T_CYC / NSTEP
W = 2 * math.pi * F_LINE
TAU_MIN = 0.43
GAMMA_MAX = 4.2
CAL_PH = np.linspace(0, math.pi, 6, endpoint=False)
E_CARRY = 87.0
KMAX = int(60.0 / DT)


def floor_g(t, ph):
    return (np.maximum(np.abs(math.sqrt(2) * 17.5 * np.sin(W * t + ph)) - 12.0, 0.0) / 10.9) ** 2


def sine_g(irms, t, ph):
    return 2 * irms ** 2 * np.sin(W * t + ph) ** 2


def arrays(ks):
    k = np.array(ks, dtype=float)
    return k[:, [0, 2]], k[:, [1, 3]], k[:, 4]


def run(a, tau, gm, c, wave, tmax, stop=True):
    dec = np.exp(-DT / tau)
    gain = a * tau * (1 - dec)
    n = len(gm)
    z = np.zeros((n, 2)); th = np.zeros(n); peak = np.zeros(n)
    tm = np.full(n, np.inf)
    alive = np.ones(n, bool)
    for k in range(int(round(tmax / DT))):
        p = c * wave((k + 0.5) * DT) * (1 + gm * th)
        z = z * dec + gain * p[:, None]
        th = z.sum(1)
        peak = np.maximum(peak, th)
        melt = alive & (th >= 1)
        tm = np.where(melt, (k + 1) * DT, tm)
        alive &= ~melt
        if stop and not alive.any():
            break
    return tm, peak


def calibrate(ks):
    """Per kernel: smallest c such that the 2.75 In sine melts within 10 s at every switching phase."""
    a, tau, gm = arrays(ks)
    m = len(CAL_PH)
    a, tau, gm = np.repeat(a, m, 0), np.repeat(tau, m, 0), np.repeat(gm, m)
    ph = np.tile(CAL_PH, len(ks))
    wave = lambda t: sine_g(r9.G_C * IN, t, ph)
    _, pk = run(a, tau, np.zeros_like(gm), 1.0, wave, r9.T_C, stop=False)
    c0 = 1.0 / pk                          # linear: the peak over [0, 10 s] scales with c
    lo, hi = c0 / (1 + gm), c0.copy()      # 1 <= 1 + gamma theta <= 1 + gamma while theta <= 1
    nl = gm > 0
    if nl.any():
        sel = np.where(nl)[0]
        for _ in range(18):
            mid = np.sqrt(lo[sel] * hi[sel])
            _, pkn = run(a[sel], tau[sel], gm[sel], mid, lambda t: sine_g(r9.G_C * IN, t, ph[sel]), r9.T_C, stop=False)
            up = pkn >= 1
            hi[sel] = np.where(up, mid, hi[sel])
            lo[sel] = np.where(up, lo[sel], mid)
    c_lane = np.where(nl, lo, c0 * (1 - 1e-9))   # lo does NOT melt by 10 s: slightly generous (conservative)
    return c_lane.reshape(len(ks), m).max(1)


def gates(ks, c):
    a, tau, gm = arrays(ks)
    res = {}
    for name, mult, tmax in (("2.1In", 2.1, 120.0), ("4In", 4.0, 3.05), ("10In", 10.0, 0.31)):
        res[name], _ = run(a, tau, gm, c, lambda t, mm=mult: sine_g(mm * IN, t, 0.0), tmax)
    s = (a * tau).sum(1)
    x = c * (1.5 * IN) ** 2 * s
    den = 1 - gm * x
    th15 = np.where(den > 0, x / np.where(den > 0, den, 1), np.inf)
    ok = ((res["2.1In"] <= 120.0) & (res["4In"] >= 0.15) & (res["4In"] <= 3.0) & (res["10In"] >= 0.02)
          & (res["10In"] <= 0.3) & (th15 < 1.0))
    return ok, res, th15


def adj_bound(ks, c, phases, stride, chunk=64):
    """Rigorous F-bound per (kernel, phase). Returns r (P,), node-only r (P,), T_g (P,)."""
    a0, t0, g0 = arrays(ks)
    m = len(phases)
    A = np.repeat(a0, m, 0); TAU = np.repeat(t0, m, 0); GM = np.repeat(g0, m); C = np.repeat(c, m)
    PH = np.tile(phases, len(ks))
    P = len(GM)
    r_out = np.full(P, np.inf); rn_out = np.full(P, np.inf); tg_out = np.full(P, np.inf)
    for s0 in range(0, P, chunk):
        sl = slice(s0, min(P, s0 + chunk))
        a, tau, gm, cc, ph = A[sl], TAU[sl], GM[sl], C[sl], PH[sl]
        n = len(gm)
        dec = np.exp(-DT / tau); gain = a * tau * (1 - dec)
        z = np.zeros((n, 2)); th = np.zeros(n); q = np.zeros(n)
        TH = [th.astype(np.float32)]; QT = [q.copy()]
        melt = np.full(n, -1)
        k = 0
        while (melt < 0).any() and k < KMAX:
            g = floor_g((k + 0.5) * DT, ph)
            z = z * dec + gain * (cc * g * (1 + gm * th))[:, None]
            th = z.sum(1); q = q + g * DT
            k += 1
            TH.append(th.astype(np.float32)); QT.append(q.copy())
            melt = np.where((melt < 0) & (th >= 1), k, melt)
        TH = np.array(TH); QT = np.array(QT)       # index = time step (0..N)
        ok = melt > 0
        # lanes: one per (pair, node)
        pl, nl, nlo = [], [], []
        for p in np.where(ok)[0]:
            nodes = list(range(stride, melt[p], stride)) + [int(melt[p])]
            prev = [0] + nodes[:-1]
            pl += [p] * len(nodes); nl += nodes; nlo += prev
        pl = np.array(pl); nl = np.array(nl); nlo = np.array(nlo)
        L = len(pl)
        decL, gainL, gmL, cL, phL = dec[pl], gain[pl], gm[pl], cc[pl], ph[pl]
        lam = np.zeros((L, 2)); mm = np.full(L, np.inf); Lam = np.ones(L); Lmn = np.ones(L)
        kmin = np.full(L, np.inf); bmin = np.full(L, np.inf)
        nlin = gmL > 0
        gsafe = np.where(nlin, gmL, 1.0)
        for kk in range(int(nl.max()) - 1, -1, -1):
            new = nl == kk + 1
            lam[new] = 1.0
            act = nl > kk
            v = (gainL * lam).sum(1)
            w = v / DT * (1 + gmL * TH[kk, pl])
            mm = np.where(act, np.minimum(mm, w), mm)
            lmx = np.maximum(lam.max(1), 1e-300)
            kap = cL * v / DT * gmL / lmx
            bb = (1 + gmL * TH[kk, pl]) * lmx / gsafe
            kmin = np.where(act & nlin, np.minimum(kmin, kap), kmin)
            bmin = np.where(act & nlin, np.minimum(bmin, bb), bmin)
            gk = floor_g((kk + 0.5) * DT, phL)
            lam = decL * lam + (cL * gmL * gk * v)[:, None]
            inint = act & (kk >= nlo)
            Lam = np.where(inint, np.maximum(Lam, lam.max(1)), Lam)
            Lmn = np.where(inint, np.minimum(Lmn, lam.min(1)), Lmn)
        thmin = np.array([TH[nlo[i] + 1:nl[i] + 1, pl[i]].min() for i in range(L)])
        thn = TH[nl, pl]
        fb = QT[nl, pl] + np.maximum(1 - thmin, 0) / (cL * mm / Lam)
        fn = QT[nl, pl] + np.maximum(1 - thn, 0) / (cL * mm)
        # log form (keeps x's own heating at the raised temperature, gamma > 0): D' >= kappa x (b + D)
        with np.errstate(divide='ignore', invalid='ignore'):
            flog = QT[nl, pl] + np.log1p(np.maximum(1 - thmin, 0) / (bmin / Lam)) / (kmin * Lmn / Lam)
            flogn = QT[nl, pl] + np.log1p(np.maximum(1 - thn, 0) / bmin) / kmin
        fb = np.where(nlin, np.minimum(fb, flog), fb)
        fn = np.where(nlin, np.minimum(fn, flogn), fn)
        for p in np.where(ok)[0]:
            sel = pl == p
            r_out[s0 + p] = fb[sel].max() / Q_REF
            rn_out[s0 + p] = fn[sel].max() / Q_REF
            tg_out[s0 + p] = melt[p] * DT
    return r_out, rn_out, tg_out


def per_kernel(x, nk):
    return x.reshape(nk, -1).max(1)


def sample(n, seed=11):
    rnd = np.random.default_rng(seed)
    ks = []
    for _ in range(n):
        gm = 0.0 if rnd.random() < 0.3 else rnd.uniform(0, GAMMA_MAX)
        t1 = math.exp(rnd.uniform(math.log(TAU_MIN), math.log(40.0)))
        if rnd.random() < 0.25:
            ks.append((1.0, t1, 0.0, 1.0, gm))
        else:
            a = rnd.uniform(0.02, 0.98)
            t2 = t1 * math.exp(rnd.uniform(math.log(1.5), math.log(1000.0)))
            ks.append((a, t1, 1 - a, t2, gm))
    return ks


def grid():
    ks = []
    for t in (0.43, 0.6, 0.86, 1.2, 1.7, 2.5, 3.5, 5.0, 7.0, 10.0, 14.0, 20.0, 28.0, 40.0):
        for gm in (0.0, 0.5, 1.0, 2.0, GAMMA_MAX):
            ks.append((1.0, t, 0.0, 1.0, gm))
    for t1 in (0.43, 0.8, 1.5, 3.0, 6.0):
        for ratio in (3.0, 10.0, 30.0, 100.0, 300.0):
            for a in (0.2, 0.4, 0.6, 0.8, 0.95):
                for gm in (0.0, 1.0, GAMMA_MAX):
                    ks.append((a, t1, 1 - a, t1 * ratio, gm))
    return ks


def neighbours(k, step):
    a1, t1, a2, t2, gm = k
    two = a2 > 0
    out = []
    for f1 in (math.exp(-step), 1.0, math.exp(step)):
        for f2 in ((math.exp(-step), 1.0, math.exp(step)) if two else (1.0,)):
            for da in ((-step / 3, 0.0, step / 3) if two else (0.0,)):
                for dg in (-2 * step, 0.0, 2 * step):
                    nt1 = max(TAU_MIN, t1 * f1)
                    nt2 = max(nt1 * 1.5, t2 * f2) if two else 1.0
                    na = min(0.98, max(0.02, a1 + da)) if two else 1.0
                    ng = min(GAMMA_MAX, max(0.0, gm + dg))
                    out.append((round(na, 6), round(nt1, 6), round(1 - na, 6) if two else 0.0, round(nt2, 6), round(ng, 6)))
    return out


def screen(ks, phases, stride):
    c = calibrate(ks)
    ok, gr, th15 = gates(ks, c)
    idx = np.where(ok)[0]
    r = np.full(len(ks), -1.0)
    if len(idx):
        rr, _, _ = adj_bound([ks[i] for i in idx], c[idx], phases, stride)
        r[idx] = per_kernel(rr, len(idx))
    return c, ok, gr, th15, r


def tight(k, c, ph):
    """Attained value of the impulse-then-floor family (lower estimate of the worst case; must be <= the bound)."""
    a, tau, gm = arrays([k])
    pts = np.linspace(0, 1.0, 81)
    a = np.repeat(a, len(pts), 0); tau = np.repeat(tau, len(pts), 0); gm = np.repeat(gm, len(pts))
    hz = a.sum(1)
    x0 = np.where(gm > 0, np.log1p(gm * pts) / np.where(gm > 0, gm, 1), pts) / (c * hz)
    z = pts[:, None] * a / hz[:, None]
    dec = np.exp(-DT / tau); gain = a * tau * (1 - dec)
    th = z.sum(1); q = x0.copy(); alive = th < 1
    kk = 0
    while alive.any() and kk < KMAX:
        g = floor_g((kk + 0.5) * DT, ph)
        z = z * dec + gain * (c * g * (1 + gm * th))[:, None]
        th = z.sum(1); kk += 1
        q = np.where(alive, q + g * DT, q)
        alive &= th < 1
    return q.max() / Q_REF


def mixed(k, c, seed=12, n=96):
    """Random mixed-band histories (sanity; each must stay below the bound)."""
    rnd = np.random.default_rng(seed)
    a, tau, gm = arrays([k])
    a = np.repeat(a, n, 0); tau = np.repeat(tau, n, 0); gm = np.repeat(gm, n)
    ph = rnd.uniform(0, math.pi, n)
    edges = np.cumsum(rnd.uniform(0.02, 2.0, (n, 40)), 1)
    amp = rnd.uniform(0, 1, (n, 40)) * (rnd.uniform(0, 1, (n, 40)) > 0.5)
    vx = rnd.uniform(17.5, 33.0, (n, 40))
    pre = rnd.uniform(0, 0.5, n)
    z = pre[:, None] * a / a.sum(1)[:, None]
    dec = np.exp(-DT / tau); gain = a * tau * (1 - dec)
    th = z.sum(1); q = np.zeros(n); alive = th < 1
    kk = 0
    while alive.any() and kk < KMAX:
        t = (kk + 0.5) * DT
        j = np.minimum((edges < t).sum(1), 39)
        ex = amp[np.arange(n), j] * (np.maximum(np.abs(math.sqrt(2) * vx[np.arange(n), j] * np.sin(W * t + ph)) - 12.0, 0) / 6.0) ** 2
        i2 = floor_g(t, ph) + ex
        z = z * dec + gain * (c * i2 * (1 + gm * th))[:, None]
        th = z.sum(1); kk += 1
        q = np.where(alive, q + i2 * DT, q)
        alive &= th < 1
    return q.max() / Q_REF


def fmt(k):
    return f"({k[0]:.3f}, {k[1]:.3f} s, {k[2]:.3f}, {k[3]:.2f} s, {k[4]:.2f})"


def main():
    print("## Round 11: direct phase-resolved bound on F1 clearing integral(i^2) over the admitted kernel class\n")
    print(f"Lemma bound: (2.75 In)^2 x 10 s = {Q_REF:.3f} A^2 s. Floor: pointwise (max(|e| - 12 V, 0)/10.9 ohm)^2 at "
          f"17.5 VAC, 60 Hz (per-cycle RMS {r9.floor() / IN:.3f} In). Step T/{NSTEP} = {DT * 1e6:.0f} us. Kernel "
          f"(a1, tau1, a2, tau2, gamma).\n")
    # 1. screen: structured grid + random sample, coarse (4 phases, adjoint nodes every 4 cycles; still a bound)
    ks = grid() + sample(1500)
    ph4 = np.linspace(0, math.pi, 4, endpoint=False)
    c, ok, gr, th15, r = screen(ks, ph4, 4 * NSTEP)
    nfo = sum(1 for k in ks if k[2] == 0)
    print(f"**Screen.** {len(ks)} kernels ({nfo} first order, {len(ks) - nfo} two-body; gamma 0-{GAMMA_MAX}; "
          f"structured grid + 1500 log-uniform random). Admitted by the FST/IEC gates: **{int(ok.sum())}**. Coarse "
          f"bound (4 start phases, adjoint nodes every 4 cycles):\n")
    fo = np.array([k[2] == 0 for k in ks]); lin = np.array([k[4] == 0 for k in ks])
    print("| Subclass | admitted | worst coarse r |")
    print("|---|---|---|")
    for lab, msk in (("first order, gamma = 0", fo & lin), ("first order, gamma > 0", fo & ~lin),
                     ("two-body, gamma = 0", ~fo & lin), ("two-body, gamma > 0", ~fo & ~lin)):
        mk = msk & ok
        print(f"| {lab} | {int(mk.sum())} | {r[mk].max() if mk.any() else float('nan'):.4f} |")
    rej = {"2.1 In > 120 s": int((gr["2.1In"] > 120).sum()), "4 In outside 0.15-3 s": int(((gr["4In"] < 0.15) | (gr["4In"] > 3)).sum()),
           "10 In outside 20-300 ms": int(((gr["10In"] < 0.02) | (gr["10In"] > 0.3)).sum()), "1.5 In melts": int((th15 >= 1).sum())}
    print(f"\nRejections (a kernel can fail several): {rej}. Admitted tau1 range "
          f"{min(k[1] for k, o in zip(ks, ok) if o):.2f}-{max(k[1] for k, o in zip(ks, ok) if o):.2f} s.\n")
    # 2. local refinement from the worst admitted kernels
    order = [i for i in np.argsort(-r) if ok[i]]
    seeds = [ks[i] for i in order[:3]]
    step = 0.35
    pool = {ks[i]: r[i] for i in order}
    for rnd_ in range(4):
        cand = list(dict.fromkeys(x for s in seeds for x in neighbours(s, step)))
        cc, okc, _, _, rc = screen(cand, ph4, 4 * NSTEP)
        for k, o, v in zip(cand, okc, rc):
            if o:
                pool[k] = max(pool.get(k, -1), v)
        seeds = [k for k, _ in sorted(pool.items(), key=lambda kv: -kv[1])[:3]]
        step *= 0.6
    print(f"**Refinement.** Batched coordinate search (tau1, tau2, a, gamma) from the 3 worst admitted kernels, 4 "
          f"shrinking rounds; {len(pool)} admitted kernels evaluated in total.\n")
    # 3. final: worst 8 at full resolution (16 start phases, nodes every cycle)
    top = [k for k, _ in sorted(pool.items(), key=lambda kv: -kv[1])[:8]]
    ph16 = np.linspace(0, math.pi, 16, endpoint=False)
    ct = calibrate(top)
    rf, rnode, tg = adj_bound(top, ct, ph16, NSTEP)
    rf = rf.reshape(len(top), -1); rnode = rnode.reshape(len(top), -1); tg = tg.reshape(len(top), -1)
    print("| Kernel (a1, tau1, a2, tau2, gamma) | coarse r | fine r (16 phases, nodes each cycle) | phase spread | "
          "node-only r | floor melt s |")
    print("|---|---|---|---|---|---|")
    for i, k in enumerate(top):
        print(f"| {fmt(k)} | {pool[k]:.4f} | {rf[i].max():.4f} | {rf[i].max() - rf[i].min():.4f} | {rnode[i].max():.4f} | "
              f"{tg[i][rf[i].argmax()]:.2f} |")
    fine = {k: rf[i].max() for i, k in enumerate(top)}
    allr = {k: fine.get(k, v) for k, v in pool.items()}
    kw = max(allr, key=allr.get)
    R = allr[kw]
    print(f"\n**Worst admitted r = {R:.4f}** at {fmt(kw)} (max over every admitted kernel evaluated: fine bound for "
          f"the top 8, coarse bound, which is also a bound, for the rest).\n")
    # checks on the worst kernel
    ck = calibrate([kw])[0]
    rk, _, _ = adj_bound([kw], np.array([ck]), ph16, NSTEP)
    phw = ph16[int(np.argmax(rk))]
    att = tight(kw, ck, phw)
    mx = mixed(kw, ck)
    print(f"Checks on the worst kernel: impulse-then-floor family attains {att:.4f}; worst of 96 random mixed-band "
          f"histories with pre-heat {mx:.4f}; both <= the bound {rk.max():.4f}: {'yes' if max(att, mx) <= rk.max() + 1e-9 else 'NO'}.\n")
    # sensitivity outside the class
    sens = [(1.0, t, 0.0, 1.0, g) for t in (0.1, 0.2, 0.3) for g in (0.0, GAMMA_MAX)]
    sens += [(a, t, 1 - a, 30.0, g) for t in (0.1, 0.2, 0.3) for a in (0.5, 0.9) for g in (0.0, GAMMA_MAX)]
    cs, oks, _, _, rs = screen(sens, ph4, 4 * NSTEP)
    print(f"Outside the class (tau1 0.1-0.3 s, {len(sens)} kernels): admitted by the gates {int(oks.sum())}"
          + (f", worst r {rs[oks].max():.4f}" if oks.any() else "") + ".\n")
    e_dir = RS_HI * K_F * R * Q_REF + P_E * T_ARC
    r_cov = (E_CARRY - P_E * T_ARC) / (RS_HI * K_F * Q_REF)
    r_cov0 = (E_CARRY - P_E * T_ARC) / (RS_HI * Q_REF)
    verdict = ("CLOSES O18 (r <= 1.0)" if R <= 1.0 else
               ("covered by the carried 87.0 J (1.0 < r <= 1.25)" if R <= 1.25 else "beyond 1.25: H-RS"))
    print(f"**Result: worst r = {R:.4f} -> {verdict}.** Margin left inside k_F {K_F}: {K_F / R:.3f} (= k_F / r).\n")
    print(f"Direct residual (the bound covers the whole event, start and end phases included, so the round-10 "
          f"partial-cycle term is not needed): E_RS <= {RS_HI:.2f} ohm x {K_F} x {R:.4f} x {Q_REF:.3f} A^2 s + arc "
          f"{P_E * T_ARC:.1f} J = **{e_dir:.1f} J** (round-10 figure 71.2 J; carried 87.0 J: "
          f"{'covered' if e_dir <= E_CARRY else 'NOT covered'}). The carried 87.0 J covers r <= {r_cov:.3f} with k_F "
          f"{K_F} kept, r <= {r_cov0:.3f} with k_F spent.\n")
    pres = r7.pre_states()
    hmax = max(h for h, _ in pres.values()); dmax = max(d for _, d in pres.values())
    print(f"Joint with the hottest prehistory ({hmax:.1f} J), residual x{EM}, ratio {RATIO}:\n")
    print("| Residual carried | x1.25 | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.379 | vs 118 / 123 degC |")
    print("|---|---|---|---|---|---|---|")
    for nm, ee in (("direct bound (round 11)", e_dir), ("round-10 figure", 71.2), ("operative (carried)", E_CARRY)):
        j = r7.row(hmax, dmax, P_E, ee)
        pl = r6.TA + RATIO * (j["ts"] - r6.TA)
        print(f"| {nm} {ee:.1f} J | {EM * ee:.1f} J | {j['tc']:.1f} | {j['ts']:.1f} | {j['tco']:.1f} | {pl:.1f} | "
              f"{LINE - pl:+.1f} / {123 - pl:+.1f} K |")
    print("\nHeld under H-RS: IEC 60127 AC test-current premise; FST 0034.3111 curve and thermal memory; element "
          "tau >= 0.43 s and a first-order or two-body element with R rising with temperature (gamma 0-4.2); 60 Hz line; "
          "one continuous event (interrupted clearing: H-RS-PULSE). The kernel parameters and start phase are swept "
          "(grid + random + local search), not proven over the continuum.")


if __name__ == "__main__":
    main()
