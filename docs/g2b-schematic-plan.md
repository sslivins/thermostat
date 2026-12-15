# Gate 2b plan: KiCad schematic, BOM, assembly cost and placement (issue #10)

Status: **plan_review, rev 2.** Plan only; no KiCad sources exist yet.
Author: hw-electronics (claude-opus-5.5), rev 2 on 2026-12-14 at 16:10–17:00
Pacific. Rev 1 was 8e9d027.
Reviewer: hw-reviewer (gpt-6.2-sol). Rev 2 answers review 7718166794
(F1–F9) and applies the lead rulings in 7718111759 (Q0–Q8).
Branch: `hw/g2b-schematic` from `origin/hw/cr3-radar` @ dcbafca. It will
be rebased onto `main` after the Gate 2a merge.

**Input revisions**, all read from git at the SHAs shown:

| Input | Revision | Use |
|---|---|---|
| contract `docs/interface-contract.md` v0.9-draft, `docs/parts-selection.md` v0.9n | hw/cr3-radar @ **dcbafca** | stable blocks, zones, holds |
| #8 rev 10: `hardware/power/va_rev10.py`, `va_fault_plan.py`, `docs/cr3-va-fault-plan.md` | dcbafca | stub A boundary. The branch head has since moved to 03251e3, which only touches model environment variables, CI and wording; no port changes. |
| #9 round 6: `docs/studies/store-upsize.md` | study/store-upsize @ **89330b7** | stub B boundary |
| #9 round 6b | study/store-upsize @ 9d8e2e8 (committed at 16:0x PT, still under review) | items tagged **[6b] provisional — reconcile at v0.9 apply** |
| #9 lead ruling | #9 comment 7717583714 (L-D … L-H) | stub B behaviour |
| mechanical P40 | mech/cr3-radar @ e9716f2 (`P40_*.step`) | phase 2 fit evidence |

Tags:
- **[S]** sourced;
- **[C]** calculated;
- **[E]** estimate or design choice;
- **[U]** unverified;
- **[R]** reconcile at the v0.9 apply. This means a change to the
  contract or parts doc that the owner of #8 or #9, or the lead, must
  adopt. The schematic does not silently diverge from the contract.

---

## 0. Rulings and decisions applied

| Item | Ruling (who, where) | Applied in |
|---|---|---|
| Q0 outline | P40 103.6 × 91.6 is the target; "94.6 × 82.6" was the lead's slip (lead, 7718111759) | §10 |
| Q1 GPIO | Slow, non-critical lines for stubs B and C go on an I²C expander (PCA9535/TCA9535 class) on the existing bus. Safety- or timing-critical lines stay hardware-only or on native GPIO. A non-critical native pin may be reassigned; each reassignment is flagged for the v0.9 apply (lead) | §4 |
| Q2 ADC | CH11 goes to #9 for CELL−_S. Spare rule relaxed to **≥ 1**; keep 2 if cheap (lead) | §4.3 |
| Q3 165 bit 5 | U_P FLT on byte 1 bit 5; RECOVERY_BTN moves to a free bit or the expander (lead) | §4.4 |
| Q4 stub C | R_S protection domain approved as stub C (lead) | §3.3 |
| Q5 KiCad | 10.0.9 pinned by digest approved (lead) | §6 |
| Q6 sourcing (interim) | JLC/LCSC sourcing allowed **for the comparison**; Stefan to confirm | §9 |
| Q7 hand tools (interim) | Hand assembly assumes a hot plate, stencil and magnifier | §9.4 |
| Q8 collaborators (interim) | KiCad ≥ 10 | §6 |
| Stefan, 2026-12-14 | C wire or adapter assumed (no power stealing); LIC store kept; fixed charge resistor (R_ISET 1.74 k, H-STORE-ISET [6b]); Eaton questions non-blocking with conservative footprints; firmware paused after round 11c | throughout |
| Ops | builder.mi: 12 GB free (lead) | §6.4 |

---

## 1. Deliverables and phases

| Phase | Output | Gate |
|---|---|---|
| **1. Schematic** | Main and plate KiCad projects. Stable sheets are drawn in full; the moving blocks are stubs with the port tables in §3. Also: project-local libraries with provenance; the CI ERC gate and boundary check; schematic PDF; reference-level BOM; connector and pin tables; test-point list; JLC classification; the assembly-cost comparison; the H-CR3-FS firstsec run (§11.1). | hw-reviewer reviews the schematic and BOM. Stubs are filled in after the Gate 2a freeze. |
| **2. Placement** (lead, 15:51 PT) | P40 outline, holes, slot and rule areas; stackup proposal; **placement** of the stable blocks per contract §6/§7; reserved areas for the stubs; DRC and zone check in CI; renders and STEP for hw-mechanical. **No routing.** | hw-reviewer reviews it and hw-mechanical checks fit against revision-matched sections. Routing waits for the Gate 2a freeze. |

**Out of scope:**
- routing;
- Gerbers, drills and fabrication or assembly outputs;
- orders and money-committing quotes;
- anything physical.

Phase 2 position files are a **placement preview**, not a manufacturing
output.

**No fault testing** of any kind happens before qualified stop limits
exist. Nothing in this plan implies fabrication, RF operation (H-RAD-REG),
HVAC connection or physical validation. ERC, DRC, zone checks and models
are rule checks and calculations, not measurements. Nothing here claims
electrical safety.

---

## 2. Sheet hierarchy and block boundary

### 2.1 Projects and layout

```
hardware/kicad/
  lib/       thermostat.kicad_sym, thermostat.pretty/, 3d/ (+ gen/), provenance.yaml, LICENSES/
  main/      thermostat-main.kicad_pro/.kicad_sch/.kicad_pcb + sub-sheets
  plate/     thermostat-plate.kicad_pro/.kicad_sch/.kicad_pcb
  ports.yaml     stub boundary (generated from §3 tables; reviewed source of truth)
  zones.yaml     contract zone table (phase 2; one transcription, two consumers)
  waivers.yaml   individual ERC/DRC exceptions with rationale and reviewer ack
  tools/     ci.sh, erc_gate.py, boundary_check.py, lib_check.py, bom_build.py,
             drc_gate.py, zone_check.py, outline.py, pin_tables.py, manifest.py
  tests/     negative fixtures for every gate (§6.3)
```

- `sym-lib-table` and `fp-lib-table` resolve through `${KIPRJMOD}/../lib`
  only, with no global or workstation paths.
- Reference designators follow the contract and BOM names. Nothing is
  auto-annotated. New passives take per-sheet ranges.
- **Reference collisions are resolved before drawing (§3.1.3).** Every
  refdes is unique across the stable sheets, the stubs and the stub
  provisional BOM. `bom_build.py` fails on duplicates.

### 2.2 Main board sheets

The main board is 4-layer (contract §1). "Stable" means frozen at v0.8m-r3
plus the CR-3 additions (v0.9). Changes since rev 1 are in **bold**.

| # | Sheet | Contents | Status | Basis |
|---|---|---|---|---|
| 0 | `root` | hierarchy, revision block, notes | stable | §12 |
| 1 | `field_io` | J2 ×9 spring pins, body-detect loop (R47/R48, D18/D19, U38 → BODY_OK), D5/D6 TVS | stable | §4, §11; parts §14.1 |
| 2 | `ac_front_end` | F1 + clips, PTC1 link, node N, TCO1 (generic 2-pin, MPN open, H-RS), R_S AC05-CS, crowbar **power path** (Q95 TS820, D22–D25, R_CB), main bridge D1–D4, C_BULK, V_bus | stable topology; TCO1 MPN open | §6 F11, §7, §11; parts §19.1 |
| 3 | `rs_protect` **stub C** | R_S RMS² replica, aux LDO, comparator, Q_H, self-fire path, H-RS-ST self-test | stub (Q4) | §12a H-RS, H-RS-ST; parts §22.1 |
| 4 | `power` | U1 LMR38020 + L1 → **VBUCK_PRE**; **FB divider sensed at VBUCK_PRE (R96 is outside the loop)**; U2 TPS61094 + L2 + BT1, Q1, U7, U3 TPS389001, U4 TPS3840, U6 TPS22918 V_DRV, V_SYS, CELL_NTC | stable | §6, §11; parts §14.3, §14.5; va_fault_plan.py L28–35 |
| 5 | `ac_switches` | U30–U33 TPSI3050, Q2–Q9, D7–D13, EN/REQ gating | stable | §3, §10 |
| 6 | `terminal_sense` | R1–R36, C1–C6, U10/U11 OPA4388, D14–D17, R37–R46, V_OFS | stable | §11a CH4–CH9 |
| 7 | `adc` | U9 ADS7953, U8 REF3125 (ADC, U78 low line, **U92 set-point tap via VREF_2V5**), CH0/CH1, CH10; CH11–CH14 are ports (§4.3) | stable | §11a |
| 8 | `safety_logic` | U12, U13, U15–U20, U60–U81, U78, U79, U5 TPS3430, **AND3 for BL_EN_out with BL_PERMIT on its spare input** [R] | stable | §10, §11b, §11c; parts §17.8 |
| 9 | `pf_backup` | U97–U99, U101 → **PFB_OK on GPIO57** (H-PFBIO), D20/D21, passives | stable | §11; parts §19.3, §20.9 |
| 10 | `status_chain` | the two stable 74HC165 (byte 0, byte 1), U27 MISO buffer; SER of the tail register comes from stub A U123 | stable; **bit 5 = UP_FLT̅** [R] | §12 |
| 11 | `mcu` | S31-WROOM-1U-N16R16V, straps, CHIP_PU, TC2030, USB pads, I²C pulls; **U150 TCA6416A expander** (§4.2) [R] | stable + expander | §5; parts §14.7 |
| 12 | `display` | J3, J4, 33 Ω arrays, RESETX = PANEL_RST ∧ WDO, U37 TPS61169 (VIN = V_BR, CTRL = BL_CTRL from stub A) | stable | §5 |
| 13 | `sensor_tabs` | B2 SHT45; B18 OPT3001 + VEML7700 (DNP); B3 SW1 (+ DNP alt) | stable | §6 |
| 14 | `radar` | U110 A121, Y110, R118; island U111–U117; R117 fed from **VBUCK_SNS** (sensed side of R90) | stable (CR-3) | §6 B17, §8, §11; parts §31 |
| 15 | `ui_branch` **stub A** | H-VA-FAULT and the UI-branch power path (§3.1) | stub | §12a H-VA-FAULT; #8 rev 10 |
| 16 | `energy_store` **stub B** | LIC store, protection, BST2 [6b], U_P, charger, store boost, interlock (§3.2) | stub | §11 Q-B3; store §4; #9 |

### 2.3 Plate board (separate project)

The plate board is 2-layer, 52 × 30 mm, ENIG, and passive. It carries:
- J1 WAGO 2601-3107;
- nine Ø 2.5 mm contact pads mirrored to J2;
- the DET_A–DET_B bridge;
- the locating holes;
- silkscreen labels.

The J1-to-pad map follows contract §3/§4. Mirror geometry and make/break
order are checked in phase 2 (§10.3).

### 2.4 Boundary rationale (contract citations)

- **Stub A** covers everything #8 rev 10 rewires between VBUCK_PRE and
  U37/U94/the radar island:
  - the R96 trip, U142 and the T2 divider;
  - the 2-FF retry U140/U124 and U137 TPL5111;
  - WIN with C99/R101/D140;
  - the R_C ceiling step through Q98;
  - BRANCH_ON′ (U121) and U90 + RILIM;
  - the throttle U92/R90/Q90;
  - BL_PERMIT/BL_HOLD (U131, Q99) and U130;
  - U118 INA190A3 with C96;
  - U123.

  Source: va_rev10.py L198–245 and §§G, S, W; cr3-va-fault-plan §2.
  The stable parts this block touches:
  - U8, which stays on `adc` and feeds the U92 tap through VREF_2V5;
  - the AND3, which stays on `safety_logic` and takes the BL_PERMIT port;
  - U37, which stays on `display`;
  - U117, whose CLR̅ is driven by **BRANCH_ON**, not BRANCH_ON′. U117
    therefore stays on `radar`.
- **Stub B** covers everything #9 rewires (store §4.1, §4.6, §10 V10–V19;
  contract §11 Q-B3, §12a H-L5b):
  - C90 → HSH1840 LIC, the store fuse, S-82A1, the CSD83325L pair and R3;
  - BST2 (TLV3012B + Q_K + R_DO) [6b];
  - the NTC window and Q_OV;
  - TPS61023 pre-boost, BQ25173 + R_ISET, TPS22950 U_P;
  - U94 (TPS63802 store boost);
  - U95 (VBR_OK), U96 (STORE_OK), U100 and the CHG_INH OR.
- **Stub C** covers the R_S protection electronics. They have no pin-level
  design or verified MPNs (BOM X2 "TBD [unverified]"; contract §12a H-RS,
  H-RS-ST). The crowbar power path is fixed in topology (§11), so it stays
  on sheet 2.

### 2.5 How stubs are drawn (ERC-honest, replaceable)

- **One placeholder block symbol per stub**, with one pin per port:
  - `in_bom = no`, `on_board = no`;
  - value `STUB – see #8/#9/H-RS`.
- **Pin types (F4):**
  - logic pins get their **true direction**: `output` only where the stub
    really drives the net, `input` where it only loads it;
  - open-drain outputs are `open_collector`;
  - power nets are **`passive`**, so a placeholder never counts as a
    supply or a driver. Each power source is declared in `ports.yaml`
    instead (§6.3).
  - No `power_out` pins on placeholders. This avoids fictitious drivers
    and avoids PWR_FLAG hiding a missing source.
- **PWR_FLAG** is used only where a real source exists that ERC can't
  see. Each use is listed in `waivers.yaml` with its rationale:
  - VBUCK_PRE (driven through L1 by U1's SW pin);
  - VBUCK and VBUCK_SNS (through shunts inside stub A);
  - V_BR (two declared sources: U90 output in stub A, U94 output in
    stub B);
  - CB_P/CB_N (crowbar bridge DC side).

  `boundary_check.py` independently confirms that each flagged net has
  exactly the declared sources.
- **Hierarchical labels** carry the ports. At the freeze, the placeholder
  is deleted and the real circuit is drawn behind the same labels.
- **Provisional parts** for the stubs are listed in `bom-g2b-stub.csv`
  with `state = provisional` (§7), so the cost comparison covers the
  whole board.

---

## 3. Stub port tables

Conventions:
- Direction is seen **from the stub**.
- Domains:
  - **3V3** = V_SYS 3.3 V logic;
  - **1V8i** = radar island;
  - **CELL** = LIC cell (cell− island, VSS);
  - **CB** = crowbar domain, referenced to CB_N and floating relative to
    GND.
- "Reset default" is the level while the MCU is in reset, booting or
  unpowered, set by the listed pull or by the driving gate.
- "Off" is the level with the stub's own supply absent.

### 3.1 Stub A, `ui_branch` (H-VA-FAULT, #8 rev 10 @ dcbafca)

#### 3.1.1 Power path (rev 10 order)

```
U1 LMR38020 → L1 → VBUCK_PRE ─(FB sense here)─ R96 20 mΩ WSLP1206R0200DEA ─ VBUCK (REST loads)
                                                     └ R90 throttle shunt ─ VBUCK_SNS ─┬ U90 TPS2553 → V_BR
                                                                                       └ R117 → U112 (radar island)
```

Sources: va_fault_plan.py L28–35 ("R96 shunt outside the LMR38020 FB
loop"); contract §11 radar row (the island on the sensed side of R90).
The exact R90 tap point is [R].

#### 3.1.2 Ports

| Port | Dir | Domain / level | Polarity, meaning | Pull / reset default / off | Other end | Source |
|---|---|---|---|---|---|---|
| VBUCK_PRE | passive (power in) | VBUCK (voltage per contract §6 [verify]) | — | U1 output; FB divider on `power` | U1/L1, FB divider | va_fault_plan L28–35 |
| VBUCK | passive (power out) | VBUCK | — | follows VBUCK_PRE minus R96 drop | REST loads | va_rev10 §T |
| VBUCK_SNS | passive (power out) | VBUCK | — | sensed side of R90 | R117 → U112 | contract §11 radar row |
| V_BR | passive (power, 2 sources) | V_BR | — | 0 V with U90 off and U94 off | U37 VIN, stub B | §11 Q-B3; store §4.1 |
| V_SYS, GND | passive | 3V3 | — | — | — | — |
| VREF_2V5 | input | 2.5 V ref | — | U8 output | U92 set-point tap only (U142 now serves T2) | va_rev10 L198–245 |
| BRANCH_ON | input | 3V3 | high = branch allowed (¬SHED ∧ RUN_ON_AC) | low through reset (safety_logic default [verify parts §17.8]) | safety_logic; also U117 CLR̅ on `radar` | va-fault §2.2/§2.4 |
| SUP_OK | input | 3V3 | high = supplies good | low during POR (U3) | U3; U124/U140 CLR_N | va_rev10 F1 |
| BL_PWM | input | 3V3 | high = on | 10 k down (GPIO22) | GPIO22 | parts §14.7 |
| BL_EN_OUT | input | 3V3 | high = backlight permitted | low while WDO is low or BL_EN is low (10 k down) | safety_logic AND3 | §5; va_fault_plan |
| BL_PERMIT | output (resistive node) | 3V3 | high = permit | 10 k up / 47 k down; Q99 pulls low on BL_HOLD (U131); high at reset unless BL_HOLD | AND3 spare input on `safety_logic` | va_fault_plan L28–35 [R: contract §5 still says BL_EN ∧ WDO] |
| BL_CTRL | output | 3V3 | high = LED driver on | low while BL_EN_OUT is low (U130 = BL_PWM ∧ BL_EN_out) | U37 CTRL | va-fault §2.6 |
| I_VBUCK | output (analog) | 0–2.5 V | proportional to branch current | 0 V with no current | ADC CH14 | §11a |
| WIN | output | 3V3 → 1V8i FT pin via 1 × 100 k | high = post-enable window (≈ 200 ms nominal; frames start at WIN fall) | 100 k pull-up gated by BRANCH_ON′; low with the branch off | U111 FT input [pin verify, parts §31] | va_rev10 §W, MISC34 |
| SR_CLK, STAT_LD | input | 3V3 | LD low = parallel load | STAT_LD 10 k up | SPI3 SCK, GPIO2 | §14.7 |
| SR_QH_OUT | output | 3V3 | serial status, U123 → tail SER | U123 bits per §4.4 | SER of the stable tail 165 | va-fault §2.8 |
| STORE_OK | input | 3V3 | high = store above V_RES (hysteresis) | low until the store charges | stub B (U96) | va_rev10 §S |

**Dropped since rev 1 (F1):**
- RETRY_DRV and OC_OK to the companion. Rev 10 keeps only the single
  WIN FT series resistor, and the frame-hold rule uses WIN only.
- R102/C100/D23 (the rev-9 delay), which rev 10 removed.

**Internal to stub A, not ports:**
- TRIP_N, DRV (U137 → U139 → clocks);
- BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ TRIP̅ (U121), which drives U90 EN, the
  throttle zero and the WIN pull-up;
- BL_HOLD;
- OC_OK.

#### 3.1.3 Reference reconciliation [R]

| Issue | Proposal |
|---|---|
| D22 is the rev-10 WIN BAT54 (va_rev10 L235), and also D22 in the crowbar bridge D22–D25 (contract H-RS) | Rename the stub-A diode **D140**. Flag it to the #8 owner for the v0.9 apply. |
| D23 (rev-9 delay) | Retired. It will not appear in any BOM. |
| U142 (T2 reference), U140 (sync FF), U118 → INA190A3, C96 → GCM31C5C1H104FA16L | Taken from rev 10 as listed |
| BL_PERMIT "companion pin" (rev 8 text) | Not in any rev-10 row. **Open item for the #8 owner.** It is not drawn as a port until it is ruled on. |

### 3.2 Stub B, `energy_store` (#9 round 6 @ 89330b7; [6b] provisional)

#### 3.2.1 Permit structure (store §4.6)

- **Charge** requires all of:
  - V_BR up;
  - TPS61023 EN = firmware permit ∧ ¬DISCH;
  - BQ25173 /CE low;
  - IC CO on;
  - Q_OV off (NTC_OK ∧ FW_CHG_OK).
- **Discharge** requires IC DO on and U_P TPS22950 ON = DISCH.
- **BT1 interlock:** CHG_INH = FW_CHG_INH ∨ DISCH (SN74LVC1G32).
- **L-E [6b]:** after a double-empty start, BT1 charges to READY
  (≤ 15.1 min) before the store. Firmware enforces this through
  **UI_CHG_INH**, whose hardware default is "inhibit".
- **L-F [6b]:** BST2 (TLV3012B + Q_K DMN2041L-7 + R_DO 2.2 k) is internal
  to the pack region and adds no external port.
- **STORE_OK vs V_BR source permit.** STORE_OK (U96 at V_RES with
  hysteresis) feeds **U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK**
  (va_rev10 §S). It is not a permit for the U90 V_BR source, which is
  BRANCH_ON′ in stub A.

#### 3.2.2 Ports

| Port | Dir | Domain / level | Polarity, meaning | Pull / reset default / off | Other end | Source |
|---|---|---|---|---|---|---|
| V_BR | passive (power) | V_BR | — | charger input and U94 output (declared source 2) | stub A, U37 | store §4.1 |
| V_SYS, GND, VREF_2V5 | passive / input | 3V3 / 2.5 V | — | — | — | store §4.3 |
| BL_EN_OUT | input | 3V3 | high = permit | low at reset | safety_logic | va_rev10 §S |
| RUN_ON_AC | input | 3V3 | high = on AC | per safety_logic | safety_logic | §11 Q-B3 |
| STORE_OK | output | 3V3 | high = store ≥ V_RES | low when empty or with the stub off | stub A | va_rev10 §S |
| VBR_OK | output | 3V3 via 1 k | high = V_BR ≥ 3.22 V rising / 3.17 V falling | low with V_BR off | 165 byte 1 bit 6 | contract §11a |
| DISCH | input | 3V3 | high = discharge the store (U_P on) | **100 k pull-down: off at reset and off** | **GPIO24** (§4.1) | store §4.1, §4.6 |
| UI_CHG_INH | input | 3V3 | high = inhibit store charge (/CE high) | **pull-up = inhibit at reset** (also L-E) | **GPIO54** (§4.1) | contract §12a H-L5b (U100 /CE = ¬U95 ∨ UI_CHG_INH); L-E |
| PRE_EN (TPS61023) | internal | 3V3 | EN = NOR(UI_CHG_INH, DISCH) (one SN74LVC1G02) | off at reset | — | **proposal** replacing a separate PREBOOST_EN GPIO [R, #9 owner] |
| FW_CHG_OK | input, open-drain sink | CELL-referenced gate drive via Q_OV | released = permit; held low = blocked | **pull-down = blocked** (store 6b text: "open-drain GPIO, pull-down = blocked") | **U150 P0.4** (§4.2) | store §4.6, V16 |
| FW_CHG_INH | input | 3V3 | high = inhibit BT1 charge | 10 k up at GPIO1 = inhibit | GPIO1 (parts §14.7 "CHG_INH") | store §4.6 |
| CHG_INH | output | 3V3 | high = BT1 charge inhibited (= FW_CHG_INH ∨ DISCH) | high at reset | `power` (TPS61094 inhibit, U77/U81) | store §4.6, V18 |
| CELL_P_S | output (analog) | offset divider to 0–2.5 V | cell+ (pre-fuse Kelvin, ≥ 100 k at the pad) | — | ADC CH13 | store §4.3, V14 |
| CELL_N_S | output (analog) | offset divider | cell− (VSS) | — | ADC CH11 | store §10 V14 |
| STORE_NTC | output (analog) | 0–2.5 V | FW-NTC | — | ADC CH12 | store §4.3 |
| UP_FLT_N | output, open-drain | 3V3 | **low = U_P fault** | 100 k pull-up: reads "no fault" when U_P is unpowered. This is not permissive, because DISCH defaults off. | 165 byte 1 **bit 5** | store §10 V15; Q3 |

### 3.3 Stub C, `rs_protect` (H-RS, H-RS-ST)

H-RS-ST behaviour (contract §12a; parts §22.1 concept):
- The MCU injects a test signal into the RMS² input through an
  isolating, **fail-to-fire** stage. A stuck injection can only fire the
  crowbar, which is the safe direction.
- The gate drive is read back through an isolated status line.
- A **test-block element** in the gate path **conducts unless actively
  driven**. It is proven back in conduction after every test.
- On a failure, the outputs stay open, the unit faults and HA gets
  RS_SELFTEST_FAIL. The test period is ≤ 24 h.

| Port | Dir | Domain | Polarity / default | Crosses isolation? | Other end |
|---|---|---|---|---|---|
| RS_K1, RS_K2 | input | CB (AC side) | Kelvin taps | internal | R_S pads (sheet 2) |
| NODE_N | input | CB | — | internal | node after F1 |
| CB_P, CB_N | passive (power) | CB | CB_N = domain reference | internal | D22–D25 DC side |
| SCR_G | output | CB | gate drive; normally fire, held off by Q_H | internal | Q95 gate |
| RS_ST_INJECT | input | 3V3 → CB | high = inject; **10 k pull-down, idle at reset**; a stuck high can only fire | **crosses** (isolator) | **GPIO55** |
| RS_ST_BLOCK | input | 3V3 → CB | **dynamic (pulse train) drive opens the block** [E, design proposal]; static or reset = conducts (not blocked) | **crosses** | **GPIO25** |
| RS_ST_GATE_RB | output | CB → 3V3 | gate-drive readback; isolated; reset default per the isolator's fail state [U] | **crosses** | U150 P1.2 |
| RS_ST_BLOCK_RB | output | CB → 3V3 | block-element state readback | **crosses** | U150 P1.3 |

The design of stub C is not drawn in this task. TCO1 and all of the
protection design stay provisional until H-RS and H-RS-PULSE close.

---

## 4. Pin, expander, ADC and status allocation (F3)

All of §4 is **[R]**: these are proposals to the v0.9 apply. Firmware is
paused, so hw-firmware confirmation stays open.

### 4.1 Native GPIO reassignments

| GPIO | Was (parts §14.7) | Becomes | Why native |
|---|---|---|---|
| 57 | RECOVERY_BTN (in, 10 k up) | **PFB_OK** via U101 (H-PFBIO) | power-fail timing |
| 24 | PANEL_RST (out, 10 k down) | **DISCH** (out, 100 k down in stub B) | discharge permit; fast and fail-off |
| 54 | TOUCH_RST (out, 10 k down) | **UI_CHG_INH** (out, pull-up = inhibit) | charge-path permit, read with DISCH by the NOR |
| 55 | TOUCH_INT (in, 10 k up) | **RS_ST_INJECT** (out, 10 k down) | timed self-test stimulus |
| 25 | ST7701 CSX (out, 10 k up) | **RS_ST_BLOCK** (out, dynamic) | needs edges (charge pump) and timing |

- PANEL_RST, TOUCH_RST, TOUCH_INT and CSX move to the expander (§4.2).
- Native spare GPIO stays at **0**.
- **Check before drawing:** confirm that GPIO24/25/54/55/57 have no
  strap, JTAG, USB or LCD-peripheral role that conflicts on the
  S31-WROOM-1U datasheet v0.5 [U]. The current map (parts §14.7) assigns
  only plain digital functions to them.
- **ROM recovery is unchanged:** GPIO61 BOOT strap (10 k up, pulled low
  through the TC2030), UART0 on 58/59, USB on 33/34. The app-level
  RECOVERY_BTN moves to the expander.

### 4.2 I²C expander U150

- **Part:** TI **TCA6416APWR**: 16-bit, TSSOP-24, 1.65–5.5 V, with a
  `RESET` pin and push-pull outputs. Datasheet SCPS194 [U, verify the
  revision and LCSC/authorised stock before drawing]. It is in the Q1
  class; TCA9535 is the alternate, but it has no reset pin.
- **Address 0x20** (ADDR = GND). It doesn't clash with:
  - FT5426 0x38;
  - SHT45 0x44;
  - OPT3001 (strapped away from 0x44, [verify] its ADDR pin);
  - VEML7700 0x10;
  - the companion 0x52, which sits behind U113.
- **RESET = WDO ∧ POR.** On reset every pin becomes a high-Z input, so
  the external pulls set the defaults below.
- **I²C load:** about +10 pF [E]. t_r ≈ 0.847 × 4.7 k × 90 pF ≈ 358 ns
  [C], well inside 100 kHz (≤ 1000 ns).

| Pin | Signal | Dir | Pull → reset default | Note |
|---|---|---|---|---|
| P0.0 | PANEL_RST | out | 10 k down → panel held in reset | RESETX = PANEL_RST ∧ WDO unchanged |
| P0.1 | TOUCH_RST | out | 10 k down → touch held in reset | |
| P0.2 | CSX | out | 10 k up → deselected | Toggled per init transaction (≈ 150 ms once at boot). **Firmware rule:** SPI3 is shared with the ADC/165 chain, so CSX must not be held low across other SPI3 traffic. |
| P0.3 | spare | in | 10 k down | |
| P0.4 | FW_CHG_OK | out (open-drain emulated by direction) | pull-down = blocked | Not timing-critical: Q_OV also needs NTC_OK in hardware |
| P0.5–P0.7 | BOARD_ID[2:0] | in | strap resistors | replaces the CH12 divider |
| P1.0 | TOUCH_INT | in | 10 k up | touch polled over I²C, or INT read via the expander |
| P1.1 | RECOVERY_BTN | in | 10 k up | app-level only |
| P1.2 | RS_ST_GATE_RB | in | per isolator | **A stuck bus fails the self-test**, so the outputs stay open (fail-safe) |
| P1.3 | RS_ST_BLOCK_RB | in | per isolator | same |
| P1.4–P1.7 | spare | in | 10 k down | 4 spare |

**Expander failure modes:**
- A dead or hung expander leaves every output at its pull default.
  Those are panel in reset, touch in reset, CSX deselected and charge
  blocked, so the display, touch and store charging are lost and nothing
  becomes permissive.
- Self-test readbacks fail, so the unit faults.

### 4.3 ADS7953 channels

| CH | Use | Change |
|---|---|---|
| 0–10 | stable functions (§11a) | none |
| 11 | CELL−_S | was the v2 reserve (Q2) |
| 12 | STORE_NTC (FW-NTC) | BOARD_ID moves to the expander |
| 13 | CELL+_S | was V_STORE [U per store §4.3] |
| 14 | I_VBUCK | none |
| **15** | **spare (genuine)** | — |

A second spare is blocked by:
- CH0–10, which hold fixed stable functions;
- CH11 and CH13, the store Kelvin pair (round 6 V14);
- CH12, the FW-NTC;
- CH14, I_VBUCK (H-VA-FAULT).

A second spare would need STORE_NTC to move onto the store IC's own NTC
reporting, or BOARD_ID's expander move to come with an NTC elsewhere. Both
are #9 decisions. The ruled spare minimum of ≥ 1 is met.

### 4.4 Status bits

| Register | Bit | Signal | Polarity | Source |
|---|---|---|---|---|
| byte 1 | 0 | WDT_RST | per contract | §12 |
| byte 1 | 1 | ACF_SEEN | | §12 |
| byte 1 | 2 | BODY_OK | | §12 |
| byte 1 | 3 | LL_SHED | | §12 |
| byte 1 | 4 | MODE | | §12 |
| byte 1 | **5** | **UP_FLT̅** (stub B) | low = fault | Q3 [R]; contract text says RECOVERY_BTN |
| byte 1 | 6 | VBR_OK | high = V_BR good | §11a |
| byte 1 | 7 | RADAR_WAKE | high = wake | §11a, CR-3 |
| byte 0 | 0–7 | unchanged | | transcribed from §12 and parts at drawing time; any mismatch is reported [U] |
| U123 (stub A) | 5 bits + 3 spare | OC_OK, WIN, BL_HOLD, STORE_OK, TRIP̅ | per rev 10 | va-fault §2.8 [R] |

Chain order: U123 QH → SER of the tail stable register. Which of the two
is the tail is checked against the contract figure when drawing.

---

## 5. Library strategy and integrity (F5)

- **One project library.** It includes generic R/C/D symbols copied from
  the KiCad 10.0.9 stock library. CI never needs the stock library. The
  copied items keep their licence (CC-BY-SA 4.0 with the design
  exception) in `lib/LICENSES/`.
- **Required symbol fields:** Manufacturer, MPN, Datasheet, DS_Rev
  (revision and access date), Footprint, LCSC, JLC_Class, Height_mm, Side,
  Mount, Ratings, Alternates, Hand_Class, State (§7).
  - `lib_check.py` fails CI on any missing field.
  - "n/a" is accepted only together with a `na_reason`.
- **Footprint sources, in order:**
  1. KiCad stock IPC-7351 footprints, copied, then compared with the
     maker's land pattern. The maker's pattern wins.
  2. Footprints drawn from the maker's drawing for every part-specific
     package. This list includes S31-WROOM-1U (datasheet v0.5,
     **preliminary**), A121, STM32L431 UFQFPN48, CSD19538Q3A, TPS61094,
     TPS3430, TPS389001, SHT45, OPT3001, VEML7700, the Molex FFC
     connectors, WAGO 2601-3107, Mill-Max 0951, AC05-CS, Schurter FST,
     BT1, SKRTLAE010/EVQP7C01P, TC2030-NL, ECX-2236, TCA6416A and the
     plate pads.
  3. Vendor ECAD only where its licence allows redistribution, recorded
     per item. Otherwise it is used for cross-checking only.
- **`lib/provenance.yaml`, one entry per symbol and footprint:**
  - source document, revision, figure or page, access date;
  - licence;
  - the reviewer who checked it.

  For **critical parts** it also has:
  - a pin-function table copied from the datasheet;
  - land-pattern dimensions (pad size, pitch, courtyard, paste windows);
  - the connector view (top or bottom, mating side).

  Critical parts are the S31, A121, the FFC connectors, J2/plate pads,
  WAGO, TC2030, TPSI3050, CSD19538Q3A, TPS2553, stub-B power parts at
  the freeze, and U150.
- **Pin-mapping checks:**
  - `lib_check.py` checks symbol pins against footprint pads (set
    equality, including EP) and against the provenance pin table for
    critical parts;
  - phase 2 runs DRC with `--schematic-parity`;
  - a human check covers pin 1, the FFC contact side, the A121 180°
    rotation and the S31 pad names.
- **3D models:**
  - stock models are copied with their licence;
  - maker STEP files are used where redistributable;
  - otherwise `lib/3d/gen/` builds a bounding body from datasheet
    **maximum** dimensions with CadQuery, pinned by version in the CI
    image layer.

  Generation is reproducible in the container. **The clean-container
  check** starts from a fresh checkout, with no KiCad stock libraries
  and no user config. It must:
  - resolve every symbol, footprint and model link;
  - fail on any `${KICAD*_3DMODEL_DIR}` or absolute path.

---

## 6. KiCad version and CI (F4, F9)

### 6.1 Toolchain

- **KiCad 10.0.9**, image
  `kicad/kicad@sha256:95b9db852c7025111dcbe2cd774e2a102522fad71d74c0257807368513180793`
  (tag 10.0.9-amd64; Q5 approved).
- **Checked on builder.mi on 2026-12-14 at 15:52 PT:**
  - `kicad-cli version` = 10.0.9;
  - `sch erc`, `sch export pdf`, `sch export bom` and `pcb drc` exited 0
    on a minimal sheet and board;
  - the image runs as uid 1000, needs `HOME=/tmp`, and has **no 3D
    models**.
- Collaborators need KiCad ≥ 10 (Q8 interim).

### 6.2 Workflow `.github/workflows/kicad.yml` (new CI gate; for review)

- **Triggers:** push to `hw/**`, plus PRs touching any of:
  - `hardware/kicad/**`, `hardware/bom/**`, `hardware/power/**`;
  - `docs/interface-contract.md`, `docs/parts-selection.md`,
    `docs/studies/**`;
  - the workflow itself.
- **Job:**
  - `container: kicad/kicad@sha256:95b9…`, `--user root`, `HOME=/tmp`;
  - it runs `hardware/kicad/tools/ci.sh`;
  - builder.mi runs the same script in `elec-sch-*` containers.
- **ERC:** `kicad-cli sch erc --format json --severity-all` for **both**
  projects. `erc_gate.py`:
  - fails on any error;
  - fails on any warning not matched one-to-one by a `waivers.yaml` entry
    (rule, sheet, item UUIDs, rationale, reviewer ack);
  - fails on any **stale** waiver;
  - fails if the `.kicad_pro` contains **any native ERC/DRC exclusion or
    severity override**, so all exceptions live in `waivers.yaml`;
  - fails if a report is missing or can't be parsed.
- **Boundary:** `boundary_check.py` (§6.3).
- **Library:** `lib_check.py` and the clean-container check (§5).
- **Exports:**
  - schematic PDF and netlist;
  - BOM via `kicad-cli sch export bom`, then `bom_build.py` (§7);
  - pin tables;
  - the test-point list.
- **Phase 2:**
  - `kicad-cli pcb drc --schematic-parity --severity-all --format json`;
  - `drc_gate.py` reports **parity failures separately** from unconnected
    items and fails on any parity error or rule violation;
  - unconnected items are allowed only where they are intended airwires
    (§10.5);
  - `zone_check.py`, `pcb render` top/bottom, `pcb export step`, Fab
    PDFs.
- **Artifacts:**
  - `actions/upload-artifact` with **`if: always()`**, so the reports
    upload even when a gate fails;
  - name `kicad-<sha>`, kept 90 days.
- **Manifest** `manifest.json`, written per run for both projects:
  - full commit SHA and image digest;
  - `kicad-cli version`;
  - SHA-256 of every input (sources, libraries, yaml) and every output.

### 6.3 Boundary check and negative fixtures

- **`ports.yaml`** is the reviewed source of truth, generated from the §3
  tables. Each port lists:
  - name and stub;
  - direction and electrical type;
  - expected endpoint pins as refdes.pin, for example `U37.CTRL` or
    `U9.CH14`;
  - expected driver count;
  - for power nets, the declared sources;
  - for the status chain, the chain order.
- **`boundary_check.py`** parses the exported netlist and checks:
  - **exact endpoint pins** on every boundary net;
  - **driver count**: one `output` per logic net, and the declared
    sources on power nets;
  - **chain direction**: U123 QH → tail SER → … → U27 → MISO;
  - **rail drivers** on shared nets;
  - that no stub placeholder pin is `power_out`.
- **Negative fixtures** in `tools/tests/`. Each is a small project or a
  netlist mutation, run in CI from a clean checkout, and each must make
  its gate **fail**:
  1. a renamed hierarchical port;
  2. a miswired endpoint (CTRL moved to another pin);
  3. two drivers on BL_CTRL;
  4. a reversed shift-register chain;
  5. a new ERC warning with no waiver;
  6. a stale waiver;
  7. a native exclusion in `.kicad_pro`;
  8. a missing or corrupt ERC report;
  9. a duplicate refdes in the BOMs;
  10. a footprint pad/pin mismatch;
  11. an unresolved 3D path;
  12. (phase 2) a track or via present;
  13. (phase 2) a part placed in a forbidden zone.

  The CI job fails if any fixture **passes**.

### 6.4 builder.mi operations (F9)

- **Disk:** 96 GB total, 80 GB used, **12 GB free (88 %)**. Checked by me
  at 16:10 PT, matching the lead's figure. The KiCad image is 3.53 GB.
- **Preflight** before every run:
  - `df -h /` must show ≥ 5 GB free, otherwise stop and report;
  - `docker ps -a --filter name=elec-sch` must be empty, otherwise
    report it (and remove it only if it is mine).
- **Cleanup:**
  - containers run with `--rm` and are named `elec-sch-<task>`;
  - after the run, check that no `elec-sch-*` container is left;
  - no `docker system prune`;
  - never touch another team's containers or images;
  - the pinned KiCad image stays (it is shared CI parity);
  - build outputs go to a temp directory that is removed after artifacts
    are copied.

---

## 7. BOM schema (F5)

- **Generated, never hand-edited:**
  - **`bom-g2b-refs.csv`**: the reference-level BOM, **one row per
    refdes**. Every refdes appears exactly once across the main, plate
    and stub files, which CI checks.
  - **`bom-g2b.csv`**: a grouped view keyed by MPN + footprint + board +
    side + variant + state.
  - `bom-g2b-stub.csv`: provisional stub parts, also one row per refdes.
  - `bom-g2b.md`: a summary.
- **`state`** must be one of:
  - `fitted`;
  - `dnp`;
  - `provisional` (stub);
  - `unknown` (no MPN, for example TCO1, R90, C91, L1 [U]);
  - `mechanical`;
  - `manual` (hand-fitted).

  "n/a" in any field needs a `na_reason`. **Any `unknown` row blocks
  fabrication-candidate status**, and the report says so.
- **Columns:**

| Column | Content |
|---|---|
| refdes, board, sheet, state, variant | one refdes per row |
| manufacturer, mpn, package, footprint | |
| side, mount, joints | top/bottom; SMT/THT/THR/manual/mech; solder joints per part |
| value, ratings, design_stress, derating | rating vs applied stress, cited |
| height_mm, heat | maximum height; heat-source tag (§10.4) |
| alternates | approved alternates only (§7.1) |
| datasheet, ds_rev_access | |
| lcsc, lcsc_maker_ok | the LCSC maker must equal the named maker |
| jlc_library, jlc_stock, jlc_fetched | §8 |
| auth_stock, auth_src | authorised-distributor stock |
| price tiers | requested tiers at 5 and 10 sets, plus **actual order quantity** (MOQ, reel or cut-tape increment, price break) and the extended cost at that quantity, plus leftovers |
| hand_class, purchase_path, notes | |

### 7.1 Alternates

An alternate is "approved" only after a recorded check against the
primary of:
- ratings (V, I, P, T, tolerance and temperature coefficient);
- fit (footprint, height, pinout);
- assembly (JLC class, reflow profile, MSL).

Unchecked candidates are listed as `candidate`, never substituted.

---

## 8. JLC classification (F6)

### 8.1 Fetch

`jlc_fetch.py` is extended:
- same read-only public search, with no account, cart or quote calls;
- runs on builder.mi in Docker;
- records the raw `componentLibraryType`, the preferred flag, maker,
  stock and price ladder, with a Pacific timestamp;
- writes `evidence/jlc-<date>.json`.

### 8.2 Separate dimensions per part

Each part is classified on four separate dimensions, with no single
merged class:

| Dimension | Values |
|---|---|
| **library** | basic / preferred-extended / extended / not-listed (exact MPN, maker-matched; second-source makers never count) |
| **stock per case** | stock ≥ qty × sets + attrition, for each case and quantity. Attrition follows JLC's published policy where given; otherwise [E] +2 pcs or +5 %, whichever is larger, for passives, and 0 for ICs. |
| **service and side eligibility** | allowed in Economic (single side, ≥ 0402, IC pitch ≥ 0.4 mm, BGA pitch ≥ 0.5 mm) and/or Standard (01005, 0.35 mm, 0.3 mm BGA) |
| **assembly method** | SMT, manual joint (THT), hand-only (Stefan), consigned |

- **A121 eligibility.** A121-001-T&R is fcCSP 5.5 × 5.2 × 0.821 typ /
  0.899 max (DS v1.8 Table 15) [S]. Its **ball pitch is not yet
  verified**. If it is below 0.5 mm, the A121 is not Economic-eligible.
  Until then it is **conditional** in every Economic case.

### 8.3 Published JLC fee sources (archived)

All are saved under `hardware/bom/evidence/jlc-fees-2026-12-14/` as the
fetched HTML/markdown plus a JSON extract, with the URL, the page's
"updated" date and the fetch time (PT).

| Source | Page date | Fetched (PT) | Key content [S] |
|---|---|---|---|
| <https://jlcpcb.com/help/article/pcb-assembly-price> | updated Oct 22, 2026 | 2026-12-14 15:55 | **Governs prices** (below) |
| <https://jlcpcb.com/help/article/pcb-assembly-faqs> | updated Sep 09, 2026 | 2026-12-14 ≈ 16:10 | §7: Preferred Extended parts are **exempt from the Economic feeder-loading fee**; §3: consignment supported; §10: panels ≤ 250 × 250 mm, > 30 pcs need panelising; §11: Economic panels use mouse-bites; §12: JLC adds fiducials. §1 lists **older figures** ($8.00 setup, $1.50 stencil, $0.0017 SMT, $0.0173 manual, $3.5 labour, $3 extended). These are recorded as superseded by the price page. |
| <https://jlcpcb.com/capabilities/pcb-assembly-capabilities> | — | 2026-12-14 ≈ 16:15 | service limits (below) |
| <https://jlcpcb.com/help/article/how-to-consign-parts-to-jlcpcb> | updated Dec 11, 2026 | 2026-12-14 ≈ 16:15 | Parts go to a Hong Kong warehouse with a customs declaration (COO/COD/HS code, proof of purchase). **No consignment fee is published**, so logistics are excluded [U]. |

**Prices (price page):**

| Item | Economic | Standard |
|---|---|---|
| Sides | single only | single or double |
| Setup | $8.18 | $25.56 single / $51.12 double |
| Stencil | $1.53 | $8.21 single / $16.42 double |
| Feeder loading | $3.07 per **extended** unique part; basic and preferred-extended exempt (FAQ §7) | $1.53 per unique part |
| SMT joint | $0.0016 | $0.0016 |
| Manual (THT) joint | $0.0164 | $0.0164 |
| Hand-soldering labour | $3.58 per order | $3.58 |
| X-ray | $1.64 per piece for 1–10 pcs | same |
| Fixture | — | $16.42 (1–29 pcs) |
| **Handling (conditional)** | — | charged only as the **shortfall** when the Standard − Economic difference is < $14.93 |
| **Single-board floor** | — | $0.48 is a **minimum on the bulk SMT charge**, not a flat fee |
| Confirm placement | $0.45 | $0.45 |
| Packing | free | $0.50 + $0.00003 per cm² |
| "Pre-reflow soldering" | $0.016/joint | same; meaning unconfirmed, so excluded unless clarified [U] |

**Capabilities:**

| | Economic | Standard |
|---|---|---|
| Edge rails and fiducials | not necessary | necessary (rails ship attached by default) |
| Minimum passive / IC pitch / BGA pitch | 0402 / 0.4 mm / 0.5 mm | 01005 / 0.35 mm / 0.3 mm |
| Board size | single PCB 10 × 10 to 470 × 500 mm | single PCB ≥ 70 × 70 mm; panel 70 × 70 to 250 × 250 mm |
| Quantity | 2–50 pcs | — |
| Stackup | standard only | — |
| Finish at 1.6 mm green | Lead-free HASL or **ENIG** for 2–50 pcs | — |
| Reflow | 255 ± 5 °C | 240 ± 5 °C |
| SPI | — | yes |
| Build time | 1–3 days | ≥ 4 days |

**Consequences:**
- The P40 main board fits either service.
- The 52 × 30 mm plate is below Standard's 70 × 70 minimum. Its only part
  is J1 (7 THT joints), so it is hand-fitted in every case.
- A double-sided JLC build must be Standard.
- ENIG at 1.6 mm is allowed in Economic.

This is a **budget comparison, not a quote.** It involves no account, cart
or order.

---

## 9. Assembly cost comparison (F6)

### 9.1 Model

`hardware/bom/tools/assembly_cost.py` is stdlib-only.

**Inputs:**
- the reference BOM;
- the fee JSON;
- the per-dimension classification.

**For each case, at 5 and 10 sets, it lists:**
- the **fitted refdes list** for JLC and for Stefan;
- the **SMT joint count** and the **manual joint count**;
- the **X-ray count** (BGA, CSP and QFN classes) × $;
- each fee line, with conditional fees shown and explained:
  - handling shortfall;
  - SMT floor;
  - fixture;
  - per-part feeder fees by library class;
- panelisation or rails needed (Standard), and their PCB cost effect;
- parts cost at the **actual order quantities** (MOQ and reel), with
  leftovers listed;
- PCB fabrication, common to all cases. It comes from the public price
  page, or is marked [E] for Stefan to read.

**Stefan's side:**
- the hand stencil (if bought);
- consumables [E];
- labour **hours** by part class [E]. Hours are not converted to dollars
  unless Stefan gives a rate.

**Outputs:**
- `docs/g2b-assembly-cost.md`, a CSV, and the inputs' SHA-256 values;
- the fee snapshot dates printed in the report header.

### 9.2 Cases

| Case | JLC does | Stefan does | Service |
|---|---|---|---|
| **(a)** | every part it can place, both sides, plus manual THT joints for stocked THT parts | hand-only items: LIC staking, BT1 staking, U.FL coax and flex antenna, plate J1; Mill-Max if not stocked | Standard, double |
| **(b1)** | one side only: the side with the fine-pitch and leadless parts (fixed at placement) | the other side, all leaded and THT parts | Economic, single (A121 conditional per §8.2) |
| **(b2)** | **only** the fine-pitch, leadless and CSP parts, on both sides | every leaded part and all passives (0402 by hand) | Standard, double |
| **(c)** | bare boards and stencil | everything, from authorised-distributor parts | — |

- **(c) is not ranked as equivalent** to the others wherever a part can't
  be hand-assembled and verified. The A121 fcCSP needs X-ray to verify,
  and that isn't available to Stefan. The report shows (c) with that
  caveat, and as **(c′)**, a hybrid where JLC places only the A121 and
  the hard leadless parts.
- **Hand-feasibility classes** (with Q7's hot plate + stencil +
  magnifier):

| Class | Parts | (c) treatment |
|---|---|---|
| Not hand-verifiable | A121 fcCSP; CSD83325L (stub B, package [verify]) | excluded from (c), so it becomes (c′) |
| Leadless with a thermal pad | STM32L431 UFQFPN48, TPS61094, TPS3430, TPS389001, CSD19538Q3A ×8, OPT3001, SHT45, U_P TPS22950, BQ25173/TPS63802 (stub) | feasible with a hot plate + stencil; the second side is the problem; hours counted |
| Module | S31-WROOM-1U | hot plate |
| 0402 passives (≈ 150 [E]) | — | slow; counted in hours |

- **Purchase path.** Q6 (interim) allows LCSC sourcing for the
  comparison. Stefan's authorised-distributor rule still applies to any
  real order. The report prices parts both ways where data exists.

---

## 10. Phase 2: board, stackup and placement (F7)

### 10.1 Outline

**P40**, from contract §2 and the F1 table:
- 103.6 × 91.6 mm, x ±51.8, y −39.8 … +51.8;
- tabs:
  - B2: x ±6, down to y −50.3, with neck isolation slots;
  - B3: x −36 … −28, down to y −48.3;
  - B17: x +25 … +37, down to y −50.3.

**Coordinates:**
- Contract (x, y) is the front view with its origin at the plate centre.
- KiCad X = x + 151.8, Y = −y + 151.8.
- Aux/grid origin = the fab datum.
- `outline.py` generates Edge.Cuts, holes, the slot and rule areas from
  `zones.yaml`.

**Store slot:**
- The contract slot (x +28.25 … +47.75, y −31 … +15) goes on Edge.Cuts.
- The #9 slot **extension** to y −32.4, and the E-M2 zones (store §8.2,
  §8.3), are **rule areas only, not an Edge.Cuts change**. They change
  the outline only when #9 lands at the v0.9 apply [R].

### 10.2 Zones (all transcribed from contract §2, F1–F13 and B17, at dcbafca)

| Zone | Rule | Faces |
|---|---|---|
| F2 holes | Ø 2.7 at (±44.3, +36.0), (±44.3, −35.0); Ø 8 keepout; top-left is NPTH with no copper; fallback (+24, −35) reserved (O17, conservative) | both |
| F3 under the panel | ≤ 3.85 mm; nothing at x ±13, y +42 … +48; panel 77.86 × 81.84 at (0, +3.38) | front |
| **F4 outside the panel** | ≤ 8 mm | front |
| F5 back | ≤ 13.5 mm; ≤ 10.5 mm within Ø 9 of (0, ±41.65) and (±41.5, −37); terminal shadow x ±26, y +1 … +31 no parts; wire bay x ±18, y −19 … +1 ≤ 1.5 mm | back |
| F6 BT1 | x −50 … −20, y −20 … −7.5, z 5.1 … 17.6; plate rib x ≈ −19; **no heat source in x −51.8 … −10, y −30 … +2.5** | back / both |
| F7 store | can x +29 … +47, y −28 … +14, z 3 … 21; lead pads ≈ y +17 | back |
| F8 heat | heat sources only where **y ≥ −21.05 and (x ≤ +9 or y ≥ +34)**, plus F6; radar island in F8; B17 tab ≤ 10 mW | both |
| F9 antenna | no copper on any layer at x < −35.4 over y 0 … +45 (to y +51.8 if the flex runs to +46); **no metal within 17.5 mm** of the flex (RF metal clearance) | all layers |
| F10 S31 / coax | S31 x −20 … +0.5, y +33.8 … +51.8; U.FL ≈ (−17.6, +49.3) facing −x; coax zone x −35.4 … −21, y +34 … +51.5, back parts ≤ 5 mm | back |
| **F11 R_S + TCO1** | envelope x +7.5 … +28.5, y +33.0 … +48.0, z 5.6 … 16.6; ≥ 3 mm air; **R_S shield** per §6; **plate pocket** x +6 … +30, y +36.5 … +49, 2.0 deep; **no-rib volume** x +4.5 … +31.5, y +30.0 … +52.8 | back |
| **F12 F1** | x −33.5 … −26.5, y +4 … +30, ≤ 11.5 mm, with **fuse access** for replacement checked against the plate | back |
| **B17 A121** | centre (+31, −45.1 ± 0.1); package 5.20 ∥ x, 5.50 ∥ y; **rotated 180°**; front face; **seated height 0.771–0.899 mm** (parts L1572); ABS-P absorber 1.46–1.76 mm stack and **coverage rectangle**; radome clearance; solid ground beneath | front / back |
| **J2 / plate** | J2 pitch and order mirrored to the plate pads; mating geometry and **make/break order** (DET loop order per contract §4 [verify]) | both boards |

### 10.3 Placement of the stable blocks

- **Contract positions (§6, §7):**
  - S31 on the back top band, U.FL pulled back toward −x;
  - J3/J4 at ≈ (0, +23 ± 3), front;
  - LMR38020 + L1 at the front, x +13 … +28, y +35 … +43;
  - R_S/TCO1 and the main bridge on the back top band;
  - the crowbar group at the front, x −12 … +9, y +32 … +41;
  - TPSI3050 ×4 on the back;
  - BT1 at the back lower left;
  - J2 in B9;
  - tab parts at their stated centres.
- **Stubs get rule-area reservations** sized from their provisional parts
  lists:
  - stub A: under the panel, near U37;
  - stub B: pack/protection at the slot's +y lead end (≈ y +14 … +17)
    plus the E-M2 rule areas;
  - stub C: inside the crowbar group.
- **Heat sources** are tagged `heat=1`:
  - S31, U1 + L1, TPSI3050 ×4, R_S, U37, U2;
  - the radar island U111–U116;
  - stub reservations for U90/Q90 and BQ25173.

  Each must sit in F8, outside F6, and ≥ 25 mm from the SHT45 [E,
  carried from rev 1; source to confirm in the contract thermal section].

### 10.4 Acceptance (CI and review)

- **Tolerance-aware rules.** Each `zones.yaml` entry carries:
  - the contract line it came from;
  - the board-side tolerance (placement ±0.1 mm, routing ±0.2 mm [E]);
  - the mechanical tolerance where the contract gives one.

  A courtyard must clear a forbidden zone by at least the tolerance.
- **Independent datum test.** `tests/datum_fixture` places reference
  marks at the contract coordinates of the holes, the A121 centre, the
  U.FL and the slot corners through a **second, hand-written transform**.
  CI checks that they match `outline.py`'s geometry to within 0.01 mm.
  This catches a transform or sign error that would otherwise pass both
  generator and checker.
- **Zone check** (`zone_check.py`): courtyards against forbidden zones per
  face; heights per zone; heat-source rules; F9 copper; J2 pitch and
  order; tab parts inside their tabs.
- **Fit evidence is separate.** The board STEP goes to hw-mechanical,
  who checks fit and access against **revision-matched sections** of
  `P40_*.step` (mech/cr3-radar @ e9716f2): the Eaton envelope, boss,
  AC05-CS, fuse and screw access, antenna route and FFC. **A clean
  courtyard or zone check is not fit evidence.**
- **Unrouted state** is checked positively: tracks = 0, vias = 0,
  arcs = 0, and every unconnected item is an intended airwire (all of
  them, since nothing is routed). Any copper fill is limited to declared
  planes.

### 10.5 Stackup proposal

- **Main board:** 4-layer, 1.6 mm, JLC's standard 4-layer stackup
  (current name, dielectric thicknesses and tolerances to be **verified
  from JLC's stackup page** and archived). Economic accepts only
  standard stackups.
  - L1: signal + parts;
  - L2: solid GND;
  - L3: power + slow signals;
  - L4: signal + parts.
  - Copper: 1 oz outer, 0.5 oz inner [verify the options].
- **Finish:** ENIG (allowed for Economic at 1.6 mm green, 2–50 pcs).
- **Plate board:** 2-layer, 1.6 mm, ENIG.
- **Recorded as routing-phase requirements, not inferred now:**
  - return paths under the RGB bus, SPI3 and the A121/S31;
  - whether any net needs impedance control (the A121 is on-chip
    antenna, the S31 RF is in the module, USB is test pads only; to be
    confirmed from the A121 hardware guideline and the S31 datasheet,
    not from the 25 MHz clock rate);
  - field-side spacing from the contract's isolation and creepage
    requirements and the TPSI3050 datasheet, not from fabrication
    minimums.

---

## 11. Holds (F8)

### 11.1 H-CR3-FS: a Gate 2b schematic item I own

Contract §12a: close at the Gate 2b schematic review with a
revision-matched `firstsec.py` run showing that dropouts shorter than
63 ms, with the radar load included, stay ≤ 16 VA normal and ≤ 17 VA
single fault. Until then the bound is 15.01 / 15.89 VA.

**Plan:**
- Add a radar-load dropout sweep from 1 to 62 ms to `firstsec.py`, using
  the cr3_radar and va_rev10 load terms at the schematic's SHA.
- Run it on builder.mi in `elec-sch-fs` (python:3 stdlib image, `--rm`).
- Commit the output with the SHA.
- This is a calculation, not a measurement.

### 11.2 Hold map

| Hold | Owner | Evidence this task produces | Closes at |
|---|---|---|---|
| #3-1 PFB pin level | electronics | pin-level `pf_backup` sheet with defaults and fail-off (PFB fail-off carried) | Gate 2b schematic review |
| #3-2 F-a coordination | electronics | R_S/TCO/fuse/thermal coordination stays open; sheet 2 shows the topology only | Gate 2b, needs H-RS |
| #3-4 contacts / removal | electronics + mechanical | J2/plate make/break geometry (§10.2) | Gate 2b + mechanical |
| #3-6 drawing fit | mechanical | board STEP for the fit check | mechanical review |
| #6-1 load / FW-TX1 | electronics + firmware | firstsec run (§11.1) | Gate 2b; firmware part paused |
| #6-3 isolation transitions | electronics | pin-level defaults (§3, §4) | Gate 2b |
| #6-4 0 V recovery | electronics + firmware | — (stub B) | after #9 |
| #6-5 ADC acquisition | electronics + firmware | ADC map (§4.3) | after #9 |
| #6-6 as-built thermal/energy | electronics + mechanical | placement (§10) | phase 2 + mechanical |
| H-RS, H-RS-ST, H-RS-PULSE | electronics | stub C ports only. **Interrupted clearing** is carried. | later task |
| H-L5a / b / c | firmware / electronics | H-L5b pin-level re-arm (U100 /CE port) | after #8/#9 |
| H-PFBIO | electronics + firmware | GPIO57 = PFB_OK (§4.1) | firmware confirmation (paused) |
| H-RAD | bench | none | bench |
| H-RAD-REG | **Stefan** | none. No RF operation is implied. | Stefan sign-off |
| H-VA-FAULT | #8 owner | stub A ports | v0.9 apply |
| H-CR3-ISO | bench | — | bench |
| H-CR3-FS | electronics | §11.1 | Gate 2b schematic review |
| H-CR3-ABS | mechanical / lead | ABS-P coverage rectangle on a user layer | flame evidence |
| H-STORE-ISET [6b] | Stefan / electronics | R_ISET 1.74 k in the stub BOM | before production |
| O16, O17, O19, O21, O22 | various | conservative footprints and keepouts; flagged [U] | maker data |

---

## 12. Risks and open questions

**Open, need an owner:**
1. **Firmware confirmation** of the §4 pin moves and the expander (paused
   after 11c).
2. **#8 owner:**
   - the D22 → D140 rename;
   - the BL_PERMIT "companion pin";
   - contract §5 BL_EN_out text.
3. **#9 owner:**
   - the NOR-derived PRE_EN proposal;
   - the [6b] ports at the v0.9 apply.
4. A121 ball pitch, which decides Economic eligibility.
5. TCA6416A datasheet revision and stock [U].
6. S31 v0.5 pin functions for GPIO24/25/54/55/57 [U].
7. 165 byte-0 contents and which register is the chain tail [U].

**Risks:**
- The S31 datasheet is preliminary.
- Drawings not yet retrieved: WAGO, Mill-Max, Eaton, Taoglas, Molex
  contact side.
- MPNs not yet assigned: R90, C91, TCO1, L1, MISC passives. They are
  `unknown` and block fabrication-candidate status.
- Stub ports will change at the freeze; `boundary_check.py` makes every
  change visible.
- Placement will churn if the stub reservations are mis-sized.
- JLC fee pages and the FAQ disagree; the price page governs.
- Price scrapes may only partly cover the BOM. Gaps are marked, not
  filled.

---

## 13. Effort estimate (agent sessions; one session ≈ 2–3 h)

| Work | Sessions |
|---|---|
| Library (~62 symbols, ~57 footprints, ~22 drawn), provenance, 3D generation, lib_check, clean-container check | 4–5 |
| Stable schematic: 15 sheets plus the expander, TP symbols | 4–5 |
| Stubs (3), `ports.yaml`, `boundary_check.py` | 1 |
| CI workflow, gates, manifest, 13 negative fixtures | 1.5–2 |
| BOM build (reference level), JLC fetch, 4-dimension classification | 1.5 |
| Assembly-cost model and report | 1 |
| H-CR3-FS firstsec sweep | 0.5 |
| **Phase 1 subtotal** | **≈ 13.5–16** |
| Phase 2: outline and zones, datum fixture, stackup verification, placement, zone_check, DRC gate, renders/STEP | 5–7 |
| Review fixes (2 rounds est.) | 2–3 |
| **Total** | **≈ 20–26** (rev 1: 16–22) |

**Order of work:**
1. CI skeleton and gates with their fixtures;
2. the library;
3. MCU, expander, display, radar and sensor sheets;
4. the power side;
5. the stubs and boundary check;
6. BOM and cost report. The cost report ships with phase 1, because
   Stefan is waiting for it.
