# Gate 2b plan: KiCad schematic, BOM, assembly cost and placement (issue #10)

Status: **plan_review, rev 4.** Plan only; no KiCad sources exist yet.
Author: hw-electronics (claude-opus-5.5). Rev 1 was 8e9d027; rev 2 was
a917863; rev 3 was 85b1bf2; rev 4 was written on 2026-12-14 from 16:32 Pacific.
Reviewer: hw-reviewer (gpt-6.2-sol).
- Rev 2 answered review 7718166794 (F1–F9) and applied lead rulings
  7718111759 (Q0–Q8).
- **Rev 3** answers review **7718502659** (R3-1 … R3-8, numbered R3-n here
  to keep them apart from rev 2's F-numbers). It also applies the lead's
  rev-3 rulings (§0) and the #9 L-I ruling 7718278074.
- **Rev 4** answers review **7718790124** (R4-1 … R4-7) and the lead's rev-4
  rulings (§0).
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
| Q7 hand tools (interim) | Hand assembly assumes a hot plate, stencil and magnifier. Rev 3: hot plate only on boards with no JLC parts, i.e. case (c) | §9.2 |
| Q8 collaborators (interim) | KiCad ≥ 10 | §6 |
| Stefan, 2026-12-14 | C wire or adapter assumed (no power stealing); LIC store kept; fixed charge resistor (R_ISET 1.74 k, H-STORE-ISET [6b]); Eaton questions non-blocking with conservative footprints; firmware paused after round 11c | throughout |
| Ops | builder.mi: 12 GB free (lead) | §6.4 |
| **Rev 3, R3-1** | No safety- or charge-permitting output on the expander. FW_CHG_OK and any charge, boost or discharge enable is native GPIO, or gated by the hardware watchdog so that a hung MCU or I²C bus blocks charging regardless. Expander outputs are convenience and indication only. Inputs and readbacks may stay on the expander. Add a bus-recovery and expander-reset path on a native GPIO (lead) | §4.1, §4.2 |
| **Rev 3, R3-2** | Prefer remapping away from GPIO54/55/57 if any free non-JTAG pin exists; a slow input may move to the expander to free one. Otherwise document the IO mux states through reset, ROM and download from the datasheet/TRM and fit external pulls that hold safe states (lead) | §4.1 |
| **Rev 3, R3-3 … R3-8** | Adopt as stated (lead). Also: price at 5 / 10 / **100** sets; unknown BOARD_ID boots to a safe mode (HVAC outputs off, UI fault); (c′) is a defined split (JLC: A121, S31 and all fine-pitch parts; hand: passives, connectors, THT) with inspection per step; carry L-I (#9 7718278074) into phase 2 as DRC rules with a trigger fixture | §3, §6, §7, §9, §10, §11 |
| **Rev 4, R4-1** PFB_OK | Restore the contract topology (U101 → 1 kΩ → pin, 22 kΩ pull-down at the pin) and show the VIH/VIL margins numerically (lead) | §4.1 |
| **Rev 4, R4-2** store permits | Dynamic (heartbeat) permits that fail off within a bounded time when stuck high, stuck low or stale; WDO clears a permit latch that firmware must re-arm; charge/discharge mutually exclusive in hardware; give fail-off time and parts. A simpler circuit with the same properties is allowed if justified (lead) | §3.2 |
| **Rev 4, R4-3** RADAR_EN | Stays native in the baseline; free a pin by moving another slow input or readback to the expander, or use the heartbeat pattern (lead) | §3.3, §4.1 |
| **Rev 4, R4-4 … R4-7** | Adopt as stated. BOARD_ID: resistor-divider code with valid-window bands where open/short fall outside every band; unknown ID keeps HVAC and the store permits off (lead). **Challenged once** in §4.5 (no analog input free) | §4.5, §6, §9, §10.6, §11 |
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
| 9 | `pf_backup` | U97–U99, U101 → 1 kΩ → **PFB_OK on GPIO24**, 22 kΩ pull-down at the pin (H-PFBIO; §4.1), D20/D21, passives | stable | §11; parts §19.3, §20.9 |
| 10 | `status_chain` | the two stable 74HC165 (byte 0, byte 1), U27 MISO buffer; SER of the tail register comes from stub A U123 | stable; **bit 5 = UP_FLT̅** [R] | §12 |
| 11 | `mcu` | S31-WROOM-1U-N16R16V, straps, CHIP_PU, TC2030, USB pads, I²C pulls; **U150 TCA6416A expander (convenience, gated stimuli, slow inputs) + U152 1G08 reset gate + BOARD_ID straps/probe**; **U153/U154 SN74LVC1G123 heartbeat one-shots + U151 2G08 charge/discharge interlock** (§3.2, §4) [R] | stable + additions | §5; parts §14.7 |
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

  `boundary_check.py` checks the **visible** side only: the flag set
  equals the manifest, and no `power_out` exists on any stub
  placeholder. The **declared** hidden sources are owned declarations,
  listed in `ports.yaml` and reviewed. They are not compared with
  observed drivers, because a placeholder cannot prove them (§6.3).
- **Analog outputs from a stub** (for example I_VBUCK and CELL_P_S) are
  `passive` placeholder pins, as for power. The stable consumer (ADC input)
  is `input`.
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
U1 LMR38020 → L1 → VBUCK_PRE ── R96 20 mΩ ── VBUCK ── R90 ── VBUCK_SNS ─┬─ U90 TPS2553 → V_BR
                   (FB sense)   WSLP1206R0200DEA │  (throttle   (sensed     └─ R117 → U112 (radar island)
                                                 │   shunt)      side)
                                                 └─ REST loads
```

The chain is strictly series: VBUCK_PRE → R96 → VBUCK → R90 → VBUCK_SNS.
The REST loads take VBUCK, between the two shunts. The U90 branch and the
radar island take VBUCK_SNS.

Sources: va_fault_plan.py L28–35 ("R96 shunt outside the LMR38020 FB
loop"); contract §11 radar row (the island sits on the sensed side of
R90).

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
| BL_PWM | input | 3V3 | high = on | 10 k down (GPIO22) | GPIO22; U130 | parts §14.7 |
| **BL_EN** (raw) | input | 3V3 | high = firmware requests backlight; **U131 uses its edge** for the carried BL_HOLD logic | 10 k down (GPIO23): low at reset | GPIO23 (the same net also feeds the AND3 on `safety_logic`) | va_fault_plan; parts §14.7 |
| BL_EN_OUT | input | 3V3 | high = backlight permitted (= BL_EN ∧ WDO ∧ BL_PERMIT, **a gated signal, not the same as BL_EN**) | low while WDO, BL_EN or BL_PERMIT is low | safety_logic AND3 output | §5; va_fault_plan |
| BL_PERMIT | output (resistive node) | 3V3 | high = permit | 10 k up / 47 k down; Q99 pulls low on BL_HOLD (U131); high at reset unless BL_HOLD | AND3 spare input on `safety_logic` | va_fault_plan L28–35 [R: contract §5 still says BL_EN ∧ WDO] |
| BL_CTRL | output | 3V3 | high = LED driver on | low while BL_EN_OUT is low (U130 = BL_PWM ∧ BL_EN_out) | U37 CTRL | va-fault §2.6 |
| I_VBUCK | output (analog) | 0–2.5 V | proportional to branch current | 0 V with no current | ADC CH14 | §11a |
| WIN | output | 3V3 → 1V8i FT pin via 1 × 100 k | high = post-enable window; frames start at WIN fall. **Rev 10 bounds (va_rev10 §W, run at dcbafca, unchanged from rev 9): 796 / 947 / 1006 ms** (min after ≥ 10 ms off / cold nominal / max). **Short-return behaviour:** after a branch-off of 0.5 / 1 / 2 / ≥ 3 ms, WIN min is 347 / 656 / 777 / ≥ 792 ms, falling toward 0 below 0.5 ms. Only the RUN_ON_AC return path can give a short off; that path clears the island through U117 and needs a fresh RADAR_EN. | 100 k pull-up gated by BRANCH_ON′; low with the branch off | U111 FT input [pin verify, parts §31] | va_rev10 §W, MISC34 |
| RS_ST_GATE_RB, RS_ST_BLOCK_RB | input (pass-through to U123 spare bits) | 3V3 | from stub C (§3.3) | per isolator | U123 D-inputs (2 of its 3 spare bits) [R #8 owner] | §4.4 |
| SR_CLK, STAT_LD | input | 3V3 | LD low = parallel load | STAT_LD 10 k up | SPI3 SCK, GPIO2 | §14.7 |
| SR_QH_OUT | output | 3V3 | serial status, U123 → tail SER | U123 bits per §4.4 | SER of the stable tail 165 | va-fault §2.8 |
| STORE_OK | input | 3V3 | high = store above V_RES (hysteresis) | low until the store charges | stub B (U96) | va_rev10 §S |

**Dropped since rev 1 (F1):**
- RETRY_DRV and OC_OK to the companion. Rev 10 keeps only the single
  WIN FT series resistor, and the frame-hold rule uses WIN only.
- The rev-9 delay network R102/C100 and its diode, which rev 10 removed.
  Rev 9 called that diode "D23"; **only that stub-A timing use is
  retired**. D23 as part of the stable crowbar bridge D22–D25 stays.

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
| D23 used for the rev-9 delay diode | That use is retired with the delay. **Crowbar D23 (D22–D25) is unchanged.** |
| U142 (T2 reference), U140 (sync FF), U118 → INA190A3, C96 → GCM31C5C1H104FA16L | Taken from rev 10 as listed |
| BL_PERMIT "companion pin" (rev 8 text) | Not in any rev-10 row. **Open item for the #8 owner.** It is not drawn as a port until it is ruled on. |

### 3.2 Stub B, `energy_store` (#9 round 6 @ 89330b7; [6b] provisional)

#### 3.2.1 Permit structure (store §4.6; rev 4 dynamic permits per the lead's R4-2 ruling)

**Round 6 structure** [S 89330b7]:
- **Charge** requires all of:
  - V_BR up;
  - TPS61023 EN = firmware permit ∧ ¬DISCH;
  - BQ25173 /CE low;
  - IC CO on;
  - Q_OV off (NTC_OK ∧ FW_CHG_OK).
- **Discharge** requires IC DO on and U_P TPS22950 ON = DISCH.
- **BT1 interlock:** CHG_INH = FW_CHG_INH ∨ DISCH (SN74LVC1G32).

**Rev 4: dynamic (heartbeat) permits.** This is a proposal to the #9 owner
[R], drawn by me on the `mcu` sheet as the stub B boundary. Its adoption by
#9, or a viable native alternative, is a **schematic-freeze hold** (§4.6).
The circuit choice stays provisional until then.

| Element | Part | Function |
|---|---|---|
| CHG_HB | native **GPIO55** (MTCK), 100 k down | firmware toggles it only while it requests charge |
| DISCH_HB | native **GPIO54** (MTDO), 100 k down | firmware toggles it only while it requests discharge |
| U153, U154 | **SN74LVC1G123DCUR** ×2 (the same MPN as U13/U98) | retriggerable one-shots. **B** = HB (rising-edge trigger), **A̅** = GND, **CLR̅** = WDO, R_T/C_T sets t_w. Q_C / Q_D = "request is fresh". |
| U151 | **SN74LVC2G08DCUR** (dual AND) | **hardware interlock:** CHG_P = Q_C ∧ Q̅_D; DISCH_P = Q_D ∧ Q̅_C |
| R (×2) | 100 k pull-downs on CHG_P and DISCH_P | off when the gate is unpowered (outputs high-Z, I_off) |

**What the permits drive** (same consumers as round 6; a single firmware
source per direction):
- BQ25173 /CE = NAND(VBR_OK, CHG_P) (U100);
- TPS61023 EN = CHG_P (the interlock already gives ¬DISCH);
- Q_OV firmware leg = CHG_P (push-pull with a pull-down, gated with NTC_OK);
- U_P ON = DISCH_P;
- CHG_INH = FW_CHG_INH ∨ DISCH_P.

**Why a one-shot rather than a charge pump plus a separate latch.** The lead
allowed a simpler circuit with the same fail-off properties. The '123 is
edge-triggered, so it is the dynamic detector:
- A stuck-high, stuck-low or stale level produces no edges, so Q falls
  ≤ t_w after the last edge.
- **CLR̅ = WDO** clears Q at once. Q does not come back when WDO releases:
  the cleared state is the latch, and only a **fresh edge after reset** can
  re-arm it, so no old request can resume.
- **Trigger-from-clear is excluded.** The LVC1G123 can trigger on a CLR̅
  rising edge only when B is already high [verify SCES586 function table].
  B has a 100 k pull-down, and every WDO also pulls CHIP_PU (U79), which
  returns the pad to input. B is therefore low when WDO releases.
- **Firmware rule** [R firmware]:
  - generate the heartbeat by **direct GPIO writes from the control task**,
    never with LEDC/RMT/MCPWM, which keep running when the CPU hangs;
  - start it only after the post-reset checks pass (reset reason, fresh
    ADC/165 data, qualified BOARD_ID, §4.5);
  - stop it when any input to the charge decision is stale.

  The re-arm is therefore an explicit firmware act, but it is enforced by
  firmware, not by hardware. A dedicated hardware ARM latch would need a
  seventh native pin, and none exists (§4.1).

**Timing** [E; the computation goes on the stub B sheet with the K-factor
taken from SCES586]:
- R_T 49.9 kΩ 1 % and C_T 1 µF X7R 25 V 0805: t_w nominal ≈ 50 ms.
- Band **30–70 ms** across K, ±10 % C, temperature and DC bias.
- Firmware gives a rising edge every **10 ms**, so there are ≥ 3 edges per
  t_w,min.
- **Fail-off bound:** permit off ≤ **t_w,max (70 ms)** after the last
  edge, plus gate delay (ns), plus the consumer's response: BQ25173 /CE,
  TPS61023 EN, TPS22950 ON turn-off [verify each]. Target **≤ 100 ms**
  [E].
- **WDO:** off within the gate delay of WDO falling.
- **Residual:** one spurious edge (for example a firmware bug) gives
  ≤ 70 ms of permit, with all hardware limits (VBR_OK, NTC_OK, protection
  IC, interlock) still in force.

**Truth table** (both permits; "edge" = a rising edge within t_w):

| State | CHG_HB | DISCH_HB | WDO | Q_C / Q_D | CHG_P | DISCH_P | Bound |
|---|---|---|---|---|---|---|---|
| Power-up, V_SYS < V_POR (TPS3430) | — | — | undefined | logic below its operating range | **off** (100 k pulls; consumer VIH > V_SYS [verify each]) | **off** | while V_SYS < V_POR |
| Power-up, V_SYS ≥ V_POR, before tRST | input, pulled low | low | **low** | cleared | off | off | until tRST |
| MCU in reset, ROM or download | input, low | low | per TPS3430 | no edges → time out | off | off | ≤ t_w,max |
| Charge request | edges | static | high | 1 / 0 | **on** | off | — |
| Discharge request | static | edges | high | 0 / 1 | off | **on** | — |
| **Both requests** | edges | edges | high | 1 / 1 | **off** (interlock) | **off** | gate delay; firmware fault |
| Hung MCU, pins retained at any level | static | static | high until timeout | time out | off | off | ≤ t_w,max |
| Hung MCU, watchdog fires | static | static | **low** | **cleared** | off | off | gate delay |
| WDO releases after tRST | low (CHIP_PU reset) | low | high | stay cleared until a **fresh** edge | off | off | until firmware re-arms |
| MCU-only reset (SW, panic, RTC WDT), pads retained | static | static | high | time out | off | off | ≤ t_w,max |
| **I²C stalled, watchdog still fed** | per firmware | per firmware | high | — | no dependency: charge decisions use SPI ADC/165, not I²C. The firmware stale-input rule stops the heartbeat. | — | firmware rule |
| Brownout (V_SYS sags, MCU BOD resets) | input, low | low | per V_SYS | time out | off | off | ≤ t_w,max |
| Partial power (V_SYS up, V_BR down) | any | any | high | any | CHG_P may be high, but **/CE = NAND(VBR_OK, ·) is inhibited** and the charger is unpowered | DISCH_P may be high; U_P can only source from the store (round 6 design) | — |

**Inhibit and timeout owner:** electronics (this task) draws U151/U153/U154;
the #9 owner adopts or replaces them at the v0.9 apply.

**None of this is claimed safe.** The #9 electrical implementation (ranges,
BST2, READY handoff and re-entry; 7718373889) stays an **owned stub hold**.

**Round 6b behaviour** [6b, provisional, #9-owned, **not validated**]:
- **L-E, BT1 first:** BT1 charges to READY before the store, by firmware not
  starting CHG_HB. **No duration is claimed.**
- **L-F, BST2:** internal to the pack region; no external port.
- **L-I, bypass short:** accepted as fuse-only with enforced construction
  controls (§10.6). **B-F2 total clearing** is carried. **Pre-fuse cell+
  shorts get no fuse credit.**

**STORE_OK vs the V_BR source permit.** STORE_OK feeds
**U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK** (va_rev10 §S). It is not a
permit for the U90 V_BR source; that is BRANCH_ON′ in stub A.

#### 3.2.2 Ports

| Port | Dir | Domain / level | Polarity, meaning | Pull / reset default / off | Other end | Source |
|---|---|---|---|---|---|---|
| V_BR | passive (power) | V_BR | — | charger input and U94 output (owned declaration, §6.3) | stub A, U37 | store §4.1 |
| V_SYS, GND, VREF_2V5 | passive / input | 3V3 / 2.5 V | — | — | — | store §4.3 |
| BL_EN_OUT | input | 3V3 | high = permit | low at reset | safety_logic | va_rev10 §S |
| RUN_ON_AC | input | 3V3 | high = on AC | per safety_logic | safety_logic | §11 Q-B3 |
| STORE_OK | output | 3V3 | high = store ≥ V_RES | low when empty or with the stub off | stub A | va_rev10 §S |
| VBR_OK | output | 3V3 via 1 k | high = V_BR ≥ 3.22 V rising / 3.17 V falling | low with V_BR off | 165 byte 1 bit 6 | contract §11a |
| **CHG_P** | input | 3V3 | high = fresh charge request, interlocked | **100 k down; off ≤ t_w,max without edges; cleared by WDO** | U151A (from GPIO55 via U153) | [R] replaces UI_CHG_INH / FW_CHG_OK / PREBOOST_EN |
| **DISCH_P** | input | 3V3 | high = fresh discharge request, interlocked | **100 k down; same** | U151B (from GPIO54 via U154) | [R] replaces DISCH |
| FW_CHG_INH | input | 3V3 | high = inhibit BT1 charge | 10 k up at GPIO1 = inhibit | GPIO1 | store §4.6 |
| CHG_INH | output | 3V3 | high = BT1 charge inhibited (= FW_CHG_INH ∨ DISCH_P) | high at reset | `power` (U77/U81) | store §4.6 |
| CELL_P_S | output (analog) | 0–2.5 V | cell+ (pre-fuse Kelvin) | — | ADC CH13 | V14; range hold #9 |
| CELL_N_S | output (analog) | 0–2.5 V | cell− | — | ADC CH11 | V14; range hold #9 |
| STORE_NTC | output (analog) | 0–2.5 V | FW-NTC | — | ADC CH12 | store §4.3; range hold #9 |
| UP_FLT_N | output, open-drain | 3V3 | **low = U_P fault** | 100 k pull-up | 165 byte 1 **bit 5** | store §10 V15; Q3 |

### 3.3 Stub C, `rs_protect` (H-RS, H-RS-ST)

H-RS-ST behaviour (contract §12a; parts §22.1 concept):
- The MCU injects a test signal into the RMS² input through an isolating,
  **fail-to-fire** stage.
- The gate drive is read back through an isolated status line.
- A **test-block element** in the gate path **conducts unless actively
  driven**, and is proven back in conduction after every test.
- On a failure, the outputs stay open, the unit faults and HA gets
  RS_SELFTEST_FAIL. The test period is ≤ 24 h.

**Rev 4 changes** (proposal to the H-RS owner [R]; stub C stays provisional):
- **RS_ST_BLOCK stays native and dynamic**, on GPIO57 (MTMS).
- **RS_ST_INJECT moves to the expander** (U150 P0.3) to free a native pin
  for RADAR_EN (R4-3).
  - It is **hardware-gated**: INJ_EFF = INJ ∧ BLK_ACT. BLK_ACT comes from a
    3V3-side retriggerable one-shot on RS_ST_BLOCK (provisional
    SN74LVC1G123 + 1G08, in stub C).
  - So injection reaches the RMS² input **only while the native block
    pulse train is live**. A stale expander latch cannot inject, and so
    cannot fire the real crowbar. This is stricter than the contract's
    "a stuck inject can only fire".
- **Readbacks go to U123 spare bits** (SPI, no I²C).
- **Freshness rule** for a pass: the readbacks must be seen in both states
  within the window, so a stale or constant value fails.
- **Stuck-inject detection:** the gate-drive readback goes active as soon
  as the block opens, before any inject is commanded, so a stuck INJ shows
  up at the next test (fault).
- Test-block restoration never depends on a read; static = conducts.

| Port | Dir | Domain | Polarity / default | Crosses isolation? | Other end |
|---|---|---|---|---|---|
| RS_K1, RS_K2 | input | CB | Kelvin taps | internal | R_S pads (sheet 2) |
| NODE_N | input | CB | — | internal | node after F1 |
| CB_P, CB_N | passive (power) | CB | CB_N = domain reference | internal | D22–D25 DC side |
| SCR_G | output | CB | gate drive | internal | Q95 gate |
| RS_ST_INJECT | input | 3V3 | high = inject request; 10 k down; **effective only ∧ BLK_ACT** | via the gated isolator | **U150 P0.3** |
| RS_ST_BLOCK | input | 3V3 → CB | **only a pulse train opens the block**; static, reset or glitch = conducts | **crosses** | **GPIO57** (MTMS) |
| RS_ST_GATE_RB | output | CB → 3V3 | gate-drive readback | **crosses** | U123 spare bit (stub A) |
| RS_ST_BLOCK_RB | output | CB → 3V3 | block-state readback | **crosses** | U123 spare bit (stub A) |

The design of stub C is not drawn in this task. TCO1 and all of the
protection design stay provisional until H-RS and H-RS-PULSE close.

---

## 4. Pin, expander, ADC and status allocation (R3-1/2/5, R4-1/2/3/4)

All of §4 is **[R]**. Firmware is paused, so firmware confirmation is a
freeze hold (§4.6), not a plan-approval item.

**Sources:**
- Espressif **ESP32-S31 chip datasheet pre-release v0.6** and
  **S31-WROOM-1/-1U datasheet pre-release v0.5**, fetched 2026-12-14
  ≈ 16:25 PT. Sections used: Table 2-1 (pin settings), Table 2-2 (IO MUX),
  §2.3.4–2.3.5 (GPIO priorities), §3 (straps and eFuses), Table 3-7 (JTAG
  source).
- Contract §11a PFB_OK row and §12a H-PFBIO at dcbafca.
- TI TCA6416A SCPS194F; TPS3430 §§7.3.2/7.4 (as cited by the reviewer)
  [U, pin-level numbers to be read when drawing].

### 4.1 Native GPIO

**Rules:**
- Every charge, boost and discharge permit and every crowbar self-test
  **block** drive is native and dynamic.
- RADAR_EN is native (CR-3 FW-RADAR-VA/-L5/-ACF; lead R4-3).
- The expander carries only convenience outputs, gated stimuli and slow
  inputs.

**Freeing pins.** These move to the expander: PANEL_RST (24), TOUCH_RST
(54), TOUCH_INT (55), RECOVERY_BTN (57), DCX (43) and, new in rev 4,
**RS_ST_INJECT** (gated, §3.3). That frees **24, 43, 54, 55 and 57**;
**56 keeps RADAR_EN**.

| GPIO | Pad | Chip IO MUX F0 / JTAG role | Was (§14.7) | **Rev 4** | Pull (external) | Why this pad |
|---|---|---|---|---|---|---|
| **24** | 19 | SDIO_CLK; P2 "free" | PANEL_RST | **PFB_OK** (in) | **contract topology:** U101 → **1 kΩ series** → pin, **22 kΩ pull-down at the pin**; U98 node 10 kΩ down | Non-strap; **no JTAG, USB or LCD function**, which meets the H-PFBIO pin criterion. The VDDPST_SD rule applies (below). |
| **43** | — [verify pad] | GPIO43; LCD_H_ENABLE (DE) alternate | DCX | **EXP_RST_N** (out) | 10 k down = expander in reset | DE is unused (HV mode). If firmware mis-routed DE here, the only effect would be expander resets (visible, harmless). No permit or dynamic signal goes on this pad. |
| **54** | 34 | **MTDO** (TAP output if pad-JTAG is enabled) | TOUCH_RST | **DISCH_HB** (out, dynamic) | 100 k down | A TDO drive needs an eFuse burn (none in prototypes; DIS_PAD_JTAG is proposed). Even then the interlock, WDO and protections apply. Chosen over the alternatives because discharge is the more benign permit. |
| **55** | 35 | MTCK (JTAG input) | TOUCH_INT | **CHG_HB** (out, dynamic) | 100 k down | the TAP never drives it |
| **56** | 38 | MTDI (JTAG input) | RADAR_EN | **RADAR_EN** (unchanged) | 10 k down | baseline kept; the TAP never drives it, so it stays quiet |
| **57** | 39 | MTMS (JTAG input) | RECOVERY_BTN | **RS_ST_BLOCK** (out, dynamic) | 10 k down = block conducts | the TAP never drives it |

- Native spare GPIO: **0**. Any new native need forces an owner ruling.
- **Rejected:** EXP_RST_N on a JTAG pad with a dynamic signal on GPIO43. A
  mis-routed LCD DE waveform is a periodic, high-duty signal that would
  look like a live heartbeat.

**PFB_OK margins** (contract §11a values; S31 V_IL/V_IH are 0.25/0.75 ×
VDD [verify v0.6 Table 5-x]):

| State | Pin voltage | Threshold | Margin |
|---|---|---|---|
| U101 drives high (V_SYS min; 0.14 mA into 1 k + 22 k) | **2.87 V** | V_IH 2.475 V | **+0.395 V** |
| U101 drives low (V_OL ≤ 0.1 V) | ≤ 0.10 V | V_IL 0.75 V | **+0.65 V** |
| U101 unpowered or open (15 µA × 23 kΩ) | 0.345 V → reads **loss** (fail-safe) | V_IL 0.75 V | **+0.41 V** |
| U98 node, all parts unpowered or ramping (40 µA × 10 kΩ) | 0.404 V at the U101 input | LVC V_IL 0.8 V | +0.396 V |
| GPIO24 mis-set as output | ≤ 3.3 mA through 1 kΩ into U101's output; **the U98 node is isolated by the buffer** | — | — |

- Timing is unchanged (direct GPIO, HU12 windows).
- **VDDPST_SD rule:** GPIO24 is on VDDPST_SD (3.3 V by default; firmware
  can switch it to 1.8 V). At 1.8 V a 2.87 V input would overdrive the pad
  through its ESD path (≤ ≈ 1.2 mA via 1 kΩ) and the reading would be
  wrong. Firmware must never switch it, and must read the domain setting
  back at boot and fault on a mismatch [R firmware].
- **H-PFBIO closure** (contract) needs the pin, firmware confirmation of the
  HAL bit, and P-PFB (f)/(g). **The pin part is met by GPIO24.** The rest
  is a freeze hold (§4.6).

**Mux and reset states [S chip DS v0.6]:**
- **Pads.** Table 2-1 shows 24/43 and 54–57 as **IE only, with no internal
  pull**, at and after reset (column split to be confirmed on the rendered
  PDF [U]). The external pulls set the level.
- **JTAG.** With the default eFuses, JTAG goes to USB Serial/JTAG (Table
  3-7), so pads 54–57 are not on the TAP; GPIO37 is ignored and stays NC.
- **Proposal:** burn **EFUSE_DIS_PAD_JTAG = 1** at provisioning. This is
  Stefan's and firmware's decision; it is irreversible and is a freeze
  hold. No programming is done for this review.
- **ROM and download** (GPIO61 strap, UART0 58/59, USB 33/34) are
  unchanged. No ROM function is documented on 24/43/54–57; the TRM check is
  a freeze hold.
- **MCU-only resets.** Pad retention is [U]. Every native output is either
  dynamic (a retained level fails off ≤ t_w) or harmless when static
  (EXP_RST_N, RADAR_EN under U117/firmware rules as in the contract).

### 4.2 Expander U150 (convenience, gated stimuli, slow inputs)

**Part and bus:** TI **TCA6416APWR** at 0x20, on V_SYS for VCCI and VCCP.
**RESET = EXP_RST_N (GPIO43) ∧ WDO** through U152 SN74LVC1G08.

**Rail and reset truth table:**

| Condition | RESET | State | Outputs |
|---|---|---|---|
| Power-up | low (GPIO43 is an input, pulled down) | POR, then held in reset | all inputs; the external pulls set every level |
| MCU in reset, ROM or download | low | reset | pulls |
| Firmware releases | high | defaults: **latch 0xFF, all inputs** | pulls until configured |
| Hung MCU | low after WDO | reset | pulls |
| Bus stuck, MCU alive | pulsed low by firmware (≥ t_W(RST) [verify]) | reset | pulls |
| V_SYS lost | — | unpowered | pulls to GND |

**Initialisation (mandatory order):**
1. Write the output latch: all outputs 0 (PANEL_RST, TOUCH_RST, DCX,
   RS_ST_INJECT, ID_PROBE).
2. Read the latch back, and only if it matches,
3. write the configuration register.

A direction-before-latch write would drive 1s from the 0xFF default. That
is **forbidden**. Even if it happened, no output can do harm: INJECT is
gated by BLK_ACT, and RADAR_EN is no longer on the expander.

**Bus recovery, bounded:**
- I²C runs in its **own low-priority task**. The control and sensing paths
  (SPI ADC/165, native GPIO, heartbeats, WDI) **never wait on I²C** or share
  a lock with it.
- Escalation per attempt:
  1. 9 SCL clocks bit-banged on GPIO21 plus a STOP (≈ 0.1 ms at 100 kHz);
  2. if SDA is still low, an EXP_RST_N pulse (≤ 1 ms), which also resets
     the panel and touch controller through their pulls;
  3. re-initialise (≈ 70 ms of writes [E]).
- **Rate limit:** ≤ 1 attempt/s, backing off to 1 per 30 s.
- **Sensing deadline:** the SHT45 (room temperature) shares the bus.
  No valid reading for > 60 s [E, R firmware] puts HVAC in safe mode.
  Bus loss can therefore stop HVAC, but it never enables anything.

**Stale or failed reads:** ACK plus 2 agreeing reads, otherwise invalid and
fail-closed. **Expander failure can block HVAC** (an unqualified BOARD_ID or
a stale temperature gives safe mode) **but can never enable HVAC, a store
permit or an injection.**

**Pin map:**

| Pin | Signal | Dir | Pull → default | Stale-latch consequence |
|---|---|---|---|---|
| P0.0 | PANEL_RST | out | 10 k down | panel dark (RESETX = PANEL_RST ∧ WDO) |
| P0.1 | TOUCH_RST | out | 10 k down | touch lost |
| P0.2 | DCX | out | 10 k down | none while CSX (native) is high |
| P0.3 | RS_ST_INJECT | out | 10 k down | **none: gated by BLK_ACT** (§3.3); detected at the next test |
| P0.4–P0.7 | BOARD_ID[3:0] | in | strap (§4.5) | §4.5 |
| P1.0 | TOUCH_INT | in | 10 k up | polled |
| P1.1 | RECOVERY_BTN | in | 10 k up | app-level only |
| P1.2 | ID_PROBE | out | 10 k down | §4.5 |
| P1.3–P1.7 | spare | in | 10 k down | 5 spare |

### 4.3 ADS7953 channels

| CH | Use |
|---|---|
| 0–10 | stable functions (§11a) |
| 11 | CELL−_S |
| 12 | STORE_NTC |
| 13 | CELL+_S |
| 14 | I_VBUCK |
| **15** | **spare, left unused** (not used for BOARD_ID) |

The CH11–13 acquisition and range stay a #9-owned hold (#6-5).

### 4.4 Status bits

| Register | Bit | Signal | Polarity | Source |
|---|---|---|---|---|
| byte 1 | 0–4 | WDT_RST, ACF_SEEN, BODY_OK, LL_SHED, MODE | per contract | §12 |
| byte 1 | **5** | **UP_FLT̅** | low = fault | Q3 |
| byte 1 | 6 | VBR_OK | high = good | §11a |
| byte 1 | 7 | RADAR_WAKE | high = wake | §11a |
| U123 (stub A) | 5 | OC_OK, WIN, BL_HOLD, STORE_OK, TRIP̅ | rev 10 | va-fault §2.8 |
| U123 | 2 of 3 spares | RS_ST_GATE_RB, RS_ST_BLOCK_RB | stub C | **#8 owner assignment is a freeze hold** |

### 4.5 BOARD_ID (R4-4; lead ruling and one challenge)

**Challenge (one round).** The lead asked for a resistor-divider code with
valid-window bands. A divider needs an analog input. The only free ADS7953
input is **CH15**, which Q2 and review R4-4 both require to stay unused,
and there is no free native ADC pin. I propose a digital scheme with the
same property: **every open and every single short to a rail lands outside
the valid set, deterministically.**
- If the lead prefers the divider anyway, it goes on CH15 with bands
  (6 codes, ±3 % windows, guard bands; 0 V and full scale invalid). The
  ADC spare count then drops to **0**, which needs a Q2 change.

**Digital scheme (baseline in rev 4):**
- Each of P0.4–P0.7 has **one 1 kΩ strap** to V_SYS or to GND, plus a
  **100 kΩ** to a common **ID_PROBE** net driven by P1.2.
- Firmware reads twice: once with PROBE = 0, once with PROBE = 1.
  - A strapped pin reads the same both times: the 1 k strap dominates,
    giving 3.27 V or 0.03 V.
  - An **open strap follows the probe** (0, then 1), so it is **detected
    deterministically**.
- **Code: 2-of-4 constant weight** (6 valid IDs):
  - all-0 and all-1 are invalid;
  - a single pin shorted to a rail changes the weight to 1 or 3, which is
    invalid;
  - a short between a high and a low pin (≈ 1.65 V) either reads correctly
    or changes the weight, which is invalid.
- **Qualified when:** the expander is out of reset and ACKs; both probe
  reads give the same code; no pin follows the probe; the weight is 2; and
  the code is in the firmware compatibility table.
- **Latched:** once at boot, **before** any ARM_SET, WDI-dependent
  enabling, heartbeat or RADAR_EN. It is re-checked every 10 min [E]; a
  mismatch counts as unknown.
- **Unknown identity:** firmware never asserts ARM_SET, the REQ lines stay
  at their pull-downs, CHG_HB/DISCH_HB are never toggled (store permits
  off), and the RS self-test does not run. **This is firmware-enforced**;
  BOARD_ID is a compatibility check, not a hardware interlock.
- **Fault record when the UI is unavailable:**
  - an NVS fault-log entry with the raw codes;
  - a UART0 log line;
  - an HA fault entity if Wi-Fi is up.
- **Residual:** two simultaneous faults that preserve weight 2. Recorded
  for acceptance.

### 4.6 Schematic-freeze holds (none blocks plan approval)

| Hold | Owner |
|---|---|
| #9 adopts the dynamic permits (§3.2) or a viable native alternative | #9 owner |
| #8 assigns U123's spare bits to the RS_ST readbacks; RADAR_EN unchanged | #8 owner |
| H-RS owner accepts RS_ST_INJECT on the expander with the BLK_ACT gate | H-RS owner |
| Firmware: pin map, heartbeat rules, latch-before-direction, bus-recovery bounds, BOARD_ID policy, VDDPST_SD rule, TRM IO MUX and ROM checks | hw-firmware (paused) |
| H-PFBIO firmware HAL bit and P-PFB (f)/(g) | firmware + bench |
| EFUSE_DIS_PAD_JTAG disposition | Stefan + firmware |
| Lead ruling on the BOARD_ID challenge | lead |
| Datasheet checks: SCES586 ('123 K and trigger-from-clear), SCPS194F, TPS3430, consumer VIH below V_POR | electronics |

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
    `docs/studies/**`, `docs/cr3-*.md` (the #8 plan),
    `docs/g2b-*.md`;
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

### 6.3 Boundary check and fixtures (R3-6, R4-5)

Everything here is a **specification**. Execution evidence (a passing
baseline plus each negative failing for its coded reason) is due at
implementation review.

**One manifest: `hardware/kicad/ports.yaml`.**
- Hand-written and reviewed, transcribed from the §3/§4 tables.
- **Never generated from the schematic or netlist**, so a wiring error
  can't hide in both.
- For each boundary net it gives:
  - `name`, `stub`, `net_class` (`push_pull`, `open_drain`,
    `resistive`, `power`, `analog`);
  - **observed stable endpoints**, as real refdes, **numeric pin** and
    datasheet function name, for example `U37:4 (CTRL)`,
    `U9:23 (CH14)` or `U40E:19 (GPIO24)` [pin numbers transcribed at
    drawing time]. These are checked against
    the netlist;
  - **declared stub internals**, listed separately and marked
    `declared`. These are the stub's placeholder pins, which prove
    nothing about the hidden circuit;
  - `drivers`: the expected driver endpoints;
  - `pulls`: resistor refdes and the rail it goes to;
  - for power nets, `declared_sources`: **owned declarations**, for
    example V_BR = {U90 via BRANCH_ON′ (stub A), U94 (stub B)}. They are
    reviewed text, **not** compared with observed drivers, because a
    passive placeholder can't show them. When a stub is drawn, its sources
    become observed and the declaration is deleted.
  - for the 165 chain, the order, ending at U123 QH → tail SER → … →
    U27 → MISO.

**`boundary_check.py`** reads the KiCad netlist (`kicad-cli sch export
netlist --format kicadsexpr`) and applies driver rules per net class:

| Class | Rule |
|---|---|
| `push_pull` | exactly **1** endpoint of pin type `output`; pulls only as declared |
| `open_drain` | ≥ 1 `open_collector` endpoint **and** exactly the declared pull resistor(s); no `output` |
| `resistive` | a declared divider or bias node: the resistor endpoints match `ports.yaml`, and there is no `output` unless declared |
| `power` | **visible** `power_out` drivers equal the manifest's `observed_sources` exactly (may be empty when every source is inside a stub); **any `power_out` on a stub placeholder fails**; `declared_sources` must be present and non-empty, and when observed_sources is empty, a PWR_FLAG listed in the manifest must exist |
| `analog` | the endpoints match; **≤ 1** `output`, equal to the manifest's `observed_driver` (for example an OPA4388 output); a stub source is a `passive` placeholder and counts as declared, not observed |

It also checks:
- each endpoint set equals the manifest set **exactly**: a missing or an
  extra endpoint both fail;
- the set of flags and no-connects on boundary nets equals the manifest;
- the chain order;
- that every net in `ports.yaml` exists and that no unlisted net crosses a
  stub sheet pin.

**Unrouted connectivity (phase 2), checked by partition.** KiCad's
ratsnest picks one spanning tree for a multi-pad net, so a list of pad
pairs isn't unique and isn't used. `airwires.py` instead checks:
- **parity:** DRC `--schematic-parity` shows no errors, so every PCB pad
  carries its schematic net;
- **partition:** for each net, the set of PCB pads equals the schematic
  netlist's pad set, read from the netlist, not from DRC;
- **islands:** with no copper, each pad is its own island, except pads
  joined inside a footprint (net ties and declared multi-pad pins, listed
  in the manifest). So per net, the DRC unconnected **count** must equal
  (number of islands − 1), and every pad named in the unconnected items
  must belong to that net's set.

This is independent of which tree KiCad draws, and it is not defined by
DRC's own output.

**Fixtures** in `hardware/kicad/tools/tests/`. Each has a **reason
code** that the gate must emit; a negative that fails for any other
reason counts as a fixture failure.

| # | Fixture | Expected |
|---|---|---|
| P0 | **baseline**: a small two-sheet project with one of each net class, both V_BR sources, chain and flags | **pass** (all gates) |
| N1 | renamed hierarchical port | `PORT_MISSING` |
| N2 | endpoint moved to a different pin number | `ENDPOINT_MISMATCH` |
| N3 | extra endpoint added | `ENDPOINT_EXTRA` |
| N4 | two outputs on a push-pull net | `DRIVER_COUNT` |
| N5 | open-drain net with its pull removed | `OD_PULL_MISSING` |
| N6 | open-drain net with an `output` driver | `OD_PUSH_PULL` |
| N7 | V_BR with one `declared_sources` entry removed (or the list empty) | `POWER_DECL` |
| N8 | a `power_out` pin on a stub placeholder, or an unlisted visible `power_out` on V_BR | `POWER_OBSERVED` |
| N9 | missing or extra PWR_FLAG / no-connect | `FLAG_SET` |
| N10 | reversed 165 chain | `CHAIN_ORDER` |
| N11 | new ERC warning with no waiver | `ERC_UNWAIVED` |
| N12 | stale waiver | `WAIVER_STALE` |
| N13 | native ERC/DRC exclusion or severity override in `.kicad_pro` / `.kicad_dru` | `NATIVE_EXCLUSION` |
| N14 | kicad-cli exits non-zero | `CLI_FAIL` |
| N15 | ERC/DRC report missing, truncated or not valid JSON | `REPORT_CORRUPT` |
| N16 | duplicate refdes across the BOMs | `BOM_DUP` |
| N17 | footprint pad/pin mismatch | `PADMAP` |
| N18 | unresolved 3D path | `MODEL_PATH` |
| N19 | (phase 2) schematic-parity error | `DRC_PARITY` |
| N20 | (phase 2) a pad moved to another net (parity), a pad dropped from a net (partition), or a stray copper join of two pads (island count) | `DRC_PARITY` / `PARTITION` / `ISLANDS` |
| N20b | an analog net with two `output` drivers, or a stub analog pin typed `output` | `ANALOG_DRIVER` |
| N21 | (phase 2) a track, via or arc present | `UNROUTED` |
| N22 | (phase 2) a part in a forbidden zone or over its height limit | `ZONE` |
| N23–N25c | (phase 2) L-I rules, run with the **main project's own `.kicad_dru`** (§10.6 matrix) | `LI_CLEARANCE` (L1 and L3), `LI_UNDER_ISLAND`, `LI_SERIES`, `LI_CAP_PAIR`, plus the 0.6 mm **pass** case |
| N26 | (phase 2) B17 back part > 0.6 mm or A121 wrong face/rotation | `B17` |

- Every fixture runs in CI from a clean checkout.
- CI fails if P0 fails, if any negative passes, or if a negative emits
  the wrong code.
- **Triggers (§6.2) gain** `docs/cr3-*.md`, `docs/g2b-*.md` and
  `hardware/kicad/ports.yaml`.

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
- **Separate fields** replace rev 2's single `state` (R3-5, R4-6), so a
  population decision can't hide an unresolved part:

| Field | Values | Meaning |
|---|---|---|
| `population` | `fitted` / `dnp` / `mechanical` | is the part on the built board |
| `placement` | `jlc_smt` / `jlc_tht` / `hand` / **`unresolved`** / `none`, **per case** (a, b1, c′, c) | who fits it in each case (§9). `unresolved` = no feasible fitter in that case, which makes the case incomplete. |
| `supply` | `jlc_stock` / `consigned` / `stefan` / `none`, **per case** | where the part comes from. Kept **separate from placement**: a consigned part is still placed by JLC. |
| `evidence` | `verified` (MPN, maker, datasheet rev and ratings checked) / `provisional` (stub or [6b] part, owner-tagged) / `unknown` (no MPN yet, e.g. TCO1, R90, C91, L1 [U]) | how far the part is established |

  "n/a" in any field needs an `na_reason`.
- **Fabrication-candidate prohibition.** `bom_build.py` sets
  `fab_candidate: false`, and the report header says **"NOT a
  fabrication candidate"**, while **any** row has
  `evidence ∈ {provisional, unknown}` or any stub remains. This applies
  to the stub BOM too. No flag or waiver overrides it; only the contract
  freeze and real MPNs clear it.
- **Columns:**

| Column | Content |
|---|---|
| refdes, board, sheet, variant | one refdes per row |
| population, evidence, placement_{a,b1,c1,c}, supply_{a,b1,c1,c} | as above |
| manufacturer, mpn, package, footprint, pitch_mm, lead_type | pitch and lead type drive the §9 split |
| side, mount, joints | top/bottom; SMT/THT/THR/manual/mech; solder joints per part |
| value, ratings, design_stress, derating | rating vs applied stress, cited |
| height_mm, heat | maximum height; heat-source tag (§10.3) |
| alternates | approved alternates only (§7.1) |
| datasheet, ds_rev_access | |
| lcsc, lcsc_maker_ok | the LCSC maker must equal the named maker |
| jlc_library, jlc_stock, jlc_fetched | §8 |
| auth_stock, auth_src | authorised-distributor stock |
| price_5, price_10, price_100 | unit price at the **5, 10 and 100 set** tiers; each tier also records the **actual order quantity** (MOQ, reel or cut-tape increment, price break), its extended cost and the leftovers. **Where no price exists at a tier the cell says `unavailable` with the source**; nothing is extrapolated. |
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
  0.899 max (DS v1.8 Table 15) [S]. CR-3 cites a **0.5 mm** pitch, which
  is exactly at Economic's BGA limit. Eligibility stays **conditional** in
  every Economic case until two things are archived:
  - Acconeer's recommended land pattern (hardware guideline);
  - JLC's acceptance of that land pattern at DFM review. That happens at
    order time and is **not** done in this task.

### 8.3 Published JLC fee sources (archived)

All are saved under `hardware/bom/evidence/jlc-fees-2026-12-14/` as the
fetched HTML/markdown plus a JSON extract, with the URL, the page's
"updated" date and the fetch time (PT).

| Source | Page date | Fetched (PT) | Key content [S] |
|---|---|---|---|
| <https://jlcpcb.com/help/article/pcb-assembly-price> | updated Oct 22, 2026 | 2026-12-14 15:55; **re-read 16:36** for the full tier rows | **Governs prices** (below) |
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
| X-ray (per **inspected component**, tiered on the order's component count; "required" for BGA, QFN and other leadless parts) | 1–10: $1.64; 11–50: $0.82; 51–200: $0.49; 201–500: $0.33; 501–1,000: $0.25; 1,001–3,000: $0.16; 3,001+: $0.082 | same |
| Fixture (rigid) | — | $8.21 each: 1–29 pcs → 2 ($16.42); 30–99 → 3 ($24.63); 100–199 → 5 ($41.04) |
| Panel (> 1 distinct design in a panel) | $8.18 × (designs − 1) | $25.56 / $51.12 × (designs − 1) |
| Stencil / fixture storage | — | $4.93 each [U: whether charged on a first order] |
| Large size (> 650 cm²) | $57.46 | $57.46 (not triggered: P40 ≈ 95 cm²) |
| SMT tiers | 1–100,000 joints $0.0016 | 1–50,000 $0.0016; 50,001–100,000 $0.0013; 100,001+ $0.0012 |
| Manual tiers | 1–10,000 $0.0164; 10,001–30,000 $0.015; 30,001–100,000 $0.012 | same |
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

## 9. Assembly cost comparison (F6, R3-7, R4-6)

### 9.1 Model

`hardware/bom/tools/assembly_cost.py` is stdlib-only.

**Inputs:**
- the reference BOM (§7), including its per-case `placement_*` and `supply_*` columns;
- the fee JSON (§8.3);
- the per-dimension classification (§8.2).

**Tiers: 5, 10 and 100 sets.** At 100 sets:
- Economic is out of range (2–50 pcs, §8.3), so any Economic case is
  shown as **"not offered at 100"** rather than priced;
- **Board form per case is a model input, not inferred.** The FAQ's
  "> 30 pcs need panelising" (§10) is not applied to Standard or bare
  boards by assumption. Each case records the form it is priced with
  (single boards; single with edge rails; a panel of n), the source rule
  for that form, or **[U]** where JLC publishes no rule. Where the form
  changes the PCB price, both forms are priced.

**For each case and tier, it lists:**
- a **three-way partition** of every fitted refdes: **JLC**, **hand** and
  **unresolved** (no feasible fitter in that case). The three are generated
  from the BOM, must be disjoint, and must together cover every fitted
  refdes; CI fails on a gap or overlap. **A case with any unresolved ref
  is incomplete** and is reported as a subtotal, never ranked.
- the **SMT joint count** and the **manual joint count**;
- the **X-ray count**: inspected components across the **whole order** (per board × sets), priced on the **published tier** that count falls in (§8.3). For example, 7 leadless parts × 5 sets = 35 → $0.82 each; × 100 sets = 700 → $0.25 each. The leadless count comes from the BOM, not this text.
- each fee line, with conditional fees shown and explained:
  - handling shortfall;
  - SMT floor;
  - fixture (by quantity tier);
  - per-part feeder fees by library class;
- the **PCB cost for that case's actual board form**: single boards,
  boards with **edge rails and fiducials**, or a panel. Standard needs
  rails, so its PCB cost is priced with them. PCB prices come from the
  public price page, or are marked [E] for Stefan to read; they are not
  shared across cases.
- parts cost at the **actual order quantities** (MOQ and reel), with
  leftovers listed;
- consignment logistics (S31): **excluded and flagged** [U], because no
  fee is published (§8.3).

**Stefan's side:**
- hand stencil, if the case needs one (only (c));
- consumables [E];
- labour **hours** by part class [E]. Hours are not converted to dollars
  unless Stefan gives a rate.

**Outputs:**
- `docs/g2b-assembly-cost.md`, a CSV, and the inputs' SHA-256 values;
- the fee snapshot dates printed in the report header.

**Split rule (for (c′), the lead's ruling).** The BOM generator applies
this in order:
1. **JLC:** the S31 module, the A121, and every part that is
   **leadless** (QFN, DFN, SON, LGA, CSP, BGA, module castellations) or
   has a **lead pitch ≤ 0.65 mm** [E threshold, stated in the report].
   - Indicatively, from bom-v0 @ dcbafca: U110 (A121 fcCSP), U40E (S31
     module), U2 (WSON-12), U3 (WSON-6), U5 (VSON-10), Q2–Q9 (VSON-CLIP),
     U34 (SHT45 DFN-4), U35 (OPT3001 USON-6), U9 (TSSOP-38), U10–U12,
     U28–U29 (TSSOP), U13/U15–U20/U117/U98 (VSSOP-8), U113, U150
     (TSSOP-24), the SC-70 parts (U37, U78, U91, U95–U97) and the stub-B
     WSON parts.
   - The exact list comes from the BOM's `pitch_mm`/`lead_type`, not
     from this text.
2. **Hand (Stefan):** the complement:
   - all passives;
   - SOT-23/SOT-223/SOIC parts at ≥ 0.95 mm pitch;
   - connectors;
   - THT parts;
   - the hand-only items (LIC and BT1 staking, U.FL coax and flex
     antenna, plate J1).
3. A part that is fine-pitch **and** not stocked at JLC is still placed by
   JLC, with `supply = consigned`. If consignment isn't possible it becomes
   `unresolved`, which makes the case incomplete. It is never silently
   moved to hand.
4. **Hot-air rule.** A hand part qualifies only if it can be fitted by
   **iron** alone. A part that needs hot air (a thermal pad, a leadless
   body) goes to the JLC set or becomes unresolved, so no hot air is ever
   used near supplier-inspected joints in (c′).

### 9.2 Cases

| Case | JLC does | Stefan does | Service | Status |
|---|---|---|---|---|
| **(a)** | every SMT part on both sides, plus manual joints for the stocked THT parts | the hand-only items only | **Standard, double** (rails and fiducials) | **complete** |
| **(b1)** | the **front** side only: A121 + front parts | the back side, including the **S31 and back QFN/WSON parts by hot air** | Economic, single (A121 conditional, §8.2); not offered at 100 | **conditional, inspection-limited.** The S31 ground pad and back thermal pads can't be verified, and hot air on the back may disturb JLC's front joints in the overlap area. **Not equivalent** to (a) or (c′); reported separately. |
| **(c′)** | the split-rule JLC set (A121 front; S31 and every fine-pitch or leadless part on both sides) | the iron-only hand set | **Standard, double**: the A121 is front and the S31 is back | **complete if** no ref is unresolved (stock or consignment) |
| **(c)** | bare boards only | every hand-feasible part (hot plate allowed, no JLC joints exist) | — | **incomplete:** the A121 (and any part Stefan can't verify) is `unresolved`. Reported as a subtotal, never ranked. |

**(c′) and (b2).** The lead's rev-3 ruling defined (c′) as "JLC places the
A121, the S31 and all fine-pitch parts; hand does passives, connectors and
THT". That is the (b2) concept with an explicit service and ref set, so
**(c′) formally replaces (b2)** in this plan. The lead is asked to confirm
this in the delta review.
**(c′) order of work and inspection:**
1. **JLC places the split set.** The order includes AOI and **X-ray** for
   the A121 and the leadless parts (tiered price, §8.3). The JLC inspection reports
   are kept with the build record.
2. **Stefan fits the hand set by iron only.**
   - **No hot plate or oven reflow on a JLC-populated board:** reflowing
     it would invalidate JLC's inspection of the hidden joints.
   - **No hot air on a (c′) board**: the hot-air rule (§9.1 item 4) keeps
     every hot-air part in the JLC set.
   - The hot-plate assumption (Q7) applies only to case (c).
3. **Stefan's inspection, per joint:**
   - magnified visual inspection;
   - polarity and orientation against the assembly drawing (§10.4);
   - a **rail-to-ground resistance/short check** on every rail before
     any power;
   - **no power-up without Stefan's explicit approval** for that board
     and test scope (Gate 3).
4. **Hand stencil:** none, because the hand set is iron work.

**(b1) inspection:** as in (c′), plus the recorded limits: the hand-fitted
S31 and back thermal pads can't be verified without X-ray, and JLC's front
inspection may no longer hold after back-side hot air.

**Purchase path.** Q6 (interim) allows LCSC sourcing for the
comparison. Stefan's authorised-distributor rule still applies to any
real order, and the report prices parts both ways where data exists.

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
| **B17 A121** (contract L447, L562) | centre (+31, −45.1 ± 0.1); body x +28.40 … +33.60, y −42.35 … −47.85; package 5.20 ∥ x, 5.50 ∥ y; **placed 180° (A1 at front-view lower-right)**; **front face**; seated height 0.771–0.899 mm; **tab-back parts ≤ 0.6 mm** (Y110 0.6 max, 0402 ≤ 0.55; mechanical allows ≤ 1.0); ABS-T envelope ≤ 3.0 reserved, not fitted; solid L1 ground under the A121 with no thermal reliefs, ground on every layer under and around it; ABS-P coverage rectangle x +25.75 … +36.25, y −39.70 … −50.50 on a user layer; radome aperture ≥ 15.5 × 13.3 on a user layer | front / back |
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
- **B17 checks** (fixture N26):
  - U110 on F.Cu, rotated 180°, with its centre within ±0.1 mm of
    (+31, −45.1) through the datum transform;
  - pad A1 at the front-view lower-right, checked from the footprint pad
    names;
  - every B.Cu part on the tab has a model height ≤ 0.6 mm;
  - no thermal relief on any U110 ground pad.
- **Mechanical sign-off checklist** (hw-mechanical owns it; the board
  STEP, the user layers and this list go with the handoff). Each item
  needs dimensions **with tolerances** against revision-matched P40
  sections:
  - ABS-P stack 1.46–1.76 mm in a pocket ≥ 1.76 / ≤ 2.0 mm deep, and the
    coverage rectangle with cut and position tolerance and no
    notch/relief intrusion;
  - radome W1F t 1.48, d1 7.90 (7.34–8.43), aperture ≥ 15.5 × 13.3,
    and no back-plate openings behind the chin;
  - B17 back-part heights (≤ 0.6 mm) against the plate;
  - J2/plate contact geometry and make/break order, with mating
    tolerances (DET loop breaks first / makes last per contract §4
    [verify]);
  - F2 hole/boss alignment, F12 fuse access and F10 coax route.
- **Fit evidence is separate.** The board STEP goes to hw-mechanical,
  who checks fit and access against **revision-matched sections** of
  `P40_*.step` (mech/cr3-radar @ e9716f2): the Eaton envelope, boss,
  AC05-CS, fuse and screw access, antenna route and FFC. **A clean
  courtyard or zone check is not fit evidence.**
- **Unrouted state** is checked positively: tracks = 0, vias = 0,
  arcs = 0, and the unconnected set equals the schematic-derived
  intended-airwire set (§6.3). Any copper fill is limited to declared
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

### 10.6 L-I construction controls (#9 ruling 7718278074; R3-4, R4-5)

**Status: provisional reservation.** No store is routed and stub B is
not drawn, so these rules apply to **rule areas and placeholder pads**.
**No production clearance is claimed.**

**Net classes** (in `.kicad_pro`, declared from `ports.yaml`):
- `PACK_P`: PACK+ and cell+ (pre-fuse and post-fuse);
- `CELL_N_ISL`: cell− (VSS) and the R3 sense island.

**Custom rules** in the main project's own rules file,
`hardware/kicad/main/thermostat-main.kicad_dru` (versioned; no exclusions
allowed, N13). KiCad only loads the `.kicad_dru` that shares the project's
basename, so no separately named file is used.

```
(rule LI_clearance
  (condition "A.NetClass == 'PACK_P' && B.NetClass == 'CELL_N_ISL'")
  (constraint clearance (min 0.5mm)))          # every copper layer
(rule LI_no_pack_under_island
  (condition "A.NetClass == 'PACK_P' && A.intersectsArea('LI_ISLAND')")
  (constraint disallow track via zone pad))
```

- `LI_ISLAND` is a rule area on all layers around the cell−/R3 island
  footprint pads, with ≥ 0.5 mm margin.
- **C-6 items** are checked by `li_check.py`, because DRC can't express
  them:
  - every element bridging PACK_P to CELL_N_ISL is in a ≥ 1 kΩ series
    position (from the netlist);
  - there is a solder-mask dam between their pads;
  - **every capacitor with a pad on PACK_P** that reaches CELL_N_ISL
    (directly or through other parts) is one of a **series pair**, so a
    single shorted capacitor can't bridge the gap.

**Trigger fixture** `tests/li_fixture/`: a synthetic board whose CI step
**copies the exact main-project `thermostat-main.kicad_dru`** into the
fixture as `li_fixture.kicad_dru` and asserts that the two SHA-256 values
match before running DRC. A fixture with its own private copy of the rules
would prove nothing about the real board.

| Case | Geometry / netlist | Expected |
|---|---|---|
| N25 | PACK_P track **0.6 mm** from a CELL_N_ISL pad, nothing under the island, series-pair caps, ≥ 1 kΩ bridges | **pass** |
| N23 | PACK_P track **0.4 mm** from a CELL_N_ISL pad **on L1** | **fail** `LI_CLEARANCE` |
| N23b | the same at **0.4 mm on L3** (inner) | **fail** `LI_CLEARANCE` |
| N24 | PACK_P track crossing **under the island** on an inner layer | **fail** `LI_UNDER_ISLAND` |
| N25b | a **single 100 Ω** resistor bridging PACK_P to CELL_N_ISL | **fail** `LI_SERIES` (li_check.py) |
| N25c | a **single** (non-series-pair) capacitor from PACK_P to CELL_N_ISL | **fail** `LI_CAP_PAIR` (li_check.py) |

This remains a **reservation, not a routing clearance**: passing the matrix
proves the rules fire, not that a routed store is safe.

**Owners (per the ruling):**

| Control | Owner | Evidence |
|---|---|---|
| net classes, DRC rules, fixture, `li_check.py` | **electronics (me)** | CI fixture results at implementation review |
| **H-STORE-VENT**: LIC tab sleeving, mechanical insulation and vent path, revision-matched | mechanical | drawing and STEP section |
| fuse I²t clearing ≤ 120 s; **B-F2 total clearing** | bench | measurement (none here) |
| pre-fuse cell+ shorts | — | **no fuse credit** in any analysis; only construction controls |

---

## 11. Holds (F8)

### 11.1 H-CR3-FS: a Gate 2b schematic item I own

Contract §12a: close at the Gate 2b schematic review with a
revision-matched `firstsec.py` run showing that dropouts shorter than
63 ms, with the radar load included, stay ≤ 16 VA normal and ≤ 17 VA
single fault. Until then the bound is 15.01 / 15.89 VA.

**Coverage strategy (R3-8).** A bounded sweep, not integers only:
- **Dropout duration grid:**
  - 0.05 to 2 ms in **0.1 ms** steps;
  - 2 to 62 ms in **0.5 ms** steps;
  - plus 62.9 ms.
- **× return phase:** 0–330° in 30° steps.
- **× load state:** normal and single fault, with the radar load from
  cr3_radar and the va_rev10 terms at the schematic SHA.
- **Threshold and glitch cases:**
  - dropouts that just reach, and just miss, the AC_FAIL and PF
    thresholds (± their tolerance band);
  - sub-cycle glitches (< 1 half-cycle);
  - repeated dropouts: 2–5 events with gaps of 1, 10 and 100 ms;
  - the **WIN short-return rows** from va_rev10 §W: off 0.5 / 1 / 2 /
    3 ms giving WIN 347 / 656 / 777 / ≥ 792 ms, plus the < 0.5 ms
    limit going to 0.
- **Refinement (R4-7).** The grid gives a **sampled peak**, which is
  not a bound. To claim a bound:
  - refine **every** local maximum whose sampled value is within the
    available margin of the global peak, not just the worst one;
  - refine **every threshold edge** (AC_FAIL, PF, WIN) by bisection on
    duration and phase, because the response is discontinuous there and
    a grid can step over the worst point;
  - report, for each refined point, the value and a **residual
    uncertainty**: the step-halving change, the model-term tolerance
    (va_rev10 component tolerances) and the integration error;
  - **close only if** refined peak + residual < limit, with the
    available margin being 16 − 15.01 = **0.99 VA** (normal) and
    17 − 15.89 = **1.11 VA** (single fault). If the residual can't be
    shown smaller than the remaining margin, **H-CR3-FS stays open** and
    the report says so.
- **How it runs:** on builder.mi in `elec-sch-fs` (python:3 stdlib,
  `--rm`). The output is committed with the SHA. It is a calculation,
  not a measurement.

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
| H-PFBIO | electronics + firmware | **GPIO24** (non-JTAG/USB/LCD) = PFB_OK in the **contract topology** (U98 node 10 k down → U101 → 1 kΩ → pin, 22 k down at the pin), margins in §4.1. The pin criterion is met; the firmware HAL bit (VDDPST_SD = 3.3 V read-back) and P-PFB (f)/(g) remain. | firmware confirmation (paused) |
| H-RAD | bench | none | bench |
| H-RAD-REG | **Stefan** | none. No RF operation is implied. | Stefan sign-off |
| H-VA-FAULT | #8 owner | stub A ports | v0.9 apply |
| H-CR3-ISO | bench | — | bench |
| H-CR3-FS | electronics | §11.1 | Gate 2b schematic review |
| H-CR3-ABS | mechanical / lead | ABS-P coverage rectangle on a user layer; mechanical checklist item (§10.4) | **Both needed. (1) Either** the absorber's UL file shows **UL 94 V-0 at the thickness used (≤ 1.5 mm)** with a temperature rating that covers the plate pocket, **or** the absorber is moved outside the enclosure-wall flame argument, with explicit hw-mechanical flame-boundary evidence. **And (2)** a Laird quote that fixes the ordering code and price. No other route closes it. The lead or Stefan obtains the quote; I do not. |
| **L-I** (#9 7718278074) | electronics (DRC + fixture) / mechanical / bench | §10.6 rules, fixture N23–N25c using the main `.kicad_dru` | provisional reservation; production clearance at a routed store |
| **H-STORE-VENT** | mechanical | none from me; §10.6 owner row | mechanical, revision-matched |
| **B-F2 total clearing** | bench | carried; no fuse credit for pre-fuse cell+ shorts | bench |
| #9 6b residuals: READY handoff/re-entry, permits, ADC ranges, BST2 (7718373889) | **#9 owner** | stub B ports only; **not validated**; no BT1-first duration claimed | v0.9 apply |
| **R4-2 dynamic permits** (CHG_HB/DISCH_HB → U153/U154 one-shots, CLR̅ = WDO → U151 interlock) | #9 owner adopts / electronics draws | §3.2.1, §4.6 | schematic freeze (§4.6) |
| **RS_ST_INJECT on the expander**, hardware-gated by BLK_ACT | H-RS owner accepts / electronics draws | §3.3 | schematic freeze (§4.6) |
| H-STORE-ISET [6b] | Stefan / electronics | R_ISET 1.74 k in the stub BOM | before production |
| O16, O17, O19, O21, O22 | various | conservative footprints and keepouts; flagged [U] | maker data |

---

## 12. Risks and open questions

**Open, need an owner:**
1. **Firmware confirmation** (paused after 11c) of:
   - the §4 pin moves;
   - expander sequencing (latch before direction);
   - bus recovery;
   - BOARD_ID qualification and safe mode;
   - the VDDPST_SD 3.3 V rule;
   - "never enable pad JTAG";
   - the **heartbeat rules** (direct GPIO writes from the control task,
     never LEDC/RMT/MCPWM; start only after post-reset checks; stop on
     stale inputs).
2. **#8 owner:**
   - the D22 → D140 rename;
   - the BL_PERMIT companion pin;
   - contract §5 BL_EN_out text;
   - U123's 2 spare bits for the RS_ST readbacks (RADAR_EN stays native).
3. **#9 owner:**
   - adopting the **dynamic permits** (§3.2.1): CHG_P replaces UI_CHG_INH,
     FW_CHG_OK and PREBOOST_EN at their consumers, DISCH_P replaces DISCH. If #9
     needs another arrangement, it must keep the same fail-off properties
     on native pins (freeze hold, §4.6);
   - the 6b residuals (READY handoff and re-entry, ranges, BST2);
   - the [6b] ports at the v0.9 apply.
4. **Stefan / firmware:** whether to burn EFUSE_DIS_PAD_JTAG at
   provisioning (irreversible).
5. **Lead / Stefan:** the Laird ordering code and price quote for
   H-CR3-ABS.
5a. **Lead:** ruling on the **BOARD_ID challenge** (§4.5): the digital
    2-of-4 probed scheme vs a divider on CH15 (which would leave 0 ADC
    spares). Also confirm that (c′) replaces (b2) (§9.2).
5b. **Freeze holds** are listed in one place, §4.6.
6. A121 land pattern (Acconeer) and JLC DFM acceptance, which decide
   Economic eligibility.
7. **Datasheet checks I still owe:**
   - SN74LVC1G123 **SCES586**: the t_w = K·R_T·C_T factor at 1 µF and its
     spread (the 30–70 ms band is [E] until then); retrigger behaviour;
     that **releasing CLR̅ with B already high does not trigger**, and that
     a rising B edge is required after CLR̅ goes high;
   - TCA6416A **SCPS194F**: RESET pulse width and threshold, POR, register
     defaults;
   - TPS3430: WDO state at startup and during V_DD ramp;
   - every permit consumer's **VIH is above** the voltage at which the
     gates' supply leaves V_POR, so a brown-out can't read as enabled;
   - SN74LVC1G08/2G08 revision.
8. S31 datasheet v0.6: the Table 2-1 at-reset / after-reset column split
   (from the rendered PDF), and TRM behaviour of IO MUX across CPU-only
   resets and ROM download.
9. 165 byte-0 contents and which register is the chain tail [U].
10. Native spare GPIO is **0** after rev 4 (GPIO24 PFB_OK, 43 EXP_RST_N,
    54 DISCH_HB, 55 CHG_HB, 56 RADAR_EN, 57 RS_ST_BLOCK). Any new native
    need forces a further expander move or an owner ruling.

**Risks:**
- The S31 datasheets are **preliminary** (chip v0.6, module v0.5).
- Drawings not yet retrieved: WAGO, Mill-Max, Eaton, Taoglas, Molex
  contact side.
- MPNs not yet assigned: R90, C91, TCO1, L1, MISC passives. Their
  `evidence = unknown` blocks fabrication-candidate status (§7).
- Stub ports will change at the freeze; `boundary_check.py` makes every
  change visible.
- Placement will churn if the stub reservations are mis-sized.
- JLC fee pages and the FAQ disagree; the price page governs.
- Price scrapes may only partly cover the BOM. Gaps are marked
  `unavailable`, not filled.
- (c′) Standard double-sided pricing may erase most of the saving
  against (a). That is a result to report, not a reason to bias the
  split.
- The L-I rules are a reservation only; a routed store may need more
  area than the slot leaves.

---

## 13. Effort estimate (agent sessions; one session ≈ 2–3 h)

| Work | Sessions |
|---|---|
| Library (~64 symbols, ~59 footprints, ~22 drawn; adds U150–U154 and the stub-C one-shot/AND), provenance, 3D generation, lib_check, clean-container check | 4–5 |
| Stable schematic: 15 sheets plus the expander, heartbeat permits and interlock, BOARD_ID straps, TP symbols | 5–6 |
| Stubs (3), `ports.yaml`, `boundary_check.py` with net-class rules | 1.5 |
| CI workflow, gates, manifest, **P0 + ~30 reason-coded fixtures** (incl. partition airwires, L-I matrix with the main .kicad_dru) | 2.5–3 |
| BOM build (reference level, 3 state fields, 3 tiers), JLC fetch, 4-dimension classification | 1.5–2 |
| Assembly-cost model and report (4 cases × 3 tiers, split rule) | 1–1.5 |
| H-CR3-FS firstsec sweep with refinement of all near-peak maxima and threshold edges, plus the residual budget | 1–1.5 |
| **Phase 1 subtotal** | **≈ 16.5–21** |
| Phase 2: outline and zones, datum fixture, stackup verification, placement, zone_check, B17 checks, **L-I rules and fixture**, DRC gate, renders/STEP, mechanical checklist | 6–8 |
| Review fixes (2 rounds est.) | 2–3 |
| **Total** | **≈ 24.5–32** (rev 3: 23–30) |

**Order of work:**
1. CI skeleton and gates with their fixtures;
2. the library;
3. MCU, expander, display, radar and sensor sheets;
4. the power side;
5. the stubs and boundary check;
6. BOM and cost report. The cost report ships with phase 1, because
   Stefan is waiting for it. It can come out **earlier** from bom-v0
   plus the stable-sheet refdes, marked preliminary.
