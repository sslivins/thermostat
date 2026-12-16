# power-architecture v7.6 → v7.7 delta (draft, hw-electronics)

Status: **draft for the lead** (issue #3, review-1 finding 13; routing
comment 7633200878). This file proposes text changes to
`docs/power-architecture.md` v7.6 on `main` @ 0befcca. It does not edit
that file. Each item names the v7.6 location, the proposed text and the
evidence (parts-selection v0.4 §14 and v0.5 §15, `hardware/power/`). Items marked
**(G#)** are Gate 1 changes that need the lead's ruling first
(parts-selection §14, Q-E22). Nothing here has been measured.

## D1. Baseline MCU/display (architecture-level)

- **Where:** §1 "Kept" row (≈ line 120: "S3 + QSPI baseline"), §2.2 rail
  rows, §9 self-heating.
- **Change:** baseline is option E: ESP32-S31-WROOM-1U-N16R16V driving
  the Newhaven NHD-4.0-480480AF-ASXP-CTP over RGB565 (HV mode); the frame
  buffer is in PSRAM, so the display has **no own frame memory**: a
  stalled MCU leaves the panel without refresh. Stale-image rule: on WDO,
  BL_EN_out and RESETX go low in hardware (parts-selection §14.7).
- **Evidence:** Stefan #3 7632669609; parts-selection §3.9, §14.7.

## D2. Rail terms and VA (§2.2, lines ≈ 234–314)

- Replace the S3 rail table with the E envelope terms, each tagged B
  (datasheet bound) or E (estimate): CPU 0.198, sensors 0.033, TPSI 0.082,
  logic 0.010, panel logic + CTP 0.247 (B), RGB 0.080, charging 0.176 (B),
  TX 1.369 (S31 11b 21 dBm 377 mA typ + 10 %), backlight 1.120 W
  (140 mA × 6.8 V / 0.85, B). Envelope 3.315 W.
- VA: **steady 6.87 VA, 200 ms return 13.91 VA, 10 s return 7.07 VA**
  (330 µF); 6.86 / 17.67 / 7.24 (560 µF). The 4.5 VA limit is
  **open** (Stefan) for each of: no-return steady, one-return 10 s and the
  200 ms window. No control is credited before a valid configuration is
  read; reset defaults are the SP-safe values (Q-E18 ruling).
- Retire "stack TX caps are defence in depth only" for E: TX_CAP is a
  firmware-configurable control (Q-E15), credited only where a later
  ruling says so. Retire "charge inhibit: hot cell only" (line ≈ 405):
  CHG_INH is also a VA/low-line control, and the hardware shed (D5)
  pauses charging.
- **Evidence:** `hardware/power/envelope.out.md`; parts-selection §14.6.

## D3. §2.3 PTC (line ≈ 324) (G4 withdrawn in v0.5; coordination change proposed)

- **Hold:** keep "hold ≥ 0.35 A at 40 °C" and add the E evidence: the
  highest steady input current the hardware can hold is **0.373 A rms**
  (full envelope just above the shed, 18.5–20.5 VAC); at 17.5 VAC the
  shed holds the lower state. PTC1 = Bourns **MF-MSMF050/60X-2** (0.44 A
  hold at 40 °C). MF-R065 (v0.4 G4) withdrawn. Bridge MBRA1H100 →
  MBRS2H100T3G.
- **Trip (proposed, lead rules):** replace "trip ≤ 0.9 A" with "PTC1
  trips on a downstream short at the 17.5 VAC / 5 Ω minimum current
  (≈ 1.0–1.08 A) at 0 °C ambient", met by a thermal coupling R_S → PTC1
  of **2.7–7.5 °C/W** [estimate; enclosure internal ≤ 50 °C]. Without it
  the PTC may not trip at 0 °C and R_S runs at ≈ 10 W (3 W part). Add the
  30 VAC short energy in R_S (≈ 215 J vs AC03 150 J overload test) to the
  inrush/rating checks (Q-E21).
- **Cut-off bounds unchanged:** the ACS taps R/C upstream of PTC1; a
  tripped PTC passes ≤ ≈ 0.22 W, below the ≈ 0.71 W minimum input, so PF
  → AC_FAIL gives the same ≤ 2.603 s backup bound from the trip; the
  ≤ 1.63 s chain is untouched.
- **Evidence:** `lowpk_ptc.out.md` F; parts-selection §15.4; MF-MSMF Rev
  BE 09/26; MF-R Rev AR 09/26; Vishay 28730 / 28909 Rev 05-Dec-2024.

## D4. §3.1 topology (lines ≈ 398–420) (G1, G6)

Proposed figure text:

```
BUCK LMR38020FSDDAR 3.45 V ─┬─ VIN TPS61094 ── VOUT = V_SYS ── MCU, panel logic, logic, V_DRV
  (VBUCK)                   │     EN ◄── VIN_OK ∨ RUN_HOLD
                            │     MODE ◄── ¬RUN_ON_AC  (0 = forced buck with AC; 1 = auto on loss)
                            │     SUP ── Q_CELL ── C_HU 15 F
                            │            ▲ open = M18 ∨ ((CHG_INH ∨ LL_SHED) ∧ RUN_ON_AC ∧ VIN_OK)
                            ├─ TPS61169 backlight (moved from V_SYS)
                            └─ VIN_OK supervisor
RUN_ON_AC = AC_OK ∧ PF_OK
```

- Replace "MODE ◄── 100 kΩ to V_SYS" and "BUCK 3.50 V".
- **Why:** no OSEL works in auto mode with AC present: OSEL 3.3 V needs
  VIN ≥ 3.549 V (buck max ≥ 3.66 V, over the S31 3.6 V abs max); OSEL
  3.0 V boosts to 2.94 V min, under the supervisor max 3.137 V. There is
  no 3.2 V setting. Forced buck: V_SYS 3.200–3.533 V (+50 mV to P8 3.15 V,
  +67 mV to 3.6 V). SLVSFH6C Tables 7-1, 7-4.
- **Evidence:** `rail_e.out.md`; parts-selection §14.3.
- **Bench:** P-MODE, P-START (bench-plan delta).

## D5. Low-line shed (new §3.7) (G2, G3)

- TLV7011 on a V_bus divider against VREF: LL_OK = 0 below V_LL 18.0 V
  (band ±5.8 % allocated). LL_OK̅ presets the LL_SHED latch (1G74); SUP_OK
  and WDO also preset it (reset default = shed). SHED forces the backlight
  off and pauses charging. Firmware clears it only by a BL_EN rising edge
  with LL_OK = 1.
- **Guarantee text (replaces the unconditional 17.5 VAC no-trip
  wording, lines ≈ 857–874):** "At 17.5 VAC rms (source EMF, 5 Ω), for
  both cap fits, PF does not assert at cold start, watchdog reset,
  reconnect, abrupt sag from 24 VAC at any phase or slow sag, with no
  firmware action; the screen is dark and charging paused in that state.
  Worst margin to PF max +0.43 V. LOWPK per the 17.5 VAC convention
  ruling (Q-E23)." Keep "17.5 VAC supply operation" separate from new-call
  admission (control-spec). **v0.5:** superseded by the D11 statement
  (no AC_FAIL at all at 17.5 VAC).
- **Evidence:** `lowline_dyn.out.md`, `lowline_band.out.md`.

## D6. §3.2 energy and admission constants (lines ≈ 422–559) (G5)

- Stage loads: 2.019 W for ride-through/flash/persist (no shedding
  credit; backlight on VBUCK). R_path 0.25 Ω (ESR 0.15 + Q_CELL 0.10),
  η 0.85 at the coincident current.
- From the ready floor 2.2725 V: true reserve after persist **37.2 %
  (8.98 F) / 31.0 % (8.2 F)**; Eq. 4 margin +0.133 / +0.089 V. Lowest
  start OCV for ≥ 25 %: 2.2034 V. Minimum C_eff 7.58 F.
- V_STOP 1.9457 V; ΔV_lb 16.9 mV; no-RING_VALID V_STOP 2.0164 V. The HA
  attempt is cut from the ready floor and completes only from ≥ 2.55 V:
  best effort, non-gating.
- **B4:** flash + persist energy allocation **1.817 J** (0.9 s at
  2.019 W), limit 2.602 J (1.289 s); was 1.23 J.
- A hold-up TX cap is min(hold-up, site, low-line) and never relaxes a
  stricter cap.
- **Evidence:** `holdup_e2.out.md`; parts-selection §14.5.

## D7. §4.2 PF timing and bulk cap (lines ≈ 771–782, 840–880)

- C_bulk: 330 µF EEU-FR1J331 fitted; 560 µF EKZN630ELL561MK25S second
  footprint, **DNP** pending Q-E20.
- Backup bound 2.603 s holds for 330 µF only at the Gate 1 slow corner
  (P_in ≥ 0.307 W at 30 VAC; 0.383 W at 33 VAC). 560 µF needs ≥ 0.521 /
  0.650 W. E's minimum P_in with ACS stuck present must be established
  (P7) before the bound is re-affirmed. The approved bound is not
  changed by this delta.
- Inrush (step bound): 330 µF 0.33–0.40 J, 0.040–0.049 A²s, 4.9–5.4 A;
  560 µF 0.56–0.68 J, 0.068–0.082 A²s. Part ratings (AC03 pulse, bridge
  IFSM, fuse I²t, cap ripple) are open (Q-E21).
- **Evidence:** `pf_inrush.out.md`.

## D8. §5 latches (lines ≈ 1146–1297)

- **Correction:** "share one 74LVC2G74" (≈ line 1285) is wrong: the
  SN74LVC2G74 is one flip-flop (SCES203Q). Each witness and latch is its
  own SN74LVC1G74: ARM, GAP, WDT_RST, ACF_SEEN, LL_SHED, M18. The W5
  proof cases (lines ≈ 1186–1201) are unchanged.
- Add BODY_OK to the ARM clear term: OK_ALL = WDO ∧ SUP_OK ∧ HT_OK ∧
  BODY_OK. Body-detect circuit and truth table: parts-selection §14.1.
  Loop open → load current zero ≤ 3.19 ms.
- 165 byte 1: bit 2 BODY_OK, bit 3 LL_SHED, bit 4 MODE.

## D9. FMEA rows (§10, lines ≈ 1600–1640)

| ID | Failure | Effect | Detection | Result |
|---|---|---|---|---|
| FM-new1 | Body-detect node pull-down open | BODY_OK stuck 1: removal not detected | P-BODY at build; inspection | latent; needs a second fault (body removal under load) |
| FM-new2 | DET_A–DET_B short on the main board | loop bypassed | P-BODY | latent |
| FM-new3 | TLV7011 output stuck high | no shed: low-line PF trips return | P-LL | as Gate 1 without the shed |
| FM-new4 | TLV7011 output stuck low | screen dark, no charge | firmware sees LL_SHED = 1 with V_bus high | fail-safe, UX fault |
| FM-new5 | MODE stuck 0 (forced buck) on AC loss | no boost: V_SYS collapses on AC loss; outputs still off by hardware | P-MODE | hold-up lost; safety unaffected |
| FM-new6 | MODE stuck 1 with AC present | auto mode: bypass not guaranteed, V_SYS may sit at boost target | P-MODE | functional |

## D10. Pin table (§11, lines ≈ 1724–1738)

- Replace with parts-selection §14.7 (E): 0 spare GPIO; board ID on
  ADS7953 CH12; DCX on GPIO43.

## D11. LOWPK retune and the 17.5 VAC statement (v0.5; lead ruling 7634817587, Q-E23 (a))

- **Where:** §2.2 low-line bullet (lines ≈ 277–290), §4 table (line ≈ 752),
  §4 cut-off chain (≈ 777), §4.1 P3b threshold-edge text, §4.2 LOWPK
  corners, §10 FM15 (≈ 1625), §11 thresholds (≈ 2060), summary (≈ 2120,
  2155, 2189).
- **Change:** LOWPK **16.0 → 14.5 VAC rms-eq ± 3 % (14.06–14.94)**, timer
  12.5 ms ± 10 % unchanged. Replace "1.0 VAC margin" with "+0.85 V margin
  to the worst terminal peak at 17.5 VAC EMF behind 5 Ω (15.79 V rms-eq,
  both fits, every hardware-reachable state, steady and abrupt sag)".
- **Statement (replaces the 17.5 VAC guarantee wording):** "At 17.5 VAC
  rms (source EMF, 5 Ω source), both cap fits, every hardware-reachable
  state, at cold start, watchdog reset, reconnect, abrupt sag at any phase
  and slow sag, with no firmware action: no PF (margin +0.43 V), no LOWPK
  (+0.85 V), no DEAD, hence no AC_FAIL. Below 14.94 VAC (terminal) a
  supply may be treated as lost; below 14.06 VAC it will be."
- **Unchanged:** genuine-loss detection (≤ 12.5 ms + 10 % after the last
  good peak), the ≤ 1.63 s chain and the 2.603 s backup bound.
- **Flags:** LOWPK minimum 14.06 V vs the 12–14 VAC contactor-dropout
  range (was 15.52 V); DEAD fallback 1.98 ms is 0.21 ms short at 50 Hz
  (+0.15 ms at 60 Hz); C-open residual must stay < 14.06 V rms-eq (ACS
  input impedance, Gate 2b).
- **Firmware constants 16 → 14.5 VAC** (same terminal waveform): the
  TS_R/TS_C AC-presence cross-check, `no_ac` V_AC threshold and `NO_AC`
  classification. power-arch ≈ 777, 1423, 1625, 1809, 1820; control-spec
  85, 137, 595, 695, 1098, 1113, 2528, 2565. `low` 18.7/19.2 VAC
  unchanged. Firmware brief needed.
- **Alternative not proposed (b):** keep 16.0 and raise the supported
  minimum to ≥ 18.9 VAC.
- **Evidence:** `hardware/power/lowpk_ptc.out.md` A–E; parts-selection
  §15.1.

## D12. CHG_INH default (v0.5; Q-E26)

- **Where:** §3.1 / §11 pin table (CHG_INH row), D4 figure.
- **Change:** CHG_INH **10 kΩ pull-up to V_SYS: inhibit by default**
  through reset and boot; firmware drives 0 to allow charging. Reason:
  LL_SHED is preset only by POR (SUP_OK) and WDO, so a software/panic
  reset would otherwise resume charging through boot.
- Hand-over unchanged (Q_CELL closes on AC loss via RUN_ON_AC).
- **Evidence:** parts-selection §15.2, §14.7.

## D13. P1(g) target (v0.5)

- bench-plan P1(g): "V_bus ≥ 14.4 V" → **"V_bus min ≥ PF max + 0.4 V
  (14.31 V)"**. Prediction +0.43 V (330 µF, V_LL band bottom).