# Gate 2b plan: KiCad schematic, BOM, assembly cost and placement (issue #10)

Status: **plan_review**. Plan only; no KiCad sources exist yet.
Author: hw-electronics (claude-opus-5.5), 2026-12-14, 16:20 Pacific.
Reviewer: hw-reviewer (gpt-6.2-sol).
Branch: `hw/g2b-schematic` from `origin/hw/cr3-radar` @ dcbafca. It is
rebased onto `main` after the Gate 2a merge.

Inputs read (Pacific times):
- `docs/interface-contract.md` v0.9-draft and `docs/parts-selection.md`
  v0.9n @ dcbafca;
- `hardware/bom/bom-v0.csv` with its evidence and tools;
- `docs/cr3-va-fault-plan.md` @ dcbafca (rev 9 text; rev 10 models only);
- `docs/studies/store-upsize.md` @ 89330b7 (round 6; 6b in progress);
- the hw-lead scope addition at 15:51 PT (phase 2 placement).

Stefan's decisions applied (2026-12-14):
- a C wire or adapter is assumed, so there is no power-stealing circuit;
- the LIC store is kept;
- the charge resistor is fixed (BQ25173 ISET, inside stub B);
- the Eaton questions don't block: conservative footprints and keepouts;
- firmware is paused after round 11c, so pin confirmations by
  hw-firmware stay pending (H-PFBIO, Q-B7).

Tags:
- **[S]** sourced;
- **[C]** calculated;
- **[E]** estimate or design choice;
- **[U]** unverified.

---

## 1. Deliverables and phases

| Phase | Output | Gate |
|---|---|---|
| **1. Schematic** | Main and plate KiCad projects. Stable sheets are fully drawn. Moving blocks are stubs with port lists (§3). Project-local libraries, CI ERC, schematic PDF, generated BOM, connector and pin tables, test-point list, JLC classification and the assembly-cost comparison. | hw-reviewer reviews the schematic and BOM. Stubs are filled in after the Gate 2a freeze. |
| **2. Placement** (lead, 15:51 PT) | Board outlines, holes, slot and keepouts; stackup; footprint **placement** of the stable blocks per contract §6/§7; reserved areas for the stubs; DRC and a contract-zone check in CI; 3D renders and STEP for hw-mechanical. **No routing.** | hw-reviewer reviews it; hw-mechanical checks the fit. Routing waits for the Gate 2a freeze. |

Out of scope: routing, Gerbers, drills, fab/assembly outputs, orders, money-committing quotes and anything physical. Phase 2 position files are a **placement preview only**, not a manufacturing output.

---

## 2. Sheet hierarchy and block boundary

### 2.1 Projects and layout

```
hardware/kicad/
  lib/       thermostat.kicad_sym, thermostat.pretty/, 3d/, LIBRARIES.md (provenance)
  main/      thermostat-main.kicad_pro/.kicad_sch/.kicad_pcb + sub-sheets
  plate/     thermostat-plate.kicad_pro/.kicad_sch/.kicad_pcb
  tools/     ci.sh, erc_gate.py, drc_gate.py, zone_check.py, lib_check.py, pin_tables.py
  waivers.yaml   (ERC/DRC exceptions, one entry each with rationale and reviewer ack)
```

- `sym-lib-table` and `fp-lib-table` use `${KIPRJMOD}/../lib` only. No
  global or workstation paths.
- **Reference designators are locked to the contract and BOM names**
  (U1 … U117, R_S, TCO1, BT1, …). The schematic is not auto-annotated, so
  every document keeps matching. New passives take ranges per sheet, for
  example R2xx on the ADC sheet.

### 2.2 Main board sheets

The main board is 4-layer (contract §1). Its sheets are listed below.
"Stable" means frozen at v0.8m-r3, plus the CR-3 additions in v0.9.

| # | Sheet | Contents | Status | Contract / parts basis |
|---|---|---|---|---|
| 0 | `root` | hierarchy, revision block, notes, board-ID divider (CH12) | stable | §12 |
| 1 | `field_io` | J2 ×9 spring pins (main side), body-detect loop (R47/R48, D18/D19, 330 k, 100 pF, U38 → BODY_OK), D5/D6 TVS | stable | §4, §11 body-detect; parts §14.1 |
| 2 | `ac_front_end` | F1 + clips, PTC1 0 Ω link, node N, TCO1 (generic two-pin symbol, MPN = H-RS), R_S AC05-CS, crowbar **power path** (Q95 TS820, D22–D25, R_CB), main bridge D1–D4, C_BULK, V_bus | stable topology; **TCO1 MPN open** | §6 F11, §7, §11 fault protection; parts §19.1 |
| 3 | `rs_protect` **STUB C (proposed)** | R_S true-RMS² replica, aux LDO, comparator, Q_H hold-off, self-fire Zener/R_G, H-RS-ST self-test | **stub** | §11 fault protection, §12a H-RS, H-RS-ST; BOM X2 has candidates only, all TBD and [unverified] |
| 4 | `power` | U1 LMR38020 + L1 (output **VBUCK_PRE** into stub A, FB divider on VBUCK), U2 TPS61094 + L2 + BT1, Q1 Q_CELL, U7 TLV3012 cell OV, U3 TPS389001, U4 TPS3840, U6 TPS22918 V_DRV, V_SYS, CELL_NTC | stable (CHG_INH now arrives through stub B) | §6, §11 cell ready, §11c; parts §14.3, §14.5 |
| 5 | `ac_switches` | U30–U33 TPSI3050, Q2–Q9 CSD19538Q3A, D10–D13, D7–D9, EN/REQ gating | stable | §3, §10 FX-RC/FX-FET; parts §2.2 |
| 6 | `terminal_sense` | TS strings R1–R36, C1–C6, U10/U11 OPA4388, D14–D17 ACS, R37–R46, V_OFS | stable | §11a CH4–CH9; parts §8.1–§8.2 |
| 7 | `adc` | U9 ADS7953, U8 REF3125, CH0/CH1 105 k/5.00 k + 1 nF C0G, CH10 249 k/750 k, CH12 board ID. CH11/13/14 are ports from the stubs. | stable | §11a |
| 8 | `safety_logic` | U12 TLV7034, U13 hold timer, U15–U20 latches, U60–U81 gates, U78 low line, U79, U5 TPS3430 watchdog, BL_EN_out | stable | §10 FX-SH/FX-LL, §11b, §11c; parts §14.2, §17.8 truth table |
| 9 | `pf_backup` | U97, U98 (PFB_OK), U99, U101 → GPIO, D20/D21, PFB passives, 10 kΩ pull-down, 22 kΩ at the pin | stable (GPIO under H-PFBIO) | §11 PF backup, §11a PFB_OK; parts §19.3, §20.9 |
| 10 | `status_chain` | U28/U29 74HC165 (byte 1 bits 0–7), U27 MISO buffer. The chain continues into stub A (U123). | stable, **bit 5 contended** (§8) | §12 status bits |
| 11 | `mcu` | U40E S31-WROOM-1U-N16R16V, straps (GPIO36/60/61), CHIP_PU RC + U79, TC2030, USB D± pads, I²C 4.7 kΩ pull-ups, GPIO pull table | stable | §5 boot/strap row; parts §14.7 |
| 12 | `display` | J3 Molex 5051104091, J4 522710679, 33 Ω arrays, RESETX = PANEL_RST ∧ WDO, DE 10 k, U37 TPS61169 + L/D (VIN = V_BR and CTRL = BL_CTRL, both from stub A) | stable | §5 |
| 13 | `sensor_tabs` | B2 SHT45; B18 OPT3001 + VEML7700 (DNP); B3 SW1 SKRTLAE010 (+ EVQP7C01P second footprint, DNP) | stable | §6 B2/B3/B18 |
| 14 | `radar` | B17: U110 A121, Y110, R118. Island: U111 STM32L431 + SWD pads, U112 TLV75518P, U113 TCA9803, U114 LVC1T45, U115 TPS3808, U116 AND3, U117 1G74, R117 | stable (CR-3) | §6 B17, §8, §11 radar row, §11a RADAR_EN/WAKE; parts §31 |
| 15 | `ui_branch` **STUB A** | H-VA-FAULT block and the UI branch it rewires | **stub** | §11 line cap, §12a H-VA-FAULT; cr3-va-fault-plan §2; #8 rev 10 |
| 16 | `energy_store` **STUB B** | LIC store, protection, discharge port, charger, interlock | **stub** | §11 Q-B3; store-upsize §4, §10 V10–V18; #9 |

### 2.3 Plate board (separate project)

It is 2-layer, 52 × 30 mm, ENIG (contract §1, §3, §4) and passive:
- J1 WAGO 2601-3107;
- nine Ø 2.5 mm ENIG contact pads (a custom footprint) mirrored to the J2
  positions;
- the DET_A–DET_B bridge;
- the plate-pin locating holes from hw-mechanical;
- silkscreen terminal labels.

One sheet. The J1-to-pad map is §3/§4 of the contract.

### 2.4 Why the boundary sits here

- **Stub A** takes the whole UI-branch power path. Rev 9/10 changes:
  - R96 and the O2 trip;
  - RILIM (contract 76.8 k against rev 9's 64.9 k);
  - the WIN tap R_C on the U92 throttle set point (rev 10: 21.5 k, 40 mW);
  - BRANCH_ON′ into U90 EN;
  - BL_HOLD/BL_PERMIT into the backlight CTRL;
  - a third 165, U123.

  A narrower cut would freeze parts that rev 10 is still moving
  (cr3-va-fault-plan §2.1–§2.8, §2.9 "kept"). The backlight driver U37
  and the safety gate BL_EN_out stay stable. Stub A only supplies
  BL_CTRL and V_BR to them.
- **Stub B** covers everything #9 rewires:
  - C90 (HV1840 EDLC → HSH1840 LIC);
  - U94 (TPS61021A → TPS63802);
  - U93 BQ25173 with ISET;
  - U95/U96 (VBR_OK, BUF_LOW → STORE_OK at V_RES);
  - U100;
  - the new fuse, S-82A1, CSD83325L, R3, NTC window, Q_OV, TPS61023,
    TPS22950 U_P, the DNP BST and the CHG_INH interlock OR
    (store-upsize §4.1, §4.6, §10 V10–V18).

  Contract v0.9 still shows the EDLC parts. Drawing them would be
  throw-away work.
- **Stub C (my proposal; needs the lead's OK).** The brief names two
  moving blocks. However, the R_S protection-domain electronics have no
  pin-level design and no verified MPNs: BOM row X2 is "TBD candidates
  [unverified, Gate 2b H-RS]", and TCO1 has no MPN. Drawing that block
  now would mean inventing a circuit. The crowbar **power path** is fixed
  in topology (§11), so it stays on sheet 2. If the lead rules otherwise,
  I'll draw a candidate design for review as a separate task.

### 2.5 How stubs are drawn (ERC-clean, replaceable)

- Each stub sheet holds one project-library **placeholder block symbol**,
  for example `STUB_UI_BRANCH`, with one pin per port.
- Each pin has a real electrical type: `input`, `output`, `power_out`,
  `power_in` or `bidirectional`. ERC therefore checks drivers across the
  boundary: V_BR has exactly one source, and BRANCH_ON is driven.
- The symbol has `in_bom = no` and `on_board = no`, and its value is
  `STUB – see #8/#9`.
- Hierarchical labels connect the pins to the parent. At the freeze, the
  placeholder is deleted and the real circuit is drawn behind the same
  labels. Any renamed port becomes a visible parent-sheet ERC error.
- The BOM lists the stub's **provisional** parts in a separate section,
  `bom-g2b-stub.csv`, taken from store-upsize §9 and cr3-va-fault-plan
  §5. These rows are tagged `provisional`, so the cost comparison covers
  the whole board.

---

## 3. Stub port lists (provisional; finalised at the freeze)

Direction is seen from the stub. "GPIO TBD" means no pin is free (§8, Q1).

### 3.1 Stub A, `ui_branch` (H-VA-FAULT, #8 rev 10)

Owns R90, R96, U91, U92 ×2, Q90/Q90B, U90 + RILIM, C91 C_VBR, U118, U119, R_F/C96, R97/R98, U121, U124, U137 TPL5111, U139/R102/C100/D23, U138/C99/R101/D22/Q98/R_C, U131/Q99/BL_PERMIT, U130 and U123.

| Port | Type | Connects to | Source |
|---|---|---|---|
| VBUCK_PRE | power_in | U1 LMR38020 output (L1) | va-fault §2.1 |
| VBUCK | power_out | REST loads, U112 via R117, FB divider | §11 radar row; va-fault §2.4 |
| V_BR | power_out | U37 VIN, stub B | §11 Q-B3 |
| V_SYS, GND | power_in | — | — |
| VREF_2V5 | input | U8 REF3125 (U119 divider) | va-fault §2.1 |
| BRANCH_ON | input | safety_logic (¬SHED ∧ RUN_ON_AC) | va-fault §2.2/§2.4 |
| SUP_OK | input | U3 | va-fault §2.2 |
| BL_EN, BL_PWM | input | GPIO23, GPIO22 | §14.7; va-fault §2.6 |
| BL_EN_OUT | input | safety_logic (BL_EN ∧ WDO) | §5 |
| BL_CTRL | output | U37 CTRL | va-fault §2.6 |
| I_VBUCK | output | ADC CH14 | §11a |
| WIN, RETRY_DRV, OC_OK | output | U111 FT inputs via 100 k (pins [verify]) | va-fault §2.3 |
| STORE_OK | input | stub B | va-fault §2.7 |
| SR_CLK, STAT_LD | input | SPI3 SCK, GPIO2 | §14.7 |
| SR_QH_OUT | output | U29 SER (U123 at the chain's far end) | va-fault §2.8 |

### 3.2 Stub B, `energy_store` (#9 round 6b)

Owns C90 HSH1840-3R8857-R, the store fuse, S-82A1ABT-I6T1U, R3, CSD83325L, NTC + TLV7042 window, Q_OV, TPS61023, BQ25173 + ISET (fixed, Stefan), TPS22950CDDCR + RILIM, TPS63802, the DNP BST, U95, U96, U100, the CHG_INH OR and the cell-sense offset dividers.

| Port | Type | Connects to | Source |
|---|---|---|---|
| V_BR | bidirectional (power) | stub A | store §4.1 |
| V_SYS, GND, VREF_2V5 | power_in / input | — | store §4.3 |
| RUN_ON_AC | input | safety_logic | §11 Q-B3 |
| DISCH | input (100 k pull-down inside) | **GPIO TBD** | store §4.1, §4.6 |
| FW_CHG_OK | input (open drain) | **GPIO TBD** | store §10 V16 |
| UI_CHG_INH (/CE) | input | **GPIO TBD** (contract: into U100) | §12a H-L5b |
| PREBOOST_EN | input | **GPIO TBD** (EN = firmware ∧ ¬DISCH) | store §4.1 |
| FW_CHG_INH | input | GPIO1 (10 k pull-up, inhibit) | §14.7; store §4.6 |
| CHG_INH | output | power sheet (TPS61094 inhibit, U77/U81) | store §4.6, V18 |
| ADC_CELL_P | output | ADC CH13 (was V_STORE) [U] | store §4.3 |
| ADC_CELL_N | output | **ADC CH11 (reserved for v2 in contract §11a)** | store §10 V14 |
| ADC_STORE_NTC | output | **ADC channel TBD** (FW-NTC) | store §4.3 |
| UP_FLT | output | **165 bit TBD** (V15 says "spare bit") | store §10 V15 |
| VBR_OK | output | 165 byte 1 bit 6 | §11a |
| STORE_OK | output | stub A | va-fault §2.7 |

### 3.3 Stub C, `rs_protect` (H-RS, H-RS-ST; proposed)

| Port | Type | Connects to |
|---|---|---|
| RS_K1, RS_K2 | input | Kelvin taps on both R_S pads (AC side) |
| NODE_N | input | crowbar node after F1 |
| CB_P, CB_N | power_in | crowbar bridge D22–D25 DC side (domain reference = CB_N) |
| SCR_G | output | Q95 gate |
| ST_INJECT | input | **GPIO TBD** through an isolating fail-to-fire stage (parts §22.1) |
| ST_GATE_STATUS | output | **GPIO or 165 bit TBD** (isolated) |

---

## 4. Library strategy

- **One project library.** Every symbol used lives in
  `lib/thermostat.kicad_sym`, including the generic R/C/D symbols copied
  from the KiCad 10.0.9 stock library. CI therefore never needs the
  stock library. Copied items keep the KiCad library licence notice
  (CC-BY-SA 4.0 with the design exception) in `LIBRARIES.md`.
- **Required symbol fields:**
  - Manufacturer, MPN, Datasheet (URL), DS_Rev (revision and access date),
    Footprint;
  - LCSC, JLC_Class, Height_mm, Side, Mount (SMT/THT/THR/manual);
  - Ratings, Alternates, Hand_Class, DNP.

  `lib_check.py` fails CI if any field is missing or empty. Use "n/a"
  where a field doesn't apply.
- **Footprint sources, in order of preference:**
  1. **KiCad stock IPC-7351 footprints** (SOT-23-x, SC-70, TSSOP, SOIC,
     0402–2512, SMA/SMB, DPAK). Each is copied into `thermostat.pretty`
     and checked against the maker's recommended land pattern. Where
     they differ, the maker's pattern wins, for example TI DBV vs DCK and
     the exposed-pad paste windows.
  2. **Drawn from the maker's drawing** for every part-specific package.
     The footprint description records the document, revision and
     figure. This covers: S31-WROOM-1U (datasheet v0.5 **preliminary**,
     Fig. 10-x), A121 (Acconeer datasheet v1.8 and the hardware
     guideline), STM32L431 UFQFPN48, CSD19538Q3A, TPS61094 DSS,
     TPS3430 DRC, TPS389001 DSE, SHT45, OPT3001 DNP, VEML7700, Molex
     5051104091/522710679, WAGO 2601-3107, Mill-Max 0951, AC05-CS,
     Schurter FST clips, BT1, SKRTLAE010/EVQP7C01P, TC2030-NL, ECX-2236,
     the HSH1840 (stub, later) and the plate contact pads.
  3. **Vendor ECAD** (Espressif's KiCad library, SnapEDA/Ultra Librarian)
     only if its licence allows redistribution in this public repo,
     recorded per item. Otherwise it is used for cross-checking only and
     not committed.
- **Pin-mapping check.**
  - Phase 1: `lib_check.py` compares each symbol's pin numbers with its
    footprint's pad numbers (set equality, exposed pad included) and
    flags pins whose name is NC or EP.
  - Phase 2: `kicad-cli pcb drc --schematic-parity` runs against the
    schematic.
  - A human review is still required per part: pin 1, contact side for
    the FFC, A121 orientation of 180°, S31 pad names.
- **3D models.**
  - Generic packages use KiCad stock models, copied into `lib/3d` with
    their licence.
  - Connectors, the module and the A121 use the maker's STEP where the
    licence allows redistribution.
  - Otherwise a dimensioned bounding-body STEP is generated from
    datasheet maximum dimensions by a script in `lib/3d/gen/`.
  - **Heights come from the maximum dimension**, because the zone check
    and mechanical use them.
  - Paths use `${KIPRJMOD}/../lib/3d`.

---

## 5. KiCad version and CI

- **KiCad 10.0.9.** Image `kicad/kicad:10.0.9-amd64`, pinned by
  **digest `sha256:95b9db852c7025111dcbe2cd774e2a102522fad71d74c0257807368513180793`**.
  CI pins the amd64 digest; builder.mi and the GitHub runners are both x86_64.
- **Checked on builder.mi on 2026-12-14 at 15:52 PT**, in containers
  `elec-sch-probe` and `elec-sch-smoke` (both used `--rm` and are gone):
  - `kicad-cli version` reports 10.0.9;
  - on a minimal sheet and board, `sch erc`, `sch export pdf`,
    `sch export bom` and `pcb drc` all exited 0;
  - the subcommands `pcb export step`, `pcb render`, `pcb export pos`
    and `jobset` exist;
  - the image runs as uid 1000 and has **no 3D models**, which matters
    for §4.
  - If the reviewer prefers an older 10.0.x point release, I'll pin that
    one by digest instead. The digest will be recorded when it's pulled.
- **Workflow `.github/workflows/kicad.yml`** (new; a CI-gate change for
  review):
  - **Trigger:** push to `hw/**`, and PRs touching `hardware/kicad/**`,
    `hardware/bom/**` or the workflow itself.
  - **Job:** `container: kicad/kicad@sha256:95b9…`, `options: --user root`
    with `HOME=/tmp`, because the runner workspace uid differs. The job
    runs `hardware/kicad/tools/ci.sh`. builder.mi runs the same script
    in Docker as `elec-sch-*`, so local and CI results are identical.
  - **ERC gate:**
    - command: `kicad-cli sch erc --format json --severity-all` for both
      projects;
    - `erc_gate.py` fails on any **error**;
    - it also fails on any **warning** not matched in `waivers.yaml`
      (rule, sheet, items, rationale, reviewer ack); stale waivers fail;
    - there are no blanket severity downgrades in the `.kicad_pro`.
  - **Library gate:** `lib_check.py` (§4).
  - **Exports:**
    - schematic PDF;
    - netlist (KiCad XML);
    - BOM via `kicad-cli sch export bom` with the §6 fields, then
      `bom_build.py` merges the dated price/JLC evidence into
      `bom-g2b.csv`. Prices are never typed by hand;
    - pin and connector tables (`pin_tables.py`: J2/plate pads, J3, J4,
      TC2030, radar SWD) and the test-point list from the TP symbols
      (contract §10).
  - **Phase 2 additions:**
    - `kicad-cli pcb drc --schematic-parity --format json`. `drc_gate.py`
      fails on violations and parity errors, and only reports
      unconnected items (expected, because nothing is routed);
    - `zone_check.py` (§9.4);
    - `pcb render` top and bottom PNG, `pcb export step`, F.Fab/B.Fab PDF.
  - **Artifacts:** `actions/upload-artifact`, named
    `kicad-<shortsha>`, kept 90 days. Every file is stamped with the
    commit SHA through a `${GIT_SHA}` text variable (`--define-var`).
  - Builds run on CI or builder.mi only, never on the laptop.

---

## 6. BOM schema

These files are generated, not hand-edited:
- `hardware/bom/bom-g2b.csv` (stable, drawn parts);
- `bom-g2b-stub.csv` (provisional stub parts);
- a summary `bom-g2b.md`.

Columns:

| Column | Content |
|---|---|
| line, refs, qty_per_set | grouped by MPN + footprint + DNP; a set = 1 main + 1 plate |
| board, sheet, status | main/plate; sheet name; `stable` or `provisional` (stub) |
| manufacturer, mpn, package | the maker's package name |
| footprint, side, mount, pins | lib:name; top/bottom; SMT/THT/THR/manual/mech; **joints per part** |
| value, ratings, design_stress, derating | the rating vs what the part sees (V, I, P, T, tolerance), cited |
| dnp, variant, alternates | approved alternates only (verified same footprint), not silent substitutes |
| datasheet, ds_rev_access | URL; revision and access date |
| lcsc, lcsc_maker_ok | LCSC code; does the LCSC maker equal the named maker (quality rule, evidence README) |
| jlc_class, jlc_stock, jlc_fetched | §7 |
| auth_stock, auth_src | best authorised-distributor stock (Octopart/findchips scrape, as before) |
| p5, p10, p100, price_src, price_fetched | USD per unit at 5/10/100 **sets** (qty × sets) |
| hand_class, height_mm, purchase_path, notes | §8.3; the maximum height; maker or authorised path (Stefan's rule) |

---

## 7. JLC classification method

- **Tool.** `jlc_fetch.py` is extended: same read-only public search
  endpoint, no account and no cart calls, run on builder.mi in Docker.
  It also keeps the raw `componentLibraryType` and any "preferred" flag,
  the maker, stock and the full price ladder. Output goes to
  `evidence/jlc-<date>.json`.
- **Classes**, from an exact-MPN match whose maker equals the named maker:
  - `basic` (library `base`);
  - `preferred-ext` (extended with a preferred flag). No fee waiver is
    credited unless JLC's fee page says so; today it doesn't;
  - `extended`;
  - `not-stocked`: no maker-matched row, or stock < qty × sets + an
    attrition allowance [E];
  - `hand-only`: the brief's list plus §8.3.
- A **second-source maker row** (TECH PUBLIC and similar) never counts.
- **Fetch date** in Pacific time, recorded per file.

---

## 8. Assembly cost comparison

### 8.1 Published JLC PCBA fees (snapshot)

Source: <https://jlcpcb.com/help/article/pcb-assembly-price>, page
"last updated Oct 22, 2026", fetched **2026-12-14 15:55 PT**. It will be
saved as `evidence/jlc-pcba-fees-2026-12-14.json` with the raw table.
Capabilities: <https://jlcpcb.com/capabilities/pcb-assembly-capabilities>,
same fetch. [S]

| Item | Economic | Standard |
|---|---|---|
| Sides | **single side only** | single or double |
| Setup | $8.18 | $25.56 single / **$51.12 double** |
| Stencil | $1.53 | $8.21 single / **$16.42 double** |
| SMT joints | $0.0016 | $0.0016 (≤ 50 k) |
| Manual (THT) joints | $0.0164 (≤ 10 k) | $0.0164 |
| "Pre-reflow soldering" | $0.016/joint | $0.016/joint (meaning unclear; confirm before use) |
| Hand-soldering labour | $3.58/order | $3.58/order |
| Feeder loading | **$3.07 per extended part** (basic free) | **$1.53 per unique part, basic or extended** |
| X-ray (BGA/QFN/leadless) | $1.64/pc for 1–10 pcs (higher tiers captured in the evidence JSON) | same |
| Fixture | — | 1–29 pcs: $16.42 |
| Handling, minimum | — | difference ≥ $14.93 vs Economic |
| Single-board surcharge | — | $0.48/board minimum |
| Confirm placement | $0.45 | $0.45 |
| Packing | free | $0.50 + $0.00003 × cm² |
| Size limits | single PCB ≥ 10 × 10, 2–50 pcs, 2/4/6 layers, 0.8–1.6 mm, standard stackup, min pitch 0.4 mm, BGA ≥ 0.5 mm | single PCB ≥ **70 × 70**, panel needed below that |

Consequences:
- The main board (P40, 103.6 × 91.6 mm) fits either service.
- The plate board (52 × 30 mm) is below Standard's minimum. It has only
  J1, so it is hand-soldered in every case: 7 THT joints.
- A double-sided JLC build must be **Standard**.

### 8.2 Method

`hardware/bom/tools/assembly_cost.py` (stdlib) takes:
- `bom-g2b.csv` plus `bom-g2b-stub.csv` (joints, side, mount, class,
  hand class and prices);
- the fee JSON.

For each case at **5 and 10 sets** it reports:
- every fee line separately: setup, stencil, feeder loading, SMT joints,
  manual joints, hand labour, X-ray count × $, fixture, handling,
  surcharge, packing;
- parts cost: LCSC at JLC vs authorised distributor;
- PCB fabrication, common to all cases, from JLC's public price page or
  an anonymous instant-quote read with no account, cart or order. If
  that can't be done read-only, it is marked [E] for Stefan to read;
- Stefan's side: stencil (if bought), consumables [E] and **labour hours
  by part class** [E].

Labour is reported in hours, not dollars, unless Stefan gives a rate.
Output: `docs/g2b-assembly-cost.md` and a CSV.

### 8.3 Cases

- **(a) JLC assembles everything it can, both sides.**
  - Standard double-sided, including THT through manual joints where JLC
    stocks the part.
  - Hand-only:
    - the LIC can (lithium-class cell, lead forming and RTV staking);
    - BT1 staking;
    - U.FL coax and the flex antenna;
    - the WAGO J1 on the plate;
    - Mill-Max pins if not stocked (consign or hand).
- **(b) JLC does part of it; Stefan finishes.** Two variants are costed:
  - **(b1)** Economic, single side: the side that carries the fine-pitch
    and leadless parts (fixed at placement; the A121 front/tab side is
    likely). Stefan hand-solders the other side.
  - **(b2)** Standard, double-sided, with **only the fine-pitch and
    leadless parts** on both sides. Stefan does every leaded part.
- **(c) Bare boards plus a stencil.** Stefan buys every part from
  authorised distributors and assembles everything.

Each case also flags parts that are **realistically unsuitable for hand
assembly** (tentative; confirmed from the footprints):

| Class | Parts | Note |
|---|---|---|
| Not hand (reflow + X-ray) | A121 fcCSP (U110); CSD83325L (stub B, package [verify]) | the A121 in (c) needs a stencil, a hot plate or oven and no X-ray: **high risk** |
| Leadless with a thermal pad (reflow or hot air only) | STM32L431 UFQFPN48, TPS61094 WSON-12, TPS3430 VSON-10, TPS389001 WSON-6, CSD19538Q3A ×8, OPT3001 USON-6, SHT45 DFN 1.5 mm, BQ25173/TPS61021A/TPS63802 (stubs) | feasible for a skilled person with a stencil, hot air and a microscope; the second side is the issue |
| Module | S31-WROOM-1U (castellated + ground pad) | hot air or hot plate |
| 0402 passives (≈ 150) | — | possible by hand, slow; counted in hours |

- **Purchase-path conflict.** Stefan's rule is maker or authorised
  distributor only (evidence README). In (a) and (b), JLC normally
  supplies LCSC stock. Either that is accepted for prototypes, or JLC
  global sourcing or consignment is used. Those fees aren't on the page
  above and will be captured with sources. **Question for Stefan (Q6).**

---

## 9. Phase 2: board, stackup and placement

### 9.1 Outline

- **Correction to the scope note.** The lead's note gives the main board
  as 94.6 × 82.6 mm. That is the **superseded P35** outline. Contract §2
  says "**P40 is the only layout target**":
  - 103.6 × 91.6 mm, x ±51.8, y −39.8 … +51.8;
  - tabs B2 (x ±6 to y −50.3), B3 (x −36 … −28 to y −48.3) and B17
    (x +25 … +37 to y −50.3), with isolation slots beside the B2 neck.

  **I'll draw P40 unless the lead rules otherwise (Q0).** The plate board
  is 52 × 30 mm.
- **Coordinates.**
  - Contract (x, y) is the front view with origin at the plate centre.
  - KiCad: X = x + 51.8 + 100 and Y = −y + 51.8 + 100, a fixed offset.
  - The aux and grid origin is at the fabrication datum (lower-left,
    X_fab = x + 51.8, Y_fab = y + 39.8).
  - One script, `outline.py`, generates Edge.Cuts, holes, the slot and
    the keepouts from a single table copied from contract §2/§7, so
    mechanical changes are a one-line edit.
  - The board STEP goes to hw-mechanical to check against `P40_*.step`
    (mech/cr3-radar @ e9716f2).

### 9.2 Holes, slot and keepouts (rule areas)

All of these are from the contract unless marked.

- **Holes (F2):** M2.5 Ø 2.7 at (±44.3, +36.0) and (±44.3, −35.0), with
  a Ø 8 keepout on both faces.
  - Holes are NPTH and isolated. Top-left (−44.3, +36.0) has no copper.
  - The fallback boss (+24, −35) is reserved as a keepout. This is the
    conservative choice, because O17 and the Eaton questions are not
    blocking.
- **Store slot (F7):**
  - Edge.Cuts cutout 19.5 mm wide, x +28.25 … +47.75, y −31 … +15.
  - Rule-area keepouts reserve the #9 changes as a superset:
    - slot end to −32.4 (store-upsize §8.2);
    - E-M2 zones (a) x 47.75–51.8, y −32.4 … −20 and (b) x 24.0–28.25,
      y −32.4 … −22: no footprints and no outer copper (store §8.3,
      L-A open);
    - the V-0 zone note.
- **Antenna (F9):** no copper on any layer at x < −35.4 over y 0 … +45,
  extended to the top edge.
- **Coax zone (F10):** x −35.4 … −21, y +34 … +51.5, back parts ≤ 5 mm.
- **Terminal shadow:** x ±26, y +1 … +31, back, no parts.
- **Wire bay:** x ±18, y −19 … +1, ≤ 1.5 mm.
- **Front under the panel:**
  - ≤ 3.85 mm;
  - nothing in x ±13, y +42 … +48;
  - panel outline 77.86 × 81.84 at (0, +3.38) on a user layer.
- **BT1 (F6):** x −50 … −20, y −20 … −7.5, back. No heat source in
  x −51.8 … −10, y −30 … +2.5 on either face.
- **Heights.** Back ≤ 13.5 mm, and ≤ 10.5 mm within Ø 9 of (0, ±41.65)
  and (±41.5, −37). The B17 tab back is ≤ 0.6 mm.
- **R_S + TCO1 envelope (F11):** x +7.5 … +28.5, y +33.0 … +48.0, with
  ≥ 3 mm air.
- **Main bridge:** x +32 … +40 (hard limit), y +38 … +48.
- **F1 (F12):** x −33.5 … −26.5, y +4 … +30.
- **C_bulk:** body y +20 … +30. The EDLC-pad rule is superseded by the
  LIC, so its keepout stays as a reservation.
- **A121:** solid ground on every layer under and around it; the ABS-P
  coverage rectangle goes on a user layer.

### 9.3 Placement

**Stable blocks are placed at the contract positions:**
- S31 on the back top band (x −20 … +0.5, y +33.8 … +51.8), U.FL at
  about (−17.6, +49.3) facing −x;
- J3/J4 at about (0, +23 ± 3), front;
- LMR38020 + L1 at the front, x +13 … +28, y +35 … +43;
- R_S/TCO1 and the main bridge at the back top band;
- the crowbar power parts at the front, x −12 … +9, y +32 … +41,
  ≤ 3.85 mm;
- TPSI3050 ×4 on the back;
- BT1 at the back lower left;
- J2 in zone B9 (x ±14, y +22 … +30) at a 2.54 mm pitch, +1.5 mm beside
  R and C, in the §4 order (mirrored);
- the B2/B3/B17 tab parts at their stated centres. The A121 centre is
  (+31, −45.1 ± 0.1), rotated 180°.

**Stub blocks get reserved rule areas** (courtyard-only placeholders)
sized from their parts lists:
- stub A and the TPS61094/TPS61169 group: front under the panel;
- stub B: protection block at the slot's +y lead end, about
  y +14 … +17 (store §8.2);
- stub C: inside the crowbar group rectangle.

Stable parts can't take that space.

**Heat-source rule (F8):** every heat source sits at y ≥ −21.05 and
(x ≤ +9 or y ≥ +34), outside the F6 zone, and ≥ 25 mm from the SHT45.
These parts are tagged `Heat=1`: S31, LMR38020 + L1, TPSI3050 ×4, R_S,
TPS61169, TPS61094, the radar island, plus BQ25173 and Q90 in the
reserved areas.

### 9.4 Contract-zone check (CI)

`zone_check.py` parses the `.kicad_pcb` (stdlib s-expression reader) and
fails CI on any of these:
- a courtyard intersecting a forbidden zone on its face;
- Height_mm above the zone limit for the footprint's courtyard area;
- a heat source outside F8, or < 25 mm from the SHT45;
- any copper in the F9 area;
- J2 pitch or order wrong;
- a tab part outside its tab.

The zones come from the same table as `outline.py`. This is a rule
check against our own transcription of the contract. It does not replace
the CAD fit check with mechanical's STEP.

### 9.5 Stackup proposal

- **Main board:** 4-layer, 1.6 mm, JLC's **standard** stackup (JLC04161H-7628
  class [verify the current name]). Economic PCBA accepts only standard
  stackups.
  - L1: signal + parts (front);
  - L2: **solid GND**, unbroken under the A121 and the S31;
  - L3: power pours (VBUCK, V_SYS, V_BR) + GND fill + slow signals;
  - L4: signal + parts (back).
- Copper is 1 oz outer and 0.5 oz inner.
- Finish is **ENIG**, needed for CSP/QFN flatness and matching the
  plate's ENIG contact pads (§4). Check that Economic allows ENIG.
- There are no controlled-impedance nets: the RF is inside the module
  and the A121, and USB is on test pads only. The RGB bus runs at
  25 MHz, so the trace lengths are short compared with its wavelength.
- **Plate board:** 2-layer, 1.6 mm, ENIG.
- Field-side spacing for 33 VAC peaks (≈ 47 V) uses JLC's minimums plus
  the TPSI3050 creepage from its datasheet. No mains voltages are
  present (low-voltage scope).

---

## 10. Risks and open questions

**For the lead:**
- **Q0, outline:** P40 (contract) or P35 (lead note)? I'll use P40
  unless told otherwise.
- **Q1, GPIO budget:** parts §14.7 has 0 spare GPIO. Stub B needs about
  4 control lines (DISCH, FW_CHG_OK, /CE, PREBOOST_EN) and stub C needs
  1–2 (H-RS-ST). Something has to give: an I²C expander for non-safety
  lines, more 165 bits, or a re-allocation. This belongs to the #9 and
  H-RS owners; for now the stubs carry "GPIO TBD".
- **Q2, ADC CH11:** #9 V14 takes CH11 for CELL−_S, and FW-NTC needs a
  channel too. Contract §11a reserves CH11 and CH15 for v2 and requires
  "≥ 2 truly spare", which would fail.
- **Q3, 165 byte 1 bit 5:** it is claimed by RECOVERY_BTN (H-PFBIO) and
  by U_P FLT (#9 V15). U123 (stub A) has spare bits, which may resolve it.
- **Q4, stub C:** accept the R_S protection domain as a third stub?
- **Q5, KiCad version:** is 10.0.9 (pulled and smoke-tested
  2026-12-14) acceptable as the pin?

**For Stefan:**
- **Q6, sourcing for JLC assembly:** LCSC stock vs his
  authorised-distributor rule; JLC global sourcing or consignment.
- **Q7, hand assembly:** his tools (hot plate or reflow, hot air,
  microscope) and whether to price his labour.
- **Q8, collaborators:** KiCad 10 files open only in KiCad ≥ 10. What
  version does he use on his desktop?

**Risks:**
- **builder.mi disk:** 3.8 GB free (96 %) after pulling the 3.53 GB image.
  Other teams' jobs could fail. I won't delete anything that isn't an
  `elec-sch-*` container; cleanup is for Stefan or the lead.
- **Preliminary S31 datasheet (v0.5):** a land-pattern change would hit
  rev A. Its JLC stock is likely nil (consign).
- **Drawings not retrieved:** WAGO, Mill-Max length code, Eaton HSH1840,
  Taoglas. Molex pin-1/contact side is [U]. Conservative footprints are
  flagged [U] until checked.
- **Unresolved MPNs:** R90, C91, TCO1, L1 and the MISC passives. They get
  placeholder footprints marked [U]; no MPN is invented.
- **Stub ports:** these will change at the freeze. Port-level ERC makes
  any rename visible.
- **Placement churn:** if stub areas are mis-sized, the stable placement
  moves after the freeze.
- **JLC fee page ambiguity:** the "pre-reflow soldering" line, and no
  preferred-extended waiver is published.
- **Price scrapes:** distributor sites may rate-limit, so coverage may be
  partial. Gaps are marked, not filled.

**Simulations:** none in this task. The stable blocks were sized by the
Gate 2a models. The SPICE items EL-1 and EL-2 belong to #9. ERC and DRC
are rule checks, not proof of ratings or safety.

---

## 11. Effort estimate (agent sessions; one session ≈ 2–3 h)

| Work | Sessions |
|---|---|
| Library: about 60 symbols, about 55 footprints (about 20 drawn from maker drawings), 3D, lib_check | 3–4 |
| Stable schematic: 15 sheets, about 350 parts, TP symbols | 4–5 |
| Stubs (3) + port ERC | 0.5 |
| CI workflow, ERC gate, exports, pin tables | 1 |
| BOM build, JLC + price fetch, classification | 1–1.5 |
| Assembly-cost model and report | 1 |
| **Phase 1 subtotal** | **≈ 10–13** |
| Phase 2: outline/keepout generator, stackup, placement of stable blocks, zone_check, DRC gate, renders/STEP | 4–6 |
| Review fixes (2 rounds est.) | 2–3 |
| **Total** | **≈ 16–22** |

**Order of work:**
1. CI skeleton and library tooling;
2. MCU, display, radar and sensor sheets, then the power-side sheets;
3. stubs;
4. BOM, JLC classification and the cost comparison. The cost report is
   delivered with phase 1, because Stefan is waiting for it.
