# Energy-store upsizing study (issue #9), round 3

Status: **planning study. Calculated, not measured.** No contract edits. This revision answers the round-2 review (#9 7711768605, findings F1–F7) under the lead's rulings (#9 7711635215, 7711782989), the UX conditions (#9 7711679764) and the mechanical fit (#9 7711718163).

Author: hw-electronics (claude-opus-5.5), 2026-12-14, about 12:30 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), a lithium-class cell. This study is design input only. Before any LIC goes on a board, it needs the specialist lithium review that the lead sets up (hardware-design skill, "Physical safety and authority"). Nothing here claims the circuit is safe. ERC, DRC and SPICE do not exist yet, because there is no schematic.

**Branch.** `study/store-upsize` was branched from `origin/hw/cr3-radar` @ 22e04ba, and `origin/hw/cr3-radar` @ 53e11f3 is merged in as a reference only. Contract rev 9 is in progress on `hw/cr3-radar`; §9 lists the deltas it needs.

**Model and runs.** These are the builder.mi runs that round 2 asked for; round 2 was provisional on local Docker.
- `hardware/power/store_upsize.py` (v3, stdlib, imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from it unless it is tagged otherwise.
- `hardware/power/store_prices.py` (network: findchips + octopart, exact MPN) writes `store_prices.json` and `.out.md`. Fetched 2026-12-14 12:11 Pacific.
- Both ran on **builder.mi** in Docker `python:3.12-slim` (Python 3.12.16), in containers `elec-store-prices` and `elec-store-model`, both exit 0. sha256: `store_upsize.py` fcef6ac71688…, `store_prices.json` b620ec65cd19…, `store_upsize.out.md` 85343b799b75… (byte-identical to the committed files).
- Reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md`.

**Tags.** **[S]** sourced (primary datasheet, or a distributor listing for stock and price); **[C]** calculated; **[E]** engineering estimate or design choice; **[U]** unverified.

## 0. Verdict

| Requirement (ruling) | Result, HSH1840-3R8857-R at a 3.35 V float, EOL, ACT, 1.232 W, η 0.85, 300 cd/m² | |
|---|---|---|
| **Must:** ≥ 15 min at 15–35 °C | 35/25 °C **18.6 min** (+214 s); 15 °C **16.0 min** (+60 s) | ✓ |
| Must: hold-up overlap bounded (ACT+H) | 15 °C **15.2 min** (+12 s) with BT1 recharging for the whole session | ✓ (thin) |
| **Should:** ≥ 10 min at 5 °C | **13.2 min** | ✓ |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 64–80 s (5–35 °C) | ✓ |
| UX: ≥ 5 min restored in ≤ 10 min dark | EOL 8.5 min restored (DK) | ✓ |
| UX: full ≤ 60 min after a session | EOL 22.8 min (DK); 26.0 min at RX duty 10 % | ✓ |
| UX: cut-off → ≥ 5 min restored ≤ 30 min | EOL 19.3 min; new-max cell **28.4 min** (DK and RX ≤ 10 %) | ✓ |
| UX: runtime at 400 cd/m² (stated, not required) | 35 °C 13.3 min; 15 °C 11.3 min | stated |
| Fit (mechanical #9 7711718163) | No extra depth; vent end and gas path still open (§7) | open |
| Life (H-STORE-LIFE, hold) | Central 4.9 y at 35 °C, floor 1.3 y (§3) | hold |
| Second LIC source (F7) | **None found that reaches 15 min in the slot** (§8) | **lead** |

1. **Float 3.35 V, up from 3.30 V.** At 3.30 V the 15 °C corner fails (14.4 min, −33 s) once the discharge path is modelled (fuse, Q_D and sense: 0.26 Ω). At 3.35 V it passes with +60 s, and +12 s for ACT+H. The cost is life: the central estimate at 35 °C drops from 5.8 to 4.9 y (an extrapolation). A 3.40 V float gives more margin, but it collides with the OV thresholds (§4). The lead rules on the float.
2. **The protection chain is new** (§4). It has independent series charge isolation, three-layer over-voltage, a hardwired NTC charge inhibit, a loaded UV cut-off with a guarded restart, a fuse plus an over-current trip, and every switch fails off when 3V3 is lost.
3. **Recharge (F3).** R_ISET 1.91 kΩ (140/157/175 mA), with the V_BR regulation loop active at the high-K corner in the dark state. It needs FW-2 (defer the BT1 recharge while the store is below V5) and a **bounded-RX rule: dark RX duty ≤ 10 %** while the store is below V5. 20 % passes by only 6 s.
4. **The remaining blocker is outside electronics.** There is no qualified second LIC source (F7), and the vent and gas path is still a mechanical action (F5).

## 1. Load envelope (F1)

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Source |
|---|---|---|
| REST_AWAKE minus its 2 % TX term | 0.6520 | `buffer.py` / contract |
| Radio, FW-TX1: 0.95 × RX 0.394 + 0.05 × TX 1.369 | 0.4427 | contract FW-TX1 |
| Radar AWAKE share | 0.0030 | rev 9 |
| **ACT** | **1.0977** | [C] |
| LED at the 300 cd/m² store cap (78 mA), driver input | 0.639 | [C] (400 cd/m²: 0.852; 40 cd/m²: 0.085) |
| **Store at the cell, 1.232 W set point, η 0.85** | **0.719** | [C]; 647 J per 15 min |
| ACT+H: plus BT1 recharge 0.176 W for the whole session | 0.752 | [C], overlap bound |

- **Converter.** η 0.85 is the TPS63802 worst-case bound used throughout `energy-buffer.md`. The breakeven η for 15 min is 0.701 at 35 °C and 0.803 at 15 °C.
- **Discharge path, new in v3.** The fuse at its maximum (95 mΩ), Q_D (DMG2305UX, 100 mΩ max at V_GS −2.5 V [S DS36196 Rev 8]), the 50 mΩ OC sense and 10 mΩ of traces give R_DIS 0.255 Ω in series with the cell ESR. The UV supervisor senses the cell terminal, ahead of the fuse.
- **ACT+H.** The BT1 recharge physically lasts ≤ 15.6 min, and only after an outage or at boot. Scoring it for the whole session is a bound.

## 2. Runtime envelope at EOL (F1, UX)

EOL = C min × 0.7 and ESR max × 2 [S ELX1491]. Cold factors are interpolated log-linear between Eaton's 25 °C and −25 °C rows [S ELX1491; U in between]. Minutes run from the float minimum to V_RES max, loaded. The ambient is taken as the can temperature, with no self-heating credit. Extract of `out.md` §3:

| Store, float | °C | C F | ESR Ω | **ACT min** | margin | reserve s (40 cd/m²) | 400 cd/m² | ACT+H | η 0.80 | 1.30 W |
|---|---|---|---|---|---|---|---|---|---|---|
| **HSH1840 @3.35 V** | 35 | 476 | 0.140 | **18.6** | +214 s | 80 | 13.3 | 17.7 | 17.4 | 20.6 |
| | 15 | 428 | 0.222 | **16.0** | +60 s | 72 | 11.3 | 15.2 | 14.9 | 17.8 |
| | 5 | 381 | 0.352 | **13.2** (Should ✓) | | 64 | 9.0 | 12.5 | 12.3 | 14.9 |
| | −15 | 286 | 0.883 | 7.0 (best effort) | | 48 | 3.9 | 6.4 | 6.3 | 8.2 |
| HSH1840 @3.30 V | 15 | 428 | 0.222 | **14.4 ✗** | −33 s | 72 | 10.1 | 13.7 | 13.5 | 16.1 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | 17.6 [C, `out.md`] | | 72 | | | | |
| HSH1840 + HS1225 @3.35 V | 15 | 489 | 0.164 | 18.8 | +230 s | 82 | 13.4 | 17.9 | 17.6 | 20.9 |
| | 5 | 435 | 0.260 | 15.9 | | 73 | 11.1 | 15.1 | 14.8 | 17.8 |

- **400 cd/m².** It does not meet 15 min at any temperature on one HSH1840 (13.3 min at 35 °C). This supports UX's 300 cd/m² store cap.
- **η 0.80 at 15 °C** gives 14.9 min, so the Must depends on the η 0.85 bound. A measured TPS63802 efficiency floor at 2.6–3.4 V in and 0.6 W out is a bench gate (§11).
- **HSH1840 + HS1225** (the reserved second cell, which fits per mechanical) would turn every margin comfortable and meet 15 min even at 5 °C. Keep it as the margin option if the bench η or the cold data disappoint.
- **Cold.** Sun Peaks gives 7.0 min at −15 °C, so the UI runs on the store for less time; heating and cooling are unaffected (DU7). Charging is blocked below 5 °C at the can (§4.4).

## 3. Ageing (F2: hold H-STORE-LIFE)

Per the lead's ruling, life is a hold and not scored here. Eaton publishes only the 1000 h endpoint (3.8 V, 70 °C, ΔC ≤ 30 %, ESR ≤ 200 %) [S ELX1491]. The figures below are an extrapolation, not an assurance: ×2 per 10 °C, and ×2 per k volts below 3.8 V at the float maximum.

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.30 V | central 0.212 V | 11.6 y | 5.8 | 2.9 |
| **3.35 V** | central 0.212 V | **9.9** | **4.9** | **2.5** |
| 3.35 V | weak 0.33 V [E] | 6.1 | 3.1 | 1.5 |
| any | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.40 V | central | 8.4 | 4.2 | 2.1 |

Closing the hold needs Eaton's life-versus-voltage data (FAE question E-1) or an accelerated test, so the service alert carries the risk in the meantime.

## 4. Protection design (F4, F5)

### 4.1 Block diagram

```
                                   3V3 (MCU domain, BT1-held) ── pull-ups for CHG_ALLOW and STORE_ON gates
                                     │
 V_BR ─┬─[TPS61023 boost, EN = CHG_ALLOW ∧ ¬OV2, true disconnect]─ V_PRE 3.76 V
       │                                                        │
       │                     [BQ25173 linear CC/CV, /CE = ¬CHG_ALLOW, ISET = R_ISET 1.91 k ‖ V_BR-loop FET]
       │                                                        │ VOUT (float 3.35 V via FB)
       │                                         [Q_CI: 2 × DMG2305UX back-to-back, common source,
       │                                          gate pulled to source; N-FET on from CHG_ALLOW]
       │                                                        │
       │                                                        ●── CELL_F (fused side)
       │                                                        │
       │                                         [F1: SF-1206F150-2, 1.5 A, 50 A IR] ← on the cell + pad
       │                                                        │
       │                                              ┌───── CELL+ ── HSH1840 (+NTC bead on the can, −x flank)
       │                                              │          │
       │                    U_UV TPS3840PL26 (VDD = CELL+) ──── RESET_UV (high = cell OK)
       │                    U_OV2 TPS3840PL34 (VDD = CELL+) ─── OV2 (high = over-voltage) → N-FETs pull TPS61023 EN and TPS63802 EN low
       │                    TPS22917 (EN from 3V3) → sense divider → TLV7042 V_OK/OV1 + ADS7953 CH13
       │
       │       CELL_F ── R_SENSE 50 mΩ ── [Q_D: DMG2305UX, gate pulled to source]
       │                     │                  │ ON only if  N1(RESET_UV) and N2(STORE_ON) are both on (series stack)
       │                TLV7041 OC (0.6 A) → U_UV MR (forces RESET_UV low, CT retry)
       │                                        │
       └──────────[TPS63802 buck-boost, MODE tied to AGND (PFM), EN = U94 term ∧ ¬OV2]──┘
                                 output → V_BR (behind Q90/Q90B, which block VBUCK)

 CHG_ALLOW = open-drain wired-AND, 3V3 pull-up:
             V_OK (TLV7042 + REF35, cell ≥ 2.515 V) ∧ ¬OV1 (cell < 3.50 V) ∧ NTC ≥ 5 °C (rising, 3 K hyst)
             ∧ NTC ≤ 55 °C ∧ ¬STORE_ON (no charge while discharging) ∧ FW CHG_EN (GPIO, default low)
```

- **Unpowered states.** Without 3V3, CHG_ALLOW and STORE_ON are low, so Q_CI, Q_D and the TPS61023 are off. The cell sees only the two TPS3840s (0.7 µA max each [S SNVSB03E]) and the switch leakages.
- **NTC.** It is a 10 k epoxy bead (EPCOS B57861S0103F040) on the can, as mechanical placed it. A divider from 3V3 feeds two TLV7042 comparators and ADC CH11. An open sensor reads cold, and a shorted sensor reads hot; both inhibit charging.
- **RESET_UV to firmware.** An N-FET buffers it into an open-drain line with a 3V3 pull-up, so the cell-domain level (up to 3.68 V) never reaches a GPIO.

### 4.2 Thresholds (`out.md` §2)

| Function | Part | Threshold, worst case [C from S] | Margin |
|---|---|---|---|
| Float (CV) | BQ25173 FB ±1 %, 0.1 % divider | **3.310–3.390 V** | |
| OV1 (opens Q_CI, /CE) | TLV7042 + REF35250 | 3.480–3.540 V | +90 mV over the float max |
| OV2 (independent, cell-powered) | TPS3840PL34 (VIT− 3.40 ±1.5 %, VHYS 175–225 mV) | fires 3.524–3.676 V | +134 mV over the float max; 124 mV under the 3.8 V rating |
| TPS61023 V_PRE | VREF ±2.5 % + PFM offset bound | 3.659–3.901 V | headroom to the float max 0.268 V ≥ VSLEEPZ 0.255 V |
| UV (loaded, cell terminal) | TPS3840PL26 | trip 2.561–2.639 V; release 2.636–2.764 V | +61 mV over the 2.5 V rated minimum |
| V_OK (charge permitted) | TLV7042 + REF35250 | 2.501–2.544 V | 17 mV below the UV trip minimum, so a normal cut-off always recharges |
| V_RES (end of the counted session) | firmware, ADC ±1 % | 2.67 V | reserve 64–80 s at 40 cd/m² |
| NTC charge window | TLV7042 | enable ≥ 5 °C (off < 2 °C); off > 55 °C | [E]; the cold limit is Eaton FAE E-3 |
| OC trip | TLV7041 + 50 mΩ | 0.6 A nominal [E] | normal maximum 0.294 A |

- **OV1 and OV2 overlap** (OV1 max 3.540 V, OV2 min 3.524 V). That is acceptable: either one stops charging, and they share no part.
- **OV2 latches in practice.** It releases at VIT− (3.349–3.451 V), so a cell that tripped OV2 may stay blocked until it discharges below that. That only happens after a fault, which is the wanted behaviour.
- **Why not 3.40 V.** The float maximum would be 3.441 V, which collides with OV1 and OV2 unless both move up, and that leaves under 100 mV to the 3.8 V rating.

### 4.3 Reverse-current isolation (F5)

| Path | What blocks it | Off when 3V3 is lost? |
|---|---|---|
| Cell → BQ25173 OUT → IN (backward through the charger) | Q_CI back-to-back (body diodes opposed); BQ25173 reverse blocking [S SLUSDY6] | yes (Q_CI) |
| V_PRE → V_BR (backward through the boost) | TPS61023 true disconnect in shutdown [S SLVSF14B] | yes (EN low) |
| V_BR → TPS63802 → Q_D body diode → cell (backfeed bypassing the charger) | **Q_D does not block this**: its body diode conducts from the TPS63802 input into the cell. Blocked by the TPS63802 itself: disabled = load disconnect (≤ 600 nA [S SLVSEU9D 7.5]); enabled with MODE low = PFM, no negative current. Reverse current exists only in forced PWM, MODE high [S SLVSEU9D 9.4.1.1]. Backstop: OV2 disables the TPS63802 | yes (EN low) |
| Cell → V_BR with Q_D off | Q_D body diode is reverse-biased (source at the cell) | yes |
| Store → VBUCK / 24 VAC side | Q90/Q90B (contract) | n/a |
| Sense divider leakage | TPS22917 off without 3V3 | yes |

The FMEA rows "MODE pin open" and "TPS63802 output short" cover the single faults in this table.

### 4.4 Failure modes against mitigations

| # | Failure | Effect without mitigation | Mitigation (independent layers) | Residual |
|---|---|---|---|---|
| 1 | BQ25173 pass FET short | cell → V_PRE 3.90 V max | OV1 opens Q_CI; OV2 disables the TPS61023 | needs 3 faults to overcharge |
| 2 | Q_CI short | none on its own | /CE, OV1, OV2 | |
| 3 | TPS61023 FB open (its OVP 5.5–6 V) | V_PRE up to 6 V into the BQ25173 | BQ25173 CV; OV1 (Q_CI, /CE); OV2 (TPS61023 EN) | BQ25173 IN rating to confirm [U] |
| 4 | OV1 comparator or REF35 failure | loses one OV layer | BQ25173 CV + OV2 (separate supervisor, cell-powered) | |
| 5 | Firmware hung with CHG_EN high | charging is not stopped by FW | CV + OV1 + OV2 + NTC are all hardwired | |
| 6 | NTC open / short | cold charging / missed hot | open reads cold, short reads hot → both inhibit; ADC plausibility check | |
| 7 | NTC detached from the can | reads board temperature | mechanical retention + firmware ADC cross-check against the board sensor [E] | bench check |
| 8 | Charging below 5 °C (lithium plating) | cell damage, internal short | hardwired cold inhibit | Eaton cold-charge limit [U, E-3] |
| 9 | Over-discharge under load | below the 2.5 V rating | loaded UV trip 2.561 V min at the terminal opens Q_D | |
| 10 | UV rebound cycling (OCV recovers above the release) | repeated short sessions | STORE_ON is latched low by firmware after a RESET_UV event until the cell ≥ V5; without firmware, cycling stays above the loaded trip | §4.5 |
| 11 | Long unpowered storage below the rating | self-discharge below 2.5 V | V_OK hard-blocks charging below 2.50 V min; service alert | §4.6 |
| 12 | Short after the fuse | cell short | fuse clears in 0.07–4 ms (§5) | |
| 13 | Soft fault (converter-limited, < 1.5 A) | hours of drain, heating | OC trip → Q_D off, retry with the CT delay; second trip latches STORE_ON low | |
| 14 | Short ahead of the fuse | 92 A, not interrupted | layout rule: fuse on the cell + pad, no copper under the can, conformal spacing [E] | |
| 15 | Q_D short | discharge not switchable | fuse + OC trip cannot open it; UV trip cannot either → the TPS63802 EN term and the U94 contract term stop the load | dual fault to over-discharge |
| 16 | TPS63802 MODE high or floating (forced PWM; floating is prohibited [S SLVSEU9D pin table]) | reverse current V_BR → TPS63802 → Q_D body diode → cell, bypassing Q_CI and the charger | MODE tied to AGND (pin 3, adjacent) with no resistor; a bridge to EN (pin 1) pulls EN low = safe; **OV2 disables the TPS63802** (load disconnect); OV1 raises a firmware event that drops the U94 term | dual fault (MODE high + OV2 failed) and then firmware |
| 17 | 3V3 loss | | all switches off (§4.1) | |
| 18 | Cell internal fault, venting | gas and electrolyte | vent and gas path (§7) | mechanical |
| 19 | Over-temperature in a hot wall box | accelerated ageing, venting | NTC hot inhibit 55 °C; Eaton T_max 70 °C [S] | life hold |

**Row 16 note.** In forced PWM the TPS63802 can run negative current, taking it from V_BR and pushing it into the cell [S SLVSEU9D 9.4.1.1]. That path bypasses Q_CI, the charger and OV1, and Q_D cannot stop it, because its body diode conducts into the cell even when Q_D is off. Round 3 handles it three ways:
1. **MODE is tied straight to AGND.** MODE (pin 2) sits between EN (pin 1) and AGND (pin 3), and a bridge to EN pulls EN low, which is safe.
2. **OV2 also pulls the TPS63802 EN low** through its own N-FET. In shutdown the converter disconnects the load, so the backfeed stops at 3.524–3.676 V with no firmware involved.
3. **OV1 trips first** (3.48–3.54 V) and firmware drops the U94 term.

The size of the reverse current is not published [U]. A back-to-back Q_D would block this path in hardware too, but it adds 100 mΩ to the discharge path and costs about 10 s at the 15 °C corner [E, scaled from the R_DIS delta], so I did not choose it.

### 4.5 Restart from a low cell

1. A UV trip asserts RESET_UV and opens Q_D. Firmware sees RESET_UV, latches STORE_ON low and moves the UI to line-only.
2. The cell recovers OCV (ESR × I is about 40–100 mV), possibly above the release threshold. That is harmless, because Q_D also needs STORE_ON.
3. Charging resumes automatically: the trip minimum (2.561 V) is above V_OK max (2.544 V).
4. Firmware sets STORE_ON again only when the ADC reads ≥ V5 (≈ 2.90 V at EOL) **and** the RESET_UV line is high.
5. **Boot with a low cell:** STORE_ON defaults low (GPIO pull-down, `FW-3`), and the same rule applies.

### 4.6 Storage, shipping and long outages (`out.md` §6)

Leakage at Eaton's 72 h figure (70 µA [S], a bound; the long-term figure is [U]) plus 2 µA from the board:

| Start | Days to V_OK max (2.544 V), new | EOL |
|---|---|---|
| float min 3.31 V | 84 | 59 |
| shipped at 3.0 V | 50 | 35 |
| right after a UV cut-off | 1.9 | 1.3 |

Policy [E, for the lithium review]:
- Ship isolated at about 3.0 V. Without 3V3, every switch is off.
- Label an install-by date (proposal: 30 days, until Eaton gives the long-term self-discharge).
- **Below V_OK, the hardware refuses to charge.** Firmware raises the service alert: on the device, "Backup power cell needs service · Heating and cooling still work"; in Home Assistant, the UX text from #9 7711679764.
- Replace the cell unless Eaton approves a recovery charge (E-4).
- Consequence: a chalet with its power off for more than a few weeks after a session that ended near the cut-off may come back needing a cell. Heating and cooling are not affected. UX and the lead should know this.

## 5. Fuse clearing (F5)

Bourns SF-1206F150-2 [S datasheet REV. J 04/21]:
- 1.5 A, 63 VDC, interrupting rating 50 A.
- Melting I²t 0.144 A²s at 10 × In.
- Cold R 76 mΩ ±25 %.
- 200 % clears in ≤ 60 s; 100 % holds for ≥ 4 h.
- −20…+105 °C.

| Case | V | Loop mΩ | Prospective A | vs 50 A IR | Melt |
|---|---|---|---|---|---|
| Hard short after the fuse, OV2 max, ESR min [E] | 3.676 | 97 | 37.9 | OK | 0.10 ms |
| Same, ESR 0.25 × max (stress) | 3.676 | 80 | 46.2 | OK (8 % margin) | 0.07 ms |
| Float min, EOL ESR | 3.310 | 240 | 13.8 | OK | 0.76 ms |
| 5 °C, EOL, cell at 2.7 V | 2.700 | 452 | 6.0 | OK | 4.0 ms |
| Short after Q_D | 3.676 | 197 | 18.7 | OK | 0.41 ms |
| **Short ahead of the fuse** | 3.676 | 40 | 91.9 | **exceeds** | — (layout rule) |

- **Normal current.** The maximum is 0.294 A (ACT+H at the UV trip): 20 % of rating, inside the 100 % hold rating with derating to 70 °C [E].
- **Inrush.** The TPS63802 soft-starts. Charging its 10 µF input through Q_D puts 3.4 × 10⁻⁴ A²s on the fuse, far below the melting I²t.
- **Below the fuse's range.** The fuse is rated to −20 °C and the cell to −25 °C; Sun Peaks cold soak is −15 °C, so that is OK.
- **Soft faults below 1.5 A** do not clear the fuse; the TPS63802 limits as a current source [S SLVSEU9D 9.4.2.1]. The OC trip covers them (§4.4 row 13).
- **Not yet done.** The prospective-current case depends on an ESR minimum that Eaton does not publish [U]. Ask Eaton for the short-circuit current (E-5), or bench-measure it under the lithium review.

## 6. Recharge (F3)

`out.md` §5. V_BR → TPS61023 (V_PRE 3.76 V) → BQ25173 (R_ISET 1.91 kΩ: **140/157/175 mA** [C, K_ISET 270/300/330 S SLUSDY6]) → Q_CI → fuse → cell.

- **104 mA, the round-2 finding.** It came from the old pre-boost limit and no longer applies. The charger current now comes from the cut-off target: the guaranteed minimum must be ≥ 139 mA, which restores 5 min from a cut-off in 30 min on a new maximum-C cell.
- **Branch.**
  - At the high-K corner the charger asks for 0.243 A from V_BR. The dark state (DK, 1.232 W) has only 0.223 A available.
  - The V_BR loop holds V_BR at 3.25 V by pulling ISET down. This is by design, but loop stability is a gate: SPICE, then bench (EL-1).
  - With the loop failed, the draw is 0.268 A at 3.0 V, which is ≤ I_OS max (§9).
- **FW-2.** Defer the BT1 hold-up recharge while the store is below V5. Without FW-2, at continuous dark RX, cut-off → V5 takes **78.9 min** (the round-2 F3 case).
- **Bounded RX (ruled).** Dark-state RX duty while the store is below V5:

| RX duty D | EOL: (a) restored after 10 min dark | (b) session end → full | (c) cut-off → V5 | new-max (c) | Pass |
|---|---|---|---|---|---|
| contract DK (2 % TX) | 8.5 min | 22.8 | 19.3 | 28.4 | ✓ |
| 10 % | 8.0 | 26.0 | 19.3 | 28.4 | ✓ |
| 20 % | 7.8 | 28.0 | 20.3 | 29.9 | ✓ (6 s) |
| 30 % | 7.5 | 30.4 | 21.6 | **31.8** | ✗ |

Rules and results:
- **Proposed FW rule: D ≤ 10 %** while the store is below V5 and the screen is dark. 20 % is the edge.
- New-max cells are already UX-full at the end of a session (they end above V15).
- At 5 °C (charging enabled at ≥ 5 °C), EOL, cut-off → 5 min restored takes 20.9 min.

## 7. Vent and gas path (F5; for mechanical)

From mechanical (#9 7711718163): the HSH1840 body sits at y −28…+14; the vent end is unknown; plan on ≥ 3 mm. Vent at −y leaves 3.0 mm to the board strip and points at the lower-right boss, anchor and the B17 radar tab. Vent at +y leaves 1.0 mm to the slot end.

**Requirement (electronics):**
1. **V-1.** The vent end needs ≥ 3 mm clear plus tolerance (the Eaton value is [U], E-6). With 1.0 mm, **+y is not acceptable**. −y is acceptable only if the items in V-2 move or are shielded.
2. **V-2.** No copper, terminals, wiring, the radar tab or the 24 VAC side in the direct gas path for 10 mm [E]. The −y direction currently fails this: the B17 radar tab and the anchor.
3. **V-3.** Provide a relief path to outside the enclosure that does not pass over the 24 VAC terminal block or the wall-cavity wiring. Material near the vent: UL94 V-0.
4. **V-4.** Keep the PVC sleeve intact, and fit no adhesive or foam over the vent.
5. **V-5.** The NTC bead stays on the −x flank at y ≈ −7 (mechanical), away from the vent end.
6. **Conflict for the lead.** The lead suggested relieving into the wall cavity. The reviewer's rule is "away from wiring and ignition sources", and the wall cavity has the thermostat wiring. Electronics can't resolve this; it needs a ruling and the lithium reviewer.

## 8. Sourcing (F7)

Snapshot 2026-12-14 12:11 Pacific (findchips + octopart, exact MPN, authorised only; listings, not quotes). From `out.md` §8:

| MPN | Role | Authorised stock | @1 | @10 | @100 | Note |
|---|---|---|---|---|---|---|
| **HSH1840-3R8857-R** | cell | **414** (Mouser 374, TTI 40) | $26.32 | $17.68 | $17.67 | factory MOQ 480, 27 wk 5 d |
| HS1225-3R8127-R | margin cell | 24 | $21.81 | $15.81 | no | |
| HSH1630-3R8457-R | (Eaton, smaller) | 520 (Newark 480) | $13.37 | $8.90 | $8.88 | not a second source |
| TPS63802DLAR | discharge converter | 21,984 | $3.40 | $2.55 | $2.10 | |
| TPS61023DRLR | pre-boost | 22,347 | $1.07 | $0.67 | $0.80 | |
| BQ25173DSGR | charger | **0 authorised** (brokers only) | | | | [U]: ti.com direct; EL-3 |
| TPS3840PL26DBVR | UV | 1,654 (Mouser) | $0.84 | $0.71 | $0.70 | |
| TPS3840PL34DBVR | OV2 | 1,387 (Mouser) | $0.84 | $0.71 | $0.70 | |
| TLV7042DDFR | V_OK/OV1/NTC | 18,142 | $1.86 | $1.36 | $1.11 | |
| TLV7041DBVR | OC | 9,740 | $0.67 | $0.41 | $0.36 | |
| REF35250QDBVR | reference | **0 authorised** (brokers) | | | | [U]; REF3325AIDBZR (9,022) is an alternate if the V_OK tolerance is recomputed |
| DMG2305UX-7 | Q_D, Q_CI ×2 | 150,247 | $0.08 | $0.08 | $0.08 | replaces PMV27UPEAR (0 authorised, 53 wk) |
| TPS22917DBVR | sense switch | 2,134 (TME) | $0.43 | $0.32 | $0.27 | TPS22918DBVR (17,994) is an alternate |
| SF-1206F150-2 | fuse | 21,906 | $0.57 | $0.54 | $0.34 | |
| B57861S0103F040 | NTC bead | 253,741 | $1.40 | $0.92 | $0.76 | |

**Second LIC source (F7): none qualifies.** The ruling asks for a second lithium-ion-capacitor source; there is no EDLC fallback. Exact-MPN results at authorised distributors:
- **VinaTech VEL13353R8257G** (250 F): 0 in stock, and 9.4 min at 3.6 V in round 2. It does not reach 15 min alone.
- **VinaTech VEL10303R8107G** (100 F): 220 in stock. Too small.
- **Taiyo Yuden LIC1840RS3R8107** (100 F): 20 at Verical, non-preferred. Too small.
- **Candidates to qualify, all [U].** VinaTech's larger VEL cans, Taiyo LIC2540R (Ø25, does not fit the slot), JM Energy and Musashi ULTIMO (prismatic, does not fit).
- **2 × VEL13353 in the back band** is not modelled; it needs mechanical fit data and stock.

**Lead decision (L-1):**
- (a) accept Eaton single source, with a buffer stock and a last-time-buy watch;
- (b) allow a second source that needs a larger enclosure; or
- (c) ask me to model 2 × VEL13353 if mechanical finds room.

## 9. VA and contract rev 9 deltas (F4, F5)

`out.md` §7. These are deltas for the rev 9 owner; no contract edits here.

- **Inrush.** +54 µF on V_BR adds +0.48–0.63 ms at the U90 enable (I_OS 392–303 mA). The V_PRE capacitors are not charged at the enable, because the TPS61023 is a true disconnect until CHG_ALLOW.
- **First second.** SHED holds U90 off, so the store chain draws nothing from the line. The new always-on 3V3 load is **0.35 mW** (0.106 mA): comparators, REF35 and the NTC divider.
- **H-VA-FAULT.** No change beyond the 3V3 term.
  - The branch is billed at I_OS max, and every new part sits behind U90.
  - A TPS61023 or TPS63802 input short is a V_BR short.
  - A TPS63802 reverse fault draws from V_BR, which is inside the I_OS billing; Q90/Q90B block VBUCK.
- **Rev 9 items that change:**
  1. V_RES → 2.67 V.
  2. STORE_OK → the TPS3840PL26 trip (2.561–2.639 V, loaded).
  3. U94 → TPS63802 (MODE tied to AGND; EN = the U94 term ∧ ¬OV2). Q_D is on only while RESET_UV ∧ STORE_ON.
  4. Store debit per enable from C 476–1020 F at 2.67–3.39 V.
  5. The 3V3 load term above.
  6. The charger branch: TPS61023 + BQ25173 at R_ISET 1.91 k, with the V_BR loop.

## 10. Holds and open questions

**Holds (ruled):** H-STORE-LIFE (§3) and H-SHIP-UN3508 (0.97 Wh > 0.3 Wh; shipping class [U]).

**Lead**
- L-1: Second LIC source (§8).
- L-2: Float 3.35 V (recommended) against 3.30 V, which fails the 15 °C Must by 33 s.
- L-3: The wall-cavity relief conflict (§7, V-6).
- L-4: Who owns rev 9 (§9).
- L-5: The lithium specialist review: scope and who does it.

**Reviewer**
- R-1: Accept the row-16 mitigation: the MODE tie plus OV2 disabling the TPS63802. The alternative is a back-to-back Q_D, which costs about 10 s at 15 °C.

**Mechanical**
- M-1: Vent end of the exact HSH1840 can (+y or −y), with clearance against V-1.
- M-2: The gas path, V-2 and V-3: relocate or shield the B17 radar tab and the anchor if the vent faces −y; define the relief opening; specify V-0 material.
- M-3: NTC bead retention on the can (FMEA row 7).
- M-4: Back-band room for HS1225 (fits) or for 2 × VEL13353 (L-1 c).

**UX**
- UX-1: The storage and long-outage consequence in §4.6, and whether the service alert covers it.
- UX-2: 400 cd/m² gives 13.3 min. Confirm the 300 cd/m² store cap stays.

**FW**
- FW-2: Defer the BT1 recharge while the store is below V5.
- FW-4: Bounded RX, D ≤ 10 % in the dark while the store is below V5.
- FW-3: STORE_ON and CHG_EN default low (pull-downs); latch STORE_ON after a UV or second OC event; re-enable at ≥ V5 with RESET_UV high.
- FW-5: NTC plausibility against the board sensor; firmware discharge block below −25 °C.

**Eaton FAE (sendable as is)**
> For HSH1840-3R8857-R:
> - E-1: capacitance fade and ESR growth versus float voltage (3.2–3.5 V) and temperature (25–45 °C), or the voltage acceleration factor;
> - E-2: long-term self-discharge, and the recommended storage voltage and temperature range;
> - E-3: minimum charge temperature and charge current below 10 °C;
> - E-4: whether a cell below 2.5 V (or below 2.2 V) may be recovered, and how;
> - E-5: minimum ESR, or the short-circuit current at 25 °C and 3.8 V;
> - E-6: vent location (end), required clearance above the vent, and vent opening pressure;
> - E-7: lifecycle status and the production lead time for 500 / 5000 pieces.

**Electronics (mine)**
- EL-1: SPICE of the V_BR loop and the TPS61023/BQ25173 chain, on builder.
- EL-3: Authorised stock for BQ25173DSGR and REF35250QDBVR (TI direct), or the alternates.
- EL-4: Reconcile the dark headroom with `buffer.py` LIM_DARK. The loop is active at the high-K corner.
- EL-5: Recompute V_OK with REF3325 if REF35 can't be sourced.
- EL-6: OC trip tolerance, from the TLV7041 offset over 30 mV.
- EL-7: Confirm the BQ25173 IN abs max against the TPS61023 OVP (FMEA row 3).

## 11. Evidence and limits

- Everything here is calculation, run on builder.mi in Docker. There are no bench measurements, no SPICE, no schematic and no ERC/DRC.
- Life beyond Eaton's 1000 h endpoint is extrapolated. Cold capacitance and ESR between 25 °C and −25 °C are interpolated.
- η 0.85 is a bound, not a measurement. The 15 °C Must has 60 s of margin, which disappears at η 0.80.
- The fuse case depends on an unpublished ESR minimum.
- Price and stock are a dated snapshot of listings, not quotes.
- **Bench gates for the prototype test plan, all under Stefan's approval and the lithium review:**
  1. TPS63802 η at 2.6–3.4 V in;
  2. runtime at 15 °C;
  3. V_BR loop stability;
  4. the UV, OV1, OV2, V_OK and NTC trip points;
  5. the OC trip;
  6. the MODE-tie check;
  7. a fuse short-circuit test on a sacrificial cell only, in a specialist setting.
