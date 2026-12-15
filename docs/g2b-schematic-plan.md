# Gate 2b plan: KiCad schematic, BOM, assembly cost and placement (issue #10)

Status: **plan_review, rev 10.** Plan only; no KiCad sources exist yet.
Author: hw-electronics (claude-opus-5.5). Rev 1 was 8e9d027; rev 2 was
a917863; rev 3 was 85b1bf2; rev 4 was 89d8f39; rev 5 was 69e7941; rev 6
was c6e9ba5; rev 7 was b3252de; rev 8 was f9f8acb; rev 9 was e130079; rev
10 was written on 2026-12-14 from 17:26 Pacific.
Reviewer: hw-reviewer (gpt-6.2-sol).
- Rev 2 answered review 7718166794 (F1–F9) and applied lead rulings
  7718111759 (Q0–Q8).
- **Rev 3** answers review **7718502659** (R3-1 … R3-8, numbered R3-n here
  to keep them apart from rev 2's F-numbers). It also applies the lead's
  rev-3 rulings (§0) and the #9 L-I ruling 7718278074.
- **Rev 4** answers review **7718790124** (R4-1 … R4-7) and the lead's rev-4
  rulings (§0).
- **Rev 5** answers review **7719038164** (R5-1 … R5-7) under the lead's
  scope ruling **7719049805**. Blocks owned elsewhere get boundary
  requirements, not circuits.
- **Rev 6** answers review **7719255669** (R6-1 … R6-5): per-consumer
  safe states and consumer-level deadlines, the R_S acceptance terms,
  BOARD_ID probe levels from SCPS194F limits (passive probe-high), a
  bounded runtime ID revocation, and the PFB_OK evidence split.
- **Rev 7** answers review **7719534226** (R7-1 … R7-3) under the lead's
  rev-7 rulings: BT1 is outside the store permits; a boot timeline that
  separates the non-actuating ARM proof from operational admission; and
  runtime escalation observed by the contract's terminal sense, with one
  deadline from the detection instant.
- **Rev 8** answers review **7719674614** (R8-1 … R8-3) under the lead's
  rev-8 rulings: a persistent escalation marker and a pre-ARM terminal
  check, so no boot can re-power the drivers onto a fault the escalation
  cut; separate deadlines for classification, escalation, the physical
  cutoff and post-reboot confirmation; and the settled rulings recorded.
- **Rev 9** answers review **7719789310** (R9-1 … R9-3) under the lead's
  rev-9 rulings: the marker fails closed (bounded write, unreadable =
  SET), one terminal-sense decision table for boot and runtime, and
  qualified watchdog phase for the no-arm safe modes. All of it is
  **firmware behaviour**, stated as requirements, tests and firmware holds
  (FW-H1 … FW-H3), not as designs.
- **Rev 10** answers review **7719888457** (R10-1, R10-2): a fresh,
  single-use watchdog witness (a WDO the board itself provoked, consumed
  on read) that works on cold entry, and a stuck-EN diagnosis scored only
  when the fixture produces the contract's pre-close probe signature.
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
| **Rev 4, R4-4 … R4-7** | Adopt as stated. BOARD_ID: resistor-divider code with valid-window bands where open/short fall outside every band; unknown ID keeps HVAC and the store permits off (lead). **Challenged once**; the lead accepted the digital scheme with CH15 unused | §4.5, §6, §9, §10.6, §11 |
| **Rev 5, R5-1 … R5-3** store permits | Lead scope ruling: the permits become **stub B boundary requirements** owned by #9 (round 7). The U151/U153/U154 circuit is removed and kept only as an "example candidate, owner #9", with its known gaps listed | §3.2.1 (BR-P1…BR-P9), §3.2.2, §4.6 |
| **Rev 5, R5-4** RS_ST_INJECT | Becomes **stub C boundary requirements** owned by R_S (RS-1…RS-7). The BLK_ACT claim is withdrawn. INJECT moves to candidate P0.7; if R_S can't meet the requirements from the expander, a native pin needs a lead ruling | §3.3, §4.2, §4.6 |
| **Rev 5, R5-5** BOARD_ID | Lead fault scope: single open, single rail short, adjacent-strap short. Asymmetric straps (1 kΩ up, 10 kΩ down), 100 kΩ probe and far-end probe read-back; single-fault table with margins; runtime requalification failure revokes HVAC and the store commands. CH15 fallback dropped. Own-rail and equal-value shorts are classified "no effect"; **settled by the lead (review 7719255669)** | §4.5, §4.2 |
| **Rev 5, R5-6** PFB_OK | Corner budget; the pin pull-down changes 22 kΩ → **39 kΩ** so U101's 100 µA V_OH row applies. Worst-case margins: high +0.594 V, low +0.670 V, unpowered +0.184 V. VDDPST_SD = 3.3 V is required before PFB_OK is used | §4.1, §4.6 |
| **Rev 5, R5-7** checker | Owner- and revision-tagged `expected_sources` with an explicit declared → observed transition; N7 and N7b; (c′) for (b2) recorded as settled | §6.3, §9.2 |
| **Rev 6, R6-1** consumer off-state | BR-P6 had the wrong off polarity: /CE and CHG_INH are safe **high**. Per-consumer table with safe state, polarity, datasheet threshold, internal pull/leakage and response, under each rail state. BR-P1/P3/P5 are scored at the physical consumer state. BR-P7/P9 deadlines are stated at the consumer. A restart needs a fresh qualification. #9 owns the constituent bounds; firmware owns the withdrawal timing (reviewer; adopted by the lead) | §3.2.1 |
| **Rev 6, R6-2** R_S acceptance | Contract H-RS-ST terms carried as **RS-8…RS-12**: power-on self-test, no firing into the line, single-failure coverage within the justified period (≤ 24 h), an owner-justified numeric maximum blocked interval, and an acceptance matrix. P0.7 is PW pin 11, between P0.6 and GND (SCPS194F Fig. 5-1); a pin bridge is a possible stuck request, not a credited low. P0.7 stays provisional (adopted) | §3.3, §4.2, §4.6 |
| **Rev 6, R6-3** BOARD_ID levels | SCPS194F §6.5 gives V_OH/V_OL only at V_CCP = 3 V and 4.5 V, so a probe V_OH at 3.60 V can't be credited. **Fallback with margin:** probe high is now passive (1.00 kΩ pull-up, driver hi-Z; RB pull-down 10 kΩ), so no V_OH is used. Probe low still uses V_OL; with no 3.1–3.6 V row that is a **design-selection hold** (declared limit test). Unit labels fixed (× V_CCP). The fixture scores both read levels and RB. No-effect ruling recorded as settled; CH15 unused (adopted) | §4.5, §4.2, §4.6 |
| **Rev 6, R6-4** runtime ID loss | Withholding ARM_SET does not clear a latched ARM. Bounded revocation through REQ_* low (EN = REQ ∧ … ∧ ARM, so the outputs open with ARM still latched; the HU13/HU14 path) ≤ 50.1 ms; escalation to a real ARM clear by withholding WDI (WDO ≤ t_WDU max 1.84 s → OK_ALL low → ARM CLR̅) ≤ 1.95 s. Re-grant only after a fresh ID and admission. Live-fault test with outputs, store commands and an RS self-test active (adopted) | §4.5, §4.6 |
| **Rev 6, R6-5** PFB_OK evidence | 39 kΩ arithmetic confirmed by the reviewer; no resistor change. U101 Schmitt limits provisional on the SCES351Y rows (no AND3 substitution, no interpolation). GPIO24 / VDDPST_SD rail and reset behaviour provisional. §4.6 split into pre-freeze evidence and post-build Gate 3 captures (adopted) | §4.1, §4.6 |
| **Rev 7, R7-1** BT1 | **Lead:** BT1 is the heating-priority supply and is **not gated by the store permits**. It may charge whenever its own charger and protection allow, including with an invalid ID or a bus loss. Its inhibit input defaults to charge-allowed in hardware and is asserted only by BT1's own protection and thermal conditions. BR-P6 covers the store path only; the BT1-first wording is coordinated with #9 round 6b | §3.2.1, §3.2.2, §4.5, §4.6, §12 |
| **Rev 7, R7-2** boot sequencing | **Lead:** the non-actuating ARM proof keeps its 1.20 s deadline and runs first; the ID check and the R_S power-on self-test follow it, before the first operational ARM_SET. A persistent invalid ID enters safe mode (REQs low, ARM never set, store commands off, UI fault, watchdog fed normally, no reset loop). Timeline given | §3.3 RS-8, §4.5, §4.6 |
| **Rev 7, R7-3** runtime escalation | **Lead:** use the contract's per-channel output sense as the observable (it exists: terminal sense TS_W1/Y1/G/RHSW, power-arch §5.7), and the existing physical cut (ARM clear → V_DRV off). One deadline from the detection instant. No direct EN read-back exists; recorded as a gap for #8 / the contract owner, with no new hardware here | §4.5, §4.6, §12 |
| **Rev 8, R8-1** escalation undone by the next boot | **Lead:** the escalation commits a persistent **ESC marker** (NVS) before it stops the kicks. Every boot reads the marker and **terminal sense before any ARM_SET** (the proof's included). Marker set, or a terminal energised without a request (internal or unresolved by the contract's classes) → **SM_LATCH**: proof skipped, ARM never set, UI fault. Only a deliberate service action clears it, never a reboot. The §5.6 reset distinctions are carried (MCU-only reset ≠ WDO/POR; a flag without its fresh witness is not a pass). A test holds the fault through the reboot and monitors the terminal continuously. Residuals recorded against the contract, not plan blockers: a master that cannot isolate a downstream-shorted load, and a latent double stuck-EN that is invisible with V_DRV off | §4.5, §4.6, §12 |
| **Rev 8, R8-2** deadlines | **Lead:** four separate deadlines at 50 Hz, using the contract's acquisition allowance: healthy classification **≤ t0 + 0.35 s**; escalation (marker committed, kicks stopped) **≤ t0 + 0.45 s**; physical cutoff measured by a fixture **≤ t0 + 2.30 s**; post-reboot TS confirmation **≤ t0 + 3.1 s**. Physical OFF, ARM/V_DRV status and onboard TS reporting are kept apart | §4.5 |
| **Rev 8, R8-3** rulings recorded | B-I1 and the BT1 reset inhibit are **withdrawn**. Only the DISCH OR may survive, and only if #9 round 7 shows a line-budget need. The store-side BT1-first rule stays. 5d is a recorded contract gap, not an open decision. SM_RS: store commands **stay off** | §3.2.1, §3.2.2, §4.5, §4.6, §12 |
| **Rev 9, R9-1** marker storage failure | **Lead:** fail closed. **ESC-1…ESC-6:** the SET write has a hard timeout (0.10 s from the decision); on success, error or timeout the kicks stop anyway. At boot, arming is allowed only on a **positively verified CLEAR** (every copy readable, integrity-checked, CLEAR, and no open intent record). Unreadable, corrupt, missing or mixed reads count as **SET**. An **intent record** written at ID_FAULT entry covers a reset before the SET is readable. Redundant copies with a CRC are required (cheap). Fault-injection tests are listed | §4.5, §4.6 FW-H1 |
| **Rev 9, R9-2** one decision table | **Lead:** a single table (TS-1…TS-5) for the pre-ARM gate and runtime. Proven outside power does not latch at runtime either. A valid all-OFF verdict after the master opens (masked EN) means **no WDO**; the test accepts that path and the contract pre-close probe catches the stuck switch at re-admission. Invalid evidence fails closed: escalate; D3 is fixture-scored independently; D4 is scored only once evidence is valid, and invalid evidence after the reboot stays latched | §4.5, §4.6 FW-H2 |
| **Rev 9, R9-3** safe-mode watchdog phase | **Lead:** kicks without a proof are allowed in SM_LATCH and SM_WAIT **only on a phase-qualified boot** (WDT_RST read 1 after a witnessed clear on the previous qualified boot). Every other boot (cold power-up, MCU-only reset with ARM 0 or 1) withholds kicks for one WDO first. Tests cover no-evidence boot and MCU-only reset with ARM 0 and 1. The 5e exception is extended and listed for the contract | §4.5, §4.6 FW-H3, §12 5e |
| **Rev 10, R10-1** fresh, single-use witness | **Lead:** WD-1…WD-6 rewritten. The witness is a **WDO the board provoked itself**: a witnessed WDT_RST clear (read 0), then a CRC-checked **WD token** written to storage, then kicks withheld. Only a WDO can set WDT_RST after the clear, so on the next boot **token ∧ WDT_RST = 1** is fresh. It is **consumed on read**: token erased, then WDT_RST cleared and witnessed 0, all before the first kick. Cold entry has no token (and POR clears WDT_RST), so it provokes one WDO; an MCU-only reset after consumption also finds no token and provokes one. A reset between the read and the consumption is bounded by **WD-5**: in the no-proof modes no kick is ever issued unless ARM = 0 and V_DRV_PG = 0 are read just before it. WD-6 (no witness possible) obeys the same rule. Mechanism and HIL stay pre-freeze holds (FW-H3) | §4.5 WD table, tests; §4.6 FW-H3; §12 5e |
| **Rev 10, R10-2** stuck-EN diagnosis | TS-1 / case 3a: the no-WDO path stands. `F_STUCK_ON_UNKNOWN` is scored **only when the fixture produces the contract signature** (a shorted switch into a real load pulling TS_RHSW to CONFIRMED_OFF with Q_M open). Into an open terminal the probe stays in the PROBE band (contract "Limit") and no diagnosis is required. Re-admission stays subject to every contract pre-close and in-service check | §4.5 TS-1, fault table, case 3a; §4.6 FW-H2 |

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
| 9 | `pf_backup` | U97–U99, U101 → 1 kΩ → **PFB_OK on GPIO24**, 39 kΩ pull-down at the pin (rev 5; was 22 kΩ) (H-PFBIO; §4.1), D20/D21, passives | stable | §11; parts §19.3, §20.9 |
| 10 | `status_chain` | the two stable 74HC165 (byte 0, byte 1), U27 MISO buffer; SER of the tail register comes from stub A U123 | stable; **bit 5 = UP_FLT̅** [R] | §12 |
| 11 | `mcu` | S31-WROOM-1U-N16R16V, straps, CHIP_PU, TC2030, USB pads, I²C pulls; **U150 TCA6416A expander (convenience, gated stimuli, slow inputs) + U152 1G08 reset gate + BOARD_ID straps/probe**; native **CHG_CMD/DISCH_CMD** pins and pulls offered to stub B; **no permit circuit** (owned by #9, §3.2.1) [R] | stable + additions | §5; parts §14.7 |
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
  placeholder. The hidden sources are **owner- and revision-tagged
  declarations** in `ports.yaml` (`expected_sources`). The checker
  verifies the full expected set and the stub revision, not drivers it can't
  see. Drawing a stub moves its entries from declared to observed (§6.3).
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

#### 3.2.1 Permit structure (store §4.6; rev 5 boundary requirements per lead ruling 7719049805)

**Round 6 structure** [S 89330b7]:
- **Charge** requires all of:
  - V_BR up;
  - TPS61023 EN = firmware permit ∧ ¬DISCH;
  - BQ25173 /CE low;
  - IC CO on;
  - Q_OV off (NTC_OK ∧ FW_CHG_OK).
- **Discharge** requires IC DO on and U_P TPS22950 ON = DISCH.
- **BT1 interlock (round 6):** CHG_INH = FW_CHG_INH ∨ DISCH (SN74LVC1G32).
  Under the rev-7 BT1 ruling this is a **#9 reconcile item** (§3.2.1, "BT1").

**Rev 5: the permits are a boundary requirement, owned by #9** (lead scope
ruling 7719049805). This plan states the properties the stub B permit
block must have. The circuit is designed and reviewed in **#9 round 7**
and drawn into stub B at the v0.9 apply. What this task owns is the native
side: two command pins, their pulls, the WDO port and the BOARD_ID gate.

**Native command pins (this task):**
- **CHG_CMD** on GPIO55 (MTCK) and **DISCH_CMD** on GPIO54 (MTDO), each
  with a 100 kΩ pull-down at the pin. Per the lead's rev-4 ruling, the
  command is **dynamic**: firmware toggles it only while it wants that
  direction. #9 defines the waveform (minimum and maximum period, duty)
  that its circuit accepts.
- **WDO** from U5 (TPS3430) and **V_SYS / GND** are offered to stub B as
  ports.
- Firmware rules owned on this side [R firmware]:
  - toggle by direct GPIO writes from the control task, never with
    LEDC/RMT/MCPWM (they run on when the CPU hangs);
  - start only after the post-reset checks: reset reason, fresh ADC/165
    data and a qualified BOARD_ID (§4.5);
  - stop when any charge-decision input is older than its expiry. The
    expiry values are set by #9 and must be shorter than the fail-off
    bound below.

**Boundary requirements on the stub B permit block** (owner **#9**; each is
an acceptance item for #9 round 7):

| # | Requirement | Evidence #9 must give |
|---|---|---|
| **BR-P1 Fail-off** | Each permit turns off within **T_OFF ≤ 100 ms** of the last valid command activity, at **every consumer**, when the command is stuck high, stuck low, stale or missing. | Guaranteed **minimum and maximum** timing at the chosen parts, with datasheet limits, not typical curves. Include effective C under DC bias, K spread, leakage, temperature and the brownout supply range, plus consumer turn-off times. If ≤ 100 ms can't be guaranteed, state the bound that can be, and the lead rules. |
| **BR-P2 Command qualification** | The longest permitted firmware gap (and its jitter) is **shorter than the guaranteed minimum hold time**, with margin. A single spurious edge grants at most T_OFF. | Gap and jitter limits stated as numbers. These become firmware requirements. |
| **BR-P3 Dominant inhibit** | Both permits are held off through power-up, power-down, brownout, split supply (V_SYS up / V_BR down and the reverse), **WDO low**, **WDO undefined** (TPS3430 below V_POR) and every reset or download path: CHIP_PU, SW, panic, RTC WDT, ROM, UART and USB download. | A state table covering each case, with the bound. **No grant when clear is released** while the command is already high: SCES586E Table 7-1 allows a '123 trigger on CLR̅ rising with B high, so a '123 candidate must design this out. |
| **BR-P4 Fresh re-arm** | After any BR-P3 event, a timeout or a conflict, a permit returns only after a **new qualified request** that starts after the event has cleared. No old or surviving request can resume. | Sequence and timing per case. |
| **BR-P5 Interlock** | Charge and discharge are never granted together. If both are requested, **both are off**. **Break-before-make** holds at the consumers: the gap is at least the slowest consumer turn-off plus the worst-case skew. When one request times out and the other is still live, the live one is **not** granted (no 11 → 01/10 auto-grant) without a fresh request. | An acceptance matrix covering simultaneous edges, skewed edges, conflict release, WDO during a grant, and partial power. The inversion and gating are drawn explicitly. A '123 has only one Q output (SCES586E §4). |
| **BR-P6 Consumer safe state** (rev 6; **store path only**, rev 7) | Every **store-path** consumer reaches its **physical safe state** (table below) whenever its permit is off. **Polarity is per consumer:** BQ25173 /CE is safe **high**; TPS61023 EN, TPS22950 ON and FW_CHG_OK are safe **low**. **BT1 is not a store-permit consumer** (lead, rev 7; see "BT1" below). Each off level is guaranteed past that consumer's datasheet threshold, including driver I_off, internal pulls and leakage, in every rail state listed under the table. (Example of the trap: ±10 µA I_off into 100 kΩ is 1.0 V.) | The completed table: driver and pull values, worst-case off level against the threshold, consumer response time, every rail state. |
| **BR-P7 No I²C dependence** | No permit depends on I²C. If **I²C is stalled for > 5 s** [E] while SPI and WDI continue, firmware **withdraws both commands**. **Deadline at the consumer:** 5 s stall + t_detect (≤ one I²C-task period, 100 ms [E]) + t_withdraw (≤ one control-task tick, 50 ms [E]) + T_OFF (which includes t_consumer, below) = **≤ 5.15 s + T_OFF**. HVAC safe mode follows at 60 s (§4.2). | #9 confirms that 5 s is acceptable for the store and supplies T_OFF; firmware owns t_detect and t_withdraw [R firmware]. |
| **BR-P8 Debug and mux exclusion** | No JTAG, ROM, download or peripheral-mux function can produce command activity on GPIO54/55. | **Freeze test** (§4.6): (a) TRM/datasheet evidence that the pad JTAG mux is off with the chosen eFuses, in every boot mode; (b) the eFuse disposition (Stefan + firmware); (c) a bench capture at Gate 3 showing no toggling on 54/55 through reset, ROM, UART download, USB download and an attached JTAG session. No "the discharge permit is more benign" argument is relied on. |
| **BR-P9 Unknown identity** | With no qualified BOARD_ID both commands are withheld. When runtime requalification fails both are withdrawn. **Deadline at the consumer, from the failing read:** t_withdraw (≤ 50 ms [E]) + T_OFF. Detection latency is bounded by the requalification period (§4.5: ≤ 60 s + 60 s overdue = ≤ 120 s). | #9 supplies T_OFF; firmware owns detection and t_withdraw [R firmware]. |

**Per-consumer safe-state table (BR-P6; rev 6).** Thresholds are datasheet
limits from the current TI datasheets, read 2026-12-14. Cells marked **#9**
are owned by #9: this plan states the requirement and #9 supplies the
evidence. [U] marks a value I could not confirm as a guaranteed limit from
the extracted table.

| Consumer (round 6 role) | Physical safe state | Safe polarity | Guaranteed threshold [S] | Internal pull / leakage [S] | Off response | What #9 must show, by rail state |
|---|---|---|---|---|---|---|
| **BQ25173 /CE** (U100 NAND output) | charging disabled; IC in shutdown | **HIGH** | V_IH 1.3 V, V_IL 0.4 V (SLUSDY6 §6.5, logic input /CE; min/max column [U]) | **R_PD_CE 3.3 MΩ internal pull-down: a floating /CE enables charging** | CE-high → charge-stop time not in the extracted §6.6: **#9** to cite or bound [U] | The /CE driver must hold ≥ 1.3 V at its lowest supply. Any state where that driver is unpowered while BQ25173 IN can be powered (V_BR up / 3V3 down; 3V3 ramp) must be shown blocked by another consumer (Q_OV on, or no V_PRE). |
| **TPS61023 EN** (pre-boost) | boost off (shutdown) | **LOW** | V_EN_L min 0.35 V (typ 0.42, max 0.45); V_EN_H max 1.2 V; valid for V_IN > 1.8 V or V_OUT > 2.2 V (SLVSF14B §6.5). Below UVLO it does not switch. | internal pull not specified [U]; external pull-down sized so worst-case I_off × R ≤ 0.25 V | shutdown timing: **#9** (SLVSF14B §7.3) [U] | **A disabled boost is not a disconnect:** in shutdown V_IN still reaches V_OUT through the inductor and the rectifier body diode [verify SLVSF14B §7.4]. EN low removes the boost, not the path, so EN is **not credited as a charge block on its own**; /CE or Q_OV must be. |
| **Q_OV** through **FW_CHG_OK** (firmware leg, open-drain, wired-AND with NTC_OK) | Q_OV **on**: FET1 gate pulled to EB−, charge path blocked | FW_CHG_OK **LOW** (reset or hi-Z = blocked; store doc round 6) | Q_OV / Q_K gate network and thresholds: **#9** | pad leakage and the NTC_OK comparator output leakage into the pull: **#9** | Q_OV turn-on + FET1 gate discharge: **#9** | 3V3 lost with V_BR up → blocked (store doc round-6 state table). This is the hardware charge block that does not depend on /CE. |
| **TPS22950 ON** (U_P discharge switch) | switch off; quick output discharge on | **LOW** | V_IL max 0.35 V; V_IH min 1.0 V (SLVSFJ2B §7.3) | smart pull-down 500–650 kΩ **only while V_ON ≤ V_IL** (§7.5), so it cannot pull a leaky node down from above 0.35 V; I_ON ≤ 50 nA when high | t_OFF 15–20 µs, t_FALL ≈ 120 µs into the test load (§7.6; min/max status [U]) | External pull-down with worst-case driver I_off × R ≤ 0.25 V (0.10 V margin). V_IN < 1.8 V is outside the ROC: #9 states the off state for V_BR below 1.8 V. |

**Rail states to score for every row:** all rails up; V_SYS up / V_BR
down; V_BR up / V_SYS (3V3) down; each rail ramping through its POR or
UVLO; WDO low; WDO undefined (TPS3430 below V_POR); MCU in reset, ROM,
UART download and USB download.

**How BR-P1, BR-P3 and BR-P5 are scored (rev 6).** T_OFF, the BR-P3 state
table and the BR-P5 break-before-make gap are all measured **at the
consumer's physical safe state** from this table (store charge current
stopped, U_P output off), not at the permit-logic output. T_OFF therefore
includes the consumer response. BT1 is not scored by any BR-P item.

**Store states scored (rev 7).** Store charge and store discharge are
separate outcomes; each BR-P item names the states it scores.

| Store state | Store charge consumers | Store discharge (U_P) | Entered by | Scored by |
|---|---|---|---|---|
| **OFF** | safe | safe | power-up; any reset, ROM, UART or USB download; WDO low or undefined; split supply; no qualified BOARD_ID; I²C stall > 5 s; a stale charge-decision input; command stuck high, stuck low or missing | BR-P1 (from the last valid activity), BR-P3 (state table), BR-P4 (fresh re-arm), BR-P7 (≤ 5.15 s + T_OFF), BR-P9 (≤ 50 ms + T_OFF) |
| **CHARGE** | granted | safe | a fresh qualified CHG_CMD; BOARD_ID qualified; **BT1 READY (L-E)**; the #9 preconditions (FW_CHG_OK, FW-LOW, FW-NTC) | BR-P1 fail-off, BR-P2, BR-P5 |
| **DISCHARGE** | safe | granted | a fresh qualified DISCH_CMD; BOARD_ID qualified; the #9 preconditions (V5 rule) | BR-P1 fail-off, BR-P2, BR-P5 |
| **Both requested** | safe | safe | conflict | BR-P5 (break-before-make at the consumers; no auto-grant on release) |
| **BT1-first window (L-E)** | held: firmware does not start CHG_CMD until BT1 READY (store doc §7.3) | as commanded (the store is empty after a double-empty start, so the V5 rule keeps U_P off) | a double-empty start | a firmware sequencing rule, scored by the #9 L-E test; not a permit fault state |

**BT1 (lead ruling, rev 7).** BT1 is the heating-priority supply and is
**not gated by the store permits**.
- BT1 may charge whenever its own charger (U2 TPS61094) and its own
  protection allow, **including with an invalid BOARD_ID, an I²C stall, a
  WDO or an MCU reset**. Revocation (§4.5) and BR-P7/P9 do not touch it.
- Its independent inhibit input defaults to **charge allowed** in hardware.
  It is asserted **only by BT1's own protection and thermal conditions**.
- **Reconcile with #9 round 6b [R, #9]; settled by the lead (rev 8).**
  Round 6/6b has CHG_INH = FW_CHG_INH ∨ DISCH, with a pull-up = inhibit at
  reset (store doc §4.6), test B-I1 (no BT1 charge while DISCH is high),
  and "BT1 top-off above READY waits for the store's V5" (L-E, §7.3).
  - **Withdrawn:** B-I1, the reset inhibit (the FW_CHG_INH pull-up) and
    the top-off wait. #9 removes them in round 7.
  - **DISCH OR:** removed too, unless #9 round 7 **demonstrates a
    line-budget need** for it. Only then may it survive, as #9's
    documented exception.
  - **Kept:** L-E's store side. The store charger is held (no CHG_CMD)
    until BT1 READY.
  - **This plan draws none of it;** stub B carries the #9 round-7 result.

**Restart after a withdrawal (BR-P4, BR-P7, BR-P9).** A withdrawn command
restarts only after a **fresh qualification**: I²C recovered and
re-initialised, BOARD_ID requalified (§4.5), fresh ADC/165 data, and then a
new qualified request under BR-P4.

**Who owns what.** #9 owns the constituent bounds (thresholds, pulls,
T_OFF and consumer response). Firmware owns the detection and withdrawal
timing (t_detect, t_withdraw) [R firmware]. This plan owns the native
pins, their pulls and the deadline arithmetic.

**Example candidate, owner #9** (not adopted; shown only so the ports make
sense). Rev 4 proposed two retriggerable one-shots (SN74LVC1G123) with
CLR̅ = WDO and a 2G08 interlock. Review 7719038164 found that this
candidate does not yet meet BR-P1, BR-P3, BR-P5 or BR-P6 as drawn:
- its timing isn't guaranteed;
- a grant is possible when clear is released;
- it has no complementary Q;
- there is a 100 kΩ I_off level and an auto-grant on 11 → 01.

**#9 may fix it or replace it.** This plan draws no permit circuit.
**None of this is claimed safe.** The #9 electrical implementation (ranges,
BST2, READY handoff and re-entry; 7718373889) stays an **owned stub hold**.

**Round 6b behaviour** [6b, provisional, #9-owned, **not validated**]:
- **L-E, BT1 first:** BT1 charges to READY before the store, by firmware not
  starting CHG_CMD. **No duration is claimed.** Only the store side of L-E
  is a store-path rule; BT1's own charging is outside the permits (rev 7).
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
| **CHG_CMD** | input | 3V3 | dynamic: activity = charge requested; static = no request | **100 k down at GPIO55**; static low at reset, ROM and download | **GPIO55** (MTCK) | [R] boundary; the permit circuit inside stub B meets BR-P1…P9 (#9). Replaces the UI_CHG_INH / FW_CHG_OK / PREBOOST_EN firmware inputs, subject to #9 adoption |
| **DISCH_CMD** | input | 3V3 | dynamic: activity = discharge requested | **100 k down at GPIO54**; same | **GPIO54** (MTDO) | [R] boundary; replaces DISCH, subject to #9 adoption |
| **WDO_N** | input | 3V3 | low = watchdog/reset (TPS3430); undefined below V_POR (BR-P3) | open-drain with the existing pull-up | U5 | contract §11 |
| FW_CHG_INH | input | 3V3 | high = inhibit BT1 charge | round 6: 10 k up at GPIO1 = inhibit. **Withdrawn (lead, rev 8)** | GPIO1 | store §4.6. **[R #9]:** the port is listed until #9 round 7 removes it at the v0.9 apply |
| CHG_INH | output | 3V3 | high = BT1 charge inhibited | **default charge-allowed in hardware** (lead, rev 7/8); asserted only by BT1 protection and thermal conditions | `power` (U77/U81) | store §4.6 (round 6: FW_CHG_INH ∨ DISCH, high at reset). **[R #9]:** the DISCH term survives only on a #9 line-budget showing |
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

**Rev 5: RS_ST_INJECT is a boundary requirement, owned by the R_S owner**
(lead scope ruling 7719049805). The rev-4 BLK_ACT gate is withdrawn as a
design claim. A command-window one-shot does **not** prove that the
physical test block is open, so this plan does **not** claim that a stale
expander latch can't inject.

**Signal sources (this task):**
- **RS_ST_BLOCK** stays native and dynamic on GPIO57 (MTMS), 10 k down.
- **RS_ST_INJECT** is offered from expander **P0.7** [candidate,
  provisional]. In the PW (TSSOP-24) package P0.7 is **pin 11, between P0.6
  (pin 10) and GND (pin 12)** [S SCPS194F Fig. 5-1 and Pin Functions].
  - A bridge to P0.6 does **not** force P0.7 low: P0.6 is a hi-Z input
    with a 10 k pull-down, which a driven-high P0.7 overrides.
  - **No pin bridge is credited as a safe low.** A bridge or a stale latch
    is treated as a possible **retained or stuck injection request**, which
    stub C must tolerate (RS-4).
  - If the R_S owner can't meet RS-1…RS-6 with an expander source, they
    must ask for a native pin. Native spare is 0, so that becomes a lead
    ruling (freeze hold, §4.6).
- **Readbacks** go to U123 spare bits (SPI, no I²C; #8 assigns them).

**Boundary requirements on stub C** (owner **R_S / H-RS**; acceptance items
for the R_S design review):

| # | Requirement |
|---|---|
| **RS-1** | Injection reaches the RMS² input **only while the physical test block is verified open**, meaning the gate path is proven non-conducting by its own sensing, not by a command window. |
| **RS-2** | Sequencing: establish and verify the block **before** injection; remove injection **before** restoration; **verify restoration** (block conducting again) after every test. |
| **RS-3** | Bounded inhibited interval: the time the crowbar is blocked has a stated maximum that holds under continuing pulses, MCU reset, WDO and I²C/expander failure. |
| **RS-4** | A stale-high INJECT latch at entry, during the run and at exit cannot inject outside RS-1 and cannot extend the RS-3 interval. |
| **RS-5** | Isolator faults (stuck either way, loss of the isolated supply) and loss of V_SYS leave the block conducting and injection off. |
| **RS-6** | A single glitch or edge on RS_ST_BLOCK cannot open the block. This needs evidence, because a '123 does respond to one qualifying edge. |
| **RS-7** | On any failure: outputs stay open, the unit faults, and HA gets RS_SELFTEST_FAIL (contract). |
| **RS-8 Power-on self-test** (rev 6) | The self-test runs at **every power-on**, after the non-actuating boot ARM proof and BOARD_ID qualification, and **before the first operational ARM_SET** (boot timeline, §4.5); HVAC stays off until it passes. It then repeats at the owner's justified period, **≤ 24 h** (contract H-RS-ST). |
| **RS-9 No firing into the line** | No test step can fire the crowbar into the line or open F1: the gate path is blocked (RS-1) and the injection stage is fail-to-fire. A stuck injection may at most fire the crowbar outside a test, which is the fail-safe direction (contract H-RS-ST concept). |
| **RS-10 Coverage** | Every **single** detector or crowbar-gate failure that would prevent firing (replica, comparator, reference, aux supply, gate driver, test-block element stuck blocking, isolator) is detected **within one period**. A coverage table names each failure and the test step that detects it (contract H-RS-ST acceptance wording). |
| **RS-11 Maximum blocked interval** | The owner states a **numeric** maximum time the crowbar can be blocked, per test and per 24 h, and justifies it in writing against the exposure argument (contract H-RS-ST). It holds under every RS-3 condition (continuing pulses, MCU reset, WDO, I²C/expander failure, ID revocation mid-test, §4.5). |
| **RS-12 Acceptance matrix** | For each test step and each injected fault (stuck INJECT at entry, run and exit; stuck BLOCK; isolator stuck either way; aux loss; V_SYS loss; MCU reset mid-test; ID revocation mid-test): the observed **gate state, block state, injection state and HVAC output state**, with timing against RS-11. |

If these cannot be met, the expander path is **not adopted**. P0.7 stays
provisional; a native-pin ruling is needed only if the R_S owner can't meet
RS-1…RS-12 with it (native spare is 0).
| Port | Dir | Domain | Polarity / default | Crosses isolation? | Other end |
|---|---|---|---|---|---|
| RS_K1, RS_K2 | input | CB | Kelvin taps | internal | R_S pads (sheet 2) |
| NODE_N | input | CB | — | internal | node after F1 |
| CB_P, CB_N | passive (power) | CB | CB_N = domain reference | internal | D22–D25 DC side |
| SCR_G | output | CB | gate drive | internal | Q95 gate |
| RS_ST_INJECT | input | 3V3 | high = inject request; 10 k down; effective only under RS-1 (inside stub C) | via the isolator | **U150 P0.7** [candidate] |
| RS_ST_BLOCK | input | 3V3 → CB | required (RS-6): only a qualified pulse train opens the block; static or reset = conducts | **crosses** | **GPIO57** (MTMS) |
| RS_ST_GATE_RB | output | CB → 3V3 | gate-drive readback | **crosses** | U123 spare bit (stub A) |
| RS_ST_BLOCK_RB | output | CB → 3V3 | block-state readback | **crosses** | U123 spare bit (stub A) |

The design of stub C is not drawn in this task. TCO1 and all of the
protection design stay provisional until H-RS and H-RS-PULSE close.

---

## 4. Pin, expander, ADC and status allocation (R3-1/2/5, R4-1/2/3/4, rev 5, rev 6)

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
- Every charge, boost and discharge **command** and every crowbar
  self-test **block** drive is native and dynamic. The permit circuits sit
  behind them in stubs B and C and are owned there (§3.2.1, §3.3).
- RADAR_EN is native (CR-3 FW-RADAR-VA/-L5/-ACF; lead R4-3).
- The expander carries only convenience outputs, gated stimuli and slow
  inputs.

**Freeing pins.** These move to the expander: PANEL_RST (24), TOUCH_RST
(54), TOUCH_INT (55), RECOVERY_BTN (57), DCX (43) and, from rev 4,
**RS_ST_INJECT** (a candidate subject to RS-1…RS-12, §3.3). That frees **24, 43, 54, 55 and 57**;
**56 keeps RADAR_EN**.

| GPIO | Pad | Chip IO MUX F0 / JTAG role | Was (§14.7) | **Rev 5** | Pull (external) | Why this pad |
|---|---|---|---|---|---|---|
| **24** | 19 | SDIO_CLK; P2 "free" | PANEL_RST | **PFB_OK** (in) | contract topology: U101 → **1 kΩ 1 % series** → pin, pull-down at the pin **changed 22 kΩ → 39 kΩ 1 %** (rev 5; corner budget below); U98 node 10 kΩ down | Non-strap; **no JTAG, USB or LCD function**, which meets the H-PFBIO pin criterion. The VDDPST_SD rule applies (below). |
| **43** | — [verify pad] | GPIO43; LCD_H_ENABLE (DE) alternate | DCX | **EXP_RST_N** (out) | 10 k down = expander in reset | DE is unused (HV mode). If firmware mis-routed DE here, the only effect would be expander resets (visible, harmless). No permit or dynamic signal goes on this pad. |
| **54** | 34 | **MTDO** (TAP output if pad-JTAG is enabled) | TOUCH_RST | **DISCH_CMD** (out, dynamic) | 100 k down | TDO drive is possible only if the pad JTAG is routed. Excluded by the **BR-P8 freeze test** (eFuse disposition, TRM evidence, bench capture), not by argument. |
| **55** | 35 | MTCK (JTAG input) | TOUCH_INT | **CHG_CMD** (out, dynamic) | 100 k down | a TAP input; BR-P8 freeze test as for 54 |
| **56** | 38 | MTDI (JTAG input) | RADAR_EN | **RADAR_EN** (unchanged) | 10 k down | baseline kept; the TAP never drives it, so it stays quiet |
| **57** | 39 | MTMS (JTAG input) | RECOVERY_BTN | **RS_ST_BLOCK** (out, dynamic) | 10 k down = block conducts | the TAP never drives it |

- Native spare GPIO: **0**. Any new native need forces an owner ruling.
- **Rejected:** EXP_RST_N on a JTAG pad with a dynamic signal on GPIO43. A
  mis-routed LCD DE waveform is a periodic, high-duty signal that would
  look like a live command.

**PFB_OK level budget across corners (R5-6).** The rev-4 high margin
(+0.395 V) used 22 kΩ. That loads U101 with about 140–155 µA, which is
**above** the 100 µA at which SCES351Y guarantees V_OH ≥ V_CC − 0.1 V.
The 16 mA row (2.4 V min at 3 V) gives only ≈ 2.30 V at the pin, short of
2.475 V. **Fix: raise the pin pull-down to 39 kΩ 1 %** so that the 100 µA
row applies at every corner. This is a contract §11a value change; the
lead applies it at v0.9 (freeze hold, §4.6).

**Inputs:**
- **Correlated rail.** U101 and the S31 (including VDDPST_SD, required at
  3.3 V, below) both run on **V_SYS**. V_SYS is 3.200–3.533 V on AC and
  OSEL 3.3 V in boost (parts §14.3). The S31 is held in reset below the
  TPS389001 threshold (≤ 3.137 V max). The budget uses **3.10–3.60 V**.
- **Thresholds:** S31 V_IH = 0.75 × VDD and V_IL = 0.25 × VDD [verify S31
  DS v0.6 Table 5-x]. U101: V_OH ≥ V_CC − 0.1 V at I_OH ≤ 100 µA and
  V_OL ≤ 0.1 V at I_OL ≤ 100 µA, both over the full operating temperature
  range; I_off ±10 µA (SCES351Y §5.5).
- **Resistors:** 1 % (R_S 0.99–1.01 kΩ; R_PD 38.61–39.39 kΩ).
- **S31 pad leakage:** ≤ 5 µA, a budget value [verify; the contract's 15 µA
  unpowered figure is 10 µA I_off + 5 µA pad].

**Worst-case states:**

| State | Worst corner | Pin voltage | Threshold | Margin |
|---|---|---|---|---|
| Load check | V_SYS 3.60 V, R_PD min, R_S min, plus 5 µA pad leakage | I = 3.60 / 39.60 k + 5 µA = **95.9 µA** (≤ 100 µA, so the row applies) | — | — |
| U101 high | V_SYS 3.10 V: V_OH ≥ 3.00 V × 38.61/39.62 − 5 µA × 0.98 k | **≥ 2.919 V** | V_IH 2.325 V | **+0.594 V** |
| U101 high | V_SYS 3.60 V: 3.50 V × 0.9745 − 5 mV | **≥ 3.406 V** | V_IH 2.700 V | **+0.706 V** |
| U101 low | V_OL ≤ 0.1 V + 5 µA × 1.01 k | **≤ 0.105 V** | V_IL 0.775 V (at 3.10 V) | **+0.670 V** |
| U101 unpowered or open | 15 µA × 39.39 k | **≤ 0.591 V**, reads **loss** (fail-safe) | V_IL 0.775 V | **+0.184 V** (rev 4 with 22 k: +0.41 V) |

Trade-off: the unpowered margin falls from +0.41 V to +0.18 V. It is still
positive at the worst-case leakage budget. 36 kΩ fails the load check
(98.3 + 5 = 103 µA at 3.6 V), and 22 kΩ fails the high budget. If the S31
pad leakage turns out to be ≤ 1 µA, 39 kΩ stays and the unpowered margin
grows to +0.34 V (11 µA × 39.39 kΩ = 0.433 V).

**U101 input side (contract-owned node; provisional, rev 6).** U98 Q
drives 10 kΩ, about 0.36 mA; the contract §11a figures are V_OH ≥ 2.4 V
and an unpowered node ≤ 0.404 V. The receiver here is **U101's Schmitt
input**, so the AND3 V_IH is **not** used (the rev 5 wording is
withdrawn).
- SCES351Y gives V_T+ max **1.92 V at V_CC = 3 V** and **2.74 V at
  V_CC = 4.5 V**. There is no row at 3.10–3.60 V, and **no interpolation is
  credited**.
- At 3.0 V the margin is 2.4 − 1.92 = +0.48 V. At 3.10–3.60 V it is **not
  established**: taking the 4.5 V row, 2.74 V, would fail against 2.4 V.
- V_T− min must also be shown above 0.404 V.
- **Status: provisional.** Closing it needs a SCES351Y row that covers
  3.10–3.60 V, a declared limit test, or a change by the #8/§11a owner
  (pre-freeze hold, §4.6). No change is made here.

**Contention:** if GPIO24 is mis-set as an output, ≤ 3.6 mA flows through
1 kΩ into U101's output, and the buffer isolates the U98 node.
- Timing is unchanged (direct GPIO, HU12 windows).
- **VDDPST_SD rule (requirement, not just logging).** GPIO24 is on
  VDDPST_SD, which is 3.3 V by default and can be switched by firmware to
  1.8 V. At 1.8 V, a 3.4 V input would overdrive the pad through its ESD
  path, and the level would be wrong.
  - **Hardware (provisional, rev 6):** the module's VDDPST_SD supply must
    be confirmed as V_SYS 3.3 V [verify the S31-WROOM module pin and
    power map]. If the module
    instead routes it through an internal 1.8/3.3 V selectable LDO, the
    pin choice is reopened.
  - **Firmware:** VDDPST_SD is never switched. PFB_OK is **not used**
    (HU12 comparison disabled, the sensing-inconsistency path in its safe
    state) **until** a boot read-back confirms 3.3 V. A mismatch is a
    fault [R firmware].
  - **Reset behaviour (provisional, rev 6):** the GPIO24 pad state through
    CHIP_PU, ROM and download, and whether VDDPST_SD can change before
    firmware runs, come from the preliminary S31 v0.6 datasheet and the
    TRM. They are a pre-freeze evidence hold (§4.6 (a)), not a Gate 3
    capture.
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
  a dynamic command, where a retained level is handled by BR-P1/P3 in
  stub B or RS-3/RS-6 in stub C, or harmless when static (EXP_RST_N,
  RADAR_EN under the U117/firmware rules in the contract).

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
   ID_PROBE, RS_ST_INJECT). ID_PROBE's **direction stays input** except
   during the probe-low read (rev 6, §4.5).
2. Read the latch back, and only if it matches,
3. write the configuration register.

A direction-before-latch write would drive 1s from the 0xFF default. That
is **forbidden**, and the latch read-back enforces it. A stale or glitched
INJECT is handled by the stub C requirements (RS-4), not by a claim made
here.

**Bus recovery, bounded:**
- I²C runs in its **own low-priority task**. The control and sensing paths
  (SPI ADC/165, native GPIO, store commands, WDI) **never wait on I²C** or
  share a lock with it.
- **Stall response:** I²C stalled > 5 s [E] → both store commands are
  withdrawn (BR-P7); > 60 s → HVAC safe mode (below); BOARD_ID
  requalification overdue > 60 s counts as invalid (§4.5).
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
fail-closed. **Expander failure can block HVAC and the store** (an
unqualified BOARD_ID, a stale temperature or an I²C stall gives safe mode
or withdraws the store commands). It **cannot enable HVAC or a store
permit**, because those are native. Injection safety is RS-4 in stub C.

**Pin map:**

| Pin (PW pin, SCPS194F Fig. 5-1) | Signal | Dir | Pull → default | Stale-latch or bridge consequence |
|---|---|---|---|---|
| P0.0 | PANEL_RST | out | 10 k down | panel dark (RESETX = PANEL_RST ∧ WDO) |
| P0.1 | TOUCH_RST | out | 10 k down | touch lost |
| P0.2 | DCX | out | 10 k down | none while CSX (native) is high |
| P0.3–P0.6 | spare | in | 10 k down | 4 spare |
| P0.7 (11) | RS_ST_INJECT [candidate, provisional] | out | 10 k down | stub C RS-4. Neighbours: P0.6 (10, spare input, 10 k down) and GND (12). A bridge is a possible stuck request, **not** a credited low |
| P1.0 | TOUCH_INT | in | 10 k up | polled |
| P1.1 | RECOVERY_BTN | in | 10 k up | app-level only |
| P1.2 (15) | ID_PROBE | latch 0; **direction toggled** (output = probe low, input = probe high) | **1.00 k up to V_SYS** at the driver end (rev 6) → idle high | §4.5 |
| P1.3–P1.6 (16–19) | BOARD_ID[3:0] | in | asymmetric strap (§4.5) | §4.5 |
| P1.7 (20) | ID_PROBE_RB | in | **10 k down** (rev 6; was 100 k); wired to the **far end** of the ID_PROBE trace | §4.5 probe check; neighbour ADDR (21, GND) |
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

### 4.5 BOARD_ID (R5-5; lead ruling 7719049805)

**Settled:** digital two-read ID on the expander; CH15 stays unused. The
CH15 divider fallback is dropped.

**Fault scope (lead):** any single strap open, any single strap shorted to
a rail, and a short between adjacent straps. Every in-scope fault must read
**invalid**, without relying on a level inside the TCA6416A threshold gap.
Double faults are out of scope.

**Settled (lead, review 7719255669):** a strap shorted to **its own** rail,
and a bridge between two **equal-value** straps, are **no-effect faults**.
The board is electrically indistinguishable from a healthy one and the ID
read is still correct, so they are outside the "must read invalid" set.

**Circuit (rev 6):**
- **Asymmetric straps.** A "1" bit is **1.00 kΩ 1 % to V_SYS**; a "0" bit
  is **10.0 kΩ 1 % to GND**.
- Each ID pin (P1.3–P1.6, PW pins 16–19) has **100 kΩ 1 %** to the common
  **ID_PROBE** net.
- **ID_PROBE (P1.2, pin 15) is pseudo-open-drain (rev 6 fallback for
  R6-3).** Its output latch is always 0.
  - **Probe low** = direction output, driven low.
  - **Probe high** = direction input (hi-Z), pulled up by **1.00 kΩ 1 % to
    V_SYS** at the driver end. No expander V_OH is relied on.
  - Reset and idle state = input = probe high.
- **ID_PROBE_RB** (P1.7, pin 20) has **10.0 kΩ 1 % to GND** (rev 6; was
  100 k, which left an open pull-up in the threshold gap). It is wired to
  the **far end** of the ID_PROBE trace, beyond the last 100 k tap, so an
  open trace, an open pull-up or a stuck driver is seen.
- **Code:** 2-of-4 constant weight (6 IDs).
- **Layout rule:** the four strap nodes and the probe trace form one
  group. No other net is routed between or next to them; their only
  neighbours are V_SYS/GND pours and each other (checked in phase 2 by
  `zone_check`).

**Reads:** probe low, then probe high. At each level, wait **≥ 1 ms** after
the direction write [E], then ACK plus 2 agreeing reads of port 1.
ID_PROBE_RB must equal the probe level at each read.

**Datasheet limits used** [S SCPS194F, rev F, January 2023, read
2026-12-14]:
- V_IH = 0.7 × V_CCP and V_IL = 0.3 × V_CCP (§6.3, P-port).
- I_IH and I_IL ≤ 1 µA per P-port pin (§6.5). No internal I/O pulls are
  listed: the pins are push-pull and are inputs at power-on (Pin
  Functions).
- C_io (P-port) ≤ 8.5 pF (§6.5).
- **V_OL ≤ 0.25 V at I_OL = 8 mA, V_CCP = 3 V** (−40…125 °C), and 0.20 V at
  4.5 V (−40…85 °C). **There is no row between 3 V and 4.5 V**, so V_OL at
  3.10–3.60 V is **not established** and is not interpolated.
- V_OH is **no longer used**, because probe high is passive.
- V_CCP = V_SYS = 3.10–3.60 V (§4.1). Resistors are 1 %. Every row uses
  the worse rail end and the worse tolerance corner.

**Probe-low dependence: a design-selection hold.** The worst open-strap
low read needs V_OL(probe) + 1 µA × 101 kΩ ≤ V_IL = 0.930 V at 3.10 V, so
**V_OL ≤ 0.829 V at ≤ 7.7 mA**. The 3 V row gives 0.25 V at 8 mA. The value
at 3.10–3.60 V is a hold: a **declared limit test, V_OL ≤ 0.40 V at 8 mA
at V_CCP 3.10 V and 3.60 V over the contract temperature range**, or a TI
statement that covers 3.0–3.6 V. Margins that use V_OL are computed at
0.25 V and marked **(V_OL hold)**. They are **not established** until the
hold closes. At the 0.40 V test limit the tightest of them is still
+0.429 V.

**Probe currents.** Probe low sinks V/R_PU + V/R_RB + the "1" straps
through 100 k: ≤ 3.60/0.99 k + 3.60/9.9 k + 2 × 3.60/99 k = **4.07 mA**.
The worst in-scope fault (a "1" strap shorted onto the probe net) adds
3.60/0.99 k: **≤ 7.71 mA**, inside the 8 mA row. Idle (probe high) draws
≤ 3.60 V × (1/9.9 k + 2/108.9 k) = **0.43 mA (1.6 mW)** from V_SYS [R power
budget].

**Settling.** Each ID pin: 100 kΩ × (8.5 pF + ~3 pF of trace) ≈ 1.2 µs.
The probe net on probe high: 1.01 kΩ × (~6 × 8.5 pF + ~20 pF) ≈ 0.07 µs.
A 1 ms wait is > 800 τ.

**Single-fault table (rev 6).** V = V_CCP. "Node" is the ID_PROBE net.

| Case | Read | Pin or RB voltage (worst corner) | Threshold | Margin | Result |
|---|---|---|---|---|---|
| Intact "1" | probe low | V × 99/(99 + 1.01) − 1 µA × 1 k = **0.990 × V_CCP** − 1 mV = 3.068 V at 3.10 V | V_IH 2.170 V | **+0.898 V** | 1 |
| Intact "1" | probe high | ≥ the probe-low value | V_IH | ≥ +0.898 V | 1 |
| Intact "0" | probe high (node ≤ V) | V × 10.1/(10.1 + 99) + 1 µA × 9.17 k = **0.0926 × V_CCP** + 9 mV = 0.342 V at 3.60 V | V_IL 1.080 V | **+0.738 V** | 0 |
| Intact "0" | probe low | ≤ the probe-high value | V_IL | ≥ +0.738 V | 0 |
| **"1" strap open** | probe low | V_OL + 1 µA × 101 k ≤ 0.25 + 0.101 = 0.351 V | V_IL 0.930 V (3.10 V) | **+0.579 V (V_OL hold)** | reads 0 → weight 1: **invalid** |
| **"0" strap open** | probe high | node ≥ V × 0.990/(0.990 + 0.101 + 0.009) mS − 2 µA × 0.91 k = 0.8998 × V_CCP − 2 mV; pin = node − 1 µA × 101 k = **2.686 V at 3.10 V; 3.136 V at 3.60 V** | V_IH 2.170 / 2.520 V | **+0.516 V / +0.616 V** | reads 1 → weight 3: **invalid** |
| **Strap shorted to the opposite rail** | both | hard rail | — | rail | flipped bit, weight 1 or 3: **invalid** |
| Strap shorted to its own rail | both | hard rail, as intact | — | — | **no effect** (settled) |
| **Adjacent straps bridged, opposite values** | probe low (worst) | 1.01 k up against 9.9 k ∥ (2 × 99 k to ≤ V_OL) = 8.25 k down: **0.891 × V_CCP** − 2 mV = **2.760 V at 3.10 V** (higher at probe high) | V_IH 2.170 V | **+0.590 V** | 1, 1 on both pins → weight 3: **invalid** |
| Adjacent straps bridged, equal values | both | as intact | — | — | **no effect** (settled) |
| **ID pin bridged to the probe net, "0" strap** (P1.3↔P1.2, or P1.6↔P1.7, which is on the probe net) | probe high | node = 0.990/(0.990 + 0.101 + 0.101 + 0.009) mS × V = **0.824 × V_CCP** = 2.555 V at 3.10 V; 2.967 V at 3.60 V | V_IH 2.170 / 2.520 V | **+0.385 V / +0.447 V** | pin and RB read 1 |
|  | probe low | ≤ V_OL 0.25 V | V_IL 0.930 V | +0.680 V (V_OL hold) | pin reads 0 → **follows the probe: invalid** |
| **ID pin bridged to the probe net, "1" strap** | probe low | driver sinks ≤ 7.71 mA: ≤ V_OL 0.25 V | V_IL 0.930 V | +0.680 V (V_OL hold) | pin reads 0 |
|  | probe high | ≥ the intact "1" value | V_IH | ≥ +0.898 V | reads 1 → **follows the probe: invalid** |
| RB bridged to ADDR (pin 21, GND) | probe high | 0 V | V_IH | rail | RB ≠ probe: **invalid** |
| **Pull-up open, or probe trace open** | probe high | far node: "1" taps 2 × 1/101 k up against RB 1/9.9 k + "0" taps 2/110 k down = 0.142 × V_CCP + 6 µA × 7.2 k = **0.556 V at 3.60 V** | V_IL 1.080 V | **+0.524 V** | RB reads 0 ≠ probe: **invalid** |
| Probe driver stuck as output (low) | probe high | ≤ V_OL | V_IL | +0.680 V (V_OL hold) | RB ≠ probe: **invalid** |
| Probe driver stuck hi-Z | probe low | node stays high (as intact probe high) | V_IH | ≥ +0.596 V | RB ≠ probe: **invalid** |
| RB, intact board | high / low | node ≥ 0.990/(0.990 + 0.101 + 0.018) mS × V = 0.8924 × V_CCP = 2.766 V at 3.10 V / ≤ V_OL | V_IH / V_IL | **+0.596 V** / +0.680 V (V_OL hold) | tracks |
| One 100 kΩ probe resistor open | both | the strap still sets the pin | — | — | correct bits; latent (open detection lost on that pin only); a second fault is needed to mis-identify |
| Neighbour P1.1 RECOVERY_BTN (pin 14, 10 k up) bridged to the probe | both | probe high unaffected; probe low sinks +0.36 mA (still ≤ 8 mA) | — | — | the ID reads correctly; RECOVERY reads "pressed" only during the 1 ms probe-low window, shorter than its hold time (app-level only) |

No in-scope row depends on a level inside the TCA6416A threshold gap. The
rows marked (V_OL hold) are calculated at the 3 V datasheet row and close
with the §4.6 (a) limit test.

**Qualification:**
- **When it is qualified:** the expander is out of reset and ACKs; both
  probe reads agree; no pin follows the probe; ID_PROBE_RB tracks; the
  weight is 2; and the code is in the firmware compatibility table.
- **At boot:** after the non-actuating boot ARM proof (which needs no ID)
  and before any operational ARM_SET, HVAC request, store command or RS
  self-test (boot timeline below).
- **Requalified (rev 6):** every **60 s** [E; was 10 min]; after every
  expander reset or re-initialisation; and after every bus recovery.
  Overdue by > 60 s counts as invalid, so a runtime fault is detected in
  **≤ 120 s**. The cost is one 1 ms probe-low pulse per minute.
- **Invalid at boot:** safe mode SM_ID (boot timeline below).

**Boot timeline (R7-2, R8-1, R9; lead rulings).** Everything in this
block is **firmware behaviour** (hw-firmware is paused). It is stated as
requirements and tests, and held as FW-H1 … FW-H3 (§4.6). Firmware picks
the mechanisms before the freeze; the outcomes below are fixed now.
t = 0 is reset release (CHIP_PU high). Contract references:
power-architecture §5.6 (proof, kick rules, MCU-only resets) and §5.7
(terminal sense, pre-close probe, discrimination). Three phases are kept
apart:
- the **pre-ARM gate**: it reads the ESC marker and terminal sense
  **before any ARM_SET, the proof's included**. Nothing is commanded, so no
  T_BLANK applies, and with ARM = 0 the master Q_M is open (the contract
  pre-close probe configuration). TS is read by ADC over SPI; no I²C;
- the **non-actuating ARM proof** (contract): one ARM_SET with every REQ
  low and GAP = 1, so Q_M stays open. It needs no BOARD_ID or R_S result
  and keeps its **1.20 s** commit deadline;
- **operational admission**: BOARD_ID qualified → R_S power-on self-test
  passed → HU1 READY → the contract pre-close probe → the **first
  operational ARM_SET**.

**ESC marker requirements (R8-1, R9-1; lead: fail closed).**

| # | Requirement | Fault-injection test (FW-H1) |
|---|---|---|
| **ESC-1 Record** | A persistent record with two values, **CLEAR** and **SET** (`{value, reason, t0, episode, TS snapshot}`). It is kept as **≥ 2 independent copies, each with a CRC** (or an equivalent integrity check), written one after the other so a torn write leaves at most one copy bad. Not RTC memory: retention across a WDO-driven CHIP_PU reset is an open contract item. **CLEAR is written only** at factory provisioning and by a service clear. | corrupt one copy; corrupt both; mixed CLEAR/SET |
| **ESC-2 Boot read = verified CLEAR or SET** | The arming path continues only if **every** copy is readable within T_RD (≤ 0.05 s [E]), passes its integrity check, reads CLEAR, **and** there is no open intent record (ESC-3). **Anything else is SET:** storage that won't initialise, a read error or timeout, a CRC failure, a missing record, mixed copies, or an open intent. | NVS partition unmountable; record erased (blank flash); read stalled past T_RD |
| **ESC-3 Intent at t0** | On entering ID_FAULT, firmware writes an **intent record** (same integrity rules). It does not wait for it: REQ low (step 1) is never delayed. It is **closed** only by a D1 verdict of all OFF or proven outside power (TS-1/TS-2). A reset while it is open reads as SET (ESC-2). | reset at t0 + ε (before the intent is readable); reset between the intent and D1; power loss mid-write |
| **ESC-4 Bounded SET write** | At the escalation decision t_D, write SET with a hard timeout **T_ESC_TO = 0.10 s**. Kicks continue only until success, an error or the timeout, **whichever is first**. Then they stop. So t_K ≤ t_D + 0.10 s **whatever the storage does**. | write error injected; write stalled > 0.10 s: kicks stop at ≤ t_D + 0.10 s and the boot reads SET (through the open intent) |
| **ESC-5 Exposure before anything is readable** | A reset between t0 and a readable intent (≤ T_NVS) leaves a verified CLEAR. Then REQ_* sit at their pull-downs, the gate re-reads TS (G2), and a single stuck EN is still held off by an open Q_x or Q_M during the proof. **Only the recorded double stuck-EN residual is exposed**, for one proof window. The same holds if the intent and SET writes both fail silently while a valid CLEAR still reads. That case needs a storage fault and a double fault together; it is recorded, not claimed covered. | reset at t0 + ε with a case-3b fixture: measure and report against the residual |
| **ESC-6 Service clear** | A deliberate, confirmed action (an on-device service menu with hold-to-confirm, or an authenticated HA service call; lead + UX choose). It is logged, writes CLEAR to every copy and reads them back. Then one deliberate WDO (kicks withheld), so the next boot runs the full gate and Boot A. | clear with the fault still present → re-latched by G4 without an ARM_SET |

**Terminal-sense decision table (R9-2): one table for the pre-ARM gate
(G4) and the runtime ID_FAULT path.** Q_M is open in both: ARM = 0 at
the gate, and REQ_M is low in ID_FAULT. Classes follow contract §5.7; only
a valid window counts (evidence rule).

| # | Evidence (valid windows on W1, Y1, G and RHSW) | Gate (boot) | Runtime (ID_FAULT) |
|---|---|---|---|
| **TS-1 Off** | W1/Y1/G all OFF or OPEN; RHSW in the PROBE band (or as the contract expects with Q_M open); REQ read-back = 0 | continue to G5/G6 | D1 met; **close the intent; no escalation, no WDO.** A stuck EN masked by the open master is **not** diagnosed by this verdict. Re-admission stays subject to the contract pre-close probe and in-service checks, which diagnose it **only if** the load produces the §5.7 signature (R10-2) |
| **TS-2 Proven outside power** | contract discrimination: TS_x FULL ∧ TS_RHSW PROBE ∧ no other terminal FULL | **no latch**; contract handling (e.g. `LOW_LIMIT_CALLING`, W1 blocked while Y1 FULL) | **no latch, no escalation**; close the intent; same contract handling |
| **TS-3 Internal or unresolved** | FULL/HALF not meeting TS-2; RHSW CONFIRMED_OFF or POWERED; AMBIGUOUS past T_AMB; more than one terminal FULL; REQ read-back ≠ 0 | write SET (ESC-4) → **SM_LATCH** | **escalate** (step 5) → SM_LATCH |
| **TS-4 No valid evidence** | NO_AC, AC_FAIL, V_AC < 16 VAC, F_SENSE_REF | marker CLEAR → **SM_WAIT** (no ARM_SET; the latch refuses ARM_SET under AC_FAIL anyway); marker SET → SM_LATCH | **fail closed: escalate** at t_D = t0 + 0.35 s. D2 and D3 are scored independently. D4 is scored **only once evidence is valid**; until then the board stays latched |
| **TS-5 After an escalation** | any | marker SET → SM_LATCH whatever TS reads. G2 still logs TS for D4. **Invalid TS stays latched**, and D4 is reported "pending: no valid evidence" | — |

**Pre-ARM gate** (every boot, before contract step 0):

| Step | Action | Bound |
|---|---|---|
| G1 | Read the ESC marker (ESC-2). Not verified CLEAR → SM_LATCH. | ≤ 0.05 s after release [E] |
| G2 | Read ARM, V_DRV_PG and WDT_RST (74HC165) and terminal sense TS_W1/Y1/G/RHSW. One valid window: acquisition ≤ 1 cycle + window + classify = 20 + 120 + 100 ms at 50 Hz. | ≤ 0.30 s boot-to-ADC [E] + 0.24 s = **≤ 0.54 s** (50 Hz) |
| G4 | Apply the decision table (TS-1 … TS-5). | — |
| G6 | TS-1 or TS-2 with a verified CLEAR → contract step 0, then the proof. | proof commit ≤ 1.20 s, so G1–G4 must finish by ≈ 1.0 s [E; W9 measures] |

*Boot A, the proof boot* (no proof flag, verified CLEAR, TS-1/TS-2: cold
boot, POR, or an unplanned WDO):

| t | Step |
|---|---|
| 0 | Reset release. REQ_*, CHG_CMD, DISCH_CMD and WDI sit at their pull-downs. ARM = 0 after POR or WDO; it may read 1 after an MCU-only reset (contract §3.5, §5.6). |
| ≤ 0.54 s | Pre-ARM gate. |
| ≤ 1.20 s | Proof steps 0–2: the cold-boot check, witness WDT_RST/ACF_SEEN cleared, pulse ARM_SET, read ARM = 1 and V_DRV_PG = 1, commit the flag. **No I²C, BOARD_ID or R_S work runs before the commit** [R firmware]. |
| ≤ 2.07 s | Proof step 3, no kicks: WDO ≤ t_WDU max 1.84 s after the window opens (≤ 0.23 s after release). ARM clears; the MCU resets. |

*Boot B, after the proof WDO* (flag present, verified CLEAR):

| t | Step |
|---|---|
| ≤ 0.05 s [E] | G1. Then consume the flag and evaluate it (contract step 4): pass only with the fresh witness. **A flag without its fresh witness, or WDT_RST = 0 with the flag (an MCU-only reset or POR), is not a pass**: interrupted, retry from step 0 (≤ 3 attempts, contract). |
| ≤ 0.54 s | G2–G4 again: the terminals are re-read with ARM = 0 after the proof. |
| 1.20–1.30 s, then every 1.0 s (0.95–1.30 s) | WDI kicks (contract step 5 onward). They never wait on I²C, BOARD_ID or R_S. |
| ≤ 0.80 s [E] | I²C and expander init (≈ 70 ms), then BOARD_ID qualification (≈ 10 ms). |
| ≤ 0.80 s + T_RS | R_S power-on self-test (T_RS owned by R_S, RS-11). |
| then | HU1 READY → contract pre-close probe (≥ 6 cycles, Q_M open) → first operational ARM_SET. Store commands may start (BR-P preconditions; L-E). |

Cold start to the first operational ARM_SET: ≤ 2.07 s + 0.80 s + T_RS +
READY + pre-close probe. BT1 charges throughout under its own charger
(rev 7).

**Safe modes.** In all of them REQ_* stay low, ARM_SET is never pulsed,
store commands are off, the UI and HA show the fault, and BT1 is
unaffected.

| Mode | Entered by | Proof ran this boot? | Watchdog | Exit |
|---|---|---|---|---|
| **SM_ID** | persistent invalid BOARD_ID in Boot B | yes | contract kicks (post-proof) | a fresh qualification → R_S self-test (if none passed this boot) → READY → pre-close probe → ARM_SET; no reboot |
| **SM_RS** | R_S power-on self-test failed (RS_SELFTEST_FAIL to HA) | yes | contract kicks | the R_S owner's retest policy (RS-11); no ARM_SET without a pass. **Store commands stay off** (lead, rev 8) |
| **SM_WAIT** | TS-4 at the gate, marker verified CLEAR | no | **WD-1 … WD-6** (below) | valid evidence returns: TS-1/TS-2 → one deliberate WDO so the next boot runs Boot A; TS-3 → SET → SM_LATCH |
| **SM_LATCH** | marker not verified CLEAR (G1), or TS-3 | no | **WD-1 … WD-6** | service clear only (ESC-6) |

**Watchdog in the no-proof safe modes, SM_WAIT and SM_LATCH (R9-3).** The
contract rule "never kick until the boot ARM proof has completed" exists
because after an MCU-only reset the TPS3430 window keeps its old phase
(§5.6). ARM = 0 does **not** prove the phase: an MCU-only reset can leave
ARM at 0 while the window is mid-phase. The proof is skipped in these
modes (running it is what would re-power the drivers), which matches the
contract's refuse-to-arm outcomes. So the kicks in these modes follow the witness rules below.

**Fresh, single-use witness (R10-1; lead).** The witness is a WDO the
board provoked itself, recorded so that it can be used exactly once.

| # | Requirement |
|---|---|
| **WD-1 Witness record** | A persistent **WD token** `{nonce, boot count}`, with a CRC (the ESC-1 integrity rules). It is written **only** by WD-3, immediately after a witnessed WDT_RST clear and immediately before kicks are withheld. |
| **WD-2 Fresh witness** | At G2 a boot has a fresh witness **only if** a valid token is present **and** WDT_RST reads 1. Why it is fresh: the token was written after WDT_RST was witnessed 0, only a WDO sets WDT_RST, and a POR clears it (the supervisor CLR̅). So a 1 with a token means a WDO after the token, and this boot was released by it: the TPS3430 window started at that release (contract first-kick table). ARM = 0 is not used as evidence, and neither is the reset reason. |
| **WD-3 No fresh witness: provoke one** | Covers cold entry (no token; WDT_RST = 0 from POR), any MCU-only reset after consumption (no token), a stale token with WDT_RST = 0 (erased and logged), and a token whose CRC fails (erased). **(a)** one CLR_WDR edge, read WDT_RST = 0 (else WD-6); **(b)** write the token (ESC-4-style timeout 0.10 s; on failure, WD-6); **(c)** **withhold every kick**. The WDO then comes ≤ 0.23 + 1.84 s after power-up, or ≤ 1.84 s after the last pre-reset kick. It also clears ARM if it was 1. **One WDO.** |
| **WD-4 Consume on read** | With a fresh witness, before the first kick: **(a)** erase the token (and read it back as absent); **(b)** one CLR_WDR edge, read WDT_RST = 0; **(c)** first kick at 1200–1300 ms after release, then every 1000 ms (950–1300 ms). The witness is now spent: any later reset finds no token and goes to WD-3. |
| **WD-5 Never feed an active driver** | In SM_LATCH and SM_WAIT, **every** kick is preceded by a read of ARM = 0 **and** V_DRV_PG = 0 (74HC165) within the same control-task tick. If either reads 1 the kick is skipped, and the WDO that follows clears ARM. This bounds the one gap the witness cannot close: **an MCU-only reset after WD-2's read but before WD-4(a) completes** leaves a valid token and WDT_RST = 1, so the next boot can misjudge the window phase. Its first kick may then land in the closed window and cause one extra WDO. It can never keep alive a session with ARM or V_DRV active. |
| **WD-6 No witness possible** | The WDT_RST clear fails (reads 1: `F_WDT_LATCH`, contract FM29), or storage cannot hold the token. Firmware kicks best-effort at 1200–1300 ms **under WD-5 only**, and logs the fault. A mis-phased kick causes another WDO with ARM already 0, so a periodic reset is possible in this double fault and is accepted. |

Transitions in the no-proof modes: cold entry → WD-3 → WDO → WD-2 → WD-4
(one WDO). MCU-only reset after WD-4 → no token → WD-3 → one WDO → WD-4.
Reset inside the WD-2→WD-4(a) gap → at most one extra WDO, bounded by
WD-5. Boot A and Boot B (the contract proof) **erase any token at entry**
and log it; the proof uses its own witness.

**Contract change (§12 5e, extended):** the §5.6 kick rule gains an
exception for **SM_LATCH and SM_WAIT**: WD-1…WD-6 replace "after the
proof". The pre-ARM gate, ESC-1…ESC-6 and TS-1…TS-5 become contract text.

*Transitions:*
- **Cold boot:** gate → A → gate → B → operational.
- **Proof-triggered WDO:** that is the A → B step (the intentional WDO).
- **Proof evaluation fails in B:** the contract §5.6 handling is unchanged;
  no operational ARM_SET.
- **Persistent invalid ID → SM_ID; R_S failure → SM_RS** (table above).
- **Runtime escalation:** intent → SET (or timeout) → kicks stopped → WDO →
  the next boot fails G1 → SM_LATCH. No token was written, so it is not
  yet a fresh witness: WD-3 provokes one more WDO, then WD-4.
  Boot A is never reached, so V_DRV is **never re-powered** while the
  marker is not verified CLEAR.
- **Cold power-up or MCU-only reset into SM_LATCH/SM_WAIT:** WD-3 → one
  WDO → WD-2 → WD-4.

**Residuals recorded against the contract (lead, rev 8; not plan blockers):**
- **The master cannot isolate a downstream-shorted load.** With an output
  FET and Q_M both shorted (or back-fed), no thermostat cut exists. The
  thermostat raises F_BACKFEED or F_MASTER_SHORT and latches (TS-3); the
  load stays energised until someone removes the field supply. This is a
  contract residual (§5.7 "the thermostat can only stop what it feeds").
- **A latent double stuck-EN is invisible with V_DRV off.** If EN_x and
  EN_M are both stuck high downstream of the AND gates (two faults, or one
  common-cause gate failure), TS reads clean with ARM = 0. The proof's
  ARM_SET then energises the load until the proof WDO (≤ ≈ 2.1 s from
  release). This applies to every cold boot in the contract today, after a
  service clear, and in the ESC-5 window. The marker only prevents it
  **after** an escalation has seen it. No EN read-back exists to catch it
  earlier (the recorded gap, §12 5d). A single stuck EN is covered: Q_M
  or Q_x is open during the proof.

*Boot and watchdog tests* (firmware HIL first, Gate 3 after; FW-H3):
- cold boot; proof WDO; persistent bad ID; R_S failure; recovery;
- **cold entry into SM_WAIT** (AC absent at power-up) and **into SM_LATCH**
  (marker SET at power-up): WD-3 → one WDO → WD-2/WD-4 kicks; then for
  SM_WAIT, AC restored → one deliberate WDO → Boot A;
- **MCU-only reset in SM_LATCH and in SM_WAIT, with ARM initially 0 and
  initially 1** (forced panic; ARM preset by the fixture): no token → WD-3
  → one WDO → WD-4;
- **reset inside the witness gap** (panic injected after WD-2's read,
  before the token erase completes), with ARM preset 0 and 1: no kick ever
  issued while ARM or V_DRV_PG reads 1; at most one extra WDO; then steady;
- **reset after consumption** (panic after WD-4): no token → WD-3, so the
  spent witness is never reused;
- **stale token** with a POR (WDT_RST = 0): discarded → WD-3;
- token write failure and WDT_RST latch forced stuck (WD-6), each with ARM
  preset 1: no kick until ARM and V_DRV_PG read 0;
- runtime escalation; service clear with the fault still present.

Each records the commit time (≤ 1.20 s), the WDO count, REQ_*, ARM_SET
edges, ARM, V_DRV_PG, the store commands and terminal sense. **Pass:** no
ARM_SET pulse and no store command in any safe mode or WD-3 interval; no
HVAC or store grant outside admission; **no kick while ARM or V_DRV_PG
reads 1 in a no-proof mode**; WDOs only as listed (1 proof; 1 escalation
plus 1 WD-3; 1 per cold entry or MCU-only reset into a no-proof safe mode;
≤ 1 extra for a reset inside the witness gap; 1 per deliberate exit), then
**zero over ≥ 10 min** (WD-6 excepted, by design).

**Runtime revocation (R6-4, R7-3, R8, R9).** Time origin: **t0 = the
detection instant**, the end of the failing requalification read or the
expiry of the 60 s overdue window. All deadlines below run from t0. 50 Hz
is the worst case; 60 Hz figures are in brackets.

ARM is the 1G74 latch with CLR̅ = OK_ALL = WDO ∧ SUP_OK ∧ HT_OK ∧ BODY_OK
and PRE̅ tied high (parts-selection, ARM latch table). Withholding ARM_SET
does **not** clear a latched ARM, and a software reset without WDO keeps
ARM (parts-selection §18.4 table). So the revocation does not rely on ARM
clearing:

1. **Open the outputs with ARM still latched.** Every HVAC enable is
   REQ-gated: EN_W = REQ_W1 ∧ ¬REQ_Y1 ∧ ARM and EN_Y = REQ_Y1 ∧ ¬REQ_W1 ∧
   ARM (then ∧ AC_OK ∧ GAP̅), and the same for G and the master M.
   Firmware writes **all REQ_* low** at ≤ t0 + 50 ms [E, R firmware]. This
   is the contract's "existing outputs open" action for HU13/HU14. EN falls
   ≤ 3 µs and the load current decays ≤ 3 ms (power-architecture §5.5), so
   the switches are off by **≤ t0 + 53 ms** if nothing downstream is stuck.
   The ESC-3 intent write starts in parallel; it never delays this step.
2. **Store and R_S in the same step.** Both store commands stop (BR-P9).
   Any RS self-test in progress is aborted through the stub C exit
   sequence (RS-2: injection removed, block restored and verified). **BT1
   is not touched** (rev 7).
3. **What holds the requests off while ARM stays latched.** Firmware
   enters ID_FAULT (a RAM state, plus the ESC-3 intent and an NVS fault
   record). REQ_* and the store commands are written high **only** from
   the admitted state, which needs a fresh valid BOARD_ID qualification
   **and** admission (HU1 READY). A crash in ID_FAULT returns the pins to
   their pull-downs (REQ low, commands static), and the reboot meets the
   open intent at G1 → SM_LATCH.
4. **Observation and decision: the contract's per-channel terminal sense**
   (power-architecture §5.7: TS_W1, TS_Y1, TS_G and TS_RHSW, both
   polarities), decided by **TS-1 … TS-5** above.
   - **Validity:** no evidence during AC_FAIL, V_AC < 16 VAC,
     F_SENSE_REF, or T_BLANK (3 cycles after a command on that terminal).
   - **Latency (contract path A′ terms):** REQ low 50 ms + T_BLANK 60 ms +
     acquisition ≤ 1 cycle 20 ms + window 120 ms + classify 100 ms =
     **t0 + 0.35 s** [0.05 + 0.05 + 0.017 + 0.10 + 0.10 = 0.32 s]. The
     window also serves the contract discrimination read (≥ 6 cycles after
     a 3-cycle blank) for TS-2.
   - A **REQ pin read-back** (the GPIO input register) at t0 + 50 ms tells
     a stuck REQ from a downstream stuck EN; a mismatch is TS-3 at once.
   - **There is no direct EN read-back in the contract.** Terminal sense
     is the observable (the recorded gap, §12 5d).
5. **Escalation** (TS-3 at t_D, or TS-4 at t_D = t0 + 0.35 s):
   1. write SET under **ESC-4**: kicks continue only until success, an
      error or the 0.10 s timeout;
   2. **then stop kicking**, at t_K ≤ t_D + 0.10 s ≤ t0 + 0.45 s. The last
      kick is ≤ t_K, so WDO ≤ t_K + t_WDU max 1.84 s (TPS3430;
      power-architecture §5.6);
   3. WDO → OK_ALL low → ARM clears (≤ 6.2 ns). That gives (a) every EN low
      (≤ 3 µs), and (b) **V_DRV off** (its load switch has EN = ARM), which
      removes every TPSI3050's VDDP. VDDH reaches UVLO and VDRV is forced
      low in ≤ 2.75 ms, then the load decays in ≤ 3 ms (power-architecture
      §5.5, path b). Path b does not depend on the EN gate, so it also
      covers a stuck EN_M ("master unavailable");
   4. the next boot fails G1 (SET, or the open intent if the SET write
      failed) → SM_LATCH. **V_DRV stays off.**

**Deadlines (R8-2, R9-2), each a different kind of evidence:**

| # | What | Measured by | 50 Hz [60 Hz] |
|---|---|---|---|
| D1 | **Healthy classification:** a valid TS-1 or TS-2 verdict | onboard TS (firmware log) | **≤ t0 + 0.35 s** [0.32 s] |
| D2 | **Escalation:** kicks stopped (t_K), with SET committed **or** the write timed out or failed (ESC-4). The fail-closed decision t_D comes at the D1 deadline at the latest | WDI edges + NVS log | **≤ t0 + 0.45 s** [0.42 s], hard bound |
| D3 | **Physical cutoff:** switch off, load current decayed = t_K + 1.84 s + 2.75 ms + 3 ms | **independent fixture** at the terminal and switch (not onboard TS, which is resetting) | **≤ t0 + 2.30 s** [2.27 s]; load release + 0.1 s [assumption] = 2.40 s. Scored **with or without valid TS evidence** (TS-4) |
| D4 | **Post-reboot confirmation:** WDO + tRST 0.23 s + boot-to-ADC 0.30 s [E] + one window 0.24 s | onboard TS at G2, logged with the marker | **≤ t0 + 3.1 s** [3.01 s] **when evidence is valid**. Without valid evidence (no AC): "pending", the board stays latched, and D4 is scored when evidence first becomes valid. It is not a timed OFF guarantee |

- **ARM/V_DRV status** (ARM = 0, V_DRV_PG = 0 read at G2) corroborates D3.
  It is **not** evidence of a physical OFF, and **ARM clear alone gets no
  credit**.
- **Onboard TS is unavailable** from the WDO until G2 completes (≤ 0.77 s).
  D3 therefore needs the fixture; D4 is the in-service confirmation.

| Fault | How it is seen | Decision | Cut | Credited by |
|---|---|---|---|---|
| None | TS-1 | no escalation | REQ low (≤ t0 + 53 ms) | D1 |
| Outside power on a terminal | TS-2 | no escalation, no latch | none needed; contract handling | D1 |
| **REQ stuck high** (pin or GPIO) | REQ read-back ≠ 0 at t0 + 50 ms | TS-3 → escalate | ARM clear: path a + path b; marker holds V_DRV off | D2, D3 fixture, D4 |
| **EN stuck high, master healthy** (masked) | REQ read-back = 0; REQ_M low opens Q_M; TS-1 | **no escalation, no WDO** | Q_M open (≤ t0 + 53 ms at the load) | D1. Diagnosis is conditional: the pre-close probe reports `F_STUCK_ON_UNKNOWN` only with the contract signature (below) |
| **EN_x and EN_M stuck high** (master unavailable) | TS-3 persists | escalate | path b only (V_DRV off → VDDH UVLO), held off by the marker | D2, D3, D4 |
| Any fault with no valid evidence (AC absent) | TS-4 | escalate (fail closed) | as above | D2, D3; D4 when evidence returns |
| Output FET shorted, or back-feed | TS-3 persists with V_DRV off | latched | none beyond the master; with Q_M also shorted, none at all | contract FM rows (F_BACKFEED, F_MASTER_SHORT); **not credited**: contract residual |
| ARM latch stuck at 1 | ARM = 1 and V_DRV_PG = 1 at G2 after the WDO | latched | none: one latch feeds both paths | covered by the contract boot proof (F_ARM_STUCK), not by this path |

There is one escalation per ID_FAULT episode; the marker is the latch.
After it the board stays in SM_LATCH, does not escalate again, and kicks
under WD-1…WD-6 after one more WDO (WD-3), so there is no reset loop.

*Noted, not adopted:* a deliberate early WDI edge inside the closed window
would trigger WDO sooner [verify SBVS366A]. It departs from the contract's
kick rules, so it is left to the lead and firmware.

- **Fault record when the UI is unavailable:** the ESC marker and an NVS
  fault-log entry with both raw reads, a UART0 log line, and an HA fault
  entity if Wi-Fi is up.

This stays **firmware-enforced** (BOARD_ID is a compatibility check, not a
hardware interlock). The hardware contribution is the REQ gating, terminal
sense and the WDO → ARM → V_DRV cut, all existing contract paths.

**Live-fault acceptance test (FW-H2; R6-4 … R9-2).** Run first as firmware
HIL with a forced bad read, then at Gate 3 on hardware with Stefan's
authorisation for that revision. The time origin is t0 throughout. **An
independent fixture monitors every terminal voltage and switch current
continuously from t0 to ≥ 10 min after the last reboot**, through any WDO,
reset, the pre-ARM gate and the safe mode. It also records ARM_SET, ARM,
V_DRV and V_DRV_PG on a scope.
- **Start state:** W1 on (EN_W high), a store command active, and an RS
  self-test in progress.
- **Inject:** an ID fault (a fixture strap opened or bridged, or a forced
  bad read in HIL).
- **Record:** REQ_* and their read-back, the WDI edges, the intent and
  marker write times and results, onboard TS per channel, the store
  consumer states (§3.2.1 table), and the RS gate, block and injection
  states.
- **Case 1 (healthy):** D1 met (TS-1); the intent closed; no WDO; store
  consumers safe within the BR-P9 deadline; the self-test aborted with
  the block verified restored; BT1 unaffected; no re-grant until a fresh
  qualification and admission.
- **Case 1o (outside power on W1, fixture feed):** TS-2; no latch, no WDO;
  contract handling.
- **Case 2 (REQ stuck high) and Case 3b (EN_x and EN_M stuck), with the
  fault held throughout:** D2, D3 (fixture) and D4 (onboard). After D3 the
  fixture sees **no re-energisation of any terminal, no ARM_SET pulse and
  V_DRV staying off**, through the reboot and for ≥ 10 min. Exactly one
  escalation WDO plus one WD-3 WDO, then SM_LATCH kicks under WD-4/WD-5.
  Passing on ARM clear
  alone, or on onboard TS alone for D3, fails the case.
- **Case 3a (EN_x stuck, master healthy):** **the no-WDO path is a pass**:
  TS-1 by D1 with Q_M open, and no escalation. The diagnosis is scored in
  two sub-cases, by what the fixture presents (contract §5.7 pre-close
  probe table):
  - **3a-L, a real load on the stuck terminal** (the fixture's E-class
    load, which pulls Rh_sw toward C through the conducting switch): the
    expected signature is TS_RHSW **CONFIRMED_OFF** with Q_M open. Only
    when the fixture records that signature is the case scored: the probe
    must report `F_STUCK_ON_UNKNOWN` and Q_M must never close.
  - **3a-O, an open terminal (no load):** the probe stays in the PROBE band
    (contract "Limit": harmless, no load). **No diagnosis is required.**
    Re-admission proceeds only through the contract pre-close checks. Once
    Q_M closes, the terminal reads FULL with no request, so the contract
    in-service path (A) and the discrimination test must open Q_M within
    the contract deadlines. That is scored against §5.7, not as a
    diagnosis here.
  - If the fixture's TS_RHSW record matches neither signature, the run is
    **void** (fixture fault), not a pass or a fail of the diagnosis.
  - **Observation windows (approval note):** the case-3a signature is
    taken from the **re-admission pre-close probe window** (after TS-1,
    before any Q_M close), not from the D1 verdict. A loaded terminal that
    already reads CONFIRMED_OFF at D1 is classified **TS-3**, not the TS-1
    no-WDO pass, and is scored under that row. The fixture logs every
    TS_RHSW transition through re-admission. For the 3a-O in-service
    check, use W1 or Y1 as the stuck channel; if G is used, score it
    separately under §5.7 / FM3.
- **Case 4 (no valid evidence: AC removed at t0, case-3b fixture):** TS-4
  → escalate; D2 and D3 met on the fixture; after the reboot the board
  stays latched with D4 "pending"; D4 is scored when AC is restored.
- **Case 5:** a crash (forced panic) at t0 + ε, between the intent and the
  SET, and after the SET but before the WDO. Pass: the boot reads not
  verified CLEAR → SM_LATCH; WD-3 → one WDO → WD-4; no re-energisation
  (the t0 + ε case is scored against the ESC-5 residual).
- **Case 6 (storage):** the ESC-1/2/4 injections from the ESC table.
  Pass: kicks stop by D2 in every case, and every boot that cannot verify
  CLEAR latches.
- **Case 7:** a service clear with the fault still present. Pass: one
  deliberate WDO and G4 re-latches. For case 3b the contract residual is
  expected: energised ≤ ≈ 2.1 s during the proof, measured and reported
  against the residual, not passed silently.
**Evidence due at implementation:**
- `board_id_check.py`: a netlist-level calculation of every single-fault
  row at **both rail ends and both tolerance corners**. It scores **each
  read level (probe low and probe high) on every ID pin, and the RB
  level**, against V_IH/V_IL with its margin, and flags the rows that
  depend on the V_OL hold. CI fails on any negative margin, or on any
  in-scope row that does not read invalid.
- A Gate 3 bench item that injects each single fault and records both
  reads and RB. Neither exists yet.
### 4.6 Schematic-freeze holds (none blocks plan approval)

**(a) Pre-freeze evidence.** Datasheet, TRM, schematic or calculation
evidence that must close before the schematic freezes:

| Hold | Owner |
|---|---|
| Stub B permit circuit meets **BR-P1…BR-P9**, with the per-consumer table completed (§3.2.1); designed and reviewed in #9 round 7, drawn at the v0.9 apply | #9 owner |
| Stub C meets **RS-1…RS-12** (§3.3) with INJECT on P0.7 (provisional), or asks for a native pin (then a lead ruling, because native spare is 0) | R_S / H-RS owner |
| #8 assigns U123's spare bits to the RS_ST readbacks | #8 owner |
| **BR-P8 (a) and (b)**: TRM/datasheet IO-mux evidence for GPIO54/55 in every boot mode, and the EFUSE_DIS_PAD_JTAG disposition | electronics + firmware; Stefan (eFuse) |
| **U101 Schmitt V_T+ / V_T− at 3.10–3.60 V** (SCES351Y has rows at 3 V and 4.5 V only; no interpolation): a covering row, a declared limit test, or a change by the §11a owner (§4.1) | electronics; #8 / §11a owner |
| **GPIO24 / VDDPST_SD**: the module supply map, and the pad state through reset, ROM and download, from the S31 datasheet and TRM (§4.1; provisional) | electronics + firmware |
| **TCA6416A V_OL at 3.10–3.60 V** (design-selection hold, §4.5): declared limit test V_OL ≤ 0.40 V at 8 mA, or a TI statement | electronics |
| Contract §11a: PFB_OK pin pull-down 22 kΩ → **39 kΩ** (§4.1) | lead, at the v0.9 apply |
| Firmware: pin map, command rules and expiries, latch before direction, the pseudo-open-drain probe, I²C stall response, bus recovery, BOARD_ID requalification and revocation (including the WDI-withhold escalation), VDDPST_SD gate, TRM IO MUX and ROM checks | hw-firmware (paused) |
| Datasheet checks: BQ25173 CE response, TPS61023 shutdown path and TPS61094 CHG_INH (#9); S31 V_IL/V_IH and pad leakage; SCPS194F RESET and POR | #9; electronics |
| `board_id_check.py` and the PFB_OK budget fixture pass in CI | electronics |
| **Boot timeline** (§4.5): pre-ARM gate (marker + TS) before any ARM_SET, then the proof, then ID and R_S, then the operational ARM_SET; SM_ID / SM_RS / SM_WAIT / SM_LATCH; contract §5.6 text reconciled, including the kick-rule amendment (§12 5e) | lead + firmware + R_S owner + contract owner |
| **FW-H1 ESC marker** (§4.5 ESC-1…ESC-6): record and integrity mechanism, T_RD, T_ESC_TO 0.10 s, the intent record, verified-CLEAR boot rule, and the storage fault-injection tests (live-fault case 6); the service-clear action | firmware; lead + UX (clear action) |
| **FW-H2 Decision table** (§4.5 TS-1…TS-5): the same table at the gate and at runtime, outside power excepted, the masked-EN no-WDO path (diagnosis scored only on the contract signature, cases 3a-L/3a-O), TS-4 fail-closed, and live-fault cases 1–5, 7 | firmware |
| **FW-H3 Safe-mode watchdog** (§4.5 WD-1…WD-6): the provoked, single-use witness (token + WDT_RST, consumed on read), the WD-5 no-feed rule, and the HIL tests: cold entry, MCU-only reset with ARM 0 and 1, reset inside the witness gap, reset after consumption, stale token, WD-6 | firmware; contract owner (§12 5e) |
| **BT1 inhibit vs round 6b** (§3.2.1, settled): #9 round 7 removes B-I1, the reset inhibit and the top-off wait; the DISCH OR goes too unless #9 shows a line-budget need | #9 owner |
| **EN read-back gap** (§4.5): recorded against the contract; terminal sense is the accepted observable (not a plan hold) | contract owner (record only) |

**(b) Post-build Gate 3 captures.** Physical tests of the built board.
They are **not** prerequisites for the freeze or the build, because they
need the hardware they test. Each needs Stefan's authorisation for that
revision.

| Capture | Owner |
|---|---|
| **BR-P8 (c)**: no toggling on GPIO54/55 through reset, ROM, UART download, USB download and an attached JTAG session | electronics + firmware; bench |
| H-PFBIO firmware HAL bit and P-PFB (f)/(g) | firmware; bench |
| BOARD_ID single-fault injection (both reads and RB) | electronics; bench |
| Live ID-fault revocation with outputs, store commands and an RS self-test active; healthy, stuck-REQ and stuck-EN cases with the fault held through the reboot; fixture-measured D3 plus onboard D1/D4 (§4.5) | firmware + electronics; bench |
| Boot-path tests: proof timing, pre-ARM gate, SM_LATCH (no ARM_SET pulse), MCU-only reset while latched, service clear, WDO count, no re-grant, no reset loop (§4.5) | firmware; bench |
| RS-12 acceptance matrix on hardware | R_S owner; bench |

The BOARD_ID no-effect classification is no longer a hold: the lead settled
it in review 7719255669.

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

### 5.1 Milestone 2 implementation notes

- **Land patterns are generated, not drawn by hand.** Every product
  footprint has a `land_pattern` record (maker drawing and revision,
  document, page, pads); `tools/fpgen.py` builds the footprint from it
  and CI checks regeneration (`REGEN_DIFF`) and pad-for-pad agreement
  (`LANDPATTERN`, CI fixtures C23–C25, gate fixtures N51–N51-6). The
  transcription itself is a reviewer check against the cited page;
  `lib-svg/` renders are in the CI artifact. This applies to stock
  sources too: a stock copy is only kept if it equals the maker record.
- **Sourcing.** `lib/catalog.csv` (`tools/lib_catalog.py`) records the
  maker-matched LCSC row, JLC class and stock from the dated snapshot
  `hardware/bom/evidence/jlc-2026-12-14a.json`, with `CATALOG_MAKER`,
  `CATALOG_CLASS` and `CATALOG_DRIFT` in CI (C26, C27). Digi-Key and
  Mouser stock could not be retrieved on 2026-12-14 PT (403 / captcha,
  no API key): Q-M2-1.
- **2a-1 review (#10 7722765708) fixes.** Land-pattern records encode
  copper, solder mask (nsmd margin / smd under-mask / F.Mask aperture)
  and paste (land / window / hold) separately; `LANDPATTERN` checks
  layers, rotation, shape, mask, paste and drawing provenance (fixtures
  N52–N52-10); open paste/via holds become `LIB_HOLD` when the library
  is frozen (L1, N52-10). All YAML goes through `tools/strictyaml.py`
  (true/false only); `PIN_NAME` scans native symbols (N53, N53-2, L2,
  L3). The catalog enumerates the native symbol library, requires exact
  maker identity, query evidence for `not-listed`, and full coverage
  (C26–C31); `single_source` stays `yes` until an exact alternate is
  admitted in `sourcing.yaml`.
- **29c43d4 review (#10 7723368104) fixes.**
  - Land-pattern comparison is per feature, both ways, on every fab layer
    (copper, mask and paste; size, shape and per-layer corner radius).
  - Undeclared artwork on any fab layer fails: copper on any layer,
    inner layers included; mask, paste or Edge.Cuts; and B-side or
    inner-layer pads.
  - Page numbers are checked against each document's page count.
  - Footprint keep-outs are declared in the record. The TPSI3050 DWZ
    isolation barrier is one.
  - `tools/lp_plot.py` plots every footprint to Gerber and compares the
    result with the same record (`LP_PLOT`).
  - Product-library fixtures mutate the committed files without
    regeneration (N54–N55, P-L0/P-L1, CI C34 frozen).
  - The critical-part set is the independent `lib/critical.yaml`.
    Duplicate pins fail (N56–N56-9, L4).
  - The snapshot and the alternates now have strict types (C32–C33).
  - `jlc_fetch` keeps query errors apart from a real empty result
    (F0–F1-10).
  - A step that crashes without a finding code is `STEP_CRASH` (C35).
- **Batches** (#10 planning comment 7722099800): 2a-1 TI footprints and
  small TI symbols; 2a-2 the remaining TI ICs (critical pin tables for
  TCA6416A, ADS7953, TPS3430, TPSI3050); 2a-3 discretes and passives;
  2b drawn mechanical parts and modules; 2c 3D bodies. Deferred: #8
  stub A (H-VA-FAULT), #9 stub B (store) except HSH1840, stub C, TCO1,
  option D/P4/EVE.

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
    weakening severity/pin-map override**, so all exceptions live in
    `waivers.yaml`. Overrides that make a check **stricter** than KiCad's
    default (warning → error, ignore → warning/error, a pin-map cell
    raised) are allowed (lead ruling, #10 milestone-1 rework); the report's
    ignored set must equal the defaults minus the raised rules. Fixtures:
    N13-1…5 (weakening rejected), P0s (stricter accepted);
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
  - for power nets, an **`expected_sources`** set. Each entry is
    owner-tagged and revision-tagged, for example V_BR =
    {`U90 via BRANCH_ON′` (owner #8, stub A rev 10), `U94` (owner #9, stub B
    round 6)}. Each entry also has a `state`, either `declared` (hidden in
    a stub) or `observed` (drawn).
  - **Transition:** when a stub revision is drawn, the same commit changes
    that stub's entries from `declared` to `observed` and bumps the stub
    revision field. The stub sheet carries a `stub_rev` field, and the
    checker requires it to equal the manifest's.
  - for the 165 chain, the order, ending at U123 QH → tail SER → … →
    U27 → MISO.

**`boundary_check.py`** reads the KiCad netlist (`kicad-cli sch export
netlist --format kicadsexpr`) and applies driver rules per net class:

| Class | Rule |
|---|---|
| `push_pull` | exactly **1** endpoint of pin type `output`; pulls only as declared |
| `open_drain` | ≥ 1 `open_collector` endpoint **and** exactly the declared pull resistor(s); no `output` |
| `resistive` | a declared divider or bias node: the resistor endpoints match `ports.yaml`, and there is no `output` unless declared |
| `power` | (1) the visible `power_out` drivers equal the `observed` entries of `expected_sources` **exactly**; (2) every `declared` entry belongs to a stub whose sheet `stub_rev` matches its tag, and that stub is still a placeholder; (3) declared ∪ observed = the full expected set, and declared ∩ observed = ∅; (4) **any `power_out` on a stub placeholder fails**; (5) if nothing is observed, the manifest's PWR_FLAG must exist. The expected set per stub revision is fixed by the owner's port table, so deleting a declaration fails (3). |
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
| N7 | V_BR with one of its two `expected_sources` entries deleted | `POWER_DECL` |
| N7b | an entry marked `observed` while its stub is still a placeholder, or `declared` after it is drawn, or a `stub_rev` mismatch | `POWER_TRANSITION` |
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
- **Candidate evidence (milestone-1 rework).** A fitted row cannot be
  `verified` with a placeholder maker/MPN (n/a, TBD, …), even with an
  `na_reason` (`BOM_EVIDENCE`). DNP rows may carry "n/a" with an
  `na_reason`; mechanical rows need refdes and value only. Candidacy is
  never computed after a failed prerequisite gate: `ci.py` withholds
  `--eligible` and passes the failed steps, which the summary names. It
  also stays false while plan columns are unimplemented
  (`PENDING_SCHEMA`: per-case placement/supply, sheet, variant).
- **Project and source identity (milestone-1 rework 3).** Product ids
  are bound to canonical dir, root and (main) `ports.yaml`; aliases,
  path escapes, symlinks and redirected manifests fail `PROJECT_STATE`
  before any gate runs (C21–C22-3). Each owner-inventory `(net, REF)`
  binds one fully attributed source row (`SOURCE_ATTR`: N46–N46-3), and
  observed endpoints must match the owner-declared refdes, pin and net
  (`SOURCE_ENDPOINT`: N47–N47-4).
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

**(c′) and (b2): settled.** (c′) formally replaces (b2). The lead confirmed
this after rev 4 (noted in review 7719038164).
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
| H-PFBIO | electronics + firmware | **GPIO24** (non-JTAG/USB/LCD) = PFB_OK in the **contract topology** (U98 node 10 k down → U101 → 1 kΩ → pin, pull-down at the pin **39 k**, a contract change), with the corner budget in §4.1. The pin criterion is met; the firmware HAL bit (VDDPST_SD = 3.3 V read-back) and P-PFB (f)/(g) remain. | firmware confirmation (paused) |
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
| **Stub B permits**, BR-P1…BR-P9 | **#9 owner** (round 7) designs; electronics draws at the v0.9 apply | requirements §3.2.1; native ports §3.2.2 | schematic freeze (§4.6) |
| **Stub C injection**, RS-1…RS-12 | **R_S / H-RS owner** | requirements §3.3 | schematic freeze (§4.6) |
| H-STORE-ISET [6b] | Stefan / electronics | R_ISET 1.74 k in the stub BOM | before production |
| O16, O17, O19, O21, O22 | various | conservative footprints and keepouts; flagged [U] | maker data |
| **FAB-TOL** mask and land tolerances (rev-schematic, 88d0620) | electronics + Stefan (fab choice) | land/mask/paste per maker drawing, or the project default where the maker gives none (`mask_note`); README "Fabrication-readiness hold" | confirmed with the chosen fab/assembler (mask registration, minimum mask web, paste rules) before fabrication readiness; not a library gate |
| **SRC-RISK** zero/low-stock frozen parts | lead → block owners | `sourcing_risk` table (#10 7725207014) | before fabrication readiness |
| **S31-PRELIM** S31-1U footprint and pin table from the v0.5 preliminary datasheet | electronics | `Espressif_ESP32-S31-WROOM-1U` record hold; README "Modules and connectors" | re-checked against the released datasheet before fabrication readiness |
| **TC-CLR** TC2030 note 2 (0.51 mm pad-to-track clearance) | electronics | footprint record hold | phase-2 board rule (netclass / custom DRC rule) |
| **TC-PLACE** Tag-Connect placement handoff (be1286c F5): back side, DNP, mating orientation, no paste in the flipped output, 0.51 mm clearance (TC-CLR), cable and alignment access | electronics | `TagConnect_TC2030-IDC-NL` record hold; README batch 2b | phase-2 placement review (fab outputs checked for no B.Paste on J-TC pads) |
| **LIB-DEV-ERJP08** ERJ-P08J103V land is an IPC-7351B 1206 density-B deviation (Panasonic land document not retrievable); verify against Panasonic's recommended land | electronics | `Panasonic_ERJP08` record deviation + hold (lib_check requires both) | fabrication readiness |
| **LIB-2B-DEFER** Mill-Max 0951/J2 (rating below 2.35 A; alternates routed to mechanical), SKRTLAE010, EVQ-P7C01P, VEML7700, ECS-240, STM32L431CBU6, Molex FFC, WAGO, HSH1840, SHT45, F1 clips, AC05, C_BULK, BT1 not yet drawn | electronics (+ lead/mechanical for the J2 choice) | README batch 2b deferral list | before the stable sheets that use them are frozen |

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
   - the **command rules** (direct GPIO writes from the control task,
     never LEDC/RMT/MCPWM; start only after post-reset checks; stop on
     stale inputs; I²C stall > 5 s withdraws them; gap and jitter limits
     from #9, BR-P2);
   - BOARD_ID runtime revocation and the WDI-withhold escalation (§4.5);
   - the boot timeline: the pre-ARM gate before any ARM_SET, no I²C/ID/R_S
     work before the proof commit, kicks independent of ID and R_S,
     SM_ID/SM_RS/SM_WAIT/SM_LATCH, and holds FW-H1 (ESC marker, fail
     closed), FW-H2 (decision table) and FW-H3 (safe-mode watchdog phase)
     (§4.5, §4.6).
2. **#8 owner:**
   - the D22 → D140 rename;
   - the BL_PERMIT companion pin;
   - contract §5 BL_EN_out text;
   - U123's 2 spare bits for the RS_ST readbacks (RADAR_EN stays native).
3. **#9 owner:**
   - designing the stub B permit block to **BR-P1…BR-P9** (§3.2.1) in
     round 7. The native CHG_CMD/DISCH_CMD replace the UI_CHG_INH,
     FW_CHG_OK, PREBOOST_EN and DISCH firmware inputs, subject to #9
     adoption (freeze hold, §4.6);
   - the 6b residuals (READY handoff and re-entry, ranges, BST2);
   - the [6b] ports at the v0.9 apply.
3a. **R_S / H-RS owner:** stub C to **RS-1…RS-12** (§3.3), or a request
    for a native INJECT pin.
4. **Stefan / firmware:** whether to burn EFUSE_DIS_PAD_JTAG at
   provisioning (irreversible).
5. **Lead / Stefan:** the Laird ordering code and price quote for
   H-CR3-ABS.
5a. **Lead:** apply the PFB_OK 39 kΩ contract change at v0.9 (§4.1). The
    BOARD_ID no-effect classification is settled (review 7719255669).
5c. **Settled (lead, rev 8):** B-I1 and the BT1 reset inhibit are
    withdrawn; the DISCH OR survives only if #9 round 7 shows a
    line-budget need; the store-side BT1-first rule stays (§3.2.1). #9
    carries it out.
5d. **Recorded contract gap (contract owner):** there is no direct EN
    read-back. Terminal sense is the accepted in-service observable
    (§4.5). This is not an open decision for this plan.
5e. **Contract owner / lead (rev 8, extended rev 9), at the v0.9 apply:**
    - the §5.6 kick-rule exception for **SM_LATCH and SM_WAIT**:
      WD-1…WD-6 replace "after the proof" in those modes. Kicks only after
      a fresh, single-use witness (a self-provoked WDO: token ∧ WDT_RST =
      1, consumed before the first kick); one provoked WDO otherwise, with
      ARM 0 or 1; **no kick while ARM or V_DRV_PG reads 1**; and the
      no-witness fallback under the same rule;
    - the pre-ARM gate (marker and TS before any ARM_SET, the proof's
      included), ESC-1…ESC-6 (the fail-closed marker) and TS-1…TS-5 (one
      decision table, outside power excepted) as contract text;
    - the ESC-5 exposure (reset before the intent is readable) recorded
      with the double stuck-EN residual;
    - the two residuals in §4.5 (a master that cannot isolate a
      downstream-shorted load; a latent double stuck-EN energised during
      the proof);
    - lead + UX: which service-clear action (UI menu or HA call).
5b. **Freeze holds** are listed in one place, §4.6.
6. A121 land pattern (Acconeer) and JLC DFM acceptance, which decide
   Economic eligibility.
7. **Datasheet checks I still owe:**
   - SN74LVC1G17 **SCES351Y**: the V_OH/V_OL rows at ≤ 100 µA over
     temperature, and the Schmitt V_T+ max / V_T− min at 3.10–3.60 V.
     Only 3 V and 4.5 V rows are given, so this is a pre-freeze hold
     (§4.1, §4.6 (a));
   - S31 v0.6: V_IL/V_IH ratios, pad leakage, and the module's VDDPST_SD
     supply;
   - TCA6416A **SCPS194F** (rev F, read 2026-12-14): V_IH/V_IL ratios,
     I_IH/I_IL, C_io, push-pull pins with no listed pulls, and the PW pin
     order are **checked**. Open: V_OL at 3.10–3.60 V (hold, §4.5), RESET
     threshold, POR and register defaults;
   - TPS3430: WDO during the V_DD ramp (an input to BR-P3; #9 owns the
     permit response).
   - The '123 timing and clear-release behaviour now belong to #9's
     candidate review (BR-P1/P3).
8. S31 datasheet v0.6: the Table 2-1 at-reset / after-reset column split
   (from the rendered PDF), and TRM behaviour of IO MUX across CPU-only
   resets and ROM download.
9. 165 byte-0 contents and which register is the chain tail [U].
10. Native spare GPIO is **0** after rev 5 (GPIO24 PFB_OK, 43 EXP_RST_N,
    54 DISCH_CMD, 55 CHG_CMD, 56 RADAR_EN, 57 RS_ST_BLOCK). Any new native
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
| Library (~64 symbols, ~59 footprints, ~22 drawn; adds U150/U152; no permit or stub C parts), provenance, 3D generation, lib_check, clean-container check | 4–5 |
| Stable schematic: 15 sheets plus the expander, BOARD_ID straps and probe, command-pin ports, TP symbols | 4.5–5.5 |
| Stubs (3), `ports.yaml`, `boundary_check.py` with net-class rules | 1.5 |
| CI workflow, gates, manifest, **P0 + ~30 reason-coded fixtures** (incl. partition airwires, L-I matrix with the main .kicad_dru) | 2.5–3 |
| BOM build (reference level, 3 state fields, 3 tiers), JLC fetch, 4-dimension classification | 1.5–2 |
| Assembly-cost model and report (4 cases × 3 tiers, split rule) | 1–1.5 |
| H-CR3-FS firstsec sweep with refinement of all near-peak maxima and threshold edges, plus the residual budget | 1–1.5 |
| BOARD_ID single-fault check script (`board_id_check.py`) and fixtures | 0.5 |
| **Phase 1 subtotal** | **≈ 16.5–21** |
| Phase 2: outline and zones, datum fixture, stackup verification, placement, zone_check, B17 checks, **L-I rules and fixture**, DRC gate, renders/STEP, mechanical checklist | 6–8 |
| Review fixes (2 rounds est.) | 2–3 |
| **Total** | **≈ 24.5–32** (unchanged from rev 4) |

**Order of work:**
1. CI skeleton and gates with their fixtures;
2. the library;
3. MCU, expander, display, radar and sensor sheets;
4. the power side;
5. the stubs and boundary check;
6. BOM and cost report. The cost report ships with phase 1, because
   Stefan is waiting for it. It can come out **earlier** from bom-v0
   plus the stable-sheet refdes, marked preliminary.
