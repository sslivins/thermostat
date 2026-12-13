# radar_ti_calc.py output

A121 (applied v0.9) vs TI IWRL6432AOP. C = cited, E = estimate, A = assumption.

## 1. TI peak power (chip rails and VBUCK)

| Topology | Active 1TX3RX typ at rails | Max peak at rails (Table 7-14) | Typ at VBUCK (/η 0.85) | Max at VBUCK | × A121 0.311 W (typ / max) |
|---|---|---|---|---|---|
| BOM-opt 1.8 V IO | 1.064 W | 2.740 W | 1.252 W (369 mA) | 3.224 W (951 mA) | 4.0× / 10.4× |
| Power-opt 1.8 V IO | 0.803 W | 2.066 W | 0.945 W (279 mA) | 2.431 W (717 mA) | 3.0× / 7.8× |

A121 island peak: 88.0 mA × 3.533 V = 0.311 W (cr3-radar.md §4.2).
Cross-check: TIDA-010967 (BOM-opt, 1.8 V LDO from 3.3 V) quotes 300 mA peak at 5 V = 1.50 W at its USB input (C, TIDUFE0A Table 2-1).

## 2. Unlimited TI feed against the v0.9 bounds

v0.9 proves the line cap with a **schedule-independent, hardware-only** bound: REST max + radar peak ≤ set point.

| Check | A121 (v0.9) | TI typ | TI max | Limit |
|---|---|---|---|---|
| REST max + radar peak | 1.166 W | 2.107 W | 4.079 W | ≤ 1.232 W |
| LMR38020 output current at full coincident draw (VBUCK min) | 1.146 A | 1.423 A | 2.005 A | ≤ 2.0 A rated |
| Bulk decay power in the AC-fail model (η 0.80) | 4.857 W | 6.034 W | 8.499 W | v0.9 used 4.857 W |
| Radar exposure, normal / ACS stuck (peak × window) | 7.18 / 19.90 mJ | 28.9 / 80.1 mJ | 74.5 / 206.3 mJ | v0.9 values |

A schedule-dependent bound would fit (window energy below), but it rests on TI firmware and the chirp config, not hardware. A stuck or mis-configured chirp loop draws the full active power continuously.

Schedule-dependent 200 ms window energy (one frame per window at ≤ 5 Hz):

| Burst | RF-on | RF energy at VBUCK (typ) | + processing 10 ms [E] | Window average | vs 0.311 W |
|---|---|---|---|---|---|
| 8 chirps | 0.32 ms | 0.40 mJ | 1.81 mJ | 9.1 mW | ok |
| 16 chirps | 0.64 ms | 0.80 mJ | 2.21 mJ | 11.1 mW | ok |
| 32 chirps | 1.28 ms | 1.60 mJ | 3.01 mJ | 15.1 mW | ok |
| 64 chirps | 2.56 ms | 3.20 mJ | 4.62 mJ | 23.1 mW | ok |
| 128 chirps | 5.12 ms | 6.41 mJ | 7.82 mJ | 39.1 mW | ok |

## 3. Limited feed at 88 mA (keeps every v0.9 power bound) + local reservoir

Limiter 88 mA (same 0.311 W envelope as the A121 island, so §4.2–§4.5 hold unchanged).
Reservoir after the limiter swings 3.30 V → 2.90 V (TPS628502 VIN min 2.7 V). Usable ½C(V1²−V2²) per µF: 1.250 µJ. Derating ×0.64.

| Burst | RF-on | Cap supplies (typ) | C min typ | Cap supplies (max peak) | C min max | Nominal to fit max (derated) | Recharge of the max-peak energy at 88 mA |
|---|---|---|---|---|---|---|---|
| 8 chirps | 0.32 ms | 0.31 mJ | 244 µF | 0.94 mJ | 749 µF | 1170 µF | 6.0 ms |
| 16 chirps | 0.64 ms | 0.61 mJ | 488 µF | 1.87 mJ | 1498 µF | 2341 µF | 11.9 ms |
| 32 chirps | 1.28 ms | 1.22 mJ | 976 µF | 3.74 mJ | 2996 µF | 4681 µF | 23.8 ms |
| 64 chirps | 2.56 ms | 2.44 mJ | 1953 µF | 7.49 mJ | 5992 µF | 9363 µF | 47.6 ms |
| 128 chirps | 5.12 ms | 4.88 mJ | 3905 µF | 14.98 mJ | 11985 µF | 18726 µF | 95.3 ms |

Recharge assumes processing (0.141 W at VBUCK) runs during the recharge; frames ≥ 250 ms apart recharge fully.
With a 680 µF (nominal) reservoir: ≤ 4 chirps per burst at the max peak, ≤ 14 at typ. A longer burst sags the reservoir to the buck UVLO and resets the radar; it cannot load the line.
More chirps per frame: split them into bursts of ≤ 14 chirps with burst periodicity ≥ 3 ms (frameCfg burst period) so the reservoir recharges between bursts [E; Doppler across bursts to be checked in the SDK chain].
Reservoir first charge at enable: 25.5 ms at 88 mA (inside the 1.24 s hold-off sequence; the TI must not start until it is full: NRESET from a supervisor on the reservoir or the buck PG).

## 4. Average power (presence modes)

| Schedule | Chip avg | + flash standby | Tab (chip + flash) | At VBUCK (buck η LL 0.75 + static) | Limit | A121 v0.9 |
|---|---|---|---|---|---|---|
| TI DS Table 7-13: major motion, 1 Hz, 1TX1RX, 10 chirps (C, 3.3 V power-opt) | 1.20 mW | 0.018 mW | 1.22 mW | 1.73 mW | tab 10 mW / dark 366 mW | 17.18 mW (tab 8.57) |
| DARK-equivalent: 4 Hz, 16 chirps 3RX, 8 ms processing (major + minor motion, one config) [E] | 7.27 mW | 0.018 mW | 7.29 mW | 9.82 mW | tab 10 mW / dark 366 mW | 17.18 mW (tab 8.57) |
| DARK heavy: 4 Hz, 32 chirps 3RX, 15 ms processing (minor motion with longer accumulation) [E] | 13.35 mW | 0.018 mW | 13.37 mW | 17.93 mW | tab 10 mW / dark 366 mW | 17.18 mW (tab 8.57) |
| AWAKE: 1 Hz, 16 chirps 3RX, 8 ms processing [E] | 2.18 mW | 0.018 mW | 2.19 mW | 3.03 mW | awake 5.2 mW | 2.96 mW |

Cross-check: TIDA-010967 system 3.0–10.0 mW average with the PresenceDetect config at 4 Hz, 3RX, minorStateCfg (C, TIDUFE0A Table 1-1 and §2.x cfg). The DARK-equivalent rows sit inside it.
Tab heat: the whole TI chip is on the tab (no off-tab companion to move), so tab power = chip + flash. The 10 mW cap holds for the DARK-equivalent schedule; the heavy schedule and TI's own 10 mW upper figure leave no margin.

## 5. Aperture: beam cone vs the chin pocket (inside height 14.46 mm)

| Beam (full angle, E-plane) | Cone height at d1 7.90 mm | Fits 14.46 mm? | Largest d1 that fits |
|---|---|---|---|
| A121 HPBW 53° typ (C) | 7.9 mm | yes | 14.50 mm |
| A121 64° max (C) | 9.9 mm | yes | 11.57 mm |
| AoP 80° [E] | 13.3 mm | yes | 8.62 mm |
| AoP 100° [E] | 18.8 mm | clips | 6.07 mm |
| TI FoV ±70° = 140° (C, TIDA-010967) | 43.4 mm | clips | 2.63 mm |

The AoP's per-element pattern is only in SWRS323B Fig. 7-9/7-10 (plots, not extracted). TI sells it for a ±70° field of view, so the W1F pocket clips it unless d1 drops to ≈ 2.5–3 mm (λ0/2 at 60 GHz is 2.50 mm), i.e. the tab rises ≈ 5 mm toward the window or the pocket grows.

## 6. Island cost delta (parts only), TI vs the A121 island

| Part | qty 1 | qty 10 | qty 100 | Source |
|---|---|---|---|---|
| − A121-001-T&R | −15.66 | −11.66 | −9.70 | C Mouser (cr3 §5) |
| − STM32L431CBU6 | −6.37 | −5.16 | −4.21 | C (cr3 §5) |
| − TLV75518P LDO | −0.45 | −0.35 | −0.29 | C 0.29@100 (cr3 §5); 1/10 E |
| − 24 MHz crystal (Y110) | −0.55 | −0.45 | −0.38 | C 0.381@100; 1/10 E |
| + IWRL6432BRQGAMYR (AoP) | +20.44 | +20.44 | +18.53 | C Digi-Key 2026-12-12 (fa07e48); qty 10 = qty 1 price [E] |
| + QSPI flash 16 Mbit 1.8 V (MX25U1633F class, SPRACH9 list) | +0.60 | +0.50 | +0.40 | E |
| + 40 MHz crystal 2016 | +0.55 | +0.45 | +0.35 | E |
| + TPS628502 1.8 V buck + 0.47 µH inductor | +1.30 | +1.05 | +0.85 | E |
| + 88 mA current limiter (TPS2553-class / TPS22948) + set resistor | +0.80 | +0.65 | +0.50 | E |
| + 680 µF 6.3 V polymer reservoir (main board) | +1.10 | +0.90 | +0.70 | E |
| + Extra decoupling (3 × 10 µF + 2.2 µF + 4.7 µF, 0402/0603) | +0.30 | +0.25 | +0.15 | E |
| + 1.8 V supervisor for NRESET (TPS3839-class) | +0.40 | +0.30 | +0.25 | E |
| Extended-part fees: +4 unique parts × $3/order [E] | +6.00 | +1.20 | +0.12 | E (qty 1 = 2-board minimum) |
| **TI − A121 island** | **+8.46** | **+8.12** | **+7.27** | |
| CR-3 v0.9 delta vs a171309 (C, cr3-radar.md §5) | +27.61 | +6.21 | +6.35 | frozen estimator |
| **CR-3 delta if TI** | **+36.07** | **+14.33** | **+13.62** | E |

Unchanged in both: TCA9803, LVC1T45, TPS3808, LVC1G11, LVC1G74, absorber, MISC30 passives (TI needs more, counted above).
Note: the brief's '+$6.21 at qty 100' is the qty-10 figure; v0.9's qty-100 delta is +$6.35.
