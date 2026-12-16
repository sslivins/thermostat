## Stage loads (rail W; no software shedding credit; LED on VBUCK)

- Full (ride-through, flash, persist): CPU 0.198 + sensors 0.033 + TPSI 0.082 + logic 0.01 + panel logic 0.247 + RGB 0.08 + TX 1.369 = **2.019 W**
- HA attempt (best effort): base 1.044 W for 1.0 s + TX increment 0.975 W for 0.15 s
- R_path = cell ESR 0.15 + Q_CELL 0.1 = 0.25 ohm; eta 0.85; C_w 8.98 F, C_low 8.2 F

## Guaranteed sequence from the ready floor (V0 = 2.2725 V)

| C | Stage | Rail W | t s | OCV end V | min V_t V | I_cell pk A | Eq. 4 V_t needed (no ripple / 1 MHz ripple credit) | Eq. 4 margin (no ripple) |
|---|---|---|---|---|---|---|---|---|
| 8.98 F | ride-through 1.2 s | 2.019 | 1.2 | 2.1028 | 1.767 | 1.34 | 1.454 / 1.317 | +0.313 V |
| 8.98 F | flash 0.6 s | 2.019 | 0.6 | 2.0099 | 1.650 | 1.44 | 1.454 / 1.317 | +0.196 V |
| 8.98 F | persist 0.3 s | 2.019 | 0.3 | 1.9609 | 1.587 | 1.50 | 1.454 / 1.317 | +0.133 V |
| 8.98 F | **after persist** | | | **1.9609** | | | | true reserve **37.2 %** of usable at V0 (>= 25 % required); V_REQ(V0) = 1.8942 V |
| 8.2 F | ride-through 1.2 s | 2.019 | 1.2 | 2.0856 | 1.746 | 1.36 | 1.454 / 1.317 | +0.292 V |
| 8.2 F | flash 0.6 s | 2.019 | 0.6 | 1.9822 | 1.615 | 1.47 | 1.454 / 1.317 | +0.161 V |
| 8.2 F | persist 0.3 s | 2.019 | 0.3 | 1.9272 | 1.542 | 1.54 | 1.454 / 1.317 | +0.089 V |
| 8.2 F | **after persist** | | | **1.9272** | | | | true reserve **31.0 %** of usable at V0 (>= 25 % required); V_REQ(V0) = 1.8942 V |

## HA attempt after persist (best effort; stop rule applies)

- V0_hi = 2.3210 V; V_REQ(V0_hi) = 1.9088 V; dV_lb (90 ms at full load, C_low, recomputed with R_path) = 16.9 mV
- **V_STOP = 1.9457 V**; earliest stop OCV (best mean = OCV - I_base R - 10 % TX inc R - 0.020) = **2.1595 V**
- OCV after persist 1.9609 V; after a full HA attempt 1.8678 V. Attempt **is cut by** the earliest stop.
- True reserve after the full HA attempt (if not stopped): 20.3 %; the stop keeps it >= 25 % in all cases.

- Starting OCV at which the HA attempt completes before the earliest stop (C_w): **2.550 V** (charger maximum 2.55 V; nominal VCHG 2.50 V)

## Ready floor and B4 budget

- Lowest starting OCV for which ride + flash + persist leave >= 25 % (C_w): **2.2034 V** (ready floor 2.2725 V)
- Largest flash + persist time at 2.019 W that keeps >= 25 % and Eq. 4 (no ripple credit): **1.289 s** (allocated 0.9 s); B4 rail energy limit = **2.602 J** (Gate 1 B4: 1.23 J)
- Smallest effective C for the persist guarantee: **7.58 F** (C_w 8.98 F)

## No RING_VALID (V0_hi = 2.55 V): nothing guaranteed; admission only

- V_STOP with V0_hi 2.55 V = 2.0164 V; every step after flash completion is admitted against it.

## Sensitivity: TX capped at 18 dBm (firmware setting, not credited)

- Full load 1.739 W: OCV after persist 2.0167 V, reserve 47.8 %
