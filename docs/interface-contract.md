# Interface contract v0.9-draft (board side)

v0.9-draft (**CR-3: radar in, PIR out**; issue #8, CR-3 revision 7
approved for application at #8 7678378510; Stefan's decision on #8:
radar only, the PIR removed with no footprint and no fallback). Record:
docs/cr3-radar.md (revision 7); parts-selection §31; bench delta
docs/deltas/bench-plan-v9.0-cr3-radar-delta.md. Major bump.

- **Added:** Acconeer **A121** 60 GHz radar (U110) chip-down on the B17
  tab, with an **STM32L431CBU6** companion (U111) running Acconeer RSS;
  1.8 V island (U112 TLV75518P) from VBUCK on the sensed side of R90;
  I²C buffer U113 TCA9803 (companion at 0x52); RADAR_WAKE level shifter
  U114 SN74LVC1T45; arming supervisor U115 TPS3808G01 (RADAR_ARM, MR̅ =
  RUN_ON_AC, t_D 1.24–4.75 s); enable AND U116 (**EN_LDO = RADAR_EN ∧
  RADAR_ARM ∧ RADAR_LATCH**); enable latch U117 **SN74LVC1G74DCUR** (VSSOP-8 on V_SYS; D = PRE̅ = V_SYS,
  CLK = RADAR_EN, CLR̅ = BRANCH_ON, so a shed keeps the island off until a fresh
  firmware edge); crystal Y110; sense links R117/R118; back absorber
  MISC31 (ABS-P). **GPIO56 = RADAR_EN**; **165 byte 1 bit 7 = RADAR_WAKE**.
- **Apply review r1 (#8 7678661179):** U117 named as SN74LVC1G74DCUR with
  its wiring here and in §11a; §12a holds aligned to the lead rulings
  (#8 7677786378): H-CR3-ISO tightens the wake rule only, H-CR3-ABS needs V-0
  or the absorber outside the flame argument, H-CR3-FS is Gate 2b; H-RAD now
  requires P-CAP4-R (≤ 19 ms settling, sliding-window VA with the radar
  running); ABS-T is a reserved envelope only. Bench v9.0 (UX #8
  7678734022): P-RAD1 adds a dye-black, carbon-free PC coupon as the first
  fallback; P-RAD2 adds informative T7 (side approach along the wall at
  0.5 m) and T8 (pet height).
- **Apply review r2 (#8 7678888921) and Stefan's decisions (#8
  7678969413):** H-RAD requires **P-CAP4-R** (normal runs: ≤ 19 ms
  settling, 16 / 3.25 VA) and **P-CAP3-R** (UI-branch faults: 17 / 5.1 VA)
  with separate stop limits; P-RAD2 and H-CR3-ISO carry Path N (nominal
  dB limits) and Path F (recorded miss, tighter wake rule, 0 rear or
  through-wall wakes, front ≤ 0.8 s); H-RAD-REG is an owner sign-off
  (Stefan's recorded go-ahead before first RF operation); §11 radar row:
  line VA per screen state with the new FW-RADAR-VA ordering (the REST +
  peak ≤ 1.232 W argument is withdrawn); P-RAD1 adds the 1.2 mm bevel
  coupon (Q-ID-R1); §2/§6 B17 add the A121 package datum (5.20 ∥ x,
  5.50 ∥ y, 180°) and the ABS-P stack (1.46–1.76 mm) and coverage
  rectangle (#8 7679169822).
- **Apply review r3 (#8 7679269420) and Q-R15 (#8 7679422389):** §11
  line cap and radar row: the single-fault load is corrected (continuous
  RX), giving 5.712 VA from 1 s without the radar (was 4.996); not met,
  new hold **H-VA-FAULT** (lead decision; options O1–O3). FW-RADAR-VA is
  an invariant over every panel-load rise and radar restart (fresh
  boot-count/sequence ACK or RADAR_EN low; companion boots in IDLE;
  RAD-VA1…VA5). §6 B17: no ABS-P coverage exception (Q-R14); E-plane stays
  [verify] with a P-RAD1 E/H cut. §12a H-CR3-ISO: Path F entry on any
  rear-side miss ((a), (b) alone, rear WAKE in T4–T6), deadline 0.5 s +
  T_c (≤ 0.8 s). §2 F5 / §7: anchors at (±41.5, −37).
- **Removed:** the PIR (was U36), its spacer and option S, PIR_OUT, the
  B17 lens envelope and exposure rules, the Ø 15.6 opening and P-PIR1.
- **Touched sections:** §1 tab note; §2 B17 and F8 note; §6 B17, B18,
  heat sources; §7 front tab row; §8 radar bullet; §10 FX-RAD; §11 radar
  island row; §11a RADAR_EN and RADAR_WAKE rows; §12 Q-M7, open items,
  status bits; §12a H-RAD, H-RAD-REG, H-CR3-ISO, H-CR3-FS, H-CR3-ABS.
- **Not changed:** §11b DU1–DU10, §11c HU1–HU14, every existing
  threshold, GPIO57 and bit 5 (H-PFBIO), the F6 ±31 rule (the radar
  takes the +31 position). Earlier changelog entries that mention the
  PIR are history.

v0.8m-draft (contract change requests against frozen v0.8l; lead #5
7665626318; wording and firmware constants only, no electrical change):
- **CR-1 (Q-FW-56, DU8):** the re-arm is qualified on ADS7953 CH1, which
  the MCU can read, instead of LL_OK, which it cannot. The ruled
  CC_V_BUS_ABOVE_LL = 16.85 V was checked and does **not** imply LL_OK
  across all tolerances (−10.9 mV against the U78 rising-threshold max with
  divider TCR and ageing [E]); the re-arm uses **CC_V_BUS_REARM = 16.90 V**
  (+38.9 mV), plus an LL_SHED read-back that restarts the qualification.
  Per-shed bound 373 ms for clean recovery (replaces 293 ms; DU6 17 sheds); v0.8m-r1 (#3 7665751699): one retry (N_R = 1) makes it 713 ms (DU6 9 sheds), then a persistent shed with BL_EN low; v0.8m-r2 (#3 7665800275): an absolute backlight-on deadline T_BL_MAX = 800 ms from shed detection, not extended by qualification restarts, bounds a stalled qualification; v0.8m-r3 (#3 7665847894): fail-dark on stale status (15 ms poll watchdog drives BL_EN low; SHED never declared clear without a valid fresh read-back); ≤ 816 ms, 0.0986 J per shed, DU6 7 worst-case sheds. §11a,
  §11b DU6/DU8; hardware/power/cr1.py.
- **CR-2 (Q-FW-57, Q-FW-59; HU5, HU13 (e), HU14):** a cross-check taken
  with Q_CELL closed stays valid until expiry (a)–(d), whatever Q_CELL does
  afterwards; hardware LL_SHED is a named HU13 (e) block and maps to
  XC_BLOCKED_INH. §11a CH2, §11c.
v0.8l-draft (parts round 14, reviewer #3 7659267802; lead ruling): **PIR
exposure option S is the only operative baseline**: a required 1.25 ±
0.05 mm insulating TO-5 spacer under the PIR seat and a flat chin (outer
face z 29.4); mechanical boss-tip-to-outer-face tolerance ≤ ±0.50;
opening ≥ Ø 15.6 at the chin face. **Option M (local face step) is
non-operative** (record only). §6 B17, §12 (mechanical handoff), parts
§30, BOM U36 assembly note.

v0.8k-draft (parts round 13, reviewer #3 7659126132): **PIR lens
exposure** is a contract requirement: apex above the outer face plane
around the PIR opening **≥ 1.0 mm at worst-case stack-up** (Panasonic
drawing ast-ind-250527 rev 1.0, Notes 1–2, as read by the reviewer) and
**≤ 3.0 mm protrusion**. The nominal 0.7 mm at the flat z 29.4 chin
does not meet it. Mechanical owns the opening; electronics gives two
compliant options with stack-ups (§6 B17, parts §30): **M**, a local face
step to z 28.25, or **S**, a 1.25 mm PIR spacer on the board (v0.8l: S
ruled; M non-operative). **F6
coordinates are ruled ±31**: PIR centre (+31, −46.05) on B17 x +25 … +37,
ALS and its chin window centred at x −31 on B3, SW1 and the underside
pinhole unchanged at x −32 (F-table B3/B17, §6 B3/B17/B18).

v0.8j-draft re-selects the PIR (lead #4, chin-band fit): **EKMB1207112**
(Panasonic WL low-profile type, black lens, 5 m, 2 µA, digital; fallback
EKMB1107112, the 1 µA version on the same drawing ast-ind-250542), parts
§29. Lens envelope Ø 11.0 max, apex 10.9 mm above the board front face
(§6 B17). The v0.8i black EKMB1303112K is withdrawn: its long-distance
lens (Ø 20.7, ≥ 7.1 mm exposed) does not fit the 19.4 mm chin band. F6:
mirroring the ALS and PIR at ±31 mm has no routing or clearance conflict
(§6 B17, parts §29.3); made the only baseline in v0.8k.

v0.8i-draft also moved the PIR to the black-lens EKMB1303112K (fallback
EKMC1603112; lead #3 7658626938, parts §28); withdrawn in v0.8j.

v0.8i-draft (delta round 11, parts-selection v0.9i §27; reviewer #3
7645666647, lead #3 7656848271): **§11 Fault protection** closes the
AC-to-cycle-average calibration with a direct phase-resolved bound over
the admitted F1 kernel class: worst r ≤ 1.056 of the lemma ∫i², so
E_RS ≤ 67.7 J, covered by the carried 87.0 J (envelope unchanged).
§12a H-RS adds the kernel-class premise (both copies). **§11c HU12** adds
the missed-poll rule (Q-FW-54: a poll gap > 15 ms restarts the dwell).

v0.8h-draft (delta round 10, parts-selection v0.9h §26; reviewer #3
7645557900): **§11 Fault protection** applies the round-9 lemma to the
per-cycle RMS history (the 2.773 In floor is a per-cycle RMS value, not
an instantaneous floor) and adds the start and end partial cycles:
E_RS ≤ 71.2 J (was 64.8 J), still below the carried 87.0 J; envelope
unchanged (PL1 ≤ 110.6 °C at 0.379, T_TCO1 ≤ 210 °C).

v0.8g-draft (delta round 9, parts-selection v0.9g §25; reviewer #3
7645381608): **§11 Fault protection** adds the cumulative residual bound
for one fired event that changes band during clearing: E_RS ≤ R_S,max ×
k_F × (2.75 In)² × 10 s + arc = 64.8 J, below the carried 87.0 J, so the
v0.8f envelope (PL1 ≤ 110.6 °C at 0.379, T_TCO1 ≤ 210 °C) stands.
Interrupted-clearing sequences are open item Q-R9-1.
Lead ruling Q-R9-1 (#3 7645523629): in scope as Gate 2b hold
**H-RS-PULSE** (§12a), with the P-RS (g) interrupted-clearing pulse train
as a release blocker (PL1 ≤ 118 °C, T_TCO1 ≤ 210 °C, unit ends safe).

v0.8f-draft (delta round 8, parts-selection v0.9f §24; lead ruling #3
7645182839): **§6 / §7** take mechanical fallback (C) (mech/g2a-concept
@ 0621723, mechanical-concept v1.5 §14.13) as the baseline: 0.3 mm Al
shield in a 1.0 mm top-wall recess, R_S + TCO1 group −0.5 mm in y
(envelope y +33.0 … +48.0, plate pocket y +36.5 … +49), C_bulk body
y +20.0 … +30.0; PL1/rise ≤ 0.379. **§8** names LEXAN EXL9330S as the
FR-PC candidate (O28). **§11 Fault protection** takes the round8 bound:
in-scope fired topology = main-bridge diode short with a healthy crowbar,
analytic residual ≤ 87.0 J (band C), joint PL1 ≤ 110.6 °C vs the 118 °C
line and the 123 °C limit, TCO1 T_m ≥ 210 °C. **§11c HU12** adds the
wait to the first enabled poll at the off-grid 1666 ms resume (≤ 1786 ms;
allowance never below one poll).

v0.8e-draft (delta round 7, parts-selection v0.9e §23; lead rulings #3
7644865675 and Q-R7-1 7644897384): **§11 Fault protection** takes the
one-fault scope (crowbar-failed transitions with an R_S fault are double
faults, out of the analytic envelope), the joint prehistory × residual
bound (PL1 ≤ 117.6 °C vs 123 °C, T_m ≥ 200 °C; superseded in v0.8f) and **§8** enclosure FR-PC
HDT(0.45 MPa) ≥ 138 °C. **§11b DU5** adds the late-ready case (radio timer
110 ms, cap 150 ms; BL_EN on a fresh valid sample). **§11c HU12** states
the fault deadline (resume + allowance + 100 ms + one 10 ms poll: ≤ 1841 ms
after AC return).

v0.8d-draft (delta round 6, parts-selection v0.9d §22; lead rulings #3
7644523076 and Q-R6-1 7644626225): **§11 Fault protection** takes the
round6 closed-form envelope and the fault-path criterion (R_S sacrificial;
PL1–4, no flame, unit ends safe), TCO1 Tf ≤ 98 °C, f ≥ 0.90, τ_T ≤ 10 s,
T_m ≥ 190 °C (superseded in v0.8e: 200 °C), fired prospective 31.0 A, and the **H-RS-ST** self-test
(§12a). **§11b DU5** defines valid, stale and missing VBR_OK samples and
the lead-approved ≤ 110 / ≤ 150 ms urgent-radio deferral. **§11c HU12**
resumes the comparison ≤ 1666 ms after AC return and fixes one mismatch
clock.

v0.8c-draft (delta round 5, parts-selection v0.9c §21; mechanical concept
v1.4 @ a7a8ff3): **§11 Fault protection** takes the round-5 band envelope,
thermal envelope and TCO1 window (fired ≥ 3.55 In half / 4.32 In full;
fired residual ≤ 49.5 J; τ_T ≤ 20 s, superseded in v0.8d). **§11b** DU3 legal set is the one
traffic rule (2 × 6 ms stress-only), DU5 uses the **VBR_OK** input with a
≤ 110 ms service bound and a 150 ms timeout, DU9 runs for the rest of the
session. **§11c** adds HU13 (cross-check deadline) and HU14 (HA cause and
automatic recovery) and defines every expiry case. **§11a** adds the CH1
V_bus error budget (E_VBUS 0.23 V, CC_V_BUS_ABOVE_LL 16.85 V), PFB_OK
10 kΩ pull-down with split-power margins, and VBR_OK. §12a H-PFBIO adds
lead ruling 6 (recovery independent of the app). Mechanical v1.4: R_S
shield, FR-PC material and TP-PL limits (§6), O29 crowbar group height,
main bridge x ≤ +40.0, 560 µF footprint dropped (§6, §7).

v0.8b-draft (delta round 4, parts-selection v0.9b §20; mechanical concept
v1.3 @ ed177e2): **degraded-UI table DU1–DU10 (§11b)** and **hold-up
state table HU1–HU14 (§11c)** are the single operative statements; §11
rows point to them. **HOLD_TRIP charge = MODE = ¬RUN_ON_AC** (the
"PF-only loss, no timer" text is withdrawn, §11 PF backup). O18 residual
R_S feed during crowbar clearing and the TCO1 safe operating window
(§11 fault protection). **PFB_OK MCU status input** (§11a, HU12; pin under H-PFBIO; lead #5 Q-FW-49). §12a and parts-selection §18.11 are one
byte-identical register, checked by `hardware/power/consistency.py`.
Mechanical v1.3: F11 R_S + TCO1 shifted +3.5 mm with a 2.0 mm plate
pocket (O24), F6 z, B17 PIR tab, §6/§8 clean-ups (O27), crowbar group,
main bridge and C_bulk placement (§6, §7).

v0.7-draft (delta round 2, parts-selection v0.8 §18): **§11 is now the
single operative baseline (L1–L5 + first-second envelope; parts-selection
§18.1)**; all superseded 18.0 / 20.0 / 21.0 V, 5.40 VA and 3.09/3.22 VA
limit text removed. Outline, datum, holes and slot per mechanical concept
v1.2 §9.1 F1–F13 (§2); J3/J4 under the panel at (0, +23 ± 3) (§5);
LMR38020 + L1 to the front under the panel, R_S in the back top band
(§6, §7); PFB uses Q, RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK (§10, §11); R_S
thermal replica + crowbar (§10, §11); cell thresholds on true OCV
(§11, §11a); **L5 ruled (a) + (d)**: degraded session, urgent-TX caps,
V_RES reserve, re-arm (§11, CH13 in §11a, H-L5a/H-L5b); **Gate 2b holds (§12a)**.

v0.8a-draft (lead rulings #3 7641486846, parts-selection v0.9a §19.9):
**TCO1 thermal cutoff on R_S** with its envelope (§2 F11, §7), §11 fault
protection and degraded-UI rows, §12a H-RS Accept-when (Q5) and new hold
H-L5c.

v0.8-draft (delta round 3, parts-selection v0.9 §19): one operative P40
table (§2), P40 tab values and the single F8 heat rule (§6), F6/F7/F9
details (§7); §11 O18 crowbar ahead of R_S with a self-contained
protection domain, L5 UI_CHG_INH + FW-L5-RADIO + C_VBR, PFB default
bias, cell READY 2.420 / off 2.338 V; **§12a carries the Accept-when
clauses verbatim**.

v0.6-draft (combined-review rework, parts-selection v0.7 §17): 4.3" fallback
removed, Crystalfontz second footprint **unqualified**, slot **19.5 mm**
(§2, §5, §7); BL_EN_out = BL_EN ∧ WDO (§5); boot/strap states and FFC
orientation for flex-up (§5); PFB test points (§10); VA by 200 ms windows,
fuse/R_S, V_LL, cell-ready state (§11); S31 U.FL position and antenna
pull-back (§8). §11 values marked **[lead L1–L5]** wait for the lead
decisions in parts-selection §17.1.

v0.5-draft (fold-in of #6 into #3, parts-selection v0.6 §16, energy-buffer
v0.2): P40 outline (§2); module moved to the back top band, BT1 lower left,
UI store through a board slot (§7, §8); NHD LED-bar edge (§6); TP_VCELL
(§10); 60 Hz only, cap from 1 s, Q-B3 invariant, low-line charge inhibit
(§11); **ADS7953 CH0–CH15 map (§11a)**; open items (§12).

v0.4-draft (issue #6, `docs/energy-buffer.md` v0.1, proposed): PIR is
EKMB1303111K (§6; → black-lens EKMB1303112K in v0.8i); UI store and the buffer heat sources (§6, §7); 3.0 VA cap,
single fault and branch rows (§11); new test points (§10); Q-B1 depth (§12).

v0.3.1 (parts-selection v0.5 §15): low-line row only (LOWPK 14.5 VAC ± 3 %, CHG_INH pull-up).

Status: **proposed** by hw-electronics (issue #3, Gate 2a). hw-mechanical
owns the enclosure side (issue #4, `docs/mechanical-concept.md` v1.2 on
`mech/g2a-concept` @ 5facc26, and `mechanical/`). Nothing here is agreed
until the lead merges both sides. Values marked [estimate] or [unverified]
are placeholders until the schematic/layout gate. Board revision: **rev A
(not yet drawn)**.

This contract assumes the **baseline, option E** (Stefan, #3 comment
7632669609): an **ESP32-S31-WROOM-1U-N16R16V** driving the Newhaven
NHD-4.0-480480AF-ASXP-CTP directly (RGB565), with the FT5426G touch on the
MCU I²C. There is no BT817 (`docs/parts-selection.md` §3.9). **Option D**
(S3 + BT817) is the documented fallback; its deltas are listed in §5. The
4.3" fallback panel is removed (lead #3 7637938767).

**v0.3 changes from v0.2** (review-1 fixes, parts-selection v0.4 §14):
- §4 body detect re-drawn non-inverting; fail-off budget ≤ 3.19 ms; no
  break-current credit.
- §5 exact FFC pin map with DCX (4-line init), LSBs tied low, 4.7 kΩ
  touch pull-ups; D delta updated.
- §7 a DNP 560 µF second footprint in the tall zone (dropped in v0.8c).
- §10 test points for LL_OK, LL_SHED, MODE, DET_A/DET_B.
- §11 VA envelope 6.87 VA; low-line shed and the revised guarantee.
- §12 board revision ID on ADS7953 CH12 (no spare GPIO).

**v0.2 changes from v0.1:**
- Baseline is option E: module, §5 panel interface, §6 heat sources, §7
  heights, §8 radio and §10 FX-RST.
- §11: VA is now E's computed worst case. The 4.5 VA limit is reopened,
  and the low-line PF finding is added.
- §12: the board revision ID goes on the 2 spare GPIO.

**v0.1 changes from v0:**
- MCU/panel changed from P4 + MIPI to S3 + BT817 + RGB.
- Adopted mechanical's P35 outline and holes (lead ruling).
- J2 is now 9 pins, with the body-detect loop at the row ends.
- J1 is the WAGO 2601-3107 (lead ruling).
- SW1 is a side-actuated switch at the button tab.
- PIR and ALS are on tabs (v0.1 history; v0.9 CR-3: the radar replaces the PIR).
- Antenna is a U.FL flex on the inner left wall.
- VA is updated with the real panel.



## 1. Assemblies

| Assembly | What | Boards |
|---|---|---|
| Wall plate | screwed to the wall; carries the field terminal and the plate side of the body contacts | **Plate (terminal) board**, 2-layer FR-4 1.6 mm, 52 × 30 mm |
| Body | panel, main electronics, cell, sensor tab, button/ALS tab, radar tab (v0.9) | **Main board**, 4-layer FR-4 1.6 mm |

Only J1 sees field wiring. The plate board is passive: terminal, contact
pads and the detect bridge, with no polarised components. The power stage
is on the main board.

## 2. Coordinate system, outline and holes

- **Origin:** the plate centre, which is also the box centre. +x is right
  and +y is up, viewed from the front; +z points out of the wall. The z
  datum is the plate face (mechanical-concept v1.1 §4, §8.1).
- **Main board outline (v0.7-draft; mechanical concept v1.2 §9.1 F1,
  `mech/g2a-concept` @ 5facc26; hw-mechanical owns it):**
  **103.6 × 91.6 mm**, x ±51.8, y −39.8 … +51.8, plus the tabs below that
  edge (§6); sensor centre (0, −46.05).
- **Fabrication datum (F1):** board lower-left corner. X_fab = x + 51.8,
  Y_fab = y + 39.8. Placement files use this origin.
- **Mounting holes (F2):** **M2.5, Ø 2.7 mm** at **(±44.3, +36.0)** and
  **(±44.3, −35.0)**, keep-out **Ø 8 mm** on both sides, non-plated and
  isolated. The **top-left position (−44.3, +36.0) is an NPTH with no
  copper**, for a plastic pin plus edge snap: a metal screw would sit in
  the RF keep-out (§8). Fallback lower-right boss at **(+24, −35)** only
  if the Eaton length exceeds 44.0 mm (O17).
- **UI store slot (F1/F7):** routed slot **19.5 mm wide, x +28.25 …
  +47.75, y −31 … +15**. Can body y −28 … +14, leads at y ≈ +17,
  z 3 … 21 (§7).
- **Superseded (P35):** 94.6 × 82.6 mm, holes (±39.8, +31.5/−30.5), Ø 6 ring.
- **P40 is the only layout target** (the ruled 4" panel). P35 values
  are historical.

**Operative P40 table (v0.8-draft; mechanical concept v1.2 §9.1 F1–F13
at 5facc26, copied, not CAD-checked).** Fit and access items remain
holds (#3-6, O17, O21, O22); nothing here is a CAD or hardware result.

| # | Item | Board-side value |
|---|---|---|
| F1 | Outline and slot | 103.6 × 91.6, x ±51.8, y −39.8 … +51.8, plus tabs; EDLC slot 19.5 wide, x +28.25 … +47.75, y −31.0 … +15.0 |
| B2 (P40) | Sensor tab | 12 wide, x ±6, down to **y −50.3**; sensor centre **(0, −46.05)**; isolation slots both sides of the neck |
| B3 (P40) | Button tab | 8 wide, centred x −32 (x −36 … −28), down to **y −48.3**; side-actuated switch SW1 and the underside pinhole at **x −32**, actuator −y; **ALS centre x −31** on the front face (v0.8k, F6 ±31 ruled) |
| B17 | Radar tab | **v0.9 (CR-3):** 12 wide, **x +25 … +37, from the board bottom edge (−39.8) down to y −50.3** (outline unchanged from v0.8k); **A121 (U110) centre (+31, −45.1 ± 0.1)**, 53° E-plane along y (vertical; axis [verify], parts §31); package 5.20 ∥ x, 5.50 ∥ y, placed 180° (docs/cr3-radar.md §2.1); outside the sensor chamber (x ≤ +21.2; tab 3.8 mm clear), clear of the lower-right boss keep-out (x ≥ +40.3; tab 3.3 mm clear). F6 ±31 rule kept: the radar takes the +31 position (CR-3 replaced the PIR there) |
| F2 | Holes | Ø2.7 at (±44.3, +36.0) and (±44.3, −35.0), keep-out Ø8 both faces; top-left NPTH, no pad, no copper (plastic pin + left-edge plastic snap); fallback (+24, −35) only if Eaton L > 44.0 mm (O17) |
| F3 | Front under the panel | panel 77.86 × 81.84 at (0, +3.38); parts ≤ 3.85 mm; J3/J4 at ≈ (0, +23 ± 3); no front parts x ±13, y +42 … +48 |
| F4 | Front outside the panel | ≤ 8 mm |
| F5 | Back, general | ≤ 13.5 mm; ≤ 10.5 mm within Ø9 of (0, ±41.65) and **(±41.5, −37)** (anchors, Q-R15); terminal shadow x ±26, y +1 … +31 no parts; wire bay x ±18, y −19 … +1 ≤ 1.5 mm |
| F6 | BT1 | back face, x −50 … −20, y −20 … −7.5, Ø12.5 along x, flat on the board, **z 5.1 … 17.6** (v0.8b, adopted by mechanical v1.3); **1 mm plate pocket; plate rib at x ≈ −19**; **no heat source in x −51.8 … −10, y −30 … +2.5 on either face** |
| F7 | EDLC | can x +29 … +47, body y −28 … +14, lead pads ≈ y +17 [est], **can z 3.0 … 21.0, plate pocket 2.0** |
| F8 | Heat sources | **y ≥ −21.05 and (x ≤ +9 or y ≥ +34)**, plus the F6 zone (single rule; the v0.5 "y ≥ +36" is withdrawn). **v0.9:** the radar island (U111–U116) is in F8; the B17 tab dissipates ≤ 10 mW |
| F9 | Antenna | flex at x ≈ −52.0, **y +11 … +40, z 3.2 … 11.5** (≤ 8.3 mm high); **no copper, all layers, at x < −35.4 over y 0 … +45, extended to the board top edge (y +51.8) if the flex runs to y +46**; no metal within 17.5 mm |
| F10 | S31 | back face, x −20 … +0.5, y +33.8 … +51.8, 3.2 ± 0.15; U.FL toward −x at ≈ (−17.6, +49.3); coax zone x −35.4 … −21, y +34 … +51.5, back parts ≤ 5 mm |
| F11 | R_S + TCO1 | **v0.8b (mechanical v1.3 O24, group +3.5 mm in x):** back top band, R_S body **x +9.5 … +26.5**, **y +37.5 … +47.5** (v0.8f, fallback (C): group −0.5 mm in y), standoff 1.5 (z 6.1 … 16.1), pads ≈ x **+5.5 / +30.5** [est]. **TCO1** (thermal link, ≤ Ø 4 × 13 allocation) alongside on −y, **x +10.5 … +25.5**, y +33.5 … +37.5, z 9.1 … 13.1, in contact, one sleeve over both; TCO1 pads ≈ x **+7.5 / +28.5**, y +35.5. **Combined envelope x +7.5 … +28.5, y +33.0 … +48.0, z 5.6 … 16.6**; ≥ 3 mm air around it. **Plate pocket 2.0 deep at x +6 … +30, y +36.5 … +49.** No rib, boss or snap in x +4.5 … +31.5, y +30.0 … +52.8 (mechanical v1.5; no-rib band y +30.0 … +33.0); R_S shield per §6 |
| F12 | F1 | back, x −33.5 … −26.5, y +4 … +30, ≤ 11.5 mm |
| F13 | z stack | board back z 17.6, front 19.2, panel back 24.05, front 28.2, depth 29.4 |

## 3. Field terminal J1 (plate board)

Part: **WAGO 2601-3107** (7 positions, 3.5 mm pitch, push-in; lead
ruling). Row along the bottom edge of the plate board, wire entries facing
−y. The terminal top must be ≤ 10.5 mm above the board; check this
against the WAGO drawing [not retrieved]. The current/voltage rating from
the WAGO datasheet is still to be confirmed [unverified]. Wire is 18–22
AWG solid thermostat cable. Labels are silkscreened and visible with the
body off.

| Pos (left → right, front view) | Name | Function | Rating needed |
|---|---|---|---|
| 1 | R | 24 VAC hot from the equipment | 30 VAC, 2.35 A |
| 2 | C | 24 VAC common | 30 VAC, 2.35 A |
| 3 | W1 | heat call | 30 VAC, 1 A |
| 4 | Y1 | cool call | 30 VAC, 1 A |
| 5 | G | fan call | 30 VAC, 1 A |
| 6 | S1 | spare (v2, power-arch §8) | 30 VAC, 1 A |
| 7 | S2 | spare (v2) | 30 VAC, 1 A |

## 4. Plate-to-body contacts J2 (9 pins)

- **Parts:** 9 × **Mill-Max 0951-0-15-20-71-14-11-0**, SMT, gold-plated,
  on the main-board back face. Ratings: 8 A at 30 °C rise, 6.4 A derated,
  100k cycles [maker web]. The free length and stroke against
  mechanical's 11.5 mm gap and ≥ 2.5 mm stroke are **[unverified]**; the
  maker drawing is not retrieved, so a custom length may be needed.
- **Plate side:** gold (ENIG) pads, Ø 2.5 mm, located by the plate pins.
- **Order:** one row in zone B9 (x ±14 requested, y +22 … +30). Pitch is
  2.54 mm, with +1.5 mm extra spacing on each side of the R and C pins.

| Pin (left → right, back view = mirrored) | Signal | Plate side |
|---|---|---|
| 1 | DET_A | bridged to pin 9 on the plate board |
| 2 | R | J1-1 |
| 3 | C | J1-2 |
| 4 | W1 | J1-3 |
| 5 | Y1 | J1-4 |
| 6 | G | J1-5 |
| 7 | S1 | J1-6 |
| 8 | S2 | J1-7 |
| 9 | DET_B | bridged to pin 1 |

- **Body-detect loop (v0.3, non-inverting).** Main board: V_SYS →
  10 kΩ → DET_A → plate loop → DET_B → 10 kΩ → node (330 kΩ to GND,
  100 pF, ESD clamp) → SN74LVC1G17 → BODY_OK = 1 when the body is on.
  BODY_OK is in the ARM clear term: an open loop clears ARM in hardware
  with no firmware in the path. Gates off ≤ 0.065 ms after the loop
  opens; load current zero ≤ **3.19 ms** (worst 33 VAC 50 Hz inductive
  decay), against the 5 ms target. Fail-off truth table: parts-selection
  §14.1. Firmware re-arms only after BODY_OK has been 1 for ≥ 1 s.
- **Make/break order.** The detect pins must break first (and make last).
  Mechanical guarantees this with pin length or plate relief (Q-M6).
- **Current broken on pull-off.** **No reduced-break-current credit** until
  the bench body-removal test (P-BODY) shows the detect pins break first
  and the load current is zero before a power pin breaks. Until then the
  pins are treated as breaking up to 2.35 A at 33 VAC. A maker break
  statement is outstanding (Q-E10).

## 5. Panel interface (option E baseline)

| Item | Board side |
|---|---|
| Display | Newhaven 40-pin 0.5 mm FFC. Connector: **Molex 5051104091**, bottom contact, on the main-board front at the panel FFC exit. **RGB565 on the 24-bit bus MSBs, HV mode** (PCLK 25 MHz, HS, VS; DE pin 34 to GND via 10 kΩ) from the S31 through 33 Ω series arrays. Pin map below. Init is the panel's **4-line serial** (CSX, DCX, SCL, SDA; Newhaven p. 7), write-only. RESETX = PANEL_RST (GPIO24) ∧ WDO. |
| Touch | 6-pin 1.0 mm FFC, **Molex 522710679**. The FT5426G is on the **MCU I²C** (GPIO20/21, 0x38, **4.7 kΩ pull-ups** per Newhaven p. 4; 100 kHz guaranteed, 400 kHz only after a bench rise-time check), with TOUCH_RST on GPIO54 and TOUCH_INT on GPIO55. |
| Backlight | 6.1 V typ / 6.8 V max at 140 mA LED string, driven by a TPS61169 on VBUCK. Off at reset and when WDO asserts: **BL_EN_out = BL_EN ∧ WDO** (v0.6-draft; the SHED term is dropped, Q-W5: the shed removes the line branch and the backlight runs from the UI store until BUF_LOW). Single truth table: parts-selection §17.8 as corrected by §18.4 (no-WDO reset keeps ARM; charger/boost overlap by thermal bound). |
| Second footprint | Crystalfontz CFAF480480A0-040TC (45-pin FPC; LED 15 V / 40 mA). **Unqualified** until its pin map, init, LED drive (15 V string vs the TPS61169 range) and outline are completed; not a drop-in. |
| Orientation (v0.7-draft) | **Flex-up (rotated 180°)** baseline. Both FFCs leave the panel at its top edge and fold back to **J3 at ≈ (0, +23 ± 3) on the front under the panel, J4 beside it** (concept F3; was the top band). Preferred rotation: ST7701 MADCTL (36h) ML = 1 + SDIR (C7h) SS = 1 [ST7701S V1.4; ST7701SN equivalence unverified]; fallback LVGL rotation. Touch mapped in firmware x′ = 479 − x, y′ = 479 − y. Pin 1/contact side at layout from the Molex drawings. |
| Boot/strap states (v0.6-draft) | GPIO36 10 kΩ up (VDD_SPI 3.3 V), GPIO60/61 10 kΩ up (SPI boot), GPIO37 reserved NC; no safety line on a strap. Through reset: RESETX low (WDO), BL_EN pull-down (backlight off), SHED preset, CHG_INH pull-up (inhibit), REQ_* pull-downs (outputs off). |
| Clearance (v0.7-draft) | Front components under the panel (77.86 × 81.84 at (0, +3.38)) ≤ **3.85 mm** (concept F3); **no front parts at x ±13, y +42 … +48**. Front outside the panel ≤ 8 mm (F4). The S31 module is on the back (§7). |

**Panel FFC pin map (TFT 40-pin; Newhaven rev "-" p. 4).**

| FFC pin | Signal | Board net / S31 GPIO |
|---|---|---|
| 1 / 2 | LED_K / LED_A | TPS61169 string |
| 3, 29, 36 | GND | GND |
| 4 | VDD 3.3 V | V_SYS |
| 5–7 | R0–R2 | GND |
| 8–12 | R3–R7 | GPIO 19, 35, 38, 39, 3 |
| 13–14 | G0–G1 | GND |
| 15–20 | G2–G7 | GPIO 13–18 |
| 21–23 | B0–B2 | GND |
| 24–28 | B3–B7 | GPIO 8–12 |
| 30 / 32 / 33 | PCLK / HS / VS | GPIO 40 / 44 / 45 |
| 31 | RESETX | PANEL_RST ∧ WDO |
| 34 | DE | 10 kΩ to GND (HV mode) |
| 35 | NC | — |
| 37 / 38 | CSX / DCX | GPIO 25 / **GPIO 43** |
| 39 / 40 | SCL / SDA | SPI3 SCK GPIO4 / MOSI GPIO5 via 1 kΩ |

Touch FFC: 1 VDD, 2 GND, 3 SCL (GPIO21), 4 SDA (GPIO20), 5 INT (GPIO55),
6 RST (GPIO54). Pin 1 orientation and contact side are checked against
the Molex drawing at layout [unverified].

**Option D fallback delta (parts-selection §3.6, §4).** If the design
falls back to D, only these items change:
- **Module and display chip.** ESP32-S3-WROOM-1U-N16R2, 18 × 19.2 ×
  3.2 mm. A Bridgetek BT817Q-T (VQFN-64) and its 12 MHz crystal are added.
- **Display.** 24-bit RGB comes from the BT817.
- **Touch.** The FT5426G moves to the BT817 touch host.
- **Pins.** No spare GPIO; the board revision ID stays on ADS7953 CH12.
  D also needs a DCX line (BT817 GPIO or a freed pin; Q-E25).
- **Test pad.** FX-RST gains EVE_PD_N.

## 6. Tabs, sensors and thermal

| Tab (mechanical ref) | Position | Carries | Rule |
|---|---|---|---|
| Sensor tab B2 | 12 mm wide, x ±6, down to **y −50.3**; sensor centre **(0, −46.05)** (P40) | SHT45-AD1B-R2 | Isolation slots on both sides of the neck. No pours across the neck; minimum traces. **≥ 25 mm from every heat source** (sensor-to-heat, lead ruling). |
| Button tab B3 | 8 mm wide, centred at x −32 (x −36 … −28), down to **y −48.3** (P40) | SW1 **Alps SKRTLAE010**, side-actuated, actuator facing −y at the tab tip, at **x −32** (second footprint Panasonic EVQP7C01P); ALS on the front face at **x −31** (B18; v0.8k) | SW1 aligned with the Ø 2 mm underside pinhole at x −32 (unchanged) |
| Radar tab B17 (v0.9, CR-3) | 12 mm wide, **x +25 … +37, down to y −50.3**; **A121 centre (+31, −45.1 ± 0.1)**, 53° E-plane vertical [verify: Acconeer, or the P-RAD1 E/H cut] (F6 ±31: mirrors the ALS at x −31); **package 5.20 (X, columns 1–10, Rx–Tx) ∥ x, 5.50 (Y, rows A–K) ∥ y**, placed 180° (A1 front-view lower-right), body **x +28.40 … +33.60, y −42.35 … −47.85** | Acconeer **A121-001-T&R** (U110; 60 GHz pulsed coherent radar, 5.5 × 5.2 mm fcCSP) on the front face; crystal Y110 and decaps on the back face; R118 0.2 Ω tab-supply sense link. Outputs: presence/home-away (any detection, maximum sensitivity) and screen wake (in front only, ≤ 1.5 m) (docs/cr3-radar.md §3) | **Heights:** A121 seated **0.771–0.899 mm** above the board front face (z 19.2); **tab-back parts ≤ 0.6 mm**. Solid top-layer ground under the A121 with no thermal reliefs; ground on every layer under and around it. **Radome W1F** (lead ruling Q-R7, provisional on P-RAD1): flush half-wave window **t 1.48 mm**, outer face z 29.4, inner face z 27.92; **d1 7.90 mm (7.34–8.43)**; L_R ≤ 4.9 dB two-way worst; clear aperture ≥ 15.5 (x) × 13.3 (y) mm centred on (+31, −45.1); no paint, metallic pigment, label, IMD or texture in the aperture; no marking or logo within Ø 18 mm round (+31, −45.1). **ABS-P** (MISC31, Laird Eccosorb JCS-Next 1.5 mm -SA) in the plate pocket behind the chin: stack **1.46–1.76 mm**, pocket ≥ 1.76 mm at its shallowest and ≤ 2.0 mm at its deepest; the actual solid covers **x +25.75 … +36.25, y −39.70 … −50.50** after the cut and position tolerance (**no coverage exception**, lead ruling Q-R14, #8 7679236047: a notch or relief that would intrude is moved or removed); no back-plate openings behind the chin; ABS-T envelope reserved (≤ 3.0 mm on the tab back, insulated face; not fitted, and not a closure path for H-CR3-ISO). **Tab ≤ 10 mW** (P-RAD3 via R118, TH-RAD). Holds H-RAD, H-RAD-REG, H-CR3-ISO, H-CR3-ABS (§12a) |
| ALS B18 | **centre x −31** on the B3 front face (v0.8k, F6 ±31 ruled), y −46.05 target (mirror of the radar tab; the radar centre is y −45.1), final y at layout within −46.05 … −43.0 if SW1 needs the tip; **Ø 3 mm chin window centred on the ALS (x −31, same y)**, independent of the SW1 pinhole at x −32 | TI OPT3001DNPR (VEML7700 second footprint, DNP) | outside the panel footprint |

Heat sources to keep ≥ 25 mm from the sensor: the S31 module,
LMR38020 + inductor, the four TPSI3050, R_S, the TPS61169 and the
TPS61094. (D fallback: also the BT817.) **v0.4-draft:** also the BQ25173
UI charger (≤ 0.40 W) and the throttle FET Q90 (≤ 0.21 W). **v0.9
(CR-3):** the radar island (U112 LDO, U111 companion MCU, U113–U116) is
on the main board in the F8 zone (y ≥ −21.05, x ≤ +9); only the A121,
Y110 and passives are on the B17 tab (≤ 10 mW). The A121 is about 31 mm
from the SHT45.

**Placement rule (F8, operative):** heat sources sit at **y ≥ −21.05 and
(x ≤ +9 or y ≥ +34)**, outside the F6 BT1 zone. Proposed [estimate,
closed at layout]:
- S31 module on the **back top band**, x −20 … +0.5, y +33.8 … +51.8
  (F10).
- **v0.7-draft: LMR38020 + L1 on the front under the panel, x +13 … +28,
  y +35 … +43, ≤ 3.85 mm**, and outside x ±13 / y +42 … +48 (x ≥ +14 or
  y ≤ +42). Loss ~0.2–0.23 W steady [E] (+10 K), 0.63 W transient
  (+27 K). It sits over R_S on the back; with the v0.8b shift the overlap
  is x +13 … +26.5: T_J ≈ 75 °C at the R_S bounded 1.4 W case [E]
  (+2–3 K over v0.8a; parts-selection §18.9, §20.5).
- **v0.8b / v0.8f: R_S + TCO1 on the back top band, R_S body x +9.5 … +26.5,
  y +37.5 … +47.5** (v0.8f: group −0.5 mm in y for fallback (C),
  mechanical v1.5), standoff 1.5 mm (z 6.1 … 16.1), pads ≈ x +5.5 / +30.5;
  TCO1 x +10.5 … +25.5, y +33.5 … +37.5; envelope x +7.5 … +28.5,
  y +33.0 … +48.0; 2.0 mm plate pocket x +6 … +30, y +36.5 … +49 (F11).
  ≥ 3 mm air to plastic.
  Rise [E]: 0.22 W normal +7 K; 0.66 W in-scope fault +21 K; 1.4 W
  bounded by the crowbar +45 K.
- **v0.8f (mechanical v1.5 fallback (C), lead #3 7645182839): R_S shield.**
  0.3 mm bright aluminium (1050 / 5052) in a **1.0 mm recess** in the
  top-wall inner face (recess x +4.0 … +32.0, z 3.5 … 17.1; 1.2 mm wall
  behind), shield **x +4.5 … +31.5, z 4.0 … 16.6**, ≥ 1 mm from the board
  back face, **5.0 mm air** to the R_S group, **electrically floating**
  (no connection to any net or screw), two heat stakes. **PL1/surface-rise
  ≤ 0.379** [E] (0.391 / 0.379 / 0.373 at h_out 8 / 12 / 15, mechanical
  1-D model; measured at P-RS (f)). The round8 joint bound (PL1 ≤ 110.6 °C
  vs the 118 °C line, round8 §1) assumes it and it is mandatory: at the
  superseded v0.8c 0.5 mm plate (0.446) the bound gives 122.3 °C, and
  without a shield (0.615) more. The shield must not touch R_S, TCO1 or
  their pads (≥ 3 mm air kept). TP-PL1 is the recess floor at
  (+18, +52.8, z 11.1).
- **v0.8c: enclosure material (FR-PC) for any powered prototype.** UL94
  V-0 at ≤ 1.0 mm, **RTI (electrical) ≥ 120 °C**, **HDT at 0.45 MPa
  ≥ 138 °C** (v0.8e, lead Q-R7-1; the 130 °C figure is superseded),
  confirmed on the grade datasheet and the UL Yellow Card for the grade
  and colour, supplied before fab (O28 / Q-E21). **v0.8f: named candidate
  SABIC LEXAN EXL9330S** (mechanical v1.5, O28): HDT(0.45 MPa) 139 °C
  typical, so its own limit is 124 °C; the operative limit stays 123 °C
  and the in-scope line 118 °C; the colour-specific Yellow Card and TDS
  are still to be supplied [unverified]. PETG or ASA prints are for unpowered fit checks only.
  P-RS (f) pass limits at TP-PL1/TP-PL2: sustained ≤ RTI − 10 K, peak
  through opening and afterheat ≤ HDT − 15 K (≥ 123 °C; every in-scope
  row ≤ 118 °C); TP-PL4 (outer face)
  ≤ 70 °C at 25 °C room.
- **v0.8b: crowbar group** (Q95 TS820 DPAK, D22–D25 SMB, R_CB, replica
  and aux protection domain) on the **front under the panel,
  x −12 … +9, y +32 … +41, ≤ 3.85 mm**; clear of J3/J4 at (0, +23 ± 3)
  (J4 at y ≤ +31 if it sits on the +x side of J3) and of the x ±13,
  y +42 … +48 front keep-out. Short wide trace F1 → TCO1 line-side pad
  (≈ +7.5, +36); Kelvin sense to the R_S pads. Not a steady heat source
  (dissipates only while firing, until F1 clears). **v0.8c (O29):** the
  group sits under the display FFC tail, so it is limited to **≤ 3.85 mm
  with no sharp edges**: TS820-600B DPAK (TO-252) ≈ 2.4 mm, D22–D25
  SMB (DO-214AA) ≈ 2.4 mm, R_CB 2512 ≈ 0.7 mm, replica/aux ICs ≤ 1.75 mm
  (heights from package outlines, to be confirmed against each maker
  drawing at layout [verify]). Moulded bodies only under the tail: no
  through-hole lead ends, test-point pins or exposed wire; the DPAK tab is
  flush with the board. The FFC is not bent over a component edge. If any
  part exceeds 3.85 mm the group moves to |x| ≥ 10.5.
- **v0.8b: main bridge** (MBRS2H100 ×4) on the back, **x +32 … +40,
  y +38 … +48** (**x ≤ +40.0 is a hard limit**, mechanical v1.4; pads and
  bodies included): ≥ 3 mm from the R_S envelope (x +28.5), clear of the
  upper-right boss keep-out Ø8 at (+44.3, +36).
- **v0.8f: C_bulk** body restricted to **y +20.0 … +30.0** (fallback (C);
  was y +20.5 … +30.5): 3.0 mm from the R_S envelope at y +33.0. **EDLC
  pad constraint:** the BT1 lead pads (y ≈ +17 [est], x ≈ +34.25 / +41.75
  for the 7.5 mm pitch) must have their +y edge at **≤ y +18.0** (pad
  ≤ 2.0 mm in y) to keep the 2 mm body-to-pad assembly clearance; verify
  against the Eaton HV land pattern at layout [verify].
  TH2 logs the C_bulk case temperature.
- **F1** back, x −33.5 … −26.5, y +4 … +30, ≤ 11.5 mm (F12).
- TPS61094 + L2, throttle (U90–U92, Q90/Q90B, R90), BQ25173 / TPS61021A
  / L90 and TPS61169 on the front under the panel (≤ 3.85 mm), and every
  heat source at **y ≥ −21.05 and (x ≤ +9 or y ≥ +34)** (F8).
- No heat source in x −51.8 … −10, y −30 … +2.5 (BT1 zone, F6).
- TPSI3050 ×4 (SOIC-8 wide, 2.65 mm) on the back.

**Panel LED bar (#6 (d)): unverified.** The NHD drawing (rev "-",
09/03/2025) does not show the LED bar. The FPC (40-pin, 0.5 mm, 30 mm
tail) exits the ledge edge and carries LED_A/K on pins 1–2, so the bar is
most likely on the FPC edge (top as mounted, which matches mechanical's
20 mm keep-out). The LED bar dissipates ≤ 0.95 W at 140 mA. To confirm in
writing from Newhaven, or by an IR image at TH2.

**Panel temperature (v0.8b, mechanical O26).** NHD-4.0-480480AF-ASXP-CTP
operating −20 … +70 °C, storage −30 … +80 °C (datasheet rev "-",
09/03/2025, accessed 2026-12-12). The panel back over the LMR38020 + L1
and R_S is logged near **(+20, +39)** at TH2 and P-RS (f). Limit
**≤ 70 °C** at 45 °C local in normal and in-scope fault states; fault
states are recorded against 80 °C as a functional-damage (availability)
criterion, not a safety limit.

## 7. Height zones (v0.7-draft; mechanical concept v1.2 §9.1 F3–F13)

z stack (F13): board back face z 17.6, front face 19.2, panel back 24.05,
panel front 28.2, total depth 29.4 mm.

| Zone | Limit | Parts |
|---|---|---|
| Front, under the panel (77.86 × 81.84 at (0, +3.38)) (F3) | ≤ **3.85 mm**; **no front parts x ±13, y +42 … +48** | SMT only: J3/J4 at (0, +23 ± 3), LMR38020 + L1 (x +13 … +28, y +35 … +43), TPS61094 + L2, throttle, BQ25173 / TPS61021A / L90, TPS61169 |
| Front, outside the panel (F4) | ≤ 8 mm | SMT only |
| Front, B17 radar tab (v0.9, CR-3) | A121 seated 0.771–0.899 mm; W1F inner face z 27.92 above it | U110 A121 only on the front face |
| Back, B17 radar tab (v0.9, CR-3) | ≤ 0.6 mm (mechanical allows ≤ 1.0) | Y110 (0.6 max), 0402 passives (≤ 0.55); ABS-T envelope ≤ 3.0 total (reserved, not fitted) |
| Back, general (F5) | ≤ 13.5 mm; **≤ 10.5 mm within Ø 9 of the box screws (0, ±41.65) and the anchors (±41.5, −37)** (lead ruling Q-R15, #8 7679422389; was (±38, −37)). Electronics check against the allocations (no layout yet): in x ±(37 … 46), y −41.5 … −32.5 no back part is allocated taller than 10.5 mm: the Ø8 hole keep-outs at (±44.3, −35.0) cover most of it, the store slot ends at y −31.0 (can body −28), y < −39.8 is off-board except the B17 tab (x ≤ +37, back ≤ 0.6 mm; its nearest corner is 5.3 mm from (+41.5, −37)), BT1 ends at y −20; enforced as a keep-out at layout | SMT, TPSI3050 |
| Back, terminal-board region x ±26, y +1 … +31 | no parts | — |
| Back, wire bay x ±18, y −19 … +1 | ≤ 1.5 mm, flat only | SMT passives only |
| Back, top band: S31 (F10) | x −20 … +0.5, y +33.8 … +51.8 | **S31-WROOM-1U**, U.FL at ≈ (−17.6, +49.3); coax zone x −35.4 … −21, y +34 … +51.5, ≤ 5 mm |
| Back, top band: R_S + TCO1 (F11) | **v0.8b: R_S body x +9.5 … +26.5**, **y +37.5 … +47.5** (v0.8f); standoff 1.5 mm (z 6.1 … 16.1); **2.0 mm plate pocket x +6 … +30, y +36.5 … +49** (v0.8f) | **R_S Vishay AC05-CS Ø 10 × 17 axial**, pads ≈ x +5.5 / +30.5, ≥ 3 mm air to plastic and other parts. **+ TCO1** thermal link (≤ Ø 4 × 13 allocation, MPN H-RS) along the R_S −y side, x +10.5 … +25.5, y +33.5 … +37.5, z 9.1 … 13.1, pads ≈ x +7.5 / +28.5, in contact under one ≥ 200 °C sleeve; combined envelope **x +7.5 … +28.5, y +33.0 … +48.0, z 5.6 … 16.6** (v0.8f), ≥ 3 mm air kept around it. Mechanical (v1.5) confirms no rib, boss or snap in x +4.5 … +31.5, y +30.0 … +52.8 other than the pocket and the shield recess; nearest-plastic points TP-PL1 … TP-PL4 (bench P-RS (f)) |
| Back, top band: main bridge | x +32 … +40, y +38 … +48 (v0.8b) | MBRS2H100 ×4; ≥ 3 mm from the R_S envelope; clear of the boss keep-out Ø8 at (+44.3, +36) |
| Back, F1 (F12) | x −33.5 … −26.5, y +4 … +30, ≤ 11.5 mm | **F1 Schurter FST 5 × 20** in PCB clips (clip MPN at layout; clips vs pigtail is O19) |
| Back, right x +27 … +51.8, y +16 … +32 | ≤ 13.5 mm; **v0.8f: C_bulk body y +20.0 … +30.0** (was +20.5 … +30.5) | C_bulk Ø 10 × 20 laid flat along x (3.0 mm from the R_S envelope at y +33.0; EDLC lead pad +y edge ≤ y +18.0, so ≥ 2 mm body-to-pad, §6 [verify at layout]); **v0.8c: the DNP 560 µF Ø 12.5 × 25 second footprint is dropped** (mechanical v1.4 asked for a check: it needs y +18.0 … +30.5, ≈ 1 mm to the EDLC lead pads at y ≈ +17, below the 2 mm body-to-pad assembly clearance electronics uses for solder-fillet inspection and rework [E]; Q-E20 option (c), which electronics recommended; no bound uses the 560 µF fit) |
| **UI store slot 19.5 mm, x +28.25 … +47.75, y −31 … +15 (F7)** | can x +29 … +47 through the board into the 2.0 mm plate pocket; body y −28 … +14, leads y ≈ +17, z 3.0 … 21.0 | **Eaton HV1840-2R7606-R** Ø 18 × 42, 7.5 mm lead pitch; second footprint 8 mm pitch (S4). Retention: RTV staking to the slot edges + body-side cradle ribs; formed leads carry no load. Length tolerance: hold O17 |
| **Back, lower left: BT1 (F6)** | x −50 … −20, y −20 … −7.5, z 5.1 … 17.6; 1 mm plate pocket, plate rib x ≈ −19 | **BT1** Kyocera AVX SCCT30B156SRB Ø 12.5 × 30 laid flat, staked. **No heat source in x −51.8 … −10, y −30 … +2.5.** Target ≤ 45 °C local at 25 °C room [E], TH2 |
| Back, contact zone B9 | per §4 | J2 |
| Antenna pull-back (F9) | **no copper, all layers, x < −35.4 over y 0 … +45, to the board top edge if the flex runs to y +46**; flex z 3.2 … 11.5; no metal within 17.5 mm of the flex | — |
## 8. Radio

- **Module:** ESP32-S31-WROOM-1U-N16R16V (U.FL, "first generation"
  connector; U.FL / MHF I compatible). 18.0 × 20.5 × **3.2 ± 0.15 mm**;
  U.FL at the top-right corner, ≈ 2.49 mm in from the right edge and
  ≈ 2.4 mm down from the top edge (datasheet v0.5 preliminary, Fig.
  10-2/10-3); mated plug height not given (≈ 2.5 mm for U.FL [E]). **v0.5-draft:** it sits on the
  **back top band, x −20 … +0.5, y +33.8 … +51.8** (it does not fit on the
  front strips at P40). The U.FL faces −x, towards the flex. The S31 is 2.4 GHz only; Wi-Fi 6,
  BLE 5.4 and 802.15.4 share one RF path.
- **Antenna:** Taoglas FXP73.07.0100A flex on the left **wall face
  (x ≈ −52)** (lead ruling #6 7637913802), **y +11 … +40** (F9), on a
  100 mm U.FL cable; dimensions to confirm from the Taoglas drawing (O21).
  U.FL at ≈ (−17.6, +49.3), coax in x −35.4 … −21, y +34 … +51.5, ≤ 5 mm
  (F10); mirror and mated height O22. Alternate: Molex
  1461530050.
- **Copper pull-back (v0.6-draft):** no main-board copper at **x < −35.4
  over y 0 … +45, all layers** (lead ruling); no metal within 17.5 mm
  of the flex (F9). The top-left hole is an **NPTH with no copper, for a
  plastic pin and edge snap**: a metal screw counts inside the RF
  keep-out.
- **Q-M5 (closed on paper, v0.8b):** panel frame to flex is 18.1 mm
  nominal / 17.5 mm worst case (3D, flex top z ≤ 11.5; mechanical
  §14.7, F9). The RF1 bench check measures it; if it fails, move the
  flex to the top wall.
- **v0.9 (CR-3): A121 60 GHz radar (U110)** on the B17 tab, an
  intentional radiator (57–64 GHz). Acconeer's FCC ID 2AQ6KA1201 /
  IC 24388-A121 is a grant for Acconeer's tested
  configuration (background for the owner); the XE125 kit is a separately
  authorised product. **No RF operation of our boards until H-RAD-REG
  closes** (§12a): Stefan's recorded go-ahead (he owns the regulatory
  determination, #8 7678969413). FW-RADAR-REG compiles RADAR_EN out until then
  (radar-absent behaviour). The companion and its 24 MHz crystal add to
  the Part 15B / ICES-003 scan (docs/cr3-radar.md §6).
## 9. User access and service

| Item | Board side | Enclosure side (hw-mechanical) |
|---|---|---|
| Recovery button SW1 | button tab tip, side-actuated, actuator −y | Ø 2 mm underside pinhole with a guide bore |
| Debug | TC2030 footprint on the back face; USB D+/D− on test pads only | none: bench only |
| Test points | back face, ≥ 1.0 mm pads, labelled (§10) | none on the installed unit |

## 10. Test points (rev A, from bench-plan §3.2)

| Fixture | Pads |
|---|---|
| FX-RC | Rh_sw; W1, Y1, G (each to SRC-COM via the harness); both sides of each switch Q_M, Q_W, Q_Y, Q_G; each EN; V_DRV; V_GS of each FET pair |
| FX-FET | D and S of each FET separately (8 FETs), low-inductance link pads |
| FX-SH | ACS comparator output; each switch gate; each REQ pin; each EN; ARM latch output; WDI; ACS/PF/HOLD_TRIP comparator outputs; HOLD_TRIP disable; hold-timer R/C; across each TVS; each TS buffer output; V_DRV; R_probe; WDT_RST D/SET; **BODY_OK; DET node** |
| FX-REFX | TS_R and TS_C string break links; V_OFS; one TS buffer; VREF (2.5 V) |
| FX-WDK | WDI link (MCU side and watchdog side) |
| FX-RST | WDI, WDO, CHIP_PU / EN, PANEL_RST (D fallback: EVE_PD_N) |
| FX-ESR / FX-DC | cell + and SUP (series link); V_SYS injection |
| General | GND (several), V_SYS, 3.3 V, VREF, V_bus, AC_FAIL, STAT_LD, ADC_CS, VBUCK |
| FX-LL (new) | LL_OK (TLV7011 out), LL_SHED Q, BL_EN_out, Q_CELL gate, MODE, RUN_ON_AC, DET_A and DET_B (main-board side) |
| FX-BUF (v0.4-draft, #6) | V_BR, UI store +, R90 Kelvin pair, INA186 out, Q90 D/S link pad, BUF_LOW, U95 (charge enable) out |
| FX-PFB (v0.7-draft) | **TP_PFB** (TLV7011 out), **TP_PFBQ** (LVC1G123 **Q = PFB_OK**), ¬PFB_OK (U99 out), RUN_ON_AC (AND3 out), PFB sense node (1/16), one-shot R_T/C_T node, HOLD_TRIP start (diode-OR) |
| FX-RS (v0.7-draft, new) | R_S Kelvin pair (both ends, AC side), replica filter output (filtered R_S power), trip comparator output, latch Q, SCR gate (Q95), aux gate supply, C_bulk + / − at the SCR, F1 both ends; a gate-disable link for P-FUSE/P-RS |
| FX-RAD (v0.9, CR-3) | R117 Kelvin pair (island input), R118 Kelvin pair (tab supply), island 1.8 V, RADAR_EN, U117 Q (RADAR_LATCH), RADAR_ARM (U115 RESET̅), EN_LDO (U116 out), RADAR_WAKE (both sides of U114), companion NRST pad (RAD4-S6 fixture), SWD pads (SWDIO, SWCLK, NRST, GND, 1.8 V) |
| FX-LL (v0.5-draft) | **TP_VCELL** (cell + at the divider top, ahead of Q_CELL), V_CELL divider tap (ADS7953 CH10), CHG_INH |

**Grounding note:** logic ground is the bridge negative (bench-plan §3.3).
Every probe must be differential or isolated.

## 11. Electrical limits at the interface

| Item | Value | Source |
|---|---|---|
| Field voltage | 24 VAC nominal, ≤ 30 VAC + 10 % (33 VAC); minimum supported 17.5 VAC | power-arch §2 |
| **Line frequency (v0.5-draft)** | **60 Hz only. 50 Hz is unsupported** (not tested or claimed). Both sites are 60 Hz. | lead ruling #3 7636665849 (5) |
| Current R/C | ≤ 2.35 A rms at the 2 A master corner | bench-plan FX-2A |
| Per output | ≤ 1 A rms, PF ≥ 0.35 | bench-plan FX-1A |
| Input VA | **Superseded for normal operation by the line cap below.** Historical: **the 4.5 VA limit is reopened** (Stefan, #3 7632669609) until the MI and SP transformer ratings are known. E's computed envelope (rated 140 mA backlight, 21 dBm TX, charging; estimates tagged): **6.87 VA steady**, 13.91 VA over a 200 ms return window, 7.07 VA over 10 s (330 µF). Not a bound until P1/P3 measure it. | parts-selection §14.6 |
| SP site budget | Caleffi ZSR106, 20 VA maximum transformer load. **(20 VA − panel load) / 5 ≤ 4.0 VA per thermostat** is an equal-allocation planning ceiling (open input, Q-E18). The VA controls are on by default at SP; **SP is not qualified** and no installation is implied. | Caleffi 01285/16 NA; #3 7632968885 |
| **Low line (operative, L4)** | **V_LL 16.5 V, band 16.33–16.62 V** (TLV7011, F-a). Below the band: hardware SHED (UI branch U90 off, Q_CELL charging inhibited), latched until firmware re-enables; reset default = shed. **The backlight stays on the UI store until BUF_LOW** (BL_EN_out has no SHED term). P1(g): bus valley ≥ PF max + 0.4 V in every legal state; margin at 1.30 W **+0.07 V** (sag) / +0.13 V (5 % TX). Bench P1 at 17.5 VAC is a release gate; below +0.4 V measured, the set point drops to 1.232 W (L1-C). No PF, LOWPK or AC_FAIL at steady 17.5 VAC. CHG_INH has a 10 kΩ pull-up (inhibited through reset/boot) | parts-selection §18.1, §17.5 |
| Self-heating at the tab | baseline 0.5–1.0 W board + panel/backlight 0.73 W worst at 300 cd/m² + S31 RGB stream ≈ 0.08 W [estimate] | power-arch §9; parts-selection §3.7, §3.9.4 |
| **Line cap (operative, L1–L3)** | True RMS VA at the R/C terminals, V_t,rms × I_rms over the same sliding 200 ms window, 17.5–33 VAC, 60 Hz. **From 1 s after power-up and from 1 s after AC return: ≤ 3.25 VA** in every window (modelled 3.176 VA worst, 33 VAC, 5 % TX, continuous RX). **First second after power-up or return: ≤ 16 VA** in any 200 ms window (modelled 15.84 VA, cold start at 33 VAC; ≥ 300 ms dropouts ≤ 14.23), once per return event. **In-scope UI cap/branch single fault: ≤ 5.1 VA from 1 s, ≤ 17 VA in the first second (16.89). Apply r3: the corrected fault load gives 5.712 VA from 1 s (was 4.996), so the from-1 s limit is not met on paper: hold H-VA-FAULT.** Set point **1.30 W** (L1; only contingency 1.232 W; design point A to degraded entry ≥ 310 s at 1.30 W, ≥ 258 s at 1.232 W). Hardware throttle on VBUCK, TPS2553 RILIM 76.8 kΩ. Firmware **FW-TX1**: TX airtime ≤ 5 % in every 200 ms window; U90 enable not within ±5 ms of TX. 3.0 VA is not attainable. Pass/fail in P-CAP4 / P-CAP3 | parts-selection §18.1, §18.10; firstsec.out |
| **Degraded UI (operative, L5; ruled (a) + (d))** | **The operative statement is §11b, rows DU1–DU10** (session, charging and admission, radio window FW-L5-RADIO, urgent-TX caps, wake FW-L5-WAKE, reserve, zero store, re-arm FW-L5-REARM, FW-L5-REP, set points). Summary: session = screen awake and CH13 V_STORE crossing V_RES 1.06 V; backlight fixed at 45 cd/m², no blanking on urgent TX, alerts and HA reports never deferred; CHG_INH and UI_CHG_INH held and no new call admitted for the session; caps Wi-Fi 17 dBm (HT20, 11b off) / 802.15.4 17 / BLE 16 dBm. P-QB4 with the real F1 tests every DU row and is a release blocker | parts-selection §20.2; round4 §3 |
| **Store isolation invariant (Q-B3)** | **The UI store never feeds the main supply (VBUCK / REST) or the hold-up cell, and the hold-up cell never feeds the UI (V_BR, backlight).** Enforced by topology (parts-selection §17.8 trace): the store C90 connects only to the BQ25173 (charge from V_BR) and the TPS61021A (boost to V_BR). **Q90 + Q90B back-to-back** block V_BR → VBUCK in both directions when off (TPS2553 reverse blocking is not relied on); V_BR max 3.106 V < VBUCK min 3.391 V. On AC fail RUN_ON_AC turns off both U90 and the boost. The hold-up cell sits behind the TPS61094, whose output is V_SYS only, and V_BR is fed only through U90. Schematic review must confirm there is no path in either direction. | lead ruling #6 7636666456 |
| **Low-line charge inhibit (operative)** | Firmware on ADS7953 CH1 (V_bus), valley = min over each 100 ms. **Enter CHG_INH below 17.0 V for 1 s; exit above 17.4 V for 10 s**; released while the cell state is NOT_READY, except while the screen is awake in a degraded session (L5: held). Hardware SHED at the V_LL band (16.33–16.62 V) sits below and dominates | parts-selection §18.5 |
| **Cell ready (operative)** | **The operative statement is §11c, rows HU1–HU14.** Summary: V_CELL (CH10) thresholds on true OCV (running 46 mV, admission 30 mV); **READY at ≥ 2.420 V measured on 3 admission samples (CHG_INH ≥ 400 ms, Q_CELL open) plus a valid cross-check; NOT_READY and existing outputs opened below 2.338 V** (true floor 2.292 V); open cell reads ≤ 1.04 V (τ 75 ms); stale > 10 s → NOT_READY; a second MODE = 1 episode before a valid sample opens outputs (FW-CELL-MODE). New outputs only in READY. **BT1 acceptance: C_eff ≥ 7.8 F, R_path ≤ 0.25 Ω at 0 °C after aging** (reserve 30.6 %, Eq. 4 +95 mV at the 2.292 V floor). The 84 mJ pre-MODE UI draw is bulk-only (an objective, not demonstrated; #6-3) | parts-selection §20.3; round4 §4 |
| **Radar island (v0.9, CR-3)** | A121 + STM32L431 companion on VBUCK (sensed side of R90) via U112 1.8 V LDO. Average **DARK 17.18 mW, AWAKE 2.96 mW**; peak ≤ 88 mA; line VA from 1 s per screen state (firstsec load model, normal / single fault): **AWAKE 3.174 / 5.737 VA, DARK 3.171 / 5.691 VA**: normal ≤ 3.25 with **FW-RADAR-VA** (panel load never on while the island can exceed the AWAKE window; overlap 3.649 / 6.301 VA is not a legal state); the single fault exceeds 5.1 on paper (**H-VA-FAULT**, 0.612 of the 0.637 VA shortfall predates CR-3); the earlier REST + peak ≤ 1.232 W argument is withdrawn (first-second **15.01 ≤ 16** VA). **Off paths:** EN_LDO = RADAR_EN ∧ RADAR_ARM ∧ RADAR_LATCH; RADAR_ARM hold-off t_D 1.24–4.75 s after V_SYS recovers (U115, MR = RUN_ON_AC); a shed clears U117; **L5 sessions: radar off** (firmware drops RADAR_EN at **V_RL 1.16 V** on CH13). AC-fail island energy ≤ 7.18 mJ (normal) / ≤ 19.90 mJ (ACS stuck) inside the bulk allowance; rail transfer headroom ≥ 3.49 ms ≥ 1.0 ms. Holds H-RAD, H-CR3-FS | docs/cr3-radar.md §4–§6; parts §31; bench v9.0 delta |
| Body-detect | loop open → gates off ≤ 0.065 ms; load current zero ≤ 3.19 ms. **Ordering (v0.6-draft):** last detect-pin break leads the first power-pin break by ≥ 3.25 ms at the fastest removal; no break rating credited | parts-selection §14.1, §17.11 |
| **Fault protection (operative, L4 + O18; round 9)** | PTC1 removed (0 Ω link). **F1 Schurter FST T 0.25 A (0034.3111)**, **R_S Vishay AC05-CS 8.2 Ω**, bridge MBRS2H100. **R_S thermal replica** (true RMS², τ 10 s, passive memory, trip 1.0–1.4 W incl. detector error) in a **self-contained protection domain** (own aux from the crowbar bridge; no board supply or firmware); **ST TS820-600B crowbar ahead of R_S** (node N after F1, ahead of TCO1), floating, own bridge D22–D25, R_CB 0.5 Ω, normally-fire with Q_H hold-off, so F1 clears. **Fired F1 current ≥ 3.55 In half-wave (≤ 10.1 s), ≥ 4.32 In full-wave (≤ 3.1 s)** (round5 §1, optimiser plus firing-threshold-seeded search; the minimum is the knife-edge where the crowbar fires at the line peak, 17.5 VAC, R_th 10.9 Ω, V_FIRE 12 V); the 3.55 In half-wave minimum is the crowbar-diode-open mode, a crowbar failure, so with an R_S fault it is a double fault (round8 §1); the in-scope main-bridge diode short has a search minimum of 3.85 In (band C); peak I_F1 ≤ 44.7 A. **Operative bound = the R_S band envelope over the whole fault range (any R_fault 0–open, 17.5–33 VAC, R_src 0.5–5.7 Ω, R_F1 0–5.2 Ω, V_FIRE 9–12 V, R_S 7.79–8.61 Ω, full / half / no-fire), every crowbar state (healthy fired, commanded-not-fired, failed to fire) and any transition between states (per band; a band change during one fired clearing is covered by the round9 cumulative bound below):** band A (< 2.1 In) **≤ 2.37 W indefinite**; B (2.1–2.75 In) ≤ 4.07 W × 120.1 s, ≤ 489 J; C (2.75–4 In) ≤ 8.61 W × 10.1 s, ≤ 87 J; D (4–10 In) ≤ 53.8 W × 3.1 s, ≤ 167 J; E (≥ 10 In) ≤ 139.8 W × 0.4 s, ≤ 56 J (IEC 60127-2 sheet-3 gates; arcing T_ARC 100 ms [E] added, not credited). Fired residual (R_S in parallel with the fired crowbar until F1 clears): search maxima full-wave fired 49.5 J (round5) and main-bridge diode short 50.4 J (round8); these are search results, the bound is the analytic 87.0 J below (the round-4 45.7 J / 5.97 W figure is withdrawn). Commanded-not-fired is electrically the no-fire path (≤ 9.24 W at 4.36 In, band D). Conducting and prospective fired ≤ 31.0 A rms (44.7 A pk; round5 §1b with R_F1 = 0, which is the prospective value; the 29.5 A figure is withdrawn) / 66 A hard short [E] (F1 breaking capacity: H-RS). SCR and D22–D25 are not claimed to survive a clearing event; short = fail-safe line short, open = half-wave / no-fire rows. Loss of aux/detector fires the crowbar (fail-safe). **Passive TCO1** in series with R_S between node N and R_S (not in the crowbar path), coupled to the R_S body under one sleeve; safe-or-open. **TCO1 safe operating window (every path, incl. a silently failed crowbar): I_r ≥ 2.5 A AC, U_r ≥ 50 VAC, break current ≤ 4.24 A rms at ≤ 33 VAC resistive, I²t ≤ 57 A²s, T_m ≥ 210 °C (round8 §1; 200 °C and 190 °C superseded), Tf ≤ 98 °C (+5 K tolerance), coupling f ≥ 0.90, thermal lag τ_T ≤ 10 s** (round6 §2; the 110 °C fallback and τ_T ≤ 20 s are withdrawn: at Tf 110 °C the lag would have to be ≤ 8.3 s at f 0.90). **Fault-path criterion (lead ruling Q-R6-1, #3 7644626225).** R_S is sacrificial: in fault paths it may exceed its 200 °C operating rating or fail open; pass = PL1–4 inside their limits, no flame or ignition of adjacent materials, and the unit ends safe (outputs off; F1, TCO1 or R_S open); a sacrificial R_S is not itself a pass. The 200 °C rating applies to normal and sub-trip steady states (≤ 1.4 W). **Scope (lead #3 7644865675, clarifies Q-R6-1):** one fault — an R_S/line partial fault with the crowbar healthy, or a crowbar/detector failure alone (benign without an R_S fault; caught by H-RS-ST), or a TCO1 failure alone. **Every crowbar-failed transition combined with an R_S fault is an independent double fault, out of the analytic envelope** from either pre-state (round6 rows 3, 4, 4b, C → D, C → D → E, fired → failed; the reviewer 1.4 W two-segment history, 131.68 °C); exposure limited by H-RS-ST (≤ 24 h); TCO1 stays as defence in depth. With a healthy crowbar a non-firing state is commanded-not-fired (node below V_FIRE), bounded by P_CNF 9.24 W; 4.32 In is the full-wave fired minimum, not a guaranteed firing threshold. **In-scope fired topology (round8 §1):** a main-bridge diode short with the crowbar healthy (asymmetric downstream load, R_f+ and R_f− independent; both polarities still reach the fired crowbar); the crowbar-diode-open half mode is a crowbar failure and, with an R_S fault, a double fault (out of scope). **Analytic residual bound (round8 §1, healthy crowbar commanded):** unlatched |i_RS| = |i_F1| < 1.540 A; latched |i_RS| ≤ 0.4493 A + 0.0642·|i_F1|; so per band E ≤ R_S,max × sup mean(i_RS²) × t_clear: band C (2.75–4 In) 8.61 W × 10.1 s = **87.0 J**, band D 23.63 W × 3.1 s = 73.3 J, band E 139.79 W × 0.4 s = 55.9 J; these per-band products bound fixed-band clearing (band C is reachable in scope: search minimum fired current 3.85 In; 12,960-point search maximum 50.4 J, none above the bound). **Band changes during one fired event (round9 §1, cumulative bound, no band enumeration):** |i_RS| ≤ |i_F1| at every instant, so E_RS ≤ R_S,max × ∫i_F1² dt + arc; while the healthy crowbar holds the event, i_F1 stays above the envelope max(|e| − 12 V, 0)/10.9 Ω (17.5 VAC, V_FIRE 12 V), which is zero near each zero crossing; its RMS over every whole line cycle (any window phase) is 2.773 In, so the **per-cycle floor** is I_rms,k ≥ 2.773 In (round10 §1). The lemma (any passive monotone thermal kernel; pre-heat only lowers it) is applied to the per-cycle RMS history, not to an instantaneous floor: for any per-cycle history above that floor, F1's whole-cycle Σ I_rms,k² T is ≤ its constant-floor value. Cycle averaging rests on (a) the IEC gate being an AC RMS point (the reference already contains zero crossings; lead premise, IEC 60127-1 test-current text to confirm under H-RS) and (c) the F1 element time constant τ ≥ 0.43 s = 26 line cycles ([E]: τ ≥ 0.5 × melting I²t typ 0.238 A²s / (2.1 In)²; no τ is published) ≤ (2.75 In)² × 10 s = 4.727 A²s (IEC 60127-2 sheet 3), × k_F 1.25 (cold ambient, element non-linearity, tolerance) = 5.908 A²s; so **E_RS ≤ 8.61 Ω × 5.908 A²s + 2 × 2 × 16.67 ms × 8.61 Ω × (3.318 A)² + 139.79 W × 0.1 s = 50.9 + 6.3 + 14.0 = 71.2 J** for any band sequence (start and end partial cycles each ≤ one cycle at the peak R_S current max(1.540, 0.4493 + 0.0642 × 44.7) = 3.318 A, ×2; the round-9 64.8 J omitted them and is superseded); the reviewer's 3.1 s band D + 7.0 s band C history (133.52 J) needs ∫i² ≥ 6.409 A²s > 4.727 A²s, so F1 clears first (cannot occur in one event); instantaneous-waveform check with zero crossings (kernels τ 0.43–5 s and two-pole, calibrated so a 2.75 In sine melts at exactly 10 s; random phase, mixed bands, pre-heat): ≤ 0.992 of the lemma bound before k_F (round10 §1). **AC-to-cycle-average calibration (round11 §1; the last O18 analytic round, lead #3 7656848271):** a direct, phase-resolved bound on the instantaneous element response (no cycle averaging) for every kernel in the admitted class: first-order and two-body element models, τ ≥ 0.43 s up to the slowest the FST gates admit, R constant or rising with temperature (R_hot/R_cold ≤ 5.2), each calibrated so a 2.75 In AC sine melts within 10 s at every switching phase and kept only if it meets the FST/IEC gates (2.1 In ≤ 120 s, 4 In 0.15–3 s, 10 In 20–300 ms, 1.5 In no melt). Over every history with i² ≥ the pointwise floor (any band mix, any start and end phase, any pre-heat), the worst ratio of ∫i² at clearing to 4.727 A²s is **r ≤ 1.056** (adjoint comparison bound; fine-resolution bounds of the eight worst kernels ≤ 0.988; no first-order kernel meets the gates). That is 1.0 < r ≤ 1.25, so it is **covered by the carried 87.0 J**: direct **E_RS ≤ 8.61 Ω × 1.25 × 1.056 × 4.727 A²s + 14.0 J = 67.7 J** (covers the whole event, partial cycles included) ≤ 71.2 J ≤ 87.0 J, k_F margin left 1.184; PL1 106.5 °C, T_TCO1 199.1 °C at 0.379. The kernel class and the swept kernel parameters are premises held under H-RS. **Carried residual = 87.0 J** (fixed-band C product, dominates 71.2 J; headroom: PL1 ≤ 118 °C holds up to 2.48 × the lemma Σ I_rms,k² T). Condition: one continuous event with AC present; a line interruption during clearing (sequence of events, Q-R9-1) is in scope as Gate 2b hold **H-RS-PULSE** (lead #3 7645523629: each event ≤ 64.8 J, average R_S power ≤ 2.37 W TCO1-governed, F1 memory only shortens later clearings; TCO1 pulsed lag to be bounded from part data or bench), with the bench P-RS (g) interrupted-clearing pulse train as a release blocker (PL1 ≤ 118 °C, T_TCO1 ≤ 210 °C, unit ends safe). The 68.5 J and 85.6 J figures of round 7 were search results and are withdrawn as bounds. **Joint closed-form bound (round8 §1):** maximum prehistory enthalpy over (a) detector-governed 1.4 W steady, (b1) TCO1-capped 1.60 W steady and (b2) commanded-not-fired to TCO1 opening (any P(t) ≤ 9.24 W, any start, ×1.10 on the rise, plus afterheat; 272.3 J), plus the carried residual 87.0 J × 1.25 = 108.7 J (dominates the round10 per-cycle cumulative 71.2 J × 1.25 = 89.0 J, PL1 107.2 °C, T_TCO1 201.0 °C), adiabatic (no loss to ambient), at 139.79 W for the core. **Conditions of the bound:** PL1/surface-rise ≤ 0.379 with the fallback (C) shield (§6; [E], measured at P-RS (f)); TCO1 coupling 0.90 ≤ f ≤ 0.95; τ_T ≤ 10 s; Tf ≤ 98 °C; R_S network values [E]; P_CNF 9.24 W from round5 §1. **Operative envelope (in scope): T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C, PL1 ≤ 110.6 °C with the fallback (C) shield vs the 118 °C line (margin 7.4 K) and the plastic limit 123 °C (FR-PC HDT(0.45 MPa) ≥ 138 °C − 15 K, lead Q-R7-1; margin 12.4 K); every in-scope row ≤ 118 °C.** Rows at 0.379: (b2) + band C 110.6 °C (worst; T2 + main-bridge diode short), (b2) + band D 107.7 °C (T2), (b2) + band E 103.9 °C, (b2) alone 91.9 °C; the (a) and (b1) rows are lower. For comparison: 122.3 °C at the superseded 0.446 plate, 96.9 °C at 0.30. The detector trip ceiling (1.4 W) is unchanged: it does not govern the commanded-not-fired rows. **Bench release blockers (P-RS (g)):** PL1 > 118 °C on T2 (calc ≤ 107.7 °C) or on T2 + main-bridge diode short (healthy crowbar; calc 110.6 °C); > 115 °C on the round6 row-4 crowbar-held-off check (calc 102.5 °C at 0.379), as ruled. Superseded: the round-7 envelope (T_core 351 °C, T_S 208 °C, T_TCO1 200 °C, PL1 117.6 °C at ratio 0.446), the round-6 envelope (T_core 314 °C, T_S 197 °C, T_TCO1 190 °C, PL1 113 °C vs 115 °C), the round-5 §2b/§2c outputs (T_S 192 °C, T_core 303 °C, T_TCO 162 °C, PL1 104 °C at τ_T ≤ 20 s) and the round-4 staircase peaks. PL4 ≈ 64 °C vs 70 °C. These are model bounds, to be measured at P-RS (f); enclosure grade O28 / Q-E21 (FR-PC, §8) ties before fab. No energized fault test before qualified stop limits. Opening = power loss (safe state, outputs open per PF backup). AC05 short-time capability, F1 thermal memory, V_FIRE max, R_CB and the TCO1 MPN: Gate 2b H-RS | parts-selection §19.1, §20.1, §21.1, §22.1, §23.1, §24.1, §25.1, §26.1; round5 §1; round6 §1–§3; round7 §1; round8 §1; round9 §1; round10 §1 |
| **PF backup (operative)** | PFB: terminal peak < 8.37 V min for > t_w 30–55 ms → **PFB_OK (LVC1G123 Q) low**. **RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK** and **v0.8b: HOLD_TRIP charge = MODE = ¬RUN_ON_AC** (every MODE = 1 episode charges the hold timer; a superset of AC_FAIL ∨ ¬PFB_OK; the round-3 "PF-only loss, no timer" text is withdrawn); fail-off on reset, loss, comparator stuck and unpowered parts (**10 kΩ 1 % pull-down on PFB_OK** (v0.9c; the 100 kΩ value is withdrawn), the LVC1G123 Q is high-Z unpowered; pull-up on the U99 output; leakage margins in §11a PFB_OK). MODE = 1 is auto (boost on loss). **Backup bound 1.666 s** of accumulated MODE = 1. **Internal cutoff with terminal AC present** (TCO1 or F1 open): only PF on V_BUS detects it; outputs de-energised in hardware ≤ 1.87 s at 17.5 VAC, ≤ 3.06 s at 33 VAC (0.25 W draw [E]); supervised until PF (round4 §5). Burden 1.03 mA rms. C-open ghost limit (series RC) **15.1 nF at 33 VAC** | parts-selection §18.2, §19.3, §20.1; round4 §5 |

## 11b. Degraded-UI spec (v0.8b, operative; identical to parts-selection §20.2)

One table for the L5 degraded session. Contract §11, bench P-QB4 and parts-selection §20.2 use these IDs; `hardware/power/consistency.py` checks the two copies are identical.

| ID | Case | Rule (operative) | Modelled (round4 §3; sensitivities) | P-QB4 pass |
|---|---|---|---|---|
| DU1 | Session | Screen awake and CH13 V_STORE ≤ V_RES 1.06 V (measured): entered by a crossing from above while awake, or at wake with the store already below V_RES (DU5, DU7); ends when the screen sleeps; one level per session. Backlight fixed at 45 cd/m² (11.8 mA, `BL_DEG_MA`); no blanking on urgent TX; alerts and HA reports are never deferred | — | 45 cd/m² steady (≥ 1 s average); no blank: the 1 ms moving average never below 90 % of steady |
| DU2 | Charging and admission | CHG_INH and UI_CHG_INH held for the whole session; no new call is admitted during the session; existing calls follow HU4–HU8; Q-W8 extends by the awake time | — | both inhibits held; no new call admitted |
| DU3 | Radio window (FW-L5-RADIO; the one traffic rule for contract, firmware and P-QB4) | In every sliding 200 ms window: ≤ 10 ms radio-active in total, ≤ 2 blocks, block starts ≥ 50 ms apart; each block ≤ 5 ms, except that **at most one block per window may be longer than 5 ms, and that block is a single PPDU ≤ 6 ms** (interim, H-L5c). TX, RX, scan and beacon listen all count. No BLE or 802.15.4 RX or scan overlapping an urgent TX burst. **Legal set (exhaustive for P-QB4): 1 × 5, 2 × 5, 1 × 6, 6 + 4, 4 + 6 ms, at 50 ms and 95 ms start spacing. 2 × 6 ms is never legal**; it is a stress-only bound and is never run as a legal P-QB4 case. FW-TX1 unchanged | worst legal at the DU1 entry state (round4 §3: store at V_RES, BLE 4 + 6, 1.232 W, 470 µF): bus margin +0.536 V, V_BR ≥ 2.808 V; stress 2 × 6 +0.510 V, 2.796 V. Store empty, branch at line value (round5 §3c, a different case): worst legal +0.915 V, V_BR ≥ 2.929 V; stress 2 × 6 +0.895 V | no LL_SHED with each legal pattern on each radio, RX included; V_BR ≥ 2.70 V |
| DU4 | Urgent-TX caps | Wi-Fi 17 dBm HT20 only, 802.11b off; 802.15.4 17 dBm; BLE 16 dBm; fallback 16 dBm on all radios if the IDF APIs are missing (H-L5a) | rows 299 / 310 / 340 mA (S31 v0.6 Table 5-5, typical) | measured peak ≤ 299 / 310 / 340 mA at the caps |
| DU5 | Wake with an empty store and V_BR = 0 (FW-L5-WAKE) | U90 enabled at wake. **Ready input: VBR_OK** (U95 TLV7011 output, V_BR ≥ 3.22 V rising / 3.17 V falling, through 1 kΩ to 74HC165 byte 1 bit 6; §11a). **Valid sample (v0.9d):** a VBR_OK value counts only if it comes from a completed 10 ms 165 poll taken ≤ 20 ms ago, with no read error, since the current branch enable; a stale sample (none valid in the last 20 ms), a missing or invalid read counts as **not ready** for backlight admission; an MCU reset restarts the wake from the next branch enable and no VBR_OK value survives it (stuck-chain detection by fixed reference bits: H-L5b). With CH13 below BUF_LOW (1.10 V) there are **three cases (v0.9e; lead #3 7644865675)**, t from branch enable. (1) **Normal:** BL_EN and all radio activity start at the first 10 ms 165 poll at or after 100 ms that reads a valid VBR_OK = 1 within [100, 110] ms, so **service ≥ 100 ms and ≤ 110 ms**. (2) **Late-ready** (first valid VBR_OK = 1 in (110, 150] ms): a **radio-release timer at 110 ms**, independent of the 165 read, releases radio (urgent TX included) under DU3 regardless of readiness, **never later than the 150 ms cap**; BL_EN rises only at the first poll with a fresh valid VBR_OK = 1 (≤ 20 ms old), e.g. ready at 120 ms → BL_EN ≤ 130 ms; no UI_BR_NOT_READY. (3) **Timeout 150 ms:** no valid VBR_OK = 1 by 150 ms; radio has already been released by the timer, so a stale, missing or invalid VBR_OK never defers urgent radio beyond 150 ms; BL_EN stays low until a fresh valid VBR_OK = 1 is read, and UI_BR_NOT_READY is reported to HA (self-clearing when VBR_OK = 1). **Urgent-radio deferral ≤ 110 ms (timer), ≤ 150 ms cap** (lead-approved extension, #3 7644523076 and 7644865675; the 100 ms deadline of #3 7642678566 is superseded for this row). With the store at or above BUF_LOW the 100 ms quiet window alone applies | round5 §3a/§3b: VBR_OK ≤ 27.7 ms (1200 µF); service 100 ms; worst bus margin +0.893 V, V_BR ≥ 2.929 V after BL_EN; timeout path no shed (+0.893 V); round7 §2: the late-ready BL_EN state is the timeout-path state (V_BR ≥ 3.22 V, DU3 traffic), +0.893 V. The round-4 "BLE 6 + 4 at C_VBR ≥ 800 µF sheds without the quiet window" claim is withdrawn (no-quiet +0.247 V, no shed) | no shed; no blank after BL_EN; V_BR ≥ 2.70 V after BL_EN; service delay ≥ 100 ms and ≤ 110 ms; late-ready (VBR_OK valid first at 120 ms): radio at the 110 ms timer (≤ 150 ms cap), BL_EN ≤ 130 ms on a fresh valid sample, no UI_BR_NOT_READY; VBR_OK forced low, stale or invalid: radio by the 110 ms timer (≤ 150 ms cap), BL_EN only after a valid VBR_OK = 1 sample ≤ 20 ms old, UI_BR_NOT_READY raised and cleared on release |
| DU6 | Reserve | ≥ 0.779 J above the 1.02 V cut-off, held back only after a DU1 crossing (17 clean-recovery sheds at the 373 ms CR-1 re-arm bound, 7 worst-case sheds at the DU8 T_BL_MAX deadline (≤ 816 ms, 0.0986 J; one MCU hang at 0.2223 J plus 5 sheds); 22 at the replaced 293 ms). A session that starts with the store already below V_RES has no reserve; DU7 governs | round3 §1 | V_STORE > 1.02 V through 10 forced sheds |
| DU7 | Zero store | No shed and V_BR ≥ 2.70 V (TPS61169 V_IN min [verify]) with the store at 0 V; C_VBR ≥ 470 µF effective (1000 µF design, 800 µF at −20 %) | DU3 and DU5 rows at 470 and 800 µF | no LL_SHED from store 0 V |
| DU8 | Re-arm at minimum C (FW-L5-REARM) | **CR-1 (v0.8m):** SHED cleared by a BL_EN low pulse ≤ 20 µs once the CH1 V_bus reading (every FW-VBUS-BURST sample) has stayed above **CC_V_BUS_REARM = 16.90 V** continuously for 100 ms (any sample at or below restarts the 100 ms), within 150 ms; LL_SHED (74HC165 byte 1 bit 3) is read at the next poll and, if still 1 (a sag between bursts left LL_OK low; PRE̅ wins), the 100 ms qualification restarts (a **retry**, which extends the same shed and is not a new shed). The CH1 condition implies LL_OK = 1 at every sampled instant across all tolerances (true V_bus ≥ U78 rising-threshold max + 38.9 mV; shared REF3125; cr1.out). **Clean recovery** (read-back SHED = 0 at the first attempt): ≤ 373 ms per shed (LL_OK low ≤ 43 ms [E] + first CH1 burst ≤ 80 ms + 100 + 150; the LL_OK-based 293 ms is replaced). **Retries:** while SHED = 1 the store carries the LED at any V_bus, so each retry (≤ 10 + 80 + 100 + 150 = 340 ms, 0.0411 J) draws reserve; **N_R = 1** retry with the backlight on, so a shed with its retry is ≤ 713 ms and 0.0861 J (inside the 1 s sizing basis). If the read-back after the retry still shows SHED = 1 (persistent shed): BL_EN low (boost off, no store load), UI_SHED_PERSIST to HA, the screen sleeps (session ends); attempts continue at most once per 1 s as a ≤ 20 µs BL_EN high pulse plus read-back, and BL_EN is raised only after a read-back of SHED = 0. **Fail-dark status (v0.8m-r3):** every valid 165 status poll re-arms a **poll watchdog** (hardware timer, IRAM ISR) for 15 ms (Q-FW-54); a missed, invalid or stale status read (no valid poll for > 15 ms) drives BL_EN low from the ISR with no pulse, SHED is treated as possibly set, and BL_EN rises again only through this re-arm path (CH1 qualification, pulse, valid fresh read-back of SHED = 0). **Backlight-on deadline (v0.8m-r2):** **T_BL_MAX = 800 ms** from shed detection (the first valid fresh poll reading LL_SHED = 1), not extended by qualification restarts (a CH1 reading that keeps dipping to or below 16.90 V) or by the retry; at the deadline BL_EN goes low (persistent path) unless the latest read-back is valid, fresh (≤ 15 ms old, after the last pulse) and shows SHED = 0; a pending, missing or stale read-back counts as SHED = 1. **SHED is never declared clear without a valid fresh read-back.** Whichever comes first ends the backlight-on shed: the failed retry, a missed poll or the deadline. Worst store load per shed ≤ 816 ms (detection or dark ≤ 15 ms poll-watchdog bound + 800 + BL_EN-low action ≤ 1 ms [E]), 0.0986 J, inside the 1 s sizing basis; clean and one-retry recovery finish before it (87 ms margin). MCU fault (interrupts blocked or CPU halted): the TPS3430 WDO (≤ 1.84 s after the last kick) forces BL_EN_out low in hardware, ≤ 0.2223 J once per session (the reset ends it); cr1.out. The read-back is never skipped; EN gap (boost and LED CTRL both low) ≤ 1 ms | 470 µF: 71 mV droop, V_BR ≥ 2.798 V; max gap 2.39 ms (4.07 ms at 800 µF); 3 ms fails at 470 µF | V_BR ≥ 2.70 V; no blank through 10 forced sheds |
| DU9 | After a shed (FW-L5-REP) | One 5 ms block per 400 ms **for the rest of the session** (re-arm restores the backlight, not the DU3 window) | round5 §3c: +1.255 V, V_BR ≥ 2.999 V | no second shed |
| DU10 | Set point | 1.30 W, contingency 1.232 W (L1-C); every DU row is modelled at both | both pass | run at the set point in use |

## 11c. Hold-up state and transition table (v0.8b, operative; identical to parts-selection §20.3)

States NOT_READY and READY; degraded-awake is an overlay. Preserves the lead rulings (#3 7640543824 item 3; CHG_INH precedence). Bench P-VCELL1/2 and P-CHGINH use these IDs.

| ID | Event or state | Rule (operative) | Basis |
|---|---|---|---|
| HU1 | Boot / reset | NOT_READY; CHG_INH inhibited by its pull-up until firmware; no output before READY and ARM | §19.3 |
| HU2 | Sample validity (FW-CELL-VALID) | A CH10 sample is valid only after MODE = 0 for ≥ 100 ms; samples during MODE = 1 or < 100 ms after it are MODE-invalid | round3 §3 |
| HU3 | Admission sample, new call (FW-CELL-ADMIT) | CHG_INH asserted (Q_CELL open) ≥ 400 ms, then CH10; READY at ≥ 2.420 V measured on 3 admission samples, plus a valid HU5 cross-check. An open cell reads ≤ 1.04 V (τ 75 ms via 750 k; 1 µA Q_CELL leakage [verify] + 20 mV) → NOT_READY | round4 §4 |
| HU4 | Running sample, existing calls | Running budget 46 mV; below 2.338 V measured → NOT_READY and existing outputs open (true floor 2.292 V) | §19.3 |
| HU5 | Cross-check (open 750 k) | **Acquisition:** Q_CELL closed (CHG_INH released and LL_SHED = 0), MODE = 0 for ≥ 100 ms, then CH10 and CH2 in one scan (≤ 1 ms apart); pass if \|Δ\| ≤ 60 mV; one retry within ≤ 1 s. **Validity (CR-2, v0.8m):** a passed cross-check is taken with Q_CELL closed and stays valid from acquisition, whether Q_CELL then stays closed or opens, until the first expiry case (a)–(d) below; nothing else expires it (with Q_CELL open the pair drifts ≤ 4 mV in 600 s, bounded by (b)). **Expiry (each case):** (a) start of any MODE = 1 episode; (b) 600 s after acquisition; (c) a failed refresh (\|Δ\| > 60 mV after the retry, a scan error, or either channel range-INVALID); (d) reset. Expiry starts the HU13 deadline | round4 §4; round5 §4 |
| HU6 | Invalid or stale samples | MODE-invalid: existing calls keep their state and are re-decided at the first valid sample (≤ 0.3 s after MODE returns to 0). Range-INVALID (outside 0–2.63 V) or no valid sample for > 10 s with MODE = 0 → NOT_READY and existing outputs open (a failed cross-check is HU13 case (d)) | round4 §4 |
| HU7 | Repeated MODE = 1 (FW-CELL-MODE) | A second MODE = 1 episode that starts before a valid sample opens existing outputs at its start. Hardware: HOLD_TRIP charge = MODE accumulates across episodes and clears ARM at 1.30–1.60 s. Unobserved drain ≤ one hold-up episode (≤ 217 mV) | round4 §4, §5 |
| HU8 | Cross-check refresh after MODE = 1 | Refresh (HU5 acquisition) within 10 s after MODE returns to 0. Any reason it cannot refresh or the refresh fails (CHG_INH held for degraded-awake or low-line, failed check, scan error) is handled by HU13 | round4 §4; round5 §4 |
| HU9 | Degraded-awake overlay | CHG_INH and UI_CHG_INH held; no new call admitted (DU2); existing calls under HU4–HU8 | lead #3 7640543824 (3) |
| HU10 | READY recheck | HU3 availability sample every ≤ 10 s while READY | §19.3 |
| HU11 | Low-line CHG_INH | Enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s; released while NOT_READY except in degraded-awake; hardware SHED and M18 dominate | §18.5 |
| HU12 | PFB_OK status read (FW-PFB-READ; lead #5 Q-FW-49) | PFB_OK is MCU-readable on a GPIO through U101 (SN74LVC1G17, 1 kΩ series; §11a; pin H-PFBIO) and is a second loss source beside the AC cross-check. PFB_OK = 0 confirms a loss (LOST path, Q-FW-45). **One clock (v0.9d; lead #3 7644523076, Q-FW-51).** The 55 ms and 63 ms figures are qualification windows, not separate timers: at loss PFB_OK falls ≤ 63 ms after the last qualifying peak (LOWPK ≤ 22.08 ms); at return PFB_OK rises at the first qualifying peak. **AC return** = the first CH0 sample with V_AC_pk > 10.31 V after a loss. The comparison is suspended from AC return until AC_OK has re-qualified **or 1666 ms (the PFB bound) have passed, whichever is first**, so an AC_OK that never re-qualifies suspends it for at most 1666 ms. **v0.9c (Q-FW-52): the V_AC_pk comparison uses the no-compare dead band 7.84–10.31 V** (PFB band 8.37–9.78 V ± E_VAC 0.53 V, §11a): **qualification runs continuously on CH0, including during the suspension** (v0.9e): V_AC_pk > 10.31 V for ≥ 55 ms expects PFB_OK = 1 and V_AC_pk < 7.84 V for ≥ 63 ms expects PFB_OK = 0 (each expectation forms only after its window and is recognised at the next poll, so the hardware skew is inside it); no expectation and no comparison inside the band. **Mismatch dwell:** starts at the first poll at which the comparison is enabled, an expectation exists and PFB_OK disagrees with it; it resets on any agreeing poll or when the expectation lapses; disagreement for > 100 ms is a sensing-inconsistency fault (outputs safe, installer-visible); on the poll grid the fault is raised at the first poll with elapsed > 100 ms, i.e. 110 ms after the dwell start. **Poll period 10 ms** (PFB_OK GPIO read and V_AC_pk evaluation; firmware assumption, round7 §2). **Missed poll (v0.9i, Q-FW-54; lead #5 7649566775):** any gap > 15 ms (1.5 × the poll period) between consecutive polls counts as a missed poll and restarts the disagreement dwell (the new dwell starts at the next enabled disagreeing poll); the fault deadlines below assume no missed poll, and the worst resume under flash and radio load is a bench release blocker (H-FW-HU12T). **Fault deadline = t_ref + qualification allowance + 100 ms + one poll (10 ms)** (lead #3 7644865675); allowance = **max(one poll (10 ms) for grid alignment, window + one poll if the expectation is not yet formed)**: 65 ms at return, 73 ms at loss, never less than one poll (v0.9f, round8 §2; the zero allowance is withdrawn). **Off-grid resume (v0.9f):** the 1666 ms cap does not fall on the poll grid, so the comparison is first evaluated at the **first enabled poll at or after AC return + 1666 ms** (wait < 10 ms). Return, AC_OK never re-qualifying: t_ref = AC return + 1666 ms → **fault ≤ 1841 ms after AC return**; with the mismatch expectation already formed before the resume (prequalified) the fault is ≤ 1666 + 10 + 110 = **1786 ms** after AC return (AC return at poll-grid offsets 0 and 6 ms → 1780 / 1784 ms); return, AC_OK re-qualifying at t_q < 1666 ms: t_ref = t_q → ≤ t_q + 175 ms; loss (comparison not suspended): t_ref = first poll with V_AC_pk < 7.84 V → **≤ t_ref + 183 ms**. This catches Q stuck high at the next real loss and Q stuck low above the band. Read only: RUN_ON_AC and HOLD_TRIP = MODE stay in hardware and do not depend on the read; a GPIO pull or misdrive cannot reach the PFB_OK node | lead #5 7642559615; lead #3 7644523076, 7644865675; §17.3; round7 §2; round8 §2 |
| HU13 | Cross-check deadline (FW-CELL-XC) | **Origin = the first HU5 expiry since the last valid cross-check**; later MODE = 1 episodes, retries and repeated expiries do not move it. If no valid cross-check by **origin + 10 s**: existing outputs open, NOT_READY, cause per HU14. Cases: (a) MODE = 1 expiry, refresh passes within 10 s → no action; (b) repeated MODE = 1 episodes inside the 10 s → origin unchanged, outputs open at origin + 10 s unless a refresh passes (HOLD_TRIP = MODE still clears ARM in hardware at 1.30–1.60 s accumulated, HU7); (c) 600 s age expiry → refresh within 10 s, else as (b); (d) failed refresh (\|Δ\| > 60 mV after the retry) → outputs open at once, XC_FAIL; (e) a charge inhibit blocks the refresh, either CHG_INH held (degraded-awake or HU11 low-line) or hardware LL_SHED = 1 (Q_CELL inhibit = (CHG_INH ∨ SHED), parts §14.2; CR-2) → outputs open at origin + 10 s, XC_BLOCKED_INH; (f) reset → NOT_READY (HU1), RESET | round5 §4 |
| HU14 | Fault cause and automatic recovery (FW-CELL-REC; lead #3 7642678566 (2)) | When HU13 opens outputs, the cause **XC_EXPIRED** (cases b, c), **XC_FAIL** (d), **XC_BLOCKED_INH** (e) or **RESET** (f) is reported to HA as an installer-visible fault. **Recovery is automatic:** XC_BLOCKED_INH retries when the block clears (HU11 release, the degraded session ends, or SHED cleared by the DU8 re-arm); XC_EXPIRED and XC_FAIL retry every ≤ 10 s with MODE = 0; RESET starts at boot. Each retry is HU5 acquisition then HU3 admission (CHG_INH ≥ 400 ms + 3 samples; ≤ 2.3 s to READY). The fault clears in HA on READY. Outputs return only as new calls through READY and ARM, never during a degraded session (DU2) | round5 §4 |

## 11a. ADS7953 channel map (v0.5-draft, #6 (g))

U9 ADS7953 (16 ch, 12 bit, REFP = 2.5 V REF3125). CH0–CH9 follow the
order in power-architecture §9. hw-firmware owns the scan order.

| CH | Net | Source / scaling | Notes |
|---|---|---|---|
| 0 | V_AC | AC sense (ACS node: terminal \|v_R − v_C\| after one BAS21 and the low-side bridge diode); **v0.9c: 105 kΩ / 5.00 kΩ 0.1 % 25 ppm/K (1/22), 1 nF C0G** | Terminal peak **V_AC_pk = 22 × V_CH0,max + 1.475 V** (burst ≤ 20 µs over a half-cycle); **CH0 error E_VAC = 0.53 V** at the PFB band (table below, Q-FW-52); PFB_OK compare dead band 7.84–10.31 V (§11c HU12); power-arch §9 |
| 1 | V_bus | **v0.9c: 105 kΩ / 5.00 kΩ 0.1 % 25 ppm/K (1/22), 1 nF C0G at the pin** (R_th 4.77 kΩ, τ 4.8 µs) | CHG_INH valley input; **CH1 error budget E_VBUS = 0.23 V** (table below); **CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V**; read per FW-VBUS-BURST |
| 2 | V_SUP | TPS61094 SUP pin | after Q_CELL; does not see the cell when Q_CELL is open. **v0.7-draft: cross-check for CH10** (\|V_CELL − V_SUP\| ≤ 60 mV while Q_CELL is closed; stays valid from acquisition until an HU5 expiry (a)–(d), whether Q_CELL stays closed or opens; v0.8m CR-2: §11c HU5) |
| 3 | CELL_NTC | hold-up cell NTC | |
| 4 | TS_R | terminal sense string, R | |
| 5 | TS_C | terminal sense string, C | |
| 6 | TS_W1 | terminal sense string, W1 | |
| 7 | TS_Y1 | terminal sense string, Y1 | |
| 8 | TS_G | terminal sense string, G | |
| 9 | TS_RHSW | terminal sense, RH switch | |
| **10** | **V_CELL** | cell + ahead of Q_CELL, 249 k / 750 k 0.1 %, 100 nF | cell-ready rule (§11); valid 0–2.63 V at the cell; open lead or open 249 k reads ≤ 1.04 V after the ≥ 400 ms admission dwell (τ 75 ms, NOT_READY; v0.8b §11c HU3); open 750 k caught by the range bound and the CH2 cross-check; TP_VCELL |
| 11 | **spare** | — | reserved for v2 by power-arch §8 |
| 12 | BOARD_ID | 0.1 % divider, 8 codes | §12 |
| 13 | V_STORE | UI store voltage divider | UI buffer level (#6); **L5 degraded entry V_RES = 1.06 V measured** (error budget ±20 mV [E], Gate 2b #6-5) |
| 14 | I_VBUCK | INA186 output (throttle current) | cap monitor (#6) |
| 15 | **spare** | — | reserved for v2 by power-arch §8 |

**Spares: exactly 2 (CH11, CH15).** That meets the "≥ 2 truly spare"
requirement with no margin, and both are already reserved for v2 in
power-arch §8, so a v2 that uses them leaves zero. Reported per (g).

**CH1 V_bus measurement error budget (v0.9c; round5 §6; firmware #5 Q-FW-50).**
Bus-referred at V_bus = 16.62 V (V_LL band top; ADC node 0.7555 V; 1 LSB =
0.610 mV = 13.4 mV at the bus), board 0–50 °C referred to 25 °C.

| Term | Basis | mV at V_bus |
|---|---|---|
| REF3125 initial | ± 0.2 % | 33.2 |
| REF3125 drift | 20 ppm/K × 25 K | 8.3 |
| Divider ratio | 2 × 0.1 % × 105/110 | 31.7 |
| Divider TCR | 2 × 25 ppm/K × 25 K (opposite) | 19.8 |
| Divider ageing [E] | 2 × 0.05 % load life | 15.9 |
| ADS7953 offset | ± 3.5 LSB [SLAS605C §7.6] | 47.0 |
| ADS7953 gain | ± 2 LSB at full scale × 0.302 | 8.1 |
| ADS7953 INL (S grade) | ± 1.5 LSB [SLAS605C §7.6] | 20.1 |
| Quantisation | ± 0.5 LSB | 6.7 |
| Input leakage [E] | 100 nA × 4.77 kΩ (61 nA typ at 125 °C) | 10.5 |
| Filter lag (reads high) | 1.14 V/ms [E] × 4.8 µs | 5.4 |
| Valley sampling (reads high) | 1.14 V/ms [E] × 20 µs | 22.7 |
| **Worst-case linear sum** | uncalibrated | **230 → E_VBUS = 0.23 V** |

- RSS of the static terms plus the one-sided dynamic terms is 103 mV.
  Firmware's provisional 0.10 V covers the RSS only, so **E_VBUS = 0.23 V**
  and **CC_V_BUS_ABOVE_LL = 16.85 V** are operative. A per-board two-point
  calibration would give 0.12 V; it is not assumed.
- **CC_V_BUS_REARM = 16.90 V (v0.8m CR-1, DU8 re-arm).** CC_V_BUS_ABOVE_LL
  clears the U78 *falling* threshold; re-arming needs the *rising* one.
  U78 and the ADS7953 share the REF3125, so its error cancels. Rising max
  16.6724 V (parts §16.3 stack plus divider TCR and ageing [E]); a CH1
  reading above 16.85 V only guarantees 16.6615 V (−10.9 mV), so 16.85 V
  does not imply LL_OK; above 16.90 V guarantees 16.7113 V (**+38.9 mV**;
  minimum level 16.861 V). At 17.5 VAC (true valley ≥ 17.84 V) CH1 reads
  ≥ 17.630 V, +0.730 V above CC_V_BUS_REARM, so ripple at the minimum line
  never blocks the re-arm. hardware/power/cr1.out.md.
- **FW-VBUS-BURST:** in each 100 ms valley window, CH1 is read as a
  same-channel burst (ADS7953 manual mode, first 2 frames discarded, so no
  kick-back from another channel) at ≤ 20 µs spacing for ≥ 20 ms. A longer
  spacing dt adds 1.14 V/ms × dt to E_VBUS. A sag shorter than the 80 ms
  between bursts can be missed; the TLV7011 hardware SHED covers fast sags.
- Cross-checks: the CHG_INH enter level (17.0 V reading) is a true valley
  ≥ 16.77 V, +0.15 V above the V_LL band top, so the inhibit still acts
  before the shed. 16.85 V is below the CHG_INH exit (17.4 V), and the
  Q-FW-50 test points (16.70 V holds, 17.0 V releases) still pass.
- Bench: P-CHGINH (c) checks CH1 against a DMM at 16.85 and 17.40 V.

**PFB threshold band and CH0 V_AC error (v0.9c, #5 Q-FW-52; round5 §7).**
Firmware compares PFB_OK with V_AC_pk around the PFB threshold, so it needs
a no-compare dead band.

- **PFB threshold (terminal peak): 8.37 V min, 8.90 V nom, 9.78 V max**
  (TLV7011 0.476–0.524 V × 16 + low-side bridge diode 0.60–1.00 V + BAT54C
  0.15–0.40 V). The "8.37 V" in §11 is the minimum of this band.
- **CH0 error at 9.78 V (terminal-referred, linear sum, uncalibrated):**

| Term | mV |
|---|---|
| REF3125 initial + drift | 19.6 + 4.9 |
| Divider ratio + TCR + ageing [E] | 18.7 + 11.7 + 9.3 |
| ADS7953 offset + gain + INL + quantisation | 47.0 + 4.1 + 20.1 + 6.7 |
| Input leakage [E] | 10.5 |
| Peak sampling + filter amplitude (read low) | 0.1 + 0.0 |
| ADC chain subtotal | 153 |
| Diode-drop correction [E] (bridge 0.60–1.00 V + BAS21 0.50–0.85 V; 1.475 V nom added) | 375 |
| **Total → E_VAC = 0.53 V** | **528** |

- **No-compare dead band on V_AC_pk: 7.84–10.31 V** (PFB band ± E_VAC).
  Compare only outside it: V_AC_pk > 10.31 V on every half-cycle for
  ≥ 55 ms → PFB_OK must be 1; V_AC_pk < 7.84 V for ≥ 63 ms → PFB_OK must
  be 0. The HU12 loss/return skew rules apply on top. At the lowest
  supported line (17.5 VAC) the terminal peak is far above 10.31 V, so the
  band never masks normal operation. The diode term is an estimate; a
  per-board calibration of the 1.475 V offset at a known AC level is not
  assumed. Bench: P-PFB (h).

**MCU status inputs (digital, not ADC; v0.8b, lead #5 Q-FW-49).**

| Input | Source | Path to the MCU | Notes |
|---|---|---|---|
| **PFB_OK** | U98 SN74LVC1G123 Q (1 = AC peaks present within t_w; **v0.9c: 10 kΩ 1 % pull-down**, reads 0 when U98 is unpowered) | **U101 SN74LVC1G17** (V_SYS, input on the PFB_OK node) → 1 kΩ → **S31 GPIO with a 22 kΩ pull-down at the pin**, pin a Gate 2b hold (§12a H-PFBIO); internal pulls disabled (FW-PFB-READ) | HAL status bit; second loss source beside the AC cross-check; disagreement > 100 ms → sensing-inconsistency fault (§11c HU12). Node margins (round5 §5, datasheet I_off ± 10 µA, I_I ± 5 µA): U98 unpowered 25 µA → 0.252 V (**+0.548 V** to V_IL 0.8 V); U98 and U101 unpowered 30 µA → 0.303 V (+0.497 V); all unpowered or ramping 40 µA → 0.404 V (+0.396 V); powered, Q drives (V_OL ≤ 0.1 V low; V_OH ≥ 2.4 V high vs V_IH 2.0 V, load 0.37 mA). GPIO side (safe high-Z read): U101 unpowered or open → 15 µA × 23 kΩ = 0.34 V vs S31 V_IL 0.75 V [verify] (+0.41 V) = loss (fail-safe); U101 high → 2.87 V vs V_IH 2.475 V. Misdrive ≤ 3.3 mA through 1 kΩ cannot reach the PFB_OK node. The v0.9b 100 kΩ sizing failed every unpowered state (2.5–4.0 V) and is withdrawn. TP_PFBQ unchanged |
| **VBR_OK** (v0.9c) | U95 TLV7011 output (V_BR comparator: VBR_OK = 1 at V_BR ≥ 3.22 V rising, 0 below 3.17 V falling) | 1 kΩ → **74HC165 byte 1 bit 6** (polled every 10 ms) | Wake-ready input for FW-L5-WAKE (§11b DU5). No ADC channel used |
| **RADAR_EN** (v0.9, CR-3) | S31 **GPIO56** output, 10 kΩ pull-down | → U117 SN74LVC1G74DCUR CLK (D = PRE̅ = V_SYS, CLR̅ = BRANCH_ON) and U116 (EN_LDO = RADAR_EN ∧ RADAR_ARM ∧ RADAR_LATCH) | low = island off; FW-RADAR-EN/ACF/L5/REG; a shed clears U117, so only a fresh rising edge re-enables |
| **RADAR_WAKE** (v0.9, CR-3) | companion (U111) output, 1.8 V | U114 SN74LVC1T45 (1.8 → 3.3 V) → **74HC165 byte 1 bit 7**, 100 kΩ to GND (reads 0 with the island off) | screen-wake request, latched ≥ 40 ms until WAKE_ACK (FW-RADAR-WAKE); ignored while RADAR_EN is low or compiled out |
| BODY_OK, WDT_RST, ACF_SEEN, LL_SHED, MODE | as before | 74HC165 byte 1 bits 0–4 (§12) | unchanged |

## 12. Open items

- **Q-M4 / Q-M8:** face size for the ruled panel (4" 101–109 mm). The
  board outline follows.
- **Q-M5:** closed on paper (18.1 nominal / 17.5 mm worst, §8; RF1
  measures). **Q-M6:** detect pins break first. **Q-M7 (v0.9, CR-3; replaces the
  PIR depth and option S handoff, removed):** mechanical handoff for the
  radar: A121 centre (+31, −45.1 ± 0.1), seated 0.771–0.899 mm, tab back
  ≤ 0.6 mm; W1F flush window t 1.48 (outer z 29.4, inner z 27.92),
  aperture ≥ 15.5 × 13.3, no marking within Ø 18; ABS-P in the ≤ 2.0 mm
  plate pocket; no back-plate openings behind the chin (§6 B17).
  Mechanical-concept B17, F10 and the `pir_*` CAD parameters need the
  matching update (mechanical's file).
- **Q-B1 (closed by the slot baseline):** the 60 F store goes through the
  board slot at the current depth; +5 mm depth is the fallback. CH13/CH14
  are assigned in §11a (hw-firmware to confirm, Q-B7).
- **Q-B10 / O17:** Eaton HV1840 drawing and tolerances still not
  retrieved. Slot 19.5 mm, y −31 … +15; fallback boss (+24, −35) only if
  L > 44.0 mm.
- **Q-B11 (new):** NHD LED-bar edge unverified (§6).
- **Q-B12:** S31 module on the back top band (§7–§8); U.FL at
  ≈ (−17.6, +49.3), coax zone per F10; mirror and mated height O22.
- **O20 closed:** J3/J4 under the panel at (0, +23 ± 3) (§5).
- **L1–L5 ruled** (lead #3 7639530099, 7639627513 and the option (a)
  first-second ruling); §11 is the operative baseline. L5 under urgent
  TX is ruled and modelled (parts-selection §19.2); P-QB4 confirms.
- **Radar (v0.9, CR-3) open items [verify before layout]:** the A121
  E-plane axis against Acconeer's radiation pattern; the STM32L431CBU6
  boot path (AN2606) and memory map for the RSS build; the Y110 load
  capacitance; TPS3808 price breaks; U66 fan-out with U116 added; the
  JCS-Next UL file (H-CR3-ABS); the TPS61094 reverse block (BUF5-R3).
  Stefan's open question Q-R1 (XE125 kit, on hold for the A121 vs TI
  study) doesn't block the paper application. Decided (#8 7678969413):
  Q-R2 accepted, Q-R4 owner sign-off (H-RAD-REG), Q-R6 pets count as
  presence with no classification.
- **Q-E10:** spring-pin length/stroke and break statement.
- **VA:** the limit is reopened pending transformer ratings (Q-E7
  superseded). Low line: hardware shed and revised guarantee (Q-E22).
- **Firmware board revision ID (v0.3):** a 0.1 % divider on ADS7953
  **CH12**; `board_rev = round(code × 8 / 4096)` gives 8 codes. GPIO43 is
  now DCX and GPIO37 is a reserved strap (NC). Same in D. hw-firmware to
  confirm.
- **Status bits (165 byte 1):** bit 0 WDT_RST, bit 1 ACF_SEEN, bit 2
  BODY_OK, bit 3 LL_SHED, bit 4 MODE, **bit 5 RECOVERY_BTN (only when
  H-PFBIO closes; spare until then), bit 6 VBR_OK (v0.9c, DU5)**, **bit 7
  RADAR_WAKE (v0.9, CR-3; via U114, 100 kΩ to GND)**. **GPIO56 =
  RADAR_EN** (v0.9, CR-3; out, 10 kΩ pull-down).

## 12a. Gate 2b holds (v0.8-draft)

These block any fabrication request. The Gate 2b schematic review closes
each one against the reviewer's Accept-when text, copied **verbatim** below
and in parts-selection §18.11. Annotations for superseded limits are in a
separate column and are not part of the clause.

| Hold | Accept when (verbatim from the reviewer) | Annotation (hw-electronics; not part of the clause) |
|---|---|---|
| **#3-1** PFB pin level | "show the real output polarity/inversion and fail-off defaults in a pin-level diagram, including exact AC sense/ground/diode connections and isolation from ACS; establish an admissible C-open residual envelope and bounded one-shot timing over parts, supply and temperature. P-PFB/P2/P3/P3b/P7 must test the actual timeout/cut chain with ACS stuck present, including boot and return, and distinguish timing from the last qualifying edge versus the initiating loss. Keep 560 µF DNP." | v0.9: PFB default bias (PFB_OK pull-down, U99 pull-up) and the truth table are fixed at Gate 2a (parts-selection §19.3). v0.9b: HOLD_TRIP charge = MODE = ¬RUN_ON_AC (§20.1); hold-up states in contract §11c. Pin level stays here. |
| **#3-2** F-a coordination | "retain F-a but show temperature-aware total clearing and non-clearing partial-fault coordination for bridge, resistor, fuse and fixture over the supported source range, using maker-backed bounds or qualified evidence, and recalculate normal/fault/inrush stresses for the ruled VA envelope. Define safe time/temperature limits before P-FUSE; damage is not a stop criterion. Keep Q-E21 and authorized bench evidence as explicit holds." | v0.9: no fault test before qualified stop limits; 200 °C withdrawn (§19.1). v0.9c: R_S band envelope over the whole fault range and every crowbar state, from an optimiser plus vertex and firing-threshold seeding (A ≤ 2.37 W indefinite; B ≤ 489 J / 120.1 s; C ≤ 87 J; D ≤ 167 J; E ≤ 56 J; fired residual ≤ 49.5 J, fired ≥ 3.55 In half / 4.32 In full), the thermal envelope with afterheat and the crowbar-fails-to-fire path (T_S ≤ 192 °C, T_TCO ≤ 162 °C, PL1 ≤ 104 °C shielded) and the TCO1 window (I²t ≤ 57 A²s, break ≤ 4.24 A, τ_T ≤ 20 s, superseded in v0.9d: ≤ 10 s) (round5 §1, §2b, §2c; parts-selection §21.1). The v0.9b round-4 figures (45.7 J, 488 J, staircase peaks) are superseded. SCR and crowbar-bridge stress, FST breaking capacity and total clearing I²t join H-RS. v0.9d (round 6, lead Q-R6-1): the v0.9c thermal envelope and τ_T ≤ 20 s are superseded by the closed-form adiabatic envelope (T_core ≤ 314 °C, T_S ≤ 197 °C, T_TCO1 ≤ 190 °C, PL1 ≤ 113 °C shielded; R_S sacrificial in fault paths) with TCO1 Tf ≤ 98 °C, f ≥ 0.90, τ_T ≤ 10 s, the H-RS-ST self-test and fired prospective 31.0 A (round6 §1–§3; parts-selection §22.1). v0.9e (round 7, lead #3 7644865675 and Q-R7-1): scope = one fault, crowbar-failed transitions with an R_S fault are double faults out of the analytic envelope; joint bound (superseded in v0.9f) PL1 ≤ 117.6 °C vs 123 °C (FR-PC HDT(0.45 MPa) ≥ 138 °C − 15 K), T_core ≤ 351 °C, T_S ≤ 208 °C, T_TCO1 ≤ 200 °C (round7 §1; parts-selection §23.1); the v0.9d envelope is superseded. v0.9f (round 8, lead #3 7645182839): in-scope fired topology = main-bridge diode short with a healthy crowbar; analytic residual ≤ 87.0 J (band C); fallback (C) shield, PL1/rise ≤ 0.379 (mechanical v1.5); joint bound PL1 ≤ 110.6 °C vs the 118 °C line and 123 °C, T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C (round8 §1; parts-selection §24.1); the v0.9e envelope is superseded. v0.9g (round 9, #3 7645381608): one fired event that changes band during clearing is bounded cumulatively, E_RS ≤ R_S,max × k_F × (2.75 In)² × 10 s + arc = 64.8 J ≤ the carried 87.0 J (round9 §1; parts-selection §25.1); the round-8 envelope (T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C, PL1 ≤ 110.6 °C at 0.379) stands; interrupted-clearing sequences (Q-R9-1) are in scope as Gate 2b hold H-RS-PULSE (lead #3 7645523629) with the P-RS (g) pulse-train release blocker. v0.9h (round 10, #3 7645557900): the round-9 floor is a per-cycle RMS value, so the lemma is applied to the per-cycle RMS history and the start and end partial cycles are added (each ≤ one cycle at the peak R_S current 3.318 A, ×2): E_RS ≤ 50.9 + 6.3 + 14.0 = 71.2 J ≤ the carried 87.0 J (round10 §1; parts-selection §26.1); 64.8 J is superseded; envelope unchanged. |
| **#3-4** contacts / removal | "tie lead time to the inspectable contact/assembly geometry and specified removal envelope, hold P-BODY/W5 with no unsupported break-under-load credit, and resolve the actual no-WDO reset/ARM/witness behavior in the common truth table." | No superseded limit. |
| **#3-6** drawing fit | "inspect matching electronics/mechanical drawings for Eaton worst-case length/diameter/retention, moved boss, AC05-CS, screw/tool access, mated antenna route and thermal/sensor distances. Retain exact FFC orientation, NHD LED-edge, ST7701SN flip/touch and module boot/flash qualification holds; mark no unverified alternate as build-qualified." | P40 table in contract §2 (mechanical v1.3 @ ed177e2: F11 shift, F6, B17); fit items remain here. |
| **#6-1** load/phase, FW-TX1 | "demonstrate ≤5.40 VA across cold start and returns, including longer dropouts, or take the counterexample back to the lead for an explicit new ruling. Make the first second a pass/fail test; enforce ≤3.25 VA in each subsequent sliding 200 ms terminal window from both events. Bound the legal load/phase combinations and attach enforceability evidence for FW-TX1, including exempt-priority traffic; keep P1 measured margin and its ruled fallback separate." | Superseded limit: ≤5.40 VA is replaced by the ruled 16/17 VA first-second envelope and ≤3.25/5.1 VA from 1 s. Still open: load/phase enumeration, the bridge-drop sensitivity (16.024 VA at 0.5 V, §19.4) and FW-TX1 enforceability. |
| **#6-3** isolation transitions | "provide exact pin-level default and transition paths, show how cutoff drives isolation and MODE during normal loss and ACS-stuck loss, and bound both directions through power-down, reset, return and the specified faults, including charger/boost and gate behavior. Carry timed, numeric leakage/rail/energy criteria in P-BUF5 and prove no BT1 reserve debit beyond the recalculated allowance (#3 finding 3)." | v0.9: 0.68 W charger/boost overlap is an estimate [E], not a bound; worst overlap and transitions belong here (§19.6). The 84 mJ bulk-only draw is an objective. v0.9b: every MODE = 1 episode charges HOLD_TRIP (§20.1). |
| **#6-4** 0 V recovery | "apply the ruled floor and no-flicker criterion at the cover, including mandatory traffic, or obtain an explicit, quantified exemption for urgent-TX blanking and its recovery behavior. Bound the actual branch/LED/charger equilibrium and worst-case 0 V recovery with measured acceptance criteria and all admitted traffic; include the fallback setting if retained." | Superseded: urgent-TX blanking is designed out (UI_CHG_INH, FW-L5-RADIO, FW-L5-WAKE, C_VBR), not exempted. v0.9b: one degraded-UI table DU1–DU10 (contract §11b); v0.9c: VBR_OK wake input (DU5) and the DU3 legal set as the one traffic rule; measured acceptance stays here and in P-QB4. |
| **#6-5** ADC acquisition | "define valid depletion/disconnection handling, fail-off for existing and new calls with true-OCV/delay margins, and prove acquisition/error, bounded recovery and no chatter under charger/TX/reset/return. Reconcile P-CHGINH and the remaining 18.0 V text with L4 and the state table; keep hardware inhibits dominant." | v0.9b (historical, superseded by v0.9c): one hold-up table HU1–HU12 (contract §11c): admission dwell ≥ 400 ms (τ 75 ms), open cell ≤ 1.04 V, stale > 10 s, FW-CELL-MODE, cross-check expiry. v0.9c: HU1–HU14 (HU5 acquisition and expiry cases, HU13 deadline, HU14 HA cause and automatic recovery); CH1 error budget E_VBUS 0.23 V (§11a). The 18.0 V text is withdrawn (L4: V_LL 16.5 V). |
| **#6-6** as-built thermal/energy | "link the rated/end-of-life energy and local thermal/tolerance assumptions to the as-built geometry and test conditions, including simultaneous loads and the actual fallback envelope if used. Keep 19.5 mm slot, retention, boss/clearance and thermal separation as mechanical acceptance items, and keep full UX/TH2 traces as later evidence rather than calling the model a physical pass." | No superseded limit; the 1.232 W fallback envelope is ≥ 258 s to V_RES (§19.6). |

Other holds (no reviewer clause; a lead clause where one is given):

| Hold | Subject and Accept when |
|---|---|
| **H-RS** | Pin-level R_S protection domain: differential true-RMS² sensing across R_S with the error budget (1.03–1.37 W), passive replica memory, aux LDO from the crowbar bridge, normally-fire gate with Q_H hold-off and its power-up ordering, R_CB and crowbar bridge surge ratings (SCR and D22–D25 not claimed to survive a clearing event; failure modes inside the envelope, parts-selection §20.1), FST breaking capacity (prospective 31.0 A rms fired, the round5 §1b conducting maximum with R_F1 = 0 — the 29.5 A figure is withdrawn — / 66 A hard short [E] at 33 VAC) and total clearing I²t, F1 thermal memory (round5 §2c model [E]), AC05 short-time capability, crowbar V_FIRE max (≤ 12 V assumed) and R_CB, verified MPNs; qualified R_S / plastic stop limits before any P-FUSE or P-RS fault test (required enclosure material rating, Q-E21); P-RS cooling-curve check of d ln u/dt ≥ −1/τ_r. F1 element inside the round11 kernel class (first-order or two-body, τ ≥ 0.43 s, R_hot/R_cold ≤ 5.2; round11 §1, v0.9i). **TCO1** MPN, Tf/Th, I_r ≥ 2.5 A AC, U_r ≥ 50 VAC, fusing I²t > F1 clearing I²t, sleeve; Tf ≤ 98 °C, T_m ≥ 210 °C (v0.9f, round8 §1; was 200 °C in v0.9e and 190 °C before); measured k_T, f ≥ 0.90, ρ, ρ_pl and τ_T ≤ 10 s (P-RS (f)) inside the round6 §2 / round8 §1 window; TP-PL1–4 inside the P-RS (f) limits. **Accept when (lead, #3 7641486846, Q5): "no false fire across 17.5-33 VAC, power-up and AC return including 1-1000 ms dropouts and bounce, at both temperature extremes."** |
| **H-RS-ST** | **R_S protection self-test** (lead ruling Q-R6-1, #3 7644626225): power-on and periodic (period ≤ 24 h) test of the replica detector and the crowbar gate path up to the gate drive, **without firing into the line**; on failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL). Concept (parts-selection §22.1): MCU-driven test injection into the RMS² sense input through an isolating, fail-to-fire stage (a stuck injection can only fire the crowbar); the gate-drive node read back through an isolated status; a test-block element in the gate path that conducts unless actively driven and is itself proven to return to conduction in every test. Coverage, the test-block element's own failure modes, the period and the exposure argument are this hold; every crowbar-failed transition combined with an R_S fault is an independent double fault outside the analytic envelope (lead #3 7644865675); this hold limits its exposure to one period (≤ 24 h). **Accept when (lead, #3 7644626225, Q-R6-1): "the coverage shows every single detector or crowbar-gate failure that would prevent firing is detected within one period, and the period is chosen so the exposure is justified in writing."** |
| **H-RS-PULSE** | **TCO1 lag under pulsed heating (interrupted clearing)** (lead ruling Q-R9-1, #3 7645523629): with an R_S fault (the single fault), mains drops and brownouts are normal environment, so a crowbar event that clears, re-arms and fires again on each AC return is in scope. Gate 2a basis (accepted): each fired event adds ≤ 71.2 J (round10 §1, per-cycle form; was 64.8 J in round9 §1); average R_S power ≤ 2.37 W, TCO1-governed; F1 thermal memory only shortens later clearings. The TCO1 lag under pulsed heating is not yet bounded. Bench: P-RS (g) interrupted-clearing pulse train (repeat AC drops timed inside the clearing until F1 or TCO1 opens), a **release blocker**: PL1 ≤ 118 °C and T_TCO1 ≤ 210 °C, and the unit ends safe. **Accept when (lead, #3 7645523629, Q-R9-1): "before release, bound TCO1 lag under pulsed heating using the chosen TCO1 part's data, or show it with a bench measurement."** |
| **H-L5c** | **Accept when (lead, #3 7641486846, Q2): "the modelled margin is re-proven with the real worst PPDU and beacon/DTIM RX timing, with no shed at an empty store."** Interim rule: one PPDU ≤ 6 ms (DU3; round3 §6, round4 §3). |
| **H-L5a** | IDF on the ESP32-S31 provides, and the degraded-session code uses: Wi-Fi max TX power (`esp_wifi_set_max_tx_power`), 11b rates off (`esp_wifi_config_11b_rate`), HT20 (`esp_wifi_set_bandwidth`), BLE and 802.15.4 TX power setters. If any is missing, use option 2 (16 dBm all radios); if 11b cannot be disabled, P-QB4 measures 11b peak current at the cap before release. Enforceability of DU3 and DU5 (block and window rule, RX/scan/beacon counted, wake radio quiet; modem-sleep listen interval/DTIM). |
| **H-L5b** | Pin-level re-arm path: TPS61169 CTRL shutdown delay (SNVSA40B) > 20 µs pulse; TPS61021A EN restart and TPS2553 turn-on times (SLVSDM0, SLVS841G); EN gap (boost and LED CTRL both low) ≤ 1 ms (DU8); C_VBR ≥ 470 µF effective (1000 µF design) so V_BR stays ≥ TPS61169 V_IN min (2.70 V [verify]) at zero store (DU7); UI_CHG_INH pin level (U100 into BQ25173 /CE); P-QB4 photodiode shows no blank through a forced shed and re-arm. |
| O16 | NHD LED-bar edge confirmed from Newhaven. |
| O17 | Eaton HV1840 length tolerance; boss fallback (+24, −35) if L > 44.0 mm. |
| O19 | F1 local derating; clips vs pigtail. |
| O21 | Taoglas FXP73 drawing dimensions. |
| O22 | U.FL mirror and mated height. |
| **H-PFBIO** | PFB_OK MCU input (lead #5 7642559615, Q-FW-49): GPIO assignment. The §14.7 map has 0 spare GPIO. Proposal: move RECOVERY_BTN (GPIO57, non-safety, polled) to 165 byte 1 bit 5 and put PFB_OK on GPIO57 through U101; fallback PFB_OK on 165 bit 5 (polled, no GPIO) only if the lead accepts a non-GPIO read. Close when the S31 pin map names a non-strapping GPIO with no JTAG/USB/LCD function, hw-firmware confirms the HAL bit, and P-PFB (f) passes. **Lead ruling 6 (#3 7642678566): RECOVERY_BTN moves to 165 bit 5 only if recovery is app-level; the ROM BOOT strap (GPIO61, 10 kΩ pull-up, pulled low on the TC2030 header), the TC2030 UART0 programming path and USB Serial-JTAG download (GPIO33/34) stay unchanged, so recovery works with an unhealthy or non-booting app. Also close when P-PFB (g) shows ROM download entry and a reflash from an image whose app fails to boot.** |
| **H-RAD** | Radar bench acceptance (CR-3, lead #8 7678378510; docs/deltas/bench-plan-v9.0-cr3-radar-delta.md). Close when P-RAD1, P-RAD2 (Path N, or Path F under H-CR3-ISO), P-RAD3–P-RAD6, TH-RAD, RAD4-S1…S8, RAD-VA1…VA5, QB4-R1…R3, BUF5-R1…R4, **P-CAP4-R** (normal) **and P-CAP3-R** (single fault) all pass on the rev A board at their stated limits, with tab power ≤ 10 mW measured at R118 and the BUF5 transfer headroom ≥ 1.0 ms. **P-CAP4-R** (normal runs, no fault injected) must show the throttle settling **≤ 19 ms** from each radar load step and **first second ≤ 16 VA, ≤ 3.25 VA from 1 s** in every sliding 200 ms window, including the FW-RADAR-VA wake and dark transitions. **P-CAP3-R** (the P-CAP3 UI-branch faults injected, radar running) must show **first second ≤ 17 VA, ≤ 5.1 VA from 1 s** (not met on paper with the r3-corrected fault load; H-VA-FAULT must close first). The stop values (17 / 3.4 VA normal; P-CAP3 limits and 5.5 VA fault) abort a run and are not acceptance. None of these rows runs before H-RAD-REG closes. |
| **H-RAD-REG** | **Owner sign-off (Stefan) before first RF operation of own boards** (CR-3; Stefan's decision #8 7678969413). Stefan owns the regulatory determination; the team does no regulatory analysis. Closes when Stefan's explicit go-ahead for the first RF operation (powered bench, prototype or installed) of the identified board revision is recorded on the issue. FW-RADAR-REG keeps RADAR_EN compiled out until this closes. |
| **H-VA-FAULT** | **Single-fault line VA (apply r3, reviewer #8 7679269420 finding 1; lead decision pending).** The corrected fault load (continuous RX added; firstsec.py and rework.py case G) gives **5.712 VA from 1 s with no radar** and 5.737 VA with the radar (AWAKE), against **5.1 VA**; first second 16.89 / 16.90 ≤ 17. The 4.996 / 5.003 VA figures are withdrawn. No enforceable exclusion exists in the current design. Options (cr3_radar.out.md §2b): **O1** RILIM ≥ 107 k (I_OS 217–287 mA; 5.031 VA) limits the branch in normal operation below the 320 mA need at 1.30 W; **O2** an independent averaged over-current trip on the total buck current into SHED (trip ≈ 520 mA, τ 30 ms, ≈ 14 ms to trip) [E], recommended; **O3** a re-ruling of the limit. Also pre-existing: the 76.8 k I_OS min (303 mA) is below the 320 mA normal need at the 1.30 W set point. Closes on a lead ruling and, for O1/O2, a reviewed design change and P-CAP3-R. |
| **H-CR3-ISO** | Front/back wake isolation (Q-R10, lead ruling #8 7677786378). Two acceptance paths in P-RAD2 (bench v9.0). **Path N (nominal):** P-RAD2 meets the with-wall (27.1 dB) and no-wall (36.9 dB) limits separately, (b) gives no WAKE and the scored front/rear trials pass. **If either limit is not met, the only fallback is a tighter wake rule** (minimum wake range 0.5 m and/or approach plus dwell, firmware): **Path F.** **Path F entry (apply r3):** any Path N rear-side miss enters Path F: an (a) isolation shortfall in either wall condition, a WAKE in (b) (a (b)-only miss with (a) met included), or a rear WAKE in T4–T6. Each missed item is **recorded on the issue as a miss** with its measured value ((a) dB shortfall per wall condition; (b) WAKE count and range; rear WAKE count per set) and stays a miss. A front-only miss in (c) (front WAKE late or missing) does not enter Path F: it fails P-RAD2 and goes to the lead. With the tighter rule (F-R: floor 0.5 m, no added latency; F-C: confirmation dwell T_c ≤ 0.30 s; parameters recorded; bench v9.0 P-RAD2), (b) and T1–T6 are rerun at the same trial counts, and Path F closes this hold only with **0 rear or through-wall screen wakes** in every rear set and the front 1.5 m wake ≥ 48/50 within **0.5 s + T_c (≤ 0.8 s)** (approach) or 2.0 s (dwell). PRESENCE through walls stays allowed (Stefan accepts it). **No hardware change** (no ABS-T, window or layout change) and no acceptance of rear wake on either path. |
| **H-CR3-FS** | First-second and short-dropout VA with the radar load (Q-R11, lead ruling #8 7677786378): **a Gate 2b schematic item**, not apply work. Close at the Gate 2b schematic review when firstsec.py models dropouts shorter than 63 ms with the radar island load and the worst case stays ≤ 16 VA (≤ 17 VA single fault). Until then the bound is the worst modelled return plus the radar term (15.01 / 15.89 VA). |
| **H-CR3-ABS** | Back absorber ABS-P (Q-R12, lead ruling #8 7677786378; MISC31 Laird Eccosorb JCS-Next 1.5 mm -SA), confirmed at Gate 2b. Close when **both** hold: (1) **either** the UL file shows UL 94 **V-0** at the thickness used (≤ 1.5 mm) with a temperature rating covering the plate pocket, **or** the absorber is moved outside the enclosure-wall flame argument, with explicit flame-boundary evidence from hw-mechanical (a non-V-0 absorber is allowed only with that evidence); and (2) a Laird quote fixes the ordering code and price. No other fallback. |
