# H-VA-FAULT simplification study numbers (va_simplify.py), STUDY ONLY

Calculations, not measurements. Reuses va_fault_plan.py rev 8 models unchanged (400 steps/cycle, Python 3.12.16). RILIM 64.9 k, I_OS max 459 mA. Rev 8 trip 562 / 623 mA (min / max), τ 28.7–31.7 ms.

## A1. Trip window per tolerance option (trip max held at the rev 8 value)

| Option | trip max / trip min | trip min at trip max 623 mA |
|---|---|---|
| T0 rev 8 (TLV4041R5 0.5 V ±2 %, WSLP 1 % + TCR, INA186 1 %) | 1.1078 | 562 mA |
| T1 REF3125-referenced comparator at the amplifier output (no divider; ref 0.2 % + divider 0.2 % + comparator V_OS 2.5 mV at 1.2 V) | 1.0731 | 580 mA |
| T2 = T1 + 0.5 % / 50 ppm shunt (R96 ±0.83 %) | 1.0587 | 588 mA |

Check: T0 model ratio 1.1078 vs rev 8 window 1.1079.

## A2. Worst legal normal filtered peak versus the filter τ (at τ min = nominal × 0.95 × 0.999)

| τ nominal | N1 | N2 | N3 | N4 | N5 | worst legal (N) | S1 sens. | S2 stress | headroom T0 / T1 / T2 at trip max 623 | trip max needed for +15 % (T0 / T1 / T2) |
|---|---|---|---|---|---|---|---|---|---|---|
| 30.2 ms | 463.8 | 499.5 | 526.6 | 496.6 | 485.2 | **526.6** | 552.5 | 519.4 | +6.8 % / +10.2 % / +11.7 % | 671 / 650 / 641 mA |
| 50.0 ms | 431.8 | 456.1 | 474.1 | 458.5 | 455.0 | **474.1** | 490.7 | 468.9 | +18.6 % / +22.4 % / +24.1 % | 604 / 585 / 577 mA |
| 75.0 ms | 415.0 | 432.1 | 447.7 | 442.4 | 443.6 | **447.7** | 458.2 | 441.3 | +25.6 % / +29.6 % / +31.4 % | 570 / 552 / 545 mA |
| 100.0 ms | 406.8 | 420.1 | 434.6 | 433.7 | 436.2 | **436.2** | 443.4 | 427.5 | +28.9 % / +33.1 % / +34.9 % | 556 / 538 / 531 mA |
| 150.0 ms | 399.2 | 408.3 | 421.2 | 424.5 | 427.4 | **427.4** | 428.3 | 414.2 | +31.5 % / +35.8 % / +37.6 % | 544 / 527 / 520 mA |
| 200.0 ms | 395.7 | 402.6 | 414.5 | 419.9 | 422.6 | **422.6** | 420.8 | 407.7 | +33.0 % / +37.3 % / +39.2 % | 538 / 521 / 514 mA |
| 300.0 ms | 392.3 | 397.0 | 407.9 | 415.2 | 417.3 | **417.3** | 413.5 | 401.4 | +34.7 % / +39.1 % / +41.0 % | 532 / 515 / 508 mA |

## A2b. Worst legal normal filtered peak with the U90 enable inrush kept out of every TX block (τ nominal 30.2 ms)

The rev 8 legal set (A2) puts the 3 ms I_OS max inrush on a 21 dBm block start (conservative: FW-TX1 forbids it for S31-initiated enables, but a hardware AC-return enable can land anywhere). Here the inrush start d is swept 1 ms steps over the 200 ms period, keeping ≥ 1 ms from any block; N1 (no inrush) is the floor.

| Case | worst peak, inrush separated | at d | headroom T0 / T1 / T2 at trip max 623 |
|---|---|---|---|
| N2 | 494.5 mA | 12 ms | +13.7% / +17.4% / +19.0% |
| N3 | 531.9 mA | 12 ms | +5.7% / +9.1% / +10.6% |
| N4 | 503.6 mA | 16 ms | +11.6% / +15.2% / +16.8% |
| N5 | 509.7 mA | 56 ms | +10.3% / +13.9% / +15.4% |

Worst legal with the inrush separated: **531.9 mA** at τ min; +15 % needs trip min ≥ 612 mA, i.e. trip max ≥ 678 / 656 / 648 mA (T0 / T1 / T2).

## A3. Single fault with an S1 latch (never clears; T_off = ∞), 24 corners × 2 onset phases, VA from 1 s

10848 runs.

| Design | Worst VA from 1 s (shape) | near / extremal | hard | slow | pulsed | ≤ 5.1? |
|---|---|---|---|---|---|---|
| D0 rev 8 window, τ 30.2 ms (latched) | **5.081** (extremal 0.999 TX+RAD) | 5.081 | 3.939 | 4.882 | 4.596 | yes |
| D1 T0, τ 100 ms, trip max 623 | **5.860** (extremal 0.999 TX+RAD) | 5.860 | 4.685 | 5.019 | 4.764 | **NO** |
| D2 T0, τ 150 ms, trip max 623 | **6.495** (extremal 0.999 TX+RAD) | 6.495 | 5.342 | 5.246 | 5.293 | **NO** |
| D3 T1, τ 100 ms, trip max 600 | **5.707** (extremal 0.999 TX+RAD) | 5.707 | 4.504 | 4.831 | 4.609 | **NO** |
| D4 T0, τ 100 ms, trip max 580 | **5.582** (extremal 0.9999 TX+RAD) | 5.582 | 4.365 | 4.661 | 4.478 | **NO** |
| D5 T0, τ 75 ms, trip max 623 | **5.586** (extremal 0.999 TX+RAD) | 5.586 | 4.393 | 4.908 | 4.744 | **NO** |
| D6 T2, τ 30.2 ms, trip max 641 (+15 % with T2) | **5.202** (extremal 0.9999 TX+RAD) | 5.202 | 3.959 | 5.005 | 4.725 | **NO** |
| D7 T0, τ 30.2 ms, trip max 671 (+15 % with T0) | **5.394** (extremal 0.999 TX+RAD) | 5.394 | 4.042 | 5.208 | 4.938 | **NO** |

## A4. First second with the fault from the event (S1 latch, power-up force ignored)

| Design | hard | extremal | ≤ 17? |
|---|---|---|---|
| D0 rev 8 window, τ 30.2 ms (latched) | 16.67 | 16.65 | yes |
| D1 T0, τ 100 ms, trip max 623 | 16.98 | 16.97 | yes |
| D2 T0, τ 150 ms, trip max 623 | 17.19 | 17.26 | **NO** |
| D3 T1, τ 100 ms, trip max 600 | 16.94 | 17.08 | **NO** |
| D4 T0, τ 100 ms, trip max 580 | 16.91 | 17.03 | **NO** |
| D5 T0, τ 75 ms, trip max 623 | 16.88 | 16.87 | yes |
| D6 T2, τ 30.2 ms, trip max 641 (+15 % with T2) | 16.68 | 16.67 | yes |
| D7 T0, τ 30.2 ms, trip max 671 (+15 % with T0) | 16.70 | 16.69 | yes |

## B. State D under S3 (no island load until t_en + b; b = — means no island in the run)

Stage A 17085 runs at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (e 0–8 ms step 0.5 ms, burst τ 0–198 ms step 3 ms); stage B 5400 runs (fine step around each worst point × 24 corners).

| TX cap | Island POR b after EN | Throttle ceiling | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|---|
| none (21 dBm) | — | P_CAP | 3.23847 | +11.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| none (21 dBm) | 0.02 s | P_CAP | 3.24353 | +6.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 8.00 ms, τ 194.25 ms |
| none (21 dBm) | 0.10 s | P_CAP | 3.24285 | +7.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| none (21 dBm) | 0.30 s | P_CAP | 3.23847 | +11.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| none (21 dBm) | 0.60 s | P_CAP | 3.23847 | +11.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| none (21 dBm) | 1.10 s | P_CAP | 3.23847 | +11.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| 17 dBm window | — | P_CAP | 3.20419 | +45.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.75 ms, τ 193.50 ms |
| 17 dBm window | 0.02 s | P_CAP | 3.20846 | +41.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.00 ms, τ 54.00 ms |
| 17 dBm window | 0.10 s | P_CAP | 3.20860 | +41.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.75 ms, τ 193.50 ms |
| 17 dBm window | 0.30 s | P_CAP | 3.20824 | +41.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.00 ms, τ 135.00 ms |
| 17 dBm window | 0.60 s | P_CAP | 3.20827 | +41.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.75 ms, τ 33.00 ms |
| 17 dBm window | 1.10 s | P_CAP | 3.20825 | +41.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.00 ms, τ 135.00 ms |
| none (21 dBm) | — | P_CAP -10 mW | 3.21981 | +30.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| none (21 dBm) | — | P_CAP -20 mW | 3.20119 | +48.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |
| none (21 dBm) | — | P_CAP -30 mW | 3.18261 | +67.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.25 ms, τ 197.25 ms |

## C. Cost and parts delta per option (frozen estimator bom_totals.py variant e, live bom-v0.csv)

Estimates: the rev 8 NEW list and quantities edited per option (scripted below); new rows are 'est' prices. Parts = placed non-MISC parts added versus the baseline BOM.

| Option | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | Δ vs rev 8 (qty 1 / 100) | unique ext. parts | added SMT joints | added parts |
|---|---|---|---|---|---|---|---|---|
| Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95) | +62.69 | +31.34 | +12.60 | +6.95 | +0.00 / +0.00 | 90 → 105 | 191 | 26 |
| S0 rev 8 + sketched fixes (+1 1G08 for the SUPPLY_SEEN clear gate) | +62.82 | +31.41 | +12.66 | +7.00 | +0.13 / +0.05 | 90 → 105 | 196 | 27 |
| S1 hardware-only latch (DU1 kept) | +45.46 | +22.73 | +9.01 | +4.86 | -17.23 / -2.09 | 90 → 101 | 130 | 18 |
| S2a no store-driven backlight below V_RES (hardware gate) | +62.97 | +31.48 | +12.73 | +7.03 | +0.28 / +0.09 | 90 → 105 | 205 | 27 |
| S2b store never carries the backlight (no comparator) | +61.81 | +30.91 | +12.20 | +6.62 | -0.88 / -0.33 | 90 → 105 | 183 | 25 |
| S3 radar off until the enable is confirmed (firmware only) | +62.69 | +31.34 | +12.60 | +6.95 | +0.00 / +0.00 | 90 → 105 | 191 | 26 |
| S1 + S2a (+ S3) | +34.66 | +17.33 | +7.28 | +4.13 | -28.03 / -2.82 | 90 → 98 | 113 | 15 |
| S1 + S2b (+ S3) | +33.51 | +16.75 | +6.75 | +3.71 | -29.18 / -3.24 | 90 → 98 | 91 | 13 |
| S1 with the T2 window | +40.51 | +20.26 | +7.82 | +4.13 | -22.18 / -2.82 | 90 → 100 | 134 | 18 |
| S1 + S2a (+ S3) with the T2 window | +29.71 | +14.86 | +6.09 | +3.39 | -32.98 / -3.55 | 90 → 97 | 117 | 15 |

## Keys

- SIM-PK-30: 526.6
- SIM-PK-50: 474.1
- SIM-PK-75: 447.7
- SIM-PK-100: 436.2
- SIM-PK-150: 427.4
- SIM-PK-200: 422.6
- SIM-PK-300: 417.3
- SIM-PK-SEP-30: 531.9
- SIM-VA1S-D0: 5.081
- SIM-VA1S-D1: 5.860
- SIM-VA1S-D2: 6.495
- SIM-VA1S-D3: 5.707
- SIM-VA1S-D4: 5.582
- SIM-VA1S-D5: 5.586
- SIM-VA1S-D6: 5.202
- SIM-VA1S-D7: 5.394
- SIM-FS-D0: 16.67
- SIM-FS-D1: 16.98
- SIM-FS-D2: 17.26
- SIM-FS-D3: 17.08
- SIM-FS-D4: 17.03
- SIM-FS-D5: 16.88
- SIM-FS-D6: 16.68
- SIM-FS-D7: 16.70
- SIM-D-NOCAP-none-0: 3.23847
- SIM-D-NOCAP-20-0: 3.24353
- SIM-D-NOCAP-100-0: 3.24285
- SIM-D-NOCAP-300-0: 3.23847
- SIM-D-NOCAP-600-0: 3.23847
- SIM-D-NOCAP-1100-0: 3.23847
- SIM-D-CAP-none-0: 3.20419
- SIM-D-CAP-20-0: 3.20846
- SIM-D-CAP-100-0: 3.20860
- SIM-D-CAP-300-0: 3.20824
- SIM-D-CAP-600-0: 3.20827
- SIM-D-CAP-1100-0: 3.20825
- SIM-D-NOCAP-none--10: 3.21981
- SIM-D-NOCAP-none--20: 3.20119
- SIM-D-NOCAP-none--30: 3.18261
- SIM-COST-Rev_8: +62.69 / +31.34 / +12.60 / +6.95
- SIM-COST-S0_rev_8_+_sketched_fixes: +62.82 / +31.41 / +12.66 / +7.00
- SIM-COST-S1_hardware-only_latch: +45.46 / +22.73 / +9.01 / +4.86
- SIM-COST-S2a_no_store-driven_backlight_below_V_RES: +62.97 / +31.48 / +12.73 / +7.03
- SIM-COST-S2b_store_never_carries_the_backlight: +61.81 / +30.91 / +12.20 / +6.62
- SIM-COST-S3_radar_off_until_the_enable_is_confirmed: +62.69 / +31.34 / +12.60 / +6.95
- SIM-COST-S1_+_S2a: +29.71 / +14.86 / +6.09 / +3.39
- SIM-COST-S1_+_S2b: +33.51 / +16.75 / +6.75 / +3.71
- SIM-COST-S1_with_the_T2_window: +40.51 / +20.26 / +7.82 / +4.13
