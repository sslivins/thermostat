# Line-draw cap, UI energy buffer and screen sleep (issue #6, electronics) v0.1

Status: **proposed** by hw-electronics for review (issue #6). Branch
`hw/g2a-buffer`, based on `hw/g2a-parts` @ 45afacd (Gate 2a, option E
baseline). Nothing here has been built or measured. Every number is a
**calculation** from `hardware/power/buffer.py` (output
`hardware/power/buffer.out.md`, N = 500 steps per mains cycle) or a
datasheet limit. [B] = bounded by a datasheet limit or a set point;
[E] = estimate; [unverified] = not checked against a primary source.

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
  own GPIO (#6 comment 7635480078).
- Gate 2a power model: `hardware/power/envelope.py` (unchanged).

## 1. Summary

| Question | Answer |
|---|---|
| Can the board be held to **3.0 VA** worst case? | **Yes, by design**, with a hardware throttle on total buck current. Worst steady VA at the throttle's top tolerance is ≤ 3.0 VA at every supply 17.5–33 VAC (§3). Single fault (throttle shorted): **5.02 VA**, bounded by a TPS2553 backstop. |
| 2.5 VA? | Yes, with less branch power (A needs 128 J; Q-W4 margin +0.053 W). |
| **2.0 VA** (stretch)? | **No.** The rest of the board alone, awake with the hold-up recharging, is 0.855 W; 2.0 VA allows 0.721 W guaranteed. Q-W4 also fails (−0.136 W). Not recommended. |
| Buffer size for design point A at 3.0 VA | **68 J** usable at the backlight driver input (§5). The UX estimate of 220–250 J assumed the whole floor came from the buffer; at 3.0 VA the line carries 0.419 W of the 0.639 W floor. |
| Store | **S5: Eaton HV1840-2R7606-R, 60 F 2.7 V, Ø 18 × 42 mm** (meets A at end of life, +14 J). Needs **+5.5 mm** of depth or a re-plan of the back zone (mechanical/UX decision). Second footprint S4 (Kyocera AVX SCCV40B506SRB 50 F). Lithium-class H1 is a fallback only with specialist review. |
| Q-W4 (line carries L_min directly) | **Yes at 3.0 VA**: +0.247 W margin over the L_min LED power. Yes at 2.5 VA (+0.053 W). No at 2.0 VA. |
| Q-W5 (shed pauses charging only; backlight stays on the buffer) | **Yes**, with the proposed logic change in §2.3. The shed removes the branch from the line; the backlight continues from the store. |
| Q-W6 (PIR) | **Panasonic EKMB1303111K** (WL long-distance, 12 m, 102° [Newark listing], 6 µA standby, 2.3–4.0 V). Same TO-5 drawing as the present part. On GPIO56, always on. The Gate 2a BOM figure for the present EKMC1603111 (1 µA) was wrong; it is a 170 µA part. |
| Q-E24 condition 1 at 17.5 VAC | Not guaranteed with the throttle alone (valley 17.52 V at the cap, shed band 16.95–19.05 V). **Proposed:** hardware foldback of the throttle from the same V_bus tap (§7). |
| Per-unit cost | About **+$29** in parts at qty 10 (buffer ≈ +$19, PIR ≈ +$10). All-in with the BOM model: **$566 at qty 2** (was $518), $369 at qty 10. §10. |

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
| Q90 | Nexperia PMV27UPEAR (−20 V P-FET, SOT-23) [datasheet not retrieved] | Throttle pass element. It starves **only the branch**. Worst dissipation 0.214 W. |
| U90 | TI TPS2553DBVR | Branch switch. EN = ¬SHED ∧ RUN_ON_AC. Reverse blocking. R_ILIM **73.2 kΩ**: 319/361/410 mA (SLVS841G eq. 1–3). This is the single-fault backstop if Q90 shorts or the loop opens. |
| U93 | TI BQ25173DSGR | Linear supercapacitor charger. R_ISET 2.00 kΩ → 135/150/165 mA (K_ISET 270/300/330 AΩ). Float set by FB (0.8 V ±1 %) to **2.50 V** (2.470–2.530 V). Charges from 0 V. R_ON 1.45 Ω max (SLUSDY6). |
| U95 | TI TLV7011DCKR | Charge enable on V_BR: on at 3.22 V, off at 3.17 V. The charger runs only when the branch has headroom above the boost output, so the charger and the boost never run together. |
| U94 | TI TPS61021ADSGR + L90 Coilcraft XFL4020-102MEC (1 µH) | Store → V_BR boost at **3.00 V** (band 2.919–3.106 V including the PFM offset; VREF 775–815 mV, SLVSDM0). Input 0.5–4.4 V; start-up ≥ 0.9 V. |
| U96 | TI TLV7011DCKR | BUF_LOW: boost off below a store voltage of 1.00 V. |
| C90 | Store (S5 recommended, §6) | UI energy only. It never feeds V_SYS or the hold-up path. |
| — | ADS7953 spare channels | Store voltage on **CH13**; optional U91 output on **CH14** (assumed spare; hw-firmware to confirm). **No new GPIO.** |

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

1. **BL_EN_out drops its SHED term** (Gate 2a §14.4.2). The shed now opens
   U90 (the branch leaves the line) and stops charging. The backlight keeps
   running from the store until BUF_LOW (this is the Q-W5 answer). Firmware
   still controls brightness and screen sleep.
2. **Charging is gated by the V_BR comparator** (U95), not only by
   firmware. The boost and the charger can't fight.
3. **On AC fail, U90 and the boost are both disabled by RUN_ON_AC.** The
   Gate 1 hold-up sequence is unchanged: the backlight goes off at AC fail
   as before. The store can't back-feed VBUCK (U90 reverse blocking, boost
   off). The UI buffer never draws on the hold-up reserve, and the hold-up
   cell never feeds the UI.
4. **Reset defaults.** SHED is asserted at reset (Gate 2a), so U90 is off
   and the branch draws nothing through boot. BL_EN_out has a pull-down, so
   the boost is off. CHG_INH has a pull-up (v0.5) and is unchanged.

## 3. The cap

### 3.1 Rail power allowed (buffer.out §1–2)

The cap is applied to buck output power through the Gate 2a bridge model
(C_bulk 330 µF ±20 %, R_S 8.2 Ω ±5 %, 50/60 Hz, η 0.80). The worst
corner is always 33 VAC.

| Cap | Allowed rail W (worst corner) |
|---|---|
| 3.0 VA | 1.271 |
| 2.5 VA | 1.028 |
| 2.0 VA | 0.793 |

### 3.2 Throttle set point (buffer.out §3)

Worst-case linear error sum: R90 0.5 %, INA gain 1.0 %, INA VOS
(50 µV / 7.06 mV ≈ 0.71 %), REF3125 0.2 %, set-point divider 0.2 %,
OPA388 VOS negligible. The total is **±2.59 %** at 3.0 VA.

| Cap | I_CAP max (= P / VBUCK_max) | nominal | min | Guaranteed line W (I_min × VBUCK_min) |
|---|---|---|---|---|
| 3.0 VA | 0.3622 A | 0.3531 A | 0.3439 A | 1.166 |
| 2.5 VA | 0.2931 | 0.2852 | 0.2774 | 0.941 |
| 2.0 VA | 0.2259 | 0.2193 | 0.2127 | 0.721 |

The nominal set point is placed so that its top tolerance equals I_CAP
max. The cap holds at every corner by construction; the bottom tolerance
only reduces the branch power.

### 3.3 Cap definition (lead to rule)

- **Steady state.** The cap holds at steady state for every firmware
  state, including a stuck-on backlight, charging and continuous TX, as
  long as the throttle works.
- **Boot and return.** The bulk-cap inrush and the hold-up recharge after
  an outage are ahead of the throttle. Return windows at the 3.0 VA cap:
  **11.92 VA over 200 ms** and **3.36 VA over 10 s** (buffer.out §10).
  Proposed definition: **the cap is a steady-state limit after a boot
  exemption**, or equivalently a 60 s rms window.
- **TX bursts.** These are part of REST (2 % duty average). A continuous TX
  at 21 dBm is not a supported steady state: the throttle limits the total,
  so it starves the branch, but REST plus continuous TX exceeds the cap
  (§4).
- **Single fault.** If Q90 is shorted or the loop is open, the branch is
  limited to 0.410 A by U90: rail 2.294 W, **5.02 VA** worst steady.
  Proposed: the single-fault limit is ≤ 5.1 VA, which is below the reopened
  Gate 2a envelope of 6.87 VA. The lead rules on whether that is acceptable
  for SP (ZSR106, 20 VA total, Q-E18).

## 4. Loads (buffer.out §4)

| Term | W | Tag |
|---|---|---|
| CPU | 0.198 | E |
| Sensors | 0.033 | E |
| TPSI3050 ×2 | 0.082 | E |
| Logic | 0.010 | E |
| PIR EKMB1303111K, 6 µA | 0.000 | B |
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
- At 3.0 VA the guaranteed line power (1.166 W) exceeds REST_MAX with
  **+0.311 W** margin, so the cap holds with the branch fully throttled.
  At 2.5 VA the margin is +0.085 W; at 2.0 VA it is **−0.134 W** (fails).

## 5. Design points (buffer.out §5, §7)

Branch line power while awake and throttled = (I_CAP_min − I_rest) ×
V_SUP_min. Net store drain = LED − branch line power. Store energy =
drain × t, delivered at V_BR. Store energies in §6 are already multiplied by η_boost (0.85), so the boost loss is counted once.

| Cap | Branch W awake | Floor net drain W | **A**: J for 310 s | **Q-W4** margin W | **E**: J for 600 s | Dark charge headroom A |
|---|---|---|---|---|---|---|
| **3.0 VA** | 0.419 | 0.220 | **68** | **+0.247** | 132 | 0.239 (≥ I_CHG max 0.165) |
| 2.5 VA | 0.225 | 0.414 | 128 | +0.053 | 249 | 0.172 |
| 2.0 VA | 0.036 | 0.603 | 187 | −0.136 | 362 | 0.107 (charger cycles) |

A = 180 s session + 120 s Low band + 10 s UI floor at the floor (UX §4.2,
§5.1).

At 3.0 VA with S5 at end of life:
- **A (Must): pass.** 82 J available against 68 J needed (+14 J). New:
  117 J (+49 J).
- **B (Must), busy hour: pass.** The lowest level reached is 182 s of
  floor above the UI floor, against Low = 120 s. Tested with the L session
  first and last.
- **C (Must), recharge from the UI floor to Full in ≤ 30 min dark: pass**,
  14.4 min at C_max 78 F and I_CHG min 135 mA. Charging runs only when the
  branch has headroom, so it never delays a call or an alert (the throttle
  protects REST).
- **D (Must, degraded allowed), 15 min installer setup: pass.** The
  first 3 min run at the floor (A covers that, even starting at Low for
  120 s). After that, L_min is carried by the line indefinitely (Q-W4,
  +0.247 W).
- **E (Should), 10 min at the floor: not met by S5** (132 J needed, 82 J
  at end of life; new, 117 J also falls short). The brightness 10 min can
  sustain from Full at end of life: net drain 82 J / 600 s = 0.137 W above
  the line share of 0.419 W, so LED input ≈ 0.556 W ≈ **68 mA ≈ 260 cd/m²
  through the cover** [E: scaled linearly from the UX floor, 78 mA ≈
  300 cd/m²].

S4 (50 F) meets A at end of life with **+0 J** and reaches **exactly
Low** in B at end of life (lowest level 120 s against Low = 120 s). Both
are at the edge, so S4 is not adequate as the primary. S2 (2 × 15 F)
fails A and B.

## 6. Store trade (buffer.out §6)

EDLC float 2.50 V, boost cut-off 1.00 V, usable at V_BR after η 0.85.
Capacitance: new = C × 0.9 (−10 % tolerance); end of life = C × 0.9 × 0.7
[E]. Need at 3.0 VA: 68 J at V_BR.

| Key | Store | Fit (P40 back zone 22 × 67 × 13.5) | J new / EOL | Meets A at EOL | Price / stock (findchips 2026-12-11) |
|---|---|---|---|---|---|
| S1 | 1 × Kyocera AVX SCCT30B156SRB 15 F, Ø 12.5 × 30 | yes, beside BT1 | 29 / 20 | no | Avnet $2.51 @ 10 |
| S2 | 2 × SCCT30B156SRB | only if BT1 leaves the zone | 59 / 41 | no | as S1 |
| S3 | Kyocera AVX SCCU25B256SRB 25 F, Ø 16 × 25 | +3.5 mm depth | 49 / 34 | no | Richardson RFPD 400 |
| S4 | Kyocera AVX SCCV40B506SRB 50 F, Ø 18 × 40, 8 mm pitch | +5.5 mm depth | 98 / 68 | edge (+0 J) | Avnet 150 (partner stock) |
| **S5** | **Eaton HV1840-2R7606-R 60 F 2.7 V, Ø 18 × 42, 18 mΩ, 7.5 mm pitch** | **+5.5 mm depth** | **117 / 82** | **yes (+14 J)** | **Newark (authorised) 215 at CAD 9.13 @ 1; Richardson RFPD 120 at $6.35 @ 1; TME 34 at $6.62** |

Lithium-class options. These need **specialist review before any use**
(hardware-design skill: lithium charging is outside the default scope).

| Key | Store | Fit | J new / at C × 0.8 | Notes |
|---|---|---|---|---|
| H1 | 2 × Eaton HS1016-3R8306-R hybrid 30 F 3.8 V, Ø 10 × 16 | yes | 106 / 85 | Window 2.2–3.0 V. Lead time 27–28 weeks; MOQ 1200 at some listings. |
| H2 | Taiyo Yuden LIC1235RS3R8406 40 F, Ø 12.5 × 35 | no, with BT1 | 71 / 57 | No authorised USD offer found. |

**Recommendation.** S5, laid flat in the back zone. That needs either
**+5.5 mm of enclosure depth** (Ø 18 against the 13.5 mm zone, with
board and clearance) or a re-plan of the zone. It is a mechanical/UX
decision (Q-B1). Put S4 on a **second footprint** (the 8 mm pitch differs
from S5's 7.5 mm, so it needs its own holes); S4 is an availability
fallback at the edge of A and B at end of life. If depth can't grow, the fallback is
H1 (fits, but lithium-class and long lead time) or accepting a shorter
session (S2: 41 J / 0.220 W ≈ 186 s at the floor at end of life, so the
UI reaches Low about 56 s into a session, against 180 s required).

**Thermal life.** EDLC life roughly halves for every 10 °C. At the 25 °C
room basis the store will sit at about 30–35 °C inside the enclosure
[E]. The 0.7 end-of-life factor is a rule of thumb, not a datasheet
figure for this duty [unverified]. The Eaton HV datasheet (ELX1152) was
fetched but its life curve was not extracted. Keep the store ≥ 25 mm from
the sensor anyway: it is not a heat source, but the charger next to it is.

## 7. Low line (Q-E24 condition 1) and foldback (buffer.out §9)

Bus valley at 17.5 VAC, 5 Ω source, C −20 %, R_S +5 %, worst of
50/60 Hz. The shed comparator U78 has a threshold band of 16.95–19.05 V.

| Rail state | Rail W | Valley V | Margin to 19.05 V |
|---|---|---|---|
| At the 3.0 VA cap, no foldback | 1.271 | 17.52 | **−1.53** |
| REST dark | 0.357 | 21.06 | +2.01 |
| REST awake (branch folded to 0) | 0.679 | 19.74 | +0.69 |
| REST awake + hold-up recharge | 0.855 | 19.07 | **+0.02** |
| REST awake + continuous 21 dBm TX | 2.021 | 14.70 | −4.35 |

The throttle alone can't keep the shed from asserting at 17.5 VAC: at
the cap the valley is below the shed band.

**Proposal: foldback.** A second amplifier (an OPA388, or a spare
OPA4388 section if the schematic has one) sets the throttle reference to
min(I_CAP, k × (V_tap − V_FB0)). V_tap is the same 0.1 % divider tap as
U78, and V_FB0 = 1.05 × V_LL, so the two thresholds track. The branch
power falls to zero before the shed threshold.

| V_LL corner | V_FB0 | Branch W awake at 17.5 VAC | Branch W dark | Floor time from Full, S5 EOL | Dark recharge |
|---|---|---|---|---|---|
| bottom 16.95 | 17.89 | 0.493 | 0.815 | 372 s | 13.8 min |
| nominal 18.0 | 18.99 | 0.196 | 0.518 | 164 s | 13.8 min |
| top 19.05 | 20.10 | 0.000 | 0.231 | 118 s | 27.3 min |

At 17.5 VAC with foldback:
- **No shed from the buffer**, provided the hold-up is not recharging
  (+0.02 V margin with it). Firmware should hold CHG_INH at low line;
  the v0.5 pull-up already does this at reset.
- **Design point A is degraded at 17.5 VAC** on the top corner: 118 s of
  floor instead of 310 s. C still passes (27.3 min). Proposed: A and B
  are guaranteed from 20 VAC; 17.5 VAC is a supported but degraded UI
  supply. UX and lead to accept.
- Continuous TX still trips the shed (Gate 2a convention, unchanged).
  With Q-W5 accepted, a shed only stops charging, so the screen stays on.
  The lead may treat the shed at continuous TX as invisible.
- The ±0.5 % relative error between V_FB0 and V_LL is an estimate
  (comparator offsets, second divider) [E]. It is set at schematic.

## 8. Margins on the branch nodes (buffer.out §8)

- V_SUP (boost output) band 2.919–3.106 V. V_BR unthrottled min 3.335 V.
- U95 comparator: +0.064 V above V_SUP max, +0.115 V below V_BR
  unthrottled.
- BQ25173 headroom at the top of charge: 3.335 − 1.45 Ω × 0.165 A =
  3.095 V, against 2.530 + 0.175 V needed. OK.
- TPS61169 VIN 2.7–18 V (unchanged part). Its input min of 2.919 V is
  above 2.7 V.
- Heat:
  - Q90 dissipates 0.214 W worst.
  - U93 dissipates 0.402 W worst (store at cut-off) and about 0.25 W
    averaged over a 14 min recharge.
  - Both are new heat sources: ≥ 25 mm from the sensor, and hw-firmware
    needs a self-heating term for "charging".
- V_SYS: unchanged from Gate 2a (U2 still fed from VBUCK).

## 9. Q-W6: PIR

| Item | EKMC1603111 (Gate 2a) | **EKMB1303111K (proposed)** |
|---|---|---|
| Series | EKMC standard | EKMB WL (low current), long distance |
| Range / angle | 12 m | 12 m, 102° × 92° [Newark listing; Panasonic PDF blocked, unverified] |
| Standby current | **170 µA** (the BOM said 1 µA: error) | **6 µA** |
| Supply | 3.0–6.0 V | 2.3–4.0 V |
| Package | TO-5, 3 pin | same 2D drawing (ast-ind-250526) |
| Stock (findchips 2026-12-11) | LCSC 80 | **Thin**: RS 3 ($23.30), TME 1 ($15.92), Newark 0 (CAD 19.67 @ 50), Sager 0 ($17.64 @ 50) |

- GPIO56, PIR_OUT, interrupt, always on, including dark and screen sleep.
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
| U93 BQ25173DSGR | 1.50 | [E]; only broker offers seen; TI.com/Digi-Key not retrievable |
| U94 TPS61021ADSGR | 0.98 | TME |
| U95, U96 TLV7011DCKR | 2 × 0.35 | LCSC (Gate 2a row) |
| L90 XFL4020-102MEC | 2.47 | Coilcraft direct |
| R90 20 mΩ 0.5 % | 0.30 | [E] |
| C90 HV1840-2R7606-R | 6.35 | Richardson RFPD @ 1 |
| Passives | 0.50 | [E] |
| **Buffer subtotal** | **≈ 18.8** | |
| PIR change (EKMB1303111K − EKMC1603111) | +10.1 | TME 15.92 − 5.83 |
| **Total delta** | **≈ +$29 per unit** | |

This is the parts-only delta at qty 10. Rolled up with
`hardware/bom/tools/bom_totals.py` (builder.mi, 2026-12-11), including
extended-part fees and attrition, option E all-in per unit goes:

| Qty | Before (#3 @ 45afacd) | After (this branch) | Delta |
|---|---|---|---|
| 2 (Q-C1 basis) | $517.86 | **$566.04** | +$48.18 |
| 10 | $335.37 | **$368.66** | +$33.29 |
| 100 | $255.87 | $283.75 | +$27.88 |

At qty 2 most of the jump is ten new unique extended parts at $3 each
spread over two boards, plus the small-quantity premium. These are model
figures, not quotes. Flagged to the lead: this exceeds the accepted ~$518
(Q-C1) and the original ≤ $500 target.

## 11. Screen sleep

- Panel sleep-in (ST7701S `SLPIN`) plus CTP monitor mode while dark:
  0.005 W [E]. Datasheet currents were not retrieved.
- The backlight is off in sleep (BL_EN_out low, boost off). The branch
  then only charges.
- Wake sources: PIR (GPIO56), touch INT, ALS, and the recovery button.
  The panel's wake time from sleep-out is the panel datasheet's figure
  (to confirm at schematic) plus the boost start-up.

## 12. Open questions

| ID | For | Question |
|---|---|---|
| Q-B1 | mechanical / UX / lead | +5.5 mm of depth for S5 (or a back-zone re-plan)? Otherwise S2/H1 with the trade-offs in §6. |
| Q-B2 | lead | Cap definition: steady state after a boot exemption (or a 60 s rms window); single-fault ≤ 5.1 VA. |
| Q-B3 | lead / reviewer | Accept the logic changes in §2.3 (BL_EN_out without SHED; RUN_ON_AC gating). |
| Q-B4 | lead / UX | Foldback and the 17.5 VAC degraded-UI statement (§7). |
| Q-B5 | lead | Lithium-class H1 only with specialist review; propose not pursuing it unless depth is refused. |
| Q-B6 | lead | 2.0 VA is not achievable with this board (REST alone exceeds it). Close the stretch target? |
| Q-B7 | hw-firmware | ADS7953 CH13/CH14 spare? GPIO56 wakes from light sleep? CHG_INH held at low line; "charging" self-heating term. |
| Q-B8 | lead | **BT1 correction:** SCCT30B156SRB is Kyocera AVX 15 F **2.7 V**, not "Eaton 3.0 V" as in Gate 2a. VCHG 2.5 V stays inside the rating. Corrected on this branch (BOM row 15, parts-selection cell row); hw/g2a-parts @ 45afacd still has the old text. |
| Q-B9 | lead / Stefan | Cost: all-in $566 per unit at qty 2 (was $518 under Q-C1), $369 at qty 10 (§10). The PIR change alone is +$10 per unit. |
| — | all | Prices/stock: Digi-Key, Mouser and TI.com were not retrievable; broker listings are not purchase paths. Every [E] price is to be confirmed. |

## 13. Sources (accessed 2026-12-11)

- TI TPS61094 SLVSFH6C (Dec 2021); TPS2553 SLVS841G; BQ25173 SLUSDY6
  (Nov 2021); TPS61021A SLVSDM0 (Jun 2016); INA186 SBOS318B; OPA388
  SBOS777D; TLV7011 (ti.com PDF); LMR38020 SNVSC40E. All from ti.com
  (text on builder.mi `~/g2a/buf`).
- Eaton HV series ELX1152; HS hybrid ELX1160; Kyocera AVX SCC series
  (findchips listings and the Eaton PDFs on builder). Taiyo Yuden
  LIC1235RS3R8406 spec sheet.
- Panasonic EKMB1303111K: Newark and findchips listings; the Panasonic
  PDF was blocked [unverified].
- Distributor prices and stock: findchips.com search pages, 2026-12-11
  (raw HTML kept outside the repo).
