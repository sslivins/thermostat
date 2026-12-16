# Line-draw cap, UI energy buffer and screen sleep (issue #6, electronics) v0.6

**v0.6d note (CR-3, contract v0.9; issue #8, approved #8 7678378510).** The PIR is removed (no footprint, no fallback). Presence and approach wake come from the Acconeer A121 radar with an STM32L431 companion on a 1.8 V island fed from **VBUCK** (sensed side of R90), **not from the UI store or the hold-up cell**. Island load: **DARK 17.18 mW, AWAKE 2.96 mW**, peak 88 mA / 0.311 W; line VA per screen state with FW-RADAR-VA (cr3_radar.out.md §2; the REST + peak ≤ 1.232 W argument is withdrawn); dark charge headroom 366 → 349 mW (docs/cr3-radar.md §4, cr3_radar.out.md). The radar is off in L5 sessions (CH13 ≤ V_RL 1.16 V), on AC fail and for the first second. PIR text below is history. `hardware/power/buffer.py` keeps its 6 µA PIR term so the v0.2 outputs and their importers stay reproducible; the radar load is budgeted in cr3_radar.py.

**v0.6c note (delta round 7).** parts-selection v0.9e §23.2: DU5 has a
third, late-ready case. If VBR_OK first reads valid in (110, 150] ms, the
radio-release timer releases radio at 110 ms (cap 150 ms) regardless of
readiness and BL_EN waits for a fresh valid sample (≤ 20 ms old).

**v0.6b note (delta round 6).** parts-selection v0.9d §22: DU5 counts a
VBR_OK value only from a valid 165 sample ≤ 20 ms old (stale, missing or
invalid = not ready for BL_EN); the 150 ms timeout releases urgent radio
by a timer independent of the 165 read, so the deferral is ≤ 110 ms
normally and ≤ 150 ms on timeout (lead-approved extension).

**v0.6a note (delta round 5).** parts-selection v0.9c §21 supersedes the
notes below where they conflict. Hold-up states are now **HU1–HU14**
(HU13 cross-check deadline, HU14 HA cause and automatic recovery).
**FW-L5-WAKE (DU5) uses VBR_OK**, the U95 output copied through 1 kΩ to
74HC165 byte 1 bit 6 (1 at V_BR ≥ 3.22 V rising, 0 below 3.17 V): BL_EN
and radio start at the first 10 ms poll ≥ 100 ms after branch enable that
reads VBR_OK = 1 (service ≤ 110 ms); a 150 ms timeout releases radio under
DU3, holds BL_EN and reports UI_BR_NOT_READY. The DU3 legal set (1 × 5,
2 × 5, 1 × 6, 6 + 4, 4 + 6 ms) is the one traffic rule; 2 × 6 ms is
stress-only. DU9 applies for the rest of the session.

**v0.6 note (delta round 4).** **parts-selection v0.9b §20 supersedes the
v0.5 and v0.4 notes below where they conflict.** The degraded-UI rules are
stated once as **DU1–DU10** (contract §11b) and the hold-up states as
**HU1–HU12** (contract §11c). New: FW-L5-WAKE (BL_EN and all radio only at
V_BR ≥ 3.00 V and ≥ 100 ms after branch enable); RX, scan and beacon listen
count as blocks; re-arm EN gap ≤ 1 ms; zero-store pass = no shed and
V_BR ≥ 2.70 V (worst legal V_BR 2.808 V; the 3.16 V figure is withdrawn);
no new call admitted in a degraded session; admission dwell ≥ 400 ms
(open cell τ 75 ms, reads ≤ 1.04 V). Design point A to degraded entry:
≥ 310 s at 1.30 W, ≥ 258 s at 1.232 W.

**v0.5 note (delta round 3).** **parts-selection v0.9 §19** supersedes the
v0.4 note below where they conflict: cell ready **2.420 V / off 2.338 V**
(admission samples with CHG_INH asserted ≥ 400 ms, v0.6 HU3); in a degraded session
**UI_CHG_INH** (U100 into BQ25173 /CE) holds the UI-store charger off and
**FW-L5-RADIO** limits radio activity (blocks ≤ 5 ms or one PPDU ≤ 6 ms, H-L5c; gap ≥ 50 ms, no
continuous RX); **C_VBR ≥ 470 µF** (1000 µF design) on V_BR; design point A
is measured to degraded entry (≥ 310 s at 1.30 W, ≥ 258 s at 1.232 W). The
0.68 W charger/boost overlap figure is an **estimate** [E], not a bound;
the static separation is 64 mV (U95 3.17 V vs boost ≤ 3.106 V), and the
worst overlap and transitions are carried to #6-3 / #6-6.

**v0.4 note (delta round 2).** **parts-selection v0.8 §18 supersedes this
document wherever they conflict; §18.1 is the single operative
baseline.** In particular:
- cap ≤ 3.25 VA from 1 s; first second ≤ 16 VA (≤ 17 VA with an in-scope
  fault); in-scope single fault ≤ 5.1 VA;
- set point 1.30 W, only contingency 1.232 W (design point A **≥ 258 s**
  to degraded entry at 1.232 W, ≥ 310 s at 1.30 W);
- V_LL 16.5 V; CHG_INH 17.0 / 17.4 V; cell ready 2.425 V / off 2.335 V (rev 3: 2.420 / 2.338 V);
  BT1 ≥ 7.8 F;
- **L5 (ruled (a) + (d), §18.7): degraded session = screen awake and
  V_STORE ≤ V_RES 1.06 V; backlight fixed at 45 cd/m²; no blanking on
  urgent TX; alerts and HA reports are never deferred.** CHG_INH held
  for the session; urgent-TX caps Wi-Fi 17 (HT20, no 11b) / 802.15.4 17 /
  BLE 16 dBm; the store keeps a **≥ 0.779 J reserve** above the 1.02 V
  cut-off (a firmware floor; BUF_LOW is unchanged), so the boost bridges a
  shed until the ≤ 20 µs re-arm. The "non-urgent TX deferred" text below
  is withdrawn;
- charger/boost overlap 0.68 W is an estimate [E], not a bound (see v0.5 note);
- the LMR38020 + L1 row of the heat table below moves to the **front
  under the panel, x +13 … +28, y +35 … +43** (§18.9).

Status: **proposed** by hw-electronics for review. v0.2 is **folded into
`hw/g2a-parts`** (Gate 2a, option E baseline), so #3 and #6 are one
revision-matched package. It applies the lead's rulings in #3 comment
7636665849 and #6 comment 7636666456, the mechanical slot (#6 7636734101),
and follow-ups (a)–(h). Nothing here has been built or measured. Every
number is a **calculation** from `hardware/power/buffer.py` (output
`buffer.out.md`, N = 500 steps per mains cycle) or
`hardware/power/foldin.py` (output `foldin.out.md`, N = 400), or a
datasheet limit. [B] = bounded by a datasheet limit or a set point;
[E] = estimate; [unverified] = not checked against a primary source.

### v0.3 changes (read first): combined-review rework

v0.3 answers reviewer #6 7637921155 (#6-1…#6-7) with the lead rulings in
#3 7637938767. The detail is in **parts-selection v0.7 §17**, which
supersedes this document wherever they conflict; models in
`hardware/power/rework.py` (outputs `rework.out.md`, `rework_f0315.out.md`,
`rework_p130.out.md`). Calculations only.

| Finding | v0.3 result | Where |
|---|---|---|
| #6-1 cap from 1 s | Measured as **true RMS VA at the terminals over sliding 200 ms windows**. 3.0 VA is **not attainable** with 5 % TX and continuous RX at 33 VAC (BRX floor 3.026 VA at any set point). Attainable **3.09 VA** (1.232 W) or **3.22 VA** (1.30 W). Lead decision L1–L3. | ps §17.1–17.2 |
| #6-2 single fault | Two independent limiters (loop / TPS2553); fault table; ~~5.003 VA ≤ 5.1~~ **superseded (CR-3 apply r3): 5.714 VA with continuous RX, exceeds 5.1; contract H-VA-FAULT** | ps §17.2 |
| #6-3 isolation | **Q90 + Q90B back-to-back** (both directions blocked when off); path-by-path trace; one reset/WDT/UI table: **BL_EN_out = BL_EN ∧ WDO** (§2.3 item 1 stands; the WDO term is restored, v7.8 B4 corrected) | ps §17.8 |
| #6-4 Q-B4 | Fixed point solved. With V_LL 18.0 the floor **fails** while the cell recharges. Attainable **≥ 71 cd/m² [E]** with **V_LL 16.5 V** and non-urgent TX deferred in degraded mode (bursts latch the shed). Recovery from 0 V ≤ 19.8 min | ps §17.5 |
| #6-5 cell ready | State machine (NOT_READY/READY, validity, 3-sample entry); CHG_INH override on the state, not the raw value; no chatter (32.5 mV < 90 mV) | ps §17.9 |
| #6-6 design point A, thermal | At EOL with tolerances A is **−8 J (282 s)** at 1.232 W; **+9 J / +4 J** at 1.30 W (η 0.85 / 0.80). BQ25173 at an empty store: 0.58 W, T_J ≤ 99 °C at 55 °C local. P-BUF1 runs the full 310 s | ps §17.10 |
| #6-7 cost | E all-in **$574.16 at qty 2** (was $566.62). Q-B9 with Stefan | ps §17.14 |
| Slot | **19.5 mm** (lead); Eaton tolerance unverified → boss option 2 | interface-contract §2, §7 |

### v0.2 changes

| Ruling / item | v0.2 result | Where |
|---|---|---|
| Line frequency (#3 ruling 5) | **60 Hz only; 50 Hz is unsupported.** All v0.2 numbers are at 60 Hz. Gate 2a scripts that took the worst of 50/60 Hz are left as they are (conservative). | §3.1 |
| Q-B2 cap definition (#3 ruling 3) | Cap = **3.0 VA steady in every state from 1 s after power-up, no rms window.** Modelled worst from 1 s, cold start: **2.92 VA** (33 VAC). Single fault: **4.90 VA** (≤ 5.1). The set point now keeps a **5 % TX airtime reserve**; sustained TX above 5 % in any ≥ 200 ms window is a firmware limit. | §3.3 |
| Q-B4 L_min at 17.5 VAC, buffer empty (#3 ruling 2) | **Carried, with conditions.** +0.177 W (5.0 Ω source) / +0.137 W (5.7 Ω) with the hold-up recharge inhibited. **Gap of −0.04 W** while the hold-up cell is below "ready" and recharging at 5.7 Ω (or at 5.0 Ω with TX at the 5 % limit). | §7 |
| V_LL band | Computed from the datasheets: **17.82–18.13 V** (was a ±5.8 % allocation, 16.95–19.05 V). Foldback zero V_FB0 = 1.02 × V_LL. | §7 |
| PTC1 (#3 ruling 1) | **MF-MSMF035/60X**, option (b) with a datasheet gap: Bourns gives trip current at 23 °C only. Derived trip at 5 °C is 0.78 A against a 1.04 A minimum short current (+33 %). | parts-selection §16.2 |
| Low-line charge inhibit, V_CELL (#6 f) | CHG_INH enters below a 20.0 V valley for 1 s and exits above 21.0 V for 10 s. It is always released while V_CELL < 2.39 V. **V_CELL on ADS7953 CH10**, 0.75 divider. | §7.3 |
| ADS7953 map (#6 g) | CH0–CH15 table in interface-contract §11a. **Exactly 2 spares** (CH11, CH15), both on the power-arch §8 v2 reservation. No spare beyond those. | interface-contract |
| Store fit (Q-B1) | S5 fits through the **board slot** (x 29…47, y −30…+16) plus the plate pocket. +5.5 mm of depth is the fallback. | §14 |
| Layout (a)–(e) | Heat sources fit; **the S31 module moves to the back top band**; BT1 lower left fits; the Eaton length tolerance is **unverified**; the NHD LED-bar edge is **unverified**; retention by RTV staking plus body ribs. | §14 |
| Lithium | **Rejected** (H1/H2). | §6 |
| Q-B6 | 2.0 VA **closed as infeasible**; 2.5 VA is the feasible floor. | §1 |
| PIR | EKMB1303111K accepted, EKMC1603111 fallback (→ black-lens EKMB1303112K / EKMC1603112, parts-selection §28, withdrawn → low-profile black EKMB1207112 / EKMB1107112, 2 / 1 µA, parts-selection §29; the 6 µA load row stays as a conservative budget). Panasonic model page verified; **angle still unverified**. | §9 | **Superseded by CR-3 (v0.9): PIR removed; radar, see the v0.6d note.**

Inputs:
- #6 body: hardware line-draw cap, initial target **≤ 3.0 VA worst case**
  (stretch 2.0 VA); energy buffer; screen sleep.
- UX: `docs/ux-wake-buffer.md` on `ux/g2a-wake` @ 0c43f0b (#6 comment
  7635357062). Design points A–E (§4.2), the ≥ 300 cd/m² floor through the
  cover, L_min ≈ 80 cd/m², Low band = 120 s at the floor, UI floor = 10 s.
- Ambient basis: **25 °C maximum room** (#6 comment 7635318110).
- Mechanical buffer envelope: #6 comment 7635267197 (P40, depth 29.4 mm,
  back zone 22 × 67 × 13.5 mm).
- PIR: wide-angle room-coverage occupancy sensor on every unit, always on,
  own GPIO (#6 comment 7635480078). **Superseded by CR-3 (v0.9):** the A121
  radar on the B17 tab (RADAR_EN on GPIO56, RADAR_WAKE on 165 bit 7).
- Gate 2a power model: `hardware/power/envelope.py` (unchanged).

## 1. Summary

| Question | Answer (v0.2, 60 Hz) |
|---|---|
| Can the board be held to **3.0 VA** in every state from 1 s after power-up (Q-B2)? | **Yes, by design**, with a hardware throttle on total buck current. Cold start, window 1–11 s, throttle at its top tolerance: **2.55–2.92 VA** over 17.5–33 VAC (foldin.out §1). Single fault (throttle shorted): **4.60–4.90 VA**, bounded by the TPS2553 backstop (≤ 5.1 VA) (**superseded by CR-3 apply r3: 5.712 VA with continuous RX; contract H-VA-FAULT**). Firmware must keep **TX airtime ≤ 5 %** at 21 dBm in any window ≥ 200 ms. |
| 2.5 VA? | Feasible floor (Q-B6): A needs 141 J, Q-W4 margin +0.011 W, REST margin +0.037 W. |
| **2.0 VA** (stretch)? | **Closed as infeasible** (Q-B6). REST_MAX 0.855 W against 0.661 W guaranteed. |
| Buffer size for design point A at 3.0 VA | **78 J** usable at the backlight driver input (§5). |
| Store | **S5: Eaton HV1840-2R7606-R, 60 F 2.7 V, Ø 18 × 42 mm**, through the **board slot** (x 29…47, y −30…+16) into a plate pocket. Meets A at end of life with **+4 J**. Second footprint S4 (Kyocera AVX SCCV40B506SRB 50 F; new only). No lithium (ruling). |
| Q-W4 (line carries L_min directly) | **Yes at 3.0 VA**: +0.216 W at nominal supply. At steady 17.5 VAC with the buffer empty (Q-B4), see §7.2. |
| Q-W5 | **Yes** (§2.3): the shed and the low-line inhibit stop charging only; the backlight stays on the store until BUF_LOW. |
| Q-W6 (PIR) | **Panasonic EKMB1303111K** (accepted), EKMC1603111 fallback (→ black-lens EKMB1303112K / EKMC1603112, parts-selection §28, withdrawn → low-profile black EKMB1207112 / EKMB1107112, 2 / 1 µA, parts-selection §29; the 6 µA load row stays as a conservative budget). Model page verified; detection angle still **unverified** (§9). | **Superseded by CR-3 (v0.9).**
| Q-E24 condition 1 at 17.5 VAC | Foldback from the shed tap, V_FB0 = 1.02 × V_LL; computed V_LL band **17.82–18.13 V** (§7). |
| Q-B4 minimum UI at 17.5 VAC, buffer depleted | **Carried** with the hold-up cell ready (+0.177 W at 5.0 Ω, +0.137 W at 5.7 Ω). **Gap ≤ 0.04 W** while the cell recharges below ready at 5.7 Ω (or at 5.0 Ω with TX at the 5 % limit). Lead/UX decision (§7.2). |
| Per-unit cost | Option E all-in: **$566.62 at qty 2**, $369.19 at qty 10, $284.09 at qty 100 (§10). |

## 2. Architecture

### 2.1 Blocks

```
24 VAC ─ bridge ─ C_bulk ─ LMR38020 ─ VBUCK ─ R_TOT 20 mΩ ─┬─ U2 TPS61094 ─ V_SYS (unchanged)
                                         (FB after R_TOT)   │
                                                            └─ U90 TPS2553 ─ Q90 P-FET ─ V_BR ─┬─ TPS61169 backlight
                                                               (EN, backstop) (throttle)        ├─ U93 BQ25173 ─┐
                                                                                                │   (/CE: U95)  │
                                                                                                └─ U94 TPS61021A ┴─ C90 store
                                                                                                    (EN: BL_EN_out ∧ RUN_ON_AC ∧ ¬BUF_LOW)
U91 INA186A3 (R_TOT, gain 100) → U92 OPA388 vs VREF divider (and the foldback, §7) → Q90 gate
```

| Ref | Part | Function |
|---|---|---|
| R90 | 20 mΩ 0.5 % 1 W current sense (MPN at schematic) | Senses **total** VBUCK current. It sits inside the LMR38020 feedback loop (FB taken after R90), so V_SYS loses no margin. |
| U91 | TI INA186A3IDCKR | Current-sense amplifier, gain 100. Gain error ±1 %, VOS ±50 µV (SBOS318B §7.5). |
| U92 | TI OPA388IDBVR | Throttle loop. It compares U91 with a 0.1 % divider from the existing 2.5 V VREF (REF3125) and drives the Q90 gate. |
| Q90 | Nexperia PMV27UPEAR (−20 V P-FET, SOT-23) [datasheet not retrieved] | Throttle pass element. It starves **only the branch**. Worst dissipation 0.207 W. |
| U90 | TI TPS2553DBVR | Branch switch. EN = ¬SHED ∧ RUN_ON_AC. Reverse blocking. R_ILIM **76.8 kΩ** (v0.2; was 73.2 kΩ): 303/345/392 mA (SLVS841G eq. 1–3). This is the single-fault backstop if Q90 shorts or the loop opens. |
| U93 | TI BQ25173DSGR | Linear supercapacitor charger. R_ISET 2.00 kΩ → 135/150/165 mA (K_ISET 270/300/330 AΩ). Float set by FB (0.8 V ±1 %) to **2.50 V** (2.470–2.530 V). Charges from 0 V. R_ON 1.45 Ω max (SLUSDY6). |
| U95 | TI TLV7011DCKR | Charge enable on V_BR: on at 3.22 V, off at 3.17 V. The charger runs only when the branch has headroom above the boost output, so the charger and the boost never run together. **v0.6a: the same output, through 1 kΩ, is VBR_OK on 74HC165 byte 1 bit 6 (DU5 wake-ready input).** |
| U94 | TI TPS61021ADSGR + L90 Coilcraft XFL4020-102MEC (1 µH) | Store → V_BR boost at **3.00 V** (band 2.919–3.106 V including the PFM offset; VREF 775–815 mV, SLVSDM0). Input 0.5–4.4 V; start-up ≥ 0.9 V. |
| U96 | TI TLV7011DCKR | BUF_LOW: boost off below a store voltage of 1.00 V. |
| C90 | Store (S5 recommended, §6) | UI energy only. It never feeds V_SYS or the hold-up path. |
| — | ADS7953 channels | Store voltage V_STORE on **CH13**, U91 output I_VBUCK on **CH14**, hold-up cell V_CELL on **CH10** (v0.2). Full CH0–CH15 map: interface-contract §11a; 2 spares remain (CH11, CH15, both v2-reserved). **No new GPIO.** |

### 2.2 Why not the alternatives

- **Series limiter on V_SYS (first draft).** It can't meet both bounds.
  V_SYS ≥ 3.15 V (P8) at 0.698 A × 225 mΩ needs V_SUP ≥ 3.307 V. V_SUP
  also has to stay below VBUCK_min (3.391 V) minus the limiter drop. That
  leaves a window of about 43 mV, which the tolerance stack can't meet.
  Rejected.
- **A second TPS61094 as the buffer manager.** Its bypass ties VIN to
  VOUT, so the backlight can't run from the store alone. Its charge
  current is set by a resistor at EN and latched, so it can't be
  throttled. Rejected.
- **Throttling the whole board.** The safety, sensing and hold-up loads
  must never be starved. The branch throttle limits the total by
  starving the backlight and charger only.

### 2.3 Logic changes (proposed; lead/reviewer to accept)

1. **BL_EN_out drops its SHED term** (Gate 2a §14.4.2) and keeps WDO:
   **BL_EN_out = BL_EN ∧ WDO** (v0.3; parts-selection §17.8 is the single
   truth table). The shed now opens
   U90 (the branch leaves the line) and stops charging. The backlight keeps
   running from the store until BUF_LOW (this is the Q-W5 answer). Firmware
   still controls brightness and screen sleep.
2. **Charging is gated by the V_BR comparator** (U95), not only by
   firmware. The boost and the charger can't fight.
3. **On AC fail, U90 and the boost are both disabled by RUN_ON_AC.** The
   Gate 1 hold-up sequence is unchanged: the backlight goes off at AC fail
   as before. The store can't back-feed VBUCK (v0.3: Q90 + Q90B back-to-back
   block both directions; TPS2553 reverse blocking is not relied on;
   boost off). The UI buffer never draws on the hold-up reserve, and the hold-up
   cell never feeds the UI.
4. **Reset defaults.** SHED is asserted at reset (Gate 2a), so U90 is off
   and the branch draws nothing through boot. BL_EN_out has a pull-down, so
   the boost is off. CHG_INH has a pull-up (v0.5) and is unchanged.

## 3. The cap

### 3.1 Rail power allowed (buffer.out §1–2)

The cap is applied to buck output power through the Gate 2a bridge model
(C_bulk 330 µF ±20 %, R_S 8.2 Ω ±5 %, **60 Hz only**, η 0.80). The worst
corner is always 33 VAC.

| Cap | Allowed rail W (worst corner) | Set point after the 5 % TX reserve |
|---|---|---|
| 3.0 VA | 1.271 | **1.232** |
| 2.5 VA | 1.029 | 0.976 |
| 2.0 VA | 0.793 | 0.728 |

**TX reserve (new in v0.2).** The throttle starves only the branch, so
Wi-Fi TX above the REST allowance adds to the line. The set point keeps
room for a sustained airtime of D = 5 % at 21 dBm in any ≥ 200 ms window:
P_set = (P_allowed − D × P_burst) / (1 − D), P_burst = 2.021 W
[E: average-power approximation]. **Firmware limit:** TX airtime ≤ 5 %
in any window ≥ 200 ms (to hw-firmware, Q-B7).

### 3.2 Throttle set point (buffer.out §3)

Worst-case linear error sum: R90 0.5 %, INA gain 1.0 %, INA VOS
(50 µV / sense mV), REF3125 0.2 %, set-point divider 0.2 %, OPA388 VOS
negligible.

| Cap | I_CAP max | nominal | min | Error | Guaranteed line W (I_min × VBUCK_min) |
|---|---|---|---|---|---|
| 3.0 VA | **0.3510 A** | 0.3421 A | 0.3332 A | ±2.61 % | **1.130** |
| 2.5 VA | 0.2782 | 0.2707 | 0.2631 | ±2.80 % | 0.892 |
| 2.0 VA | 0.2075 | 0.2012 | 0.1950 | ±3.10 % | 0.661 |

TPS2553 backstop: **RILIM 76.8 kΩ** (was 73.2 kΩ) → I_OS
303 / 345 / 392 mA (SLVS841G eq. 1–3). Single fault: branch ≤ 0.392 A,
rail 2.231 W.

### 3.3 Cap definition (ruled, Q-B2)

- **The cap is 3.0 VA steady in every operating state, boot included,
  from 1 s after power-up. No rms window** (lead ruling #3 7636665849 (3);
  #6 7636666456).
- **Cold start (foldin.out §1).** C_bulk from 0 V, hold-up cell empty,
  throttle at its top tolerance from t = 0, VA over 1–11 s:

  | Supply | VA at the cap | Single fault |
  |---|---|---|
  | 17.5 VAC, 5.0 Ω | 2.55 | 4.81 |
  | 17.5 VAC, 5.7 Ω | 2.55 | 4.86 |
  | 20 VAC | 2.65 | 4.60 |
  | 24 VAC | 2.73 | 4.65 |
  | 26.4 VAC | 2.78 | 4.71 |
  | 30 VAC | 2.86 | 4.81 |
  | 33 VAC | **2.92** | **4.90** |

  The hold-up recharge sits inside REST and therefore inside the cap.
  The first second (bulk inrush, ahead of the throttle) reaches 6.89 VA
  at 33 VAC; the ruling starts the cap at 1 s. Transients < 200 ms stay
  inside the stated envelope.
- **TX.** Covered by the 5 % reserve (§3.1). Continuous TX is not a
  supported state.
- **Single fault ≤ 5.1 VA** (4.90 VA modelled; **superseded by CR-3 apply r3: 5.712 VA with continuous RX, not met, contract H-VA-FAULT**). The buffer.out §10
  return windows (from t = 0) are kept for reference only.

## 4. Loads (buffer.out §4)

| Term | W | Tag |
|---|---|---|
| CPU | 0.198 | E |
| Sensors | 0.033 | E |
| TPSI3050 ×2 | 0.082 | E |
| Logic | 0.010 | E |
| PIR EKMB1303111K, 6 µA (history; removed by CR-3, radar island on VBUCK: DARK 17.18 mW, see the v0.6d note) | 0.000 | B |
| Panel asleep + CTP monitor | 0.005 | E (datasheet figure not retrieved) |
| Buffer quiescent | 0.002 | E |
| TX average (2 % at 21 dBm) | 0.027 | E |
| Panel awake (IDD 59 mA max × 3.3 V + CTP) | 0.247 | B |
| RGB stream | 0.080 | E |
| Hold-up recharge (U2 after an outage or at boot) | 0.176 | B |
| LED at the floor, 78 mA, driver input at V_BR | 0.639 | E |
| LED at L_min, 21 mA | 0.172 | E |
| LED at 140 mA max | 1.147 | E |

- REST dark **0.357 W**, awake **0.679 W**, awake + hold-up recharge
  **0.855 W**.
- At 3.0 VA the guaranteed line power (1.130 W, after the TX reserve)
  exceeds REST_MAX with **+0.274 W** margin, so the cap holds with the
  branch fully throttled. At 2.5 VA the margin is +0.037 W; at 2.0 VA it
  is **−0.194 W** (fails).

## 5. Design points (buffer.out §5, §7)

Branch line power while awake and throttled = (I_CAP_min − I_rest) ×
V_SUP_min. Net store drain = LED − branch line power. Store energy =
drain × t, delivered at V_BR. Store energies in §6 are already multiplied
by η_boost (0.85), so the boost loss is counted once.

| Cap | Branch W awake | Floor net drain W | **A**: J for 310 s | **Q-W4** margin W | **E**: J for 600 s | Dark charge headroom A |
|---|---|---|---|---|---|---|
| **3.0 VA** | 0.388 | 0.251 | **78** | **+0.216** | 151 | 0.228 (≥ I_CHG max 0.165) |
| 2.5 VA | 0.183 | 0.456 | 141 | +0.011 | 274 | 0.158 (charger cycles) |
| 2.0 VA | −0.016 | 0.655 | 203 | −0.188 | 393 | 0.090 (charger cycles) |

A = 180 s session + 120 s Low band + 10 s UI floor at the floor (UX §4.2,
§5.1). v0.2 numbers are lower than v0.1 because the set point now keeps
the TX reserve.

At 3.0 VA with S5 at end of life:
- **A (Must): pass.** 82 J available against 78 J needed (**+4 J**, was
  +14 J). New: 117 J (+39 J). The margin is thin; it rests on the 0.7
  end-of-life factor [E].
- **B (Must), busy hour: pass.** Lowest level 136 s of floor above the UI
  floor, against Low = 120 s (L session first and last).
- **C (Must), recharge from the UI floor to Full in ≤ 30 min dark:
  pass**, 14.4 min at C_max 78 F and I_CHG min 135 mA.
- **D (Must, degraded allowed), 15 min installer setup: pass.** A covers
  the first 3 min at the floor; L_min is then carried by the line (Q-W4
  +0.216 W).
- **E (Should), 10 min at the floor: not met by S5** (151 J needed, 82 J
  at end of life).

S4 (50 F) meets A **only when new** (−10 J at end of life) and fails B at
end of life (82 s). It is an availability fallback on a second footprint,
not an equivalent. S2 fails A and B.

## 6. Store trade (buffer.out §6)

EDLC float 2.50 V, boost cut-off 1.00 V, usable at V_BR after η 0.85.
Capacitance: new = C × 0.9; end of life = C × 0.9 × 0.7 [E]. Need at
3.0 VA: **78 J** at V_BR.

| Key | Store | Fit (P40) | J new / EOL | Meets A at EOL | Price / stock (findchips 2026-12-11) |
|---|---|---|---|---|---|
| S1 | 1 × Kyocera AVX SCCT30B156SRB 15 F, Ø 12.5 × 30 | yes | 29 / 20 | no | Avnet $2.51 @ 10 |
| S2 | 2 × SCCT30B156SRB | only if BT1 moves | 59 / 41 | no | as S1 |
| S3 | Kyocera AVX SCCU25B256SRB 25 F, Ø 16 × 25 | +3.5 mm depth | 49 / 34 | no | Richardson RFPD 400 |
| S4 | Kyocera AVX SCCV40B506SRB 50 F, Ø 18 × 40, 8 mm pitch | slot (second footprint) | 98 / 68 | **no** (−10 J); new only | Avnet 150 (partner stock) |
| **S5** | **Eaton HV1840-2R7606-R 60 F 2.7 V, Ø 18 × 42, 18 mΩ, 7.5 mm pitch** | **board slot x 29…47, y −30…+16 + 2.0 mm plate pocket** (mech #6 7636734101); +5 mm depth is the fallback | **117 / 82** | **yes (+4 J)** | **Newark (authorised) 215 at CAD 9.13 @ 1; Richardson RFPD 120 at $6.35 @ 1; TME 34 at $6.62** |

**Lithium-class options (H1/H2): rejected** by the lead (#6 ruling
7636666456, no lithium). Not evaluated further.

**Recommendation (ruled).** S5 is the baseline, through the board slot.
S4 goes on a second footprint (8 mm pitch, its own holes). Fit, tolerance
and retention are in §14.

**Thermal life.** EDLC life roughly halves for every 10 °C. At the 25 °C
room basis the store sits at about 30–35 °C [E]. The 0.7 end-of-life
factor is a rule of thumb, not a datasheet figure for this duty
[unverified]; with A at +4 J it is the assumption that matters most. Keep
the store ≥ 25 mm from the sensor and ≥ 20 mm from the heat sources (§14).

## 7. Low line (Q-E24 condition 1, Q-B4) and foldback (buffer.out §9)

### 7.1 Valleys and the V_LL band

Bus valley at 17.5 VAC, 60 Hz, C −20 %, R_S +5 %. 5.0 Ω source; 5.7 Ω is
the sensitivity with PTC1 R1max 1.7 Ω (MF-MSMF035) and the wiring
allowance unchanged.

**V_LL band, computed (U78 TLV7011, SBOS990B): 17.82–18.13 V** (REF3125
±0.2 %, 0.1 % divider pair, VIO ±8 mV, half of VHYS 15 mV on the falling
edge). It replaces the ±5.8 % allocation (16.95–19.05 V).

| Rail state | Rail W | Valley 5.0 Ω | Valley 5.7 Ω | vs V_LL top 18.13 V |
|---|---|---|---|---|
| At the cap set point, no foldback | 1.232 | 17.87 | 17.69 | −0.44 |
| REST dark | 0.357 | 21.12 | 21.05 | +2.92 |
| REST awake (branch folded to 0) | 0.679 | 19.85 | 19.75 | +1.62 |
| REST awake + hold-up recharge | 0.855 | 19.21 | 19.08 | +0.95 |
| REST awake + continuous 21 dBm TX | 2.021 | 15.03 | 14.73 | −3.40 |

**Foldback.** A second amplifier sets the throttle reference to
min(I_CAP, k × (V_tap − V_FB0)) from the same 0.1 % tap as U78. The zero
point is now **V_FB0 = 1.02 × V_LL** (was 1.05) with full I_CAP at
1.08 × V_LL; relative error ±0.3 % [E]. Worst case V_FB0 = 18.55 V.

### 7.2 Q-B4: minimum UI at steady 17.5 VAC, buffer depleted

Store empty: the boost is off (BUF_LOW) and the charger is gated off by
U95, so the LED driver runs from the line only. L_min = 21 mA LED
(≈ 80 cd/m² through the cover [E]) needs **0.183 W** of VBUCK power.

| Source | Hold-up recharge inhibited | + hold-up recharge (cell below ready) | TX at the 5 % limit, recharge inhibited | Recharge + TX at 5 % |
|---|---|---|---|---|
| 5.0 Ω | **+0.177 W** | +0.001 W | +0.136 W | **−0.040 W (gap)** |
| 5.7 Ω | **+0.137 W** | **−0.039 W (gap)** | +0.096 W | −0.080 W (gap) |

- **Carried** whenever the hold-up cell is ready (CHG_INH asserted at low
  line, §7.3). The screen is never dark at steady 17.5 VAC in that state.
- **Gap** while the cell recharges below ready, which happens only after
  an outage or at boot. Cell priority is deliberate (§7.3), so the UI
  must run below L_min for that interval [E: ≤ 15 min at 50 mA charge].
- **The driver does not dim by itself.** The TPS61169 regulates LED
  current, so if the branch can't supply the set point, V_BR falls to
  the driver UVLO and the backlight drops out or flickers. The gap
  therefore needs a **firmware brightness cap** while CHG_INH is
  overridden (cell below ready) at low line: LED power ≤ available /
  need, i.e. **≤ 0.78 × L_min (≈ 16 mA)** for recharge alone and
  **≤ 0.56 × L_min (≈ 11.8 mA)** with TX at the 5 % limit, at the 5.7 Ω
  corner [E: LED power taken as proportional to LED current]. A low but
  steady screen results, not a dark one.
- **Lead/UX to decide:** accept that cap (screen below ≈ 80 cd/m² for up
  to ≈ 15 min after an outage at 17.5 VAC), or reopen cell priority.

### 7.3 Low-line hold-up charge inhibit and V_CELL (#6 (f))

- **V_CELL → ADS7953 CH10**, at the cell + terminal ahead of Q_CELL
  (V_SUP on CH2 does not see the cell while Q_CELL is open). Divider
  249 kΩ / 750 kΩ 0.1 % (ratio 0.7508, 2.5 µA drain), 100 nF filter
  (τ 18.7 ms), ±12 mV computed error, ±20 mV used. TP_VCELL.
- **Cell ready:** V_CELL ≥ **2.39 V**; not ready below **2.30 V**
  (power-arch §3.4). Firmware does not close any output until the cell is
  ready.
- **CHG_INH (firmware on CH1 V_bus, valley = min over each 100 ms):**
  enter below **20.0 V for 1 s**, exit above **21.0 V for 10 s**. Always
  released while V_CELL < 2.39 V (cell priority).

  | Rail | Source | Enter below | Exit above | Hysteresis |
  |---|---|---|---|---|
  | At the cap | 0.5 Ω | 18.15 VAC | 18.79 VAC | 0.64 VAC |
  | At the cap | 5.0 Ω | 18.83 VAC | 19.46 VAC | 0.63 VAC |
  | REST_MAX | 0.5 Ω | 17.48 VAC | 18.14 VAC | 0.66 VAC |
  | REST_MAX | 5.0 Ω | 18.01 VAC | 18.66 VAC | 0.65 VAC |

  The enter level is 1.87 V above the V_LL band top, so the inhibit acts
  before the foldback and the shed. Reset default: CHG_INH pulled up
  (inhibit). No limit cycle in the dark at 17.5 VAC/5 Ω (inhibited valley
  21.12 V; the 1 s / 10 s timers bound toggling to one cycle per 11 s).
- **LOWPK at the capped rail** (Q-E23 band max 14.94 V, 17.5 VAC):
  +1.43 V (5.0 Ω) / +1.29 V (5.7 Ω); single fault +0.72 / +0.47 V
  (foldin.out §3). **P1(g):** 15.04 V after the abrupt sag, +1.13 V over
  PF max at either band bottom (foldin.out §4).

## 8. Margins on the branch nodes (buffer.out §8)

- V_SUP (boost output) band 2.919–3.106 V. V_BR unthrottled min 3.335 V.
- U95 comparator: +0.064 V above V_SUP max, +0.115 V below V_BR
  unthrottled.
- BQ25173 headroom at the top of charge: 3.335 − 1.45 Ω × 0.165 A =
  3.095 V, against 2.530 + 0.175 V needed. OK.
- TPS61169 VIN 2.7–18 V (unchanged part). Its input min of 2.919 V is
  above 2.7 V.
- Heat:
  - Q90 dissipates 0.207 W worst.
  - U93 dissipates 0.402 W worst (store at cut-off) and about 0.25 W
    averaged over a 14 min recharge.
  - Both are new heat sources: ≥ 25 mm from the sensor, and hw-firmware
    needs a self-heating term for "charging".
- V_SYS: unchanged from Gate 2a (U2 still fed from VBUCK).

## 9. Q-W6: PIR

**Superseded by CR-3 (contract v0.9): the PIR is removed; GPIO56 is RADAR_EN. History only.**

| Item | EKMC1603111 (Gate 2a, now fallback) | **EKMB1303111K (accepted)** |
|---|---|---|
| Series | EKMC standard | EKMB WL (low current), long distance |
| Range / angle | 12 m | 12 m (Panasonic model page, 2026-12-11); **102° × 92° [Newark listing; unverified]**: the Panasonic datasheet PDF (bltn_eng_ekmb130711) timed out from builder.mi and the laptop |
| Standby current | **170 µA** (the BOM said 1 µA: error) | **6 µA** |
| Supply | 3.0–6.0 V | 2.3–4.0 V |
| Panasonic model page (verified 2026-12-11) | — | WL series, long distance, 12 m, 6 µA, digital output, white lens, standard sensitivity |
| Package | TO-5, 3 pin | same 2D drawing (ast-ind-250526) |
| Stock (findchips 2026-12-11) | LCSC 80 | **Thin**: RS 3 ($23.30), TME 1 ($15.92), Newark 0 (CAD 19.67 @ 50), Sager 0 ($17.64 @ 50) |
| Status | fallback (ruled) | **accepted** (#6 7636666456) |

- (history, removed by CR-3) GPIO56, PIR_OUT, interrupt, always on, including dark and screen sleep.
  hw-firmware to confirm that GPIO56 can wake the S31 from light sleep.
- Occupancy reports are batched with the HA updates (TX average already
  in REST).
- **Shorter-range variant: not used** (#6 comment 7635480078).
- **Q-E4 thin stock.** The approved alternate is EKMC1603111 on the same
  footprint (170 µA: +0.6 mW, negligible against the cap). A second
  approved alternate in the WL series (EKMB1305111K, white lens) is
  [unverified].
- Lens height: still [unverified] (Q-M7); the LCSC PDFs fetched were not
  valid files.

## 10. Cost (qty 10, USD, findchips 2026-12-11)

| Item | Price | Source |
|---|---|---|
| U90 TPS2553DBVR | 1.03 | TME (authorised) |
| U91 INA186A3IDCKR | 0.94 | TME |
| U92 OPA388IDBVR (+ foldback amp) | 2 × 1.69 | TME @ 3000 tier; qty 10 price [unverified] |
| Q90 PMV27UPEAR | 0.61 | TME |
| U93 BQ25173DSGR | 1.50 | [E]; only broker offers seen |
| U94 TPS61021ADSGR | 0.98 | TME |
| U95, U96 TLV7011DCKR | 2 × 0.35 | LCSC |
| L90 XFL4020-102MEC | 2.47 | Coilcraft direct |
| R90 20 mΩ 0.5 % | 0.30 | [E] |
| C90 HV1840-2R7606-R | 6.35 | Richardson RFPD @ 1 |
| Passives | 0.50 | [E] |
| **Buffer subtotal** | **≈ 18.8** | |
| PIR change (EKMB1303111K − EKMC1603111) | +10.1 | TME 15.92 − 5.83 (history; removed by CR-3) |
| v0.2: V_CELL divider + 100 nF | +0.10 | [E] (BOM MISC3) |
| v0.2: RTV staking (C90, BT1) | +0.40 | [E] (BOM MISC8) |
| v0.2: PTC1 MF-MSMF035/60X (was 050) | 0.00 | [E]; price for 035 not re-checked |

Rolled up with `hardware/bom/tools/bom_totals.py` (builder.mi,
python:3.12-slim, 2026-12-11), including extended-part fees and attrition,
option E all-in per unit:

| Qty | #3 @ 45afacd | v0.1 (@ 96d1839) | **v0.2 (this fold-in)** |
|---|---|---|---|
| 2 | $517.86 | $566.04 | **$566.62** |
| 10 | $335.37 | $368.66 | **$369.19** |
| 100 | $255.87 | $283.75 | **$284.09** |

Model figures, not quotes. Q-B9 (≈ $566 at qty 2 against the accepted
≈ $518, Q-C1) is with Stefan; v0.2 adds $0.58.

## 11. Screen sleep

- Panel sleep-in (ST7701S `SLPIN`) plus CTP monitor mode while dark:
  0.005 W [E]. Datasheet currents were not retrieved.
- The backlight is off in sleep (BL_EN_out low, boost off). The branch
  then only charges.
- Wake sources (v0.9, CR-3): radar WAKE (165 bit 7, in front ≤ 1.5 m), touch INT, ALS, and the recovery button (the PIR is removed).
  The panel's wake time from sleep-out is the panel datasheet's figure
  (to confirm at schematic) plus the boost start-up.

## 12. Rulings and open questions

| ID | Status (v0.2) |
|---|---|
| Q-B1 | **Ruled:** the board slot is the baseline; +5 mm of depth is the fallback (lead, after mech #6 7636734101). Fit details in §14. |
| Q-B2 | **Ruled:** 3.0 VA steady in every state from 1 s, no rms window. Met: 2.92 VA worst (§3.3). |
| Q-B3 | **Accepted, subject to the reviewer.** Invariant stated in interface-contract §11: the UI store never feeds the main supply or the hold-up cell, and the hold-up cell never feeds the UI. |
| Q-B4 | **Open (lead/UX):** gap ≤ 0.04 W during cell recharge at 17.5 VAC; firmware brightness cap required (§7.2). |
| Q-B5 | Moot (no lithium). |
| Q-B6 | **Ruled:** 2.0 VA infeasible; 2.5 VA is the floor. |
| Q-B7 | **To hw-firmware:** CH10/CH13/CH14 assignments (interface-contract §11a); GPIO56 light-sleep wake; CHG_INH thresholds (§7.3); TX airtime ≤ 5 % (§3.1); Q-B4 brightness cap (§7.2); self-heating terms for charging. |
| Q-B8 | **Done:** BT1 = Kyocera AVX SCCT30B156SRB 15 F 2.7 V, on hw/g2a-parts. |
| Q-B9 | **With Stefan:** cost ($566.62 at qty 2). |
| Q-B10 (new) | Eaton HV1840 drawing and tolerances not retrieved; slot width and length tolerance at risk (§14). |
| Q-B11 (new) | NHD LED-bar edge unverified (§14). |
| Q-B12 (new) | S31 module moved to the back top band; mechanical to confirm (§14). |
| — | Prices/stock: Digi-Key, Mouser and TI.com were not retrievable; broker listings are not purchase paths. Every [E] price is to be confirmed. |

## 13. Sources (accessed 2026-12-11)

- TI TPS61094 SLVSFH6C (Dec 2021); TPS2553 SLVS841G; BQ25173 SLUSDY6
  (Nov 2021); TPS61021A SLVSDM0 (Jun 2016); INA186 SBOS318B; OPA388
  SBOS777D; TLV7011 (ti.com PDF); LMR38020 SNVSC40E. All from ti.com
  (text on builder.mi `~/g2a/buf`).
- Eaton HV series ELX1152; HS hybrid ELX1160; Kyocera AVX SCC series
  (findchips listings and the Eaton PDFs on builder). Taiyo Yuden
  LIC1235RS3R8406 spec sheet.
- Panasonic EKMB1303111K (history; the PIR is removed by CR-3): model page
  <https://industrial.panasonic.com/ww/products/pt/papirs/models/EKMB1303111K>
  (2026-12-11, verified: WL, 12 m, 6 µA, white lens). Datasheet
  <https://industrial.panasonic.com/cdbs/www-data/pdf/EWA0000/bltn_eng_ekmb130711_ast-ind-247395.pdf>
  timed out [angle unverified].
- Bourns MF-MSMF series datasheet Rev BE 09/26 (PTC1).
- TI TLV7011 SBOS990B (V_LL band).
- Newhaven NHD-4.0-480480AF-ASXP-CTP drawing rev "-" 09/03/2025.
- Mechanical: #6 comment 7636734101 (P40 slot, plate pocket); P40 outline
  on `mech/g2a-concept`.
- Distributor prices and stock: findchips.com search pages, 2026-12-11
  (raw HTML kept outside the repo).

## 14. Layout follow-up (#6 (a)–(e))

Paper placement on the P40 outline (103.6 × 91.6 mm, x ±51.8,
y −39.8…+51.8). These are estimates; layout (Gate 2b) closes them.
Coordinates are in the mechanical frame.

Fixed by mechanical: holes at (±44.3, +36 / −35); sensor at (0, −46.05);
terminal-board region on the back x ±26, y +1…+31 (no parts); wire bay
x ±18, y −19…+1 (≤ 1.5 mm); box screw heads at (0, ±41.65), Ø 9,
≤ 10.5 mm; S5 slot x 29…47, y −30…+16.

**(a) Heat sources at x ≤ +9 or y ≥ +36: fit.**

| Source | Worst W | Side | Proposed area |
|---|---|---|---|
| S31-WROOM-1U module | ≈ 0.20 (CPU) + TX | back | x −20…+0.5, y +33.8…+51.8 |
| LMR38020 + L1 | ≈ 0.3 [E] | **front, under the panel (v0.4)** | **x +13…+28, y +35…+43** (was back x +10…+25, y +38…+50) |
| TPS61094 + L2 | ≈ 0.05 [E] | front, under the panel | x ≤ +9, y −21…0 |
| Throttle Q90 + U90–U92 | 0.207 | front, under the panel | x ≤ +9 |
| BQ25173 | 0.402 | front, under the panel | x ≤ +9 |
| TPS61021A + L90 | ≈ 0.1 [E] | front, under the panel | x ≤ +9 |
| TPS61169 | ≈ 0.15 [E] | front, near the top FPC | y ≥ +36 |

About 13 cm² of footprints against ≈ 40 cm² available. **The S31 module
does not fit on the front outside the panel at P40** (side strips
≈ 11 mm wide; module 18 mm), so it moves to the back top band. Its U.FL
faces −x. **Q-B12:** mechanical to confirm the ≤ 10.5 mm clearance
around the screw head at (0, +41.65) (module 3.2 mm, OK on paper) and
the U.FL cable route to the flex.

**(b) BT1:** laid flat at lower left, x −50…−20, y −20…−7.5,
z 5.1…17.6. That is 2 mm from the wire bay and 17.5 mm from the flex
antenna moved to y +10…+40. Copper keep-out x < −33 near the flex. Fits.

**(c) Eaton HV1840-2R7606-R drawing: not retrieved** (Eaton, Mouser, TME
and Digi-Key returned 403 or empty). The nominal Ø 18 × 42 mm is from
distributor listings. Flags (Q-B10):
- The 18.0 mm slot equals the nominal diameter. It needs ≥ D_max +
  clearance, e.g. **19.5 mm** if D_max is 18.5 mm (typical +0.5 mm for
  this class [E]).
- A +2 mm length tolerance (typical L + 2 [E]) puts the can bottom at
  y −32, inside the lower-right boss ring (top at −31).
- Both need the Eaton drawing before the slot is frozen.

**(d) NHD LED bar: not shown** on the NHD-4.0-480480AF-ASXP-CTP drawing
(rev "-", 09/03/2025). The FPC (40-pin, 0.5 mm) exits the ledge edge and
carries LED_A/K, so the FPC (top) edge is most likely, which matches
mechanical's 20 mm keep-out. **Unverified (Q-B11):** confirm in writing
from Newhaven or by IR at TH2. The bar dissipates up to ≈ 0.95 W at
140 mA.

**(e) Retention.** A strap does not fit (under-panel gap 1.2–1.7 mm).
Proposed: RTV staking to the slot edges (DOWSIL 3145 RTV class
[datasheet not retrieved]; BOM MISC8), body-side cradle ribs from
mechanical, and formed leads. The leads carry no load. Keep the staking
off the vent/seal end of the can. BT1 is retained the same way.
