# BT1 charging from reset: re-check of lowline_dyn.py and rework.py boot state E (round 8, calculated)

HOLDCHG (U2 BT1 recharge, buffer.py) 0.176 W; rework BOOT_BASE 1.044 W; 21 dBm burst rail 1.369 W; RX 0.394 W; radar DARK bound 17.18 mW (sensitivity; the companion is held off at boot by FW-RADAR-BOOT-QUIET, so the radar column is conservative).

## 1. lowline_dyn.py start-up at 17.5 VAC (5 ohm source, C -20 %, R_S +5 %, eta 0.80, 50/60 Hz)

| Boot load | Rail W | V_bus min 330 uF | V_bus min 560 uF | margin to V_LL band top 19.05 V (330 uF) | margin to PF max 13.91 V (330 uF) |
|---|---|---|---|---|---|
| reset defaults, BT1 inhibited (lowline_dyn as written) | 1.044 | 18.36 V | 18.77 V | -0.69 V | +4.45 V |
| BT1 charging from reset (+HOLDCHG) | 1.220 | 17.71 V | 18.18 V | -1.34 V | +3.80 V |
| BT1 charging + radar DARK bound | 1.237 | 17.65 V | 18.13 V | -1.40 V | +3.74 V |

## 2. rework.py boot state E, terminal VA, sliding 200 ms true RMS from 1 s (same corners as rework section 1)

| Case | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst terminal VA | Worst EMF VA | vs 3.25 VA (contract, from 1 s) | vs legacy 3.0 VA |
|---|---|---|---|---|---|---|---|---|---|---|
| E: boot/prejoin, BT1 inhibited (rework as written) | 2.252 | 2.395 | 2.473 | 2.523 | 2.599 | 2.662 | **2.662** | 2.663 | +0.588 | +0.338 |
| E2: E + BT1 charging (now the reset default) | 2.585 | 2.735 | 2.817 | 2.871 | 2.953 | 3.022 | **3.022** | 3.025 | +0.228 | -0.022 |
| E2 + radar DARK bound | 2.617 | 2.768 | 2.850 | 2.904 | 2.988 | 3.058 | **3.058** | 3.060 | +0.192 | -0.058 |

Lowest bus in E2 at 17.5 VAC (4.0 ohm, fuse 0): 16.22 V.
