# Fold-in calculations (foldin.py)

Model: envelope bridge model, 60 Hz only, 400 steps/cycle, C_bulk 330 uF -20/+20 %, R_S 8.2 ohm +-5 %, eta 0.80. Calculations, not measurements.

## 1. Q-B2: VA from 1 s after power-up, cold start (C_bulk from 0 V)

Rail = 3.0 VA set point maximum after the TX reserve (5 %): I_CAP_max x VBUCK_max = **1.232 W**. REST_MAX 0.855 W < guaranteed line 1.130 W, so the throttle, not REST, sets the line. Single fault (throttle shorted, TPS2553 RILIM 76.8 k at I_OS max): 2.231 W. Reset defaults: SHED asserted (branch off), CHG_INH pulled to the inhibit state (Q-E26), so boot draws less than the cap; the table is the upper bound with the throttle at its limit from t = 0. Window = 1 s to 11 s, worst of C -20/+20 % and R_S -5/+5 %.

| Supply | Source ohm | VA (1-11 s) at cap | Peak A in window | VA first 1 s (inrush, not capped) | Single-fault VA (1-11 s) | <= 3.0? | SF <= 5.1? |
|---|---|---|---|---|---|---|---|
| 17.5 | 5.0 | 2.55 | 0.33 | 2.96 | 4.81 | yes | yes |
| 17.5 | 5.7 | 2.55 | 0.32 | 2.94 | 4.86 | yes | yes |
| 20.0 | 0.5 | 2.65 | 0.34 | 3.50 | 4.60 | yes | yes |
| 24.0 | 0.5 | 2.73 | 0.31 | 4.28 | 4.65 | yes | yes |
| 26.4 | 0.5 | 2.78 | 0.30 | 4.87 | 4.71 | yes | yes |
| 30.0 | 0.5 | 2.86 | 0.28 | 5.90 | 4.81 | yes | yes |
| 33.0 | 0.5 | 2.92 | 0.27 | 6.89 | 4.90 | yes | yes |

**Worst VA from 1 s: 2.92 VA (cap 3.0); single fault 4.90 VA (limit 5.1).** Wi-Fi TX bursts are inside the cap up to the D = 5 % reserve; a sustained duty above 5 % in any >= 200 ms window is a firmware airtime limit (Q-B7 to firmware).

## 2. PTC1 coordination (ruling 1, option b): Bourns MF-MSMF 60 V, Rev BE 09/26

The datasheet gives I_hold versus ambient (-40/-20/0/23/40/50/60/70/85 C) and I_trip at 23 C only. Trip at 5 C below is derived as I_hold(5 C) x I_trip/I_hold at 23 C (2.0 for this series) [E: Bourns states trip and hold derate together; no datasheet trip-versus-temperature table]. Downstream-short current minimum = (17.5 - 1.6) / (R_S max 8.61 + source 5.0 + PTC R1max) [conservative: the 5 ohm corner already contains the PTC].

| Part | I_hold 0 / 23 / 40 C | I_trip 23 C | R1max ohm | I_hold at 5 C (interp.) | Trip at 5 C (derived) | I_short min | Margin | Hold vs normal 0.171 A / fault 0.291 A at 40 C |
|---|---|---|---|---|---|---|---|---|
| MF-MSMF030/60X | 0.36 / 0.30 / 0.26 | 0.60 | 3.0 | 0.347 | 0.69 A | 0.96 A | +38 % | ok / NO (-0.031 A) |
| **MF-MSMF035/60X** | 0.40 / 0.35 / 0.30 | 0.70 | 1.7 | 0.389 | 0.78 A | 1.04 A | +33 % | ok / ok (+0.009 A) |
| MF-MSMF050/60X (v0.5) | 0.59 / 0.50 / 0.44 | 1.00 | 1.0 | 0.570 | 1.14 A | 1.09 A | -5 % | ok / ok (+0.149 A) |

Steady supply current with the cap: <= 3.0 VA / 17.5 V = 0.171 A rms from 1 s (section 1). Single fault 5.1 VA at 17.5 V = 0.291 A [upper bound; section 1 gives the modelled single-fault VA]. Bulk inrush < 1 s is below the MF-MSMF035 time-to-trip (0.15 s at 8 A; inrush I^2t well below).

R_S during a downstream short before the PTC trips: (I_short min)^2 x 8.61 = 9.3 W at 17.5 VAC; R_S short-time overload rating is not on file [unverified, bench P-PTC].

## 3. LOWPK at the capped rail, 17.5 VAC (Q-E23 band max 14.94 V), 60 Hz

| Rail state | Rail W | Source ohm | Lowest terminal peak (rms-eq) | Margin to 14.94 |
|---|---|---|---|---|
| 3.0 VA cap set point max | 1.232 | 5.0 | 16.37 | +1.43 |
| 3.0 VA cap set point max | 1.232 | 5.7 | 16.22 | +1.29 |
| single fault | 2.231 | 5.0 | 15.66 | +0.72 |
| single fault | 2.231 | 5.7 | 15.40 | +0.47 |

## 4. lowline_band recheck with the computed V_LL band (P1(g): V_bus >= PF max 13.91 + 0.4 V)

Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (5 ohm) at 60 Hz, 12 phases, full Gate 1 envelope until the shed (conservative: the cap now limits the rail well below it), shed state after.

| C fit | V_LL (band bottom) | V_bus min after the sag | Margin to 13.91 | >= +0.4? |
|---|---|---|---|---|
| 330 uF | 16.95 V (old) | 15.04 V | +1.13 V | yes |
| 330 uF | 17.82 V (v0.2) | 15.04 V | +1.13 V | yes |
