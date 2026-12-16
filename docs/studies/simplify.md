# Simplification study (issue #17)

Status: **plan_review, round 2.** This round reworks round 1 against review 7756400127 and lead ruling
7756410489:

- U0 (no UI store) and H0 (no hold-up) are the design. U1/H1 appear only in Appendix A.
- KISS: no new discrete logic and no hardware VA monitor.
- Datasheet worst-case values are used wherever a datasheet gives one.

This is a calculation and research study only. Nothing has been built or measured, and no KiCad file
was changed.

Evidence tags:
- **[S]** primary datasheet;
- **[C]** an earlier project calculation or bom-v0 row (cited);
- **[M]** this study's model, run on builder.mi (§14);
- **[E]** estimate, to be replaced by bench data or a schematic choice.

## 1. Short answer

- **Parts:** 553 placed parts today (rev 11f) → **160** proposed, plus 2 fuse clips and the radar
  absorber. That is −393 [M BOM]. The not-yet-built #9 LIC store (~180) is not counted on either side.
  Optional GPIO expander/ADC: +7.
- **Parts cost:** about $302 → **$136 per unit at qty 10**, and $244 → $123 at qty 100. That is −$166
  and −$121 [M BOM]; parts only, no fees.
- **Front end:**
  - F1 T0.25 A, then R_S 8.2 Ω (the BOM part), then one packaged bridge (MB2S), then the SM15T56CAY TVS
    and the 330 µF bulk cap (BOM part);
  - then an **LM5164** 100 V buck. The LM5169 cannot carry the S31 TX peak (§5.2).
  - With no overvoltage cutoff, no count/SAG/CONF logic and no hardware RMS monitor, about 120 parts
    from #8 go away.
- **Screen, no UI store (flag for Stefan):**
  - To keep worst-case steady draw ≤ 3.25 VA with every load at maximum, one resistor caps the backlight
    at **170 cd/m² guaranteed** (worst panel, worst driver tolerance). That is **32 % below the 250 target**,
    beyond the ~20 % the lead asked me to flag. A typical unit gives about 267 cd/m² (§4.1).
  - At the worst corner the 2.0 VA design draw supports almost **no continuous backlight**: 13 cd/m²
    with Wi-Fi quiet, 0 with heavy Wi-Fi. A typical unit supports 49–196 cd/m² (§4.2).
  - **Plainly:** the screen wakes at full (capped) brightness. At the worst corner that lasts about
    13 s with heavy Wi-Fi or 18 s with quiet Wi-Fi, starting from idle; a typical unit lasts about 57 s.
    After that, a continuing session has to dim. At the worst corner it dims to nearly off. A wake soon
    after the last one starts with less than the full burst.
- **Faults (flag for Stefan):** a soft internal fault behind the buck can draw **~11–12 VA**
  indefinitely at 24–33 VAC. The 0.25 A fuse does not reliably clear it (§5.6).
  - At Sun Peaks, one faulted unit plus four healthy units (~20 VA) is over the ZSR106's 16 VA design
    limit. The ZSR's resettable fuse might then trip, dropping heat to every zone **and** the
    external low-limits, which share that 24 V. This is an open site-acceptance item.
- **Power cuts:**
  - The bulk cap carries the board for 5–86 ms, then every output turns off on its own
    (driver undervoltage).
  - There is no guaranteed last-gasp message. Settings are written when they change.
  - Cooling restarts only after the compressor minimum-off, counted from the latest plausible dropout.

## 2. The philosophy applied

From #17, hardware protects only against **fire, shock and equipment damage**, using standard parts:

- a fuse, a TVS and a series resistor;
- a supervisor with watchdog;
- the TI isolated-switch reference circuit per output;
- one W1/Y1 hardware interlock.

Firmware owns the VA budget, sense checks and alerts. There is no custom logic for double faults or
nuisance single faults.

KISS (Stefan, 2026-12-15): where an IC does the job, use it with the maker's reference circuit. Lifecycle
(EOL/NRND) blocks a part. Stock does not.

## 3. Block inventory and trade-off

The "today" counts reconcile to 553 (§10). Blocks whose rows hide passives in the bom-v0 MISC lumps are
allocated [E].

| # | Block today | Parts now → proposed | Protects against | Likelihood | Consequence if removed | Standard alternative used |
|---|---|---|---|---|---|---|
| 1 | R_S protection domain: crowbar Q95 + D22–D25 + R_CB, TCO1, RMS domain (MISC10). R_S itself is kept. | 31 → 1 | A partial internal fault drawing more than 3.25 VA without blowing the fuse | Low: needs a part failure | A faulted unit can draw ~11–12 VA until repaired (§5.6) | R_S 8.2 Ω AC05 (BOM part) + F1, coordinated per maker data |
| 2 | #8 rev 11f VA-fault and OV logic: count/SAG/CONF, OV cutoff (U171, U181, Q162–Q165), Z152, reference, followers | 116 → 0 | Surges above the 80 V buck; VA-limit enforcement under fault | Surge: rare | None for surges: the TVS clamps at 69.2 V, below the LM5164's 100 V | LM5164 + SM15T56CAY |
| 3 | Hold-up: TPS61094, L2, 15 F BT1, U7, Q1 | 15 → 0 | Lost state write, missed last gasp, ride-through of dips ≤ 1 s | Power cuts: common | §6, §11 | Write on change; restart rules (§12) |
| 4 | Supervisors and window watchdog: U3, U4, U5, U6, U79 | 13 → 4 | A hung MCU leaving a call on | Low | Kept, simpler | TPS3828-33DBVR (§7) |
| 5 | Latch and gate logic: 7 × 1G74, 6 × 1G08, 10 × 1G11, 4 × 1G04, 3 × 1G32, U78, U27 | 81 → 7 | Sequencing and double-fault cases | Very low | Only W1/Y1 lockout is a damage item; it is kept | 2 × SN74LVC1G97 + 3 pulldowns |
| 6 | PF backup chain: U97, U98, D20/21, U101, MISC9 | 22 → 0 | AC-present detector failing | Very low | None: with no hold-up, outputs drop with the rail | Physics (§6) |
| 7 | AC-present comparators and hold timer: U12, U13 | 8 → 0 | Late output-off after AC loss | — | As row 6 | V_bus on the S31 ADC |
| 8 | External ADC chain: REF3125, ADS7953, 2 × OPA4388, MISC3 | 35 → 0 | Precision sense for single-fault proofs | — | Sense is narrowed (§8) | S31 SAR ADC |
| 9 | Terminal sense: 30 × 5 MΩ, taps, caps, high-ohm R (R, C, W1, Y1, G, V_bus) | 52 → 19 | Wiring check; stuck on/off; pickup proofs | — | §8 list | 4 channels + V_bus, referenced to C in firmware |
| 10 | R-feed master switch: 4th TPSI3050, 2 FETs, D6 | 10 → 0 | A shorted W1 or Y1 switch | Low | A shorted switch keeps calling until repaired | Alarm from sense; equipment's own limits |
| 11 | Status shift registers: 2 × 74HC165 | 4 → 0 | GPIO shortage | — | None | Direct GPIO (TCA6416A option) |
| 12 | Body detect: U38, D18/D19, R47/R48, J2 DET_A/DET_B | 7 → 0 | Body pulled off while live | — | None: pulling the body removes its power | — |
| 13 | #6 UI store: R90, INA186, 2 × OPA388, Q90/Q90B, TPS2553, BQ25173, TPS61021A, L90, 2 × TLV7011, C90, C91, MISC7 | 31 → 0 | Long bright sessions under 2.0 VA | — | §4 | Appendix A |
| 14 | #9 LIC store (study/store-upsize) | ~180 not built → 0 | As row 13, for 15 min | — | As row 13 | Not subtracted (§10) |
| 15 | Variants a–d | design load | S31 supply risk | — | One MCU path | S31 option E only |
| 16 | Radar hold-off: U115 + divider, U116, U117 | 7 → 0 | Radar island on before the rail is valid | Very low | None | LDO EN from a pulled-down GPIO |
| 17 | VEML7700 second footprint | 1 → 0 | OPT3001 stock | — | None (stock not a criterion) | — |
| 18 | LMR38020 80 V buck + L1 + passives | 10 → 15 | — | — | Swapped | LM5164 TI reference (§5.3) |

## 4. No UI store (U0): what the line gives the screen

Corners for every "worst" number [M §A, §B]:

- 24 and 33 VAC × 50/60 Hz;
- R_src 0.5/2.0 Ω, fuse R 0.5/0.84 Ω, R_S −5 %;
- C_bulk ±20 %;
- bridge drop at the MB2S maximum, or a low-drop 0.35 V corner [E].

Other inputs:

- Buck efficiency floor 0.75 [E]. LM5164 has no datasheet minimum; 0.75 is below the typical curves.
- Backlight boost efficiency floor 0.78 [E]. TPS61169 gives typical curves only.
- Non-LED rail load at maximum: 0.855 W [C] (awake, radar on, worst Wi-Fi TX averaged), plus
  3 × TPSI3050 VDDP at 4.65 mA. That is 3.1 mA typ [S] × 1.5, since no maximum is published [E]. Total
  **0.903 W**.

### 4.1 The backlight hardware cap (finding 1)

The TPS61169 sets I_LED = V_FB / R_SET. To guarantee the cap, the model uses:

- V_FB max 220 mV [S], with R_SET −1 %;
- LED string max V_f 6.8 V [C];
- boost η 0.78 [E] and buck η 0.75 [E].

| Item | Value [M §A] |
|---|---|
| Largest LED current with worst steady VA ≤ 3.25 | 48.8 mA |
| R_SET (E96, 1 %) | **4.64 Ω** |
| I_LED max / nominal / min | 47.9 / 44.0 / 40.1 mA |
| Worst steady VA at full backlight + 0.903 W, 24 VAC (50 Hz / 60 Hz) | 3.038 / 3.038 |
| Worst steady VA at full backlight + 0.903 W, 33 VAC (50 Hz / 60 Hz) | 3.233 / 3.234 |
| **Guaranteed luminance**: min panel 4.25 cd/m² per mA [C], linear [E], at 40.1 mA | **170 cd/m²** (−32 % vs 250) |
| Typical luminance: 6.07 cd/m² per mA at 44.0 mA | 267 cd/m² |

The 32 % loss is several worst cases stacked. Three of them are estimates rather than datasheet limits:
the 0.75 and 0.78 efficiency floors and linear luminance. The 6.8 V string maximum is [C].

Bench-measured efficiency at the corners is the cheapest way to win brightness back. Each +0.05 on
buck η is worth roughly +40 cd/m² guaranteed [E]. If Stefan wants 250 cd/m² guaranteed, the options are
for the lead:
1. Raise the 3.25 VA ceiling.
2. Accept typical rather than guaranteed brightness.
3. Re-run with bench efficiency data.

The cap holds only in normal operation. Internal faults are covered in §5.6. The window/rolling VA is
the firmware VA meter's job, per the ruling.

### 4.2 Line-only budget with Wi-Fi TX (finding 2)

Rail power available at 2.0 VA: **0.754 W guaranteed** (33 VAC, 0.5 Ω, C −20 %) and 0.962 W nominal
(24 VAC, 2 Ω, η 0.85) [M §B].

| Case | Continuous backlight at 2.0 VA, Wi-Fi quiet | Continuous, worst TX averaged |
|---|---|---|
| Guaranteed (worst corner, min panel) | 13 cd/m² | **0** (the awake load with TX, 0.903 W, already exceeds 0.754 W) |
| Nominal (typical panel, LED 6.2 V, η_bl 0.85) | 196 cd/m² | 49 cd/m² |

Burst length: backlight at the hardware cap, from a settled idle-dark average (0.25 W [E]), until the
30 s VA² average reaches 2.0 VA:

| Case | VA idle | VA at cap | Full brightness from idle |
|---|---|---|---|
| Worst corner, with TX | 0.79 | 3.23 | **12.6 s** |
| Worst corner, Wi-Fi quiet | 0.79 | 2.86 | 17.8 s |
| Nominal, Wi-Fi quiet | 0.63 | 2.16 | 56.6 s |

**What this means for the screen (no firmware policy implied):**

- The screen wakes at the capped brightness: 170 cd/m² guaranteed, ~267 typical.
- At the worst corner, full brightness lasts about 13–18 s from idle. A typical unit lasts about a
  minute.
- A session longer than that must dim:
  - at the worst corner, to nearly off (to 0 with heavy Wi-Fi);
  - on a typical unit, to about 50–200 cd/m².
- A wake soon after the previous one starts with less credit, because the 30 s average has not
  recovered.

## 5. Front end and buck

### 5.1 Topology

```
R ─ F1 T0.25 A ─ R_S 8.2 Ω AC05 ─┬─ C_IN 0.22 µF 250 V ─┬─ MB2S bridge ─┬─ D5 SM15T56CAY ─ C_BULK 330 µF 100 V ─ LM5164 ─ 3.39 V
C ─────────────────────────────── ┘                      ┘               └ (bus minus = GND)
```

The front end is F1 (2 clips counted separately), R_S, C_IN, the bridge, D5 and C_BULK: 6 placed parts.

### 5.2 LM5169 vs the TX peak: fails, so LM5164 (finding 3)

Peak rail current at the TX burst [M §F]:

| Load | Current |
|---|---|
| Awake + 3 × TPSI | 221 mA |
| S31 TX at 11b 21 dBm [S S31 v0.6 prelim] | 377 mA |
| Backlight at the cap | 127 mA |
| **Total** | **0.725 A** |

- **LM5169:** rated 0.65 A, with a high-side peak limit of min 0.71 A and a 64 ms hiccup [S SNVSBS7B].
  It fails, and would hiccup.
- **LM5164DDAR** (SNVSAU4D, Active):
  - valley limit min 0.95 A, so deliverable ≥ 0.95 + ΔI_L/2 = **1.08 A**, a 50 % margin;
  - valley limit with no hiccup [S].

### 5.3 LM5164 design, per TI's §8.2 equations (finding 3)

TI's only worked example (Fig. 7-1) is 12 V / 1 A. The values below follow its equations for 3.39 V
output [M §F]:

| Item | Value | Check |
|---|---|---|
| R_RON | 28.7 kΩ → f_sw 295 kHz | t_on at 100 V is 115 ns, above the 50 ns minimum [S] |
| L | 33 µH, Isat ≥ 2.0 A (MPN at schematic [E]) | ΔI_L 0.27–0.33 A over 15–69 V (37–46 % of the 0.725 A peak load) |
| C_OUT | 2 × 22 µF X7R 1210 (~36 µF effective [E]) | — |
| R_FB | 90.9 k / 49.9 k, 1 % | V_out 3.386 V; static band 3.290–3.482 V (V_REF 1.181–1.218 V [S]) |
| Type-3 ripple network: R_A 150 k, C_A 3.3 nF, C_B 330 pF C0G | FB ripple 18–22 mV | ≥ 12 mV at min V_in; C_A ≥ 1.05 nF |
| Ripple DC offset | +31 mV | Band 3.290–3.513 V |
| TX step 0 → 0.377 A | Droop ~36 mV; release overshoot ~19 mV | **Dynamic band 3.254–3.532 V, inside the S31 3.0–3.6 V** [S] |
| C_IN | 2 × 2.2 µF 100 V CGA6N3X7R2A225K230AB (TI's part) | — |
| C_BST | 2.2 nF | — |
| EN/UVLO | 2 resistors, on ≈ 15 V, off ≈ 14 V [E]; EN 1.5 V rising / 1.4 V falling [S] | Stops low-bulk restart at high current |

That is 15 placed parts. The droop is a one-switching-period charge estimate [E]. TI's WEBENCH or a
SIMPLIS run at schematic should confirm it.

### 5.4 TVS (finding 6)

- **D5 = ST SM15T56CAY** (SMC, 1500 W).
- Ratings [C rev 11f]: V_RM 48 V; V_BR min 53.3 V; V_CL 69.18 V at 7.8 A, 70 °C.
- It stays off at the 33 VAC + 10 % crest (51.3 V). It clamps 30.8 V below the LM5164's 100 V.
- Rejected alternatives:
  - SMBJ45CA: V_BR min 50.0 V conducts at the crest.
  - SMBJ48CA: V_C 80.9 V at 70 °C leaves 19.1 V, under the project's 20 V headroom rule.
- **Lifecycle not confirmed** (st.com was unreachable from builder). That is an open item, not a stock
  check.

### 5.5 Switch-on [M §D]

Worst case: crest switch-on at 33 VAC, 0.5 Ω, fuse 0.5 Ω, C +20 %.

- Peak **5.2 A**.
- I²t over the first 20 ms is 0.040 A²s, 17 % of F1's melting I²t of 0.238 A²s [C]. Schurter's
  pulse-derating chart needs checking at schematic.
- 7.4 VA over the first second, against the 17 VA limit.
- Bridge surge rating: 35 A IFSM [S].

### 5.6 Fuse and R_S through clearing (finding 6)

Clearing data [C]:

- F1 gates (IEC 60127-2 sheet 3): 1.5 In holds ≥ 60 min; 2.1 In clears ≤ 120 s; 2.75 In ≤ 10 s; 4 In ≤ 3 s;
  10 In ≤ 0.3 s.
- R_S AC05: P40 5 W continuous; 50 W for 5 s (250 J); UL 1412 fusing type opens ~45 W in 3–22 s.

The rail soft fault holds the LM5164 at its current limit: valley max 1.40 A + ΔI_L/2, giving 5.4 W at
the rail [M §G].

| Fault | Corner | I_rms | × In | Fuse result | P in R_S | Line VA |
|---|---|---|---|---|---|---|
| Rail soft fault | 17.5 VAC, 2 Ω, fuse 5.2 Ω | 0.26 A | 1.06 | does not clear | 0.6 W | 4.5 (buck cycles on its EN UVLO) |
| Rail soft fault | 24 VAC, 2 Ω, fuse 5.2 Ω | 0.54 A | 2.14 | clears ≤ 120 s | 2.5 W | 12.3 |
| Rail soft fault | 24 VAC, 0.5 Ω, fuse 0.5 Ω | 0.50 A | 2.01 | **not guaranteed to clear** | 2.0 W | 12.0 |
| Rail soft fault | 33 VAC, either | 0.35 A | 1.40 | does not clear | 1.0 W | 11.4–11.5 |
| Bulk/bridge/TVS short | 17.5 VAC, 2 Ω, fuse 5.2 Ω | 0.95 A | 3.8 | clears ≤ 10 s | 7.8 W, ≤ 78 J | — |
| Bulk/bridge/TVS short | 33 VAC, 0.5 Ω, fuse 0.5 Ω | 3.28 A | 13.1 | clears ≤ 0.3 s | 84 W, ≤ 25 J | — |

What this shows:

- **R_S is never over-stressed by maker data.** A soft fault is at most 2.5 W continuous (P40 is 5 W).
  Hard shorts are ≤ 78 J against the 250 J short-time rating.
- The 84 W / 0.3 s case is above the 50 W / 5 s test power but far below it in energy. The fusing-type
  data (45 W opens in ≥ 3 s) says the fuse clears first [C].
- **R_S surface temperature at 2.5 W, in the enclosure, for an unlimited time is not verified.** That
  needs qualified review.
- **A soft fault is not cleared.** The unit draws ~11–12 VA until it is repaired. Firmware may see it
  (V_bus ripple, rail) and alert, but a fault in the MCU's own domain may not.
- Option for the lead, not adopted: a smaller fuse (T 0.16 A class) would clear the 24 VAC soft fault
  (≈ 3 In). It needs the maker's curve and pulse derating against the 5.2 A inrush. No new logic.
- The bridge carries the soft fault at 0.73 W (+62 °C at R_θJA 85 °C/W [S]): about 105 °C junction at
  43 °C ambient before enclosure rise, against T_J 150 °C.

**Correction to round 1:** the external low-limit is wired across R–W **at the equipment on the same
24 V**. A ZSR106 fuse trip therefore removes the low-limit's heat path too. It does not "back up" a
shared 24 V trip, which matches requirements Safety, Freeze resilience, "Limits".

The ZSR106 aggregate is an **open site-acceptance item**: one faulted unit at ~12 VA plus four healthy
units at 2.0 VA, plus the ZSR's own load, exceeds the 16 VA design limit. The ZSR fuse rating is not
published.

No limited-power-source (UL 1310 / IEC 62368-1 PS1/PS2) or safety claim is made. That needs a qualified
engineer.

## 6. No hold-up (H0): what happens at a power cut

How long the rail holds from the loaded valley to the 14 V EN stop, C −20 %, η 0.75 [M §E]:

| Line | Full backlight + max load | Awake, backlight off |
|---|---|---|
| 17.5 VAC | 5 ms | 22 ms |
| 24 VAC | 39 ms | 86 ms |

Sequence:
1. The LM5164 stops and the rail falls.
2. At 2.86–3.00 V, the TPS3828 resets the S31.
3. The pads go high-Z and the pulldowns hold W/Y/G drive low.
4. The TPSI3050 switches stop driving their FETs once VDDP falls through 2.35–2.75 V, regardless of EN
   [S].

No firmware action is needed for outputs-off.

A dip that does not reset the MCU may still release the condenser contactor. §12 sets the restart rule.

## 7. Outputs, interlock, watchdog: pin contract (finding 4)

Outputs are 3 × TPSI3050DWZR (Active), in the TI three-wire reference circuit (R_PXFR 7.32 k, as in the
BOM). Each channel has 2 × CSD19538Q3A back-to-back, G-S zener AZ23C12, ACS diode BAS21,
CDIV1/CDIV2/C_VDDP and SMAJ48CA across the output: 10 parts per channel, 30 in total.

| Signal | Pin (proposed [E]) | Pad state in reset / brownout [S S31 v0.6] | External part | Output state through reset, brownout and rail loss | Firmware duty |
|---|---|---|---|---|---|
| W_DRV | S31 GPIO8 | IE only, no WPU/WPD, at and after reset | 10 k to GND | Low → U3 output low → W1 off | Drive push-pull; never with Y_DRV |
| Y_DRV | S31 GPIO9 | as above | 10 k to GND | Low → U4 output low → Y1 off | as above; compressor timers |
| G_DRV | S31 GPIO10 | as above | 10 k to GND, direct to TPSI EN (G) | Low → G off | — |
| W1_EN | U3 SN74LVC1G97 set as A·¬B (A = W, B = Y) | V_CC 1.65–5.5 V [S] | 100 nF | W ∧ ¬Y; both high gives **both off** | — |
| Y1_EN | U4 SN74LVC1G97 set as A·¬B (A = Y, B = W) | as above | 100 nF | Y ∧ ¬W | — |
| TPSI VDDP | 3.3 V rail | UVLO rising 2.50–2.90 V, falling 2.35–2.75 V [S] | — | VDRV low in UVLO regardless of EN [S]. This covers the region below the 1G97's 1.65 V V_CC minimum. | — |
| /RESET → CHIP_PU | U2 TPS3828-33DBVR, open drain | V_IT− 2.86/2.93/3.00 V; t_d 120–300 ms [S] | 10 k pull-up + 1 µF (the module's EN RC) | Asserted below 2.86–3.00 V, above the S31's 2.7 V BOD | — |
| WDI | S31 GPIO11 | IE only, high-Z in reset | **1 kΩ to GND** (TI SLVS165O §7.3.4; a floating WDI disables the watchdog) | In reset the 1 k holds WDI low: no edges, so the non-A "stuck reset" case cannot occur | First falling edge within **0.9 s** (t_tout min) of /RESET release, from a bootloader hook if the app starts late. Kick only on control-loop progress. |
| MR | U2 | internal 90 k pull-up [S] | none | — | — |

- **Pins avoided:** strapping GPIO36/37/60/61, USB GPIO33/34, flash/SPI and JTAG. GPIO0–7 have no
  documented reset setting, so they are not used for drives [S].
- **Known gap:** the TPS3828-33 may trip as low as 2.86 V, below the module's 3.0 V minimum. Between
  2.86 and 3.0 V the S31 may run out of spec with pads as last driven. The interlock still prevents
  W1 + Y1. The TPS3430 is an alternative, not a drop-in.
- **Break-before-make** is a firmware dead time. Mode changes are minutes apart. The hardware
  interlock covers overlapping commands.

## 8. Terminal sense, narrowed (finding 5)

There are four channels: W1, Y1, G and C. Each is 2 × 10 MΩ CRCW120610M0FKEA into the ADC node, with a
1 MΩ CRCW12061M00FKEA to GND (bus minus) and 1 nF C0G. There is no bias network. V_bus uses 1 MΩ + 47 k
+ 1 nF. That is 19 parts.

- Every terminal stays between −V_f and V_bus + V_f relative to GND, because the bridge clamps it. At
  33 VAC the ADC node spans about 0–2.2 V. The S31 ADC attenuation range needs confirming at schematic.
- Firmware samples the channels in one DMA scan and computes **terminal − C** sample by sample. It
  reports three classes:

| Terminal − C | Meaning |
|---|---|
| ≈ 0 | Off, with a load wired to C |
| Full sine | Fed: commanded on, a **stuck-on switch**, or an outside feed |
| Minus C's half-wave (terminal follows GND) | Open: no load wired |

- **Install check:** with outputs off, every wired terminal reads ≈ 0, and an open one is flagged.
  **Stuck call:** commanded off but fed means alarm, and firmware then refuses the opposing call.
- **No-call leakage** (requirements 8 µA rms):
  - sense ≤ 2.2 µA peak (46.7 V / 21 MΩ);
  - CSD19538 I_DSS ≤ 1 µA [C];
  - SMAJ48CA I_R ≤ 1 µA [verify].
  - The total is < 5 µA peak at 25 °C, and < 8 µA even with one 10 MΩ shorted. High temperature is
    unverified.
- S31 pad leakage of ~50 nA [E] gives ~50 mV of error, small against the class thresholds.

Dropped (see §11):

- pickup-voltage reporting;
- the 3.6 V envelope proof;
- "confirmed off" from magnitude;
- R-terminal sense;
- 1 % accuracy.

## 9. Two one-liners (finding 8)

- **Bridge:** one Vishay MB2S (doc 88661 rev 31-Oct-2025: 200 V, 0.5 A, V_F ≤ 1.0 V at 0.4 A,
  IFSM 35 A) replaces 4 × STPS3150U. It is VA-neutral: 0.754 vs 0.748 W at 2.0 VA, 1.328 vs 1.319 W at
  3.25 VA [M §C]. It costs 0.5 V of low-line bulk headroom (16.3 vs 16.8 V at 17.5 VAC) and saves 3
  parts. Lifecycle is to be confirmed.
- **SSR vs TPSI3050:** keep the TPSI3050. It is TI's integrated isolated-switch reference. A 100 V
  PhotoMOS is not verified for 1 A plus inrush, and a 60 V AQV252G fails the 69 V clamp.

## 10. Part count and cost roll-up (finding 9)

From `docs/studies/simplify-bom.csv` through `hardware/power/simplify_bom.py` [M BOM]. Prices are bom-v0
p10/p100 where the part is on it, otherwise [E]. Parts only; this is not a pricing study.

| Block | Main parts | Placed | $ qty 10 | $ qty 100 |
|---|---|---|---|---|
| Plate | J1 WAGO 2601-3107, 7 × Mill-Max pins | 8 | 17.16 | 15.46 |
| Front end | F1 0034.3111, R_S AC05000008208JACCS, MB2S-E3/80, SM15T56CAY, EEVFK2A331M, C3216X7R2E224K160AA | 6 | 4.62 | 3.52 |
| Buck | LM5164DDAR + TI reference | 15 | 2.99 | 2.28 |
| Watchdog | TPS3828-33DBVR + 1 k + 10 k + decap | 4 | 0.93 | 0.73 |
| Interlock | 2 × SN74LVC1G97DBVR + 2 decaps + 3 pulldowns | 7 | 0.25 | 0.21 |
| Outputs | 3 × TPSI3050DWZR, 6 × CSD19538Q3A, reference passives, 3 × SMAJ48CA | 30 | 20.94 | 18.21 |
| Sense | 4 channels + V_bus | 19 | 0.55 | 0.35 |
| Sensors | SHT45, OPT3001, SW1, pull-ups | 7 | 5.58 | 5.14 |
| Backlight | TPS61169DCKR + L, D, caps, R_SET 4.64 Ω | 6 | 0.66 | 0.49 |
| MCU/display | S31-WROOM-1U-N16R16V, DS1, J3, J4, ANT1, arrays, EN RC, decaps | 25 | 60.70 | 59.49 |
| Radar | A121, STM32L431, TLV75518, TCA9803, 1T45, crystal, 19 passives | 25 | 18.95 | 15.60 |
| Misc | Board ID, rail decoupling | 8 | 0.16 | 0.12 |
| **Placed total** | | **160** | **133.49** | **121.60** |
| Fuse clips (separate) | | 2 | 0.40 | 0.30 |
| Absorber (not placed, required) | | 1 | 2.00 | 1.00 |
| **Unit parts cost** | | | **135.89** | **122.90** |
| DNP | none | 0 | | |
| Options, not fitted | TCA6416A + 3; ADS7038 + 2 | +7 | | |

**Reconciliation:** the 25 baseline rows in `simplify-baseline.csv` sum to **553**, matching rev 11f
(option E pinned 437 + 116).

| Block | Today | Proposed |
|---|---|---|
| Plate | 8 | 8 |
| Front end (with the R_S domain) | 39 | 6 |
| Buck | 10 | 15 |
| Watchdog | 13 | 4 |
| Interlock | 81 | 7 |
| Outputs | 30 | 30 |
| Sense | 52 | 19 |
| Sensors | 7 | 7 |
| Backlight | 6 | 6 |
| MCU | 25 | 25 |
| Radar | 26 | 25 |
| Misc | 0 | 8 |
| Removed blocks | 256 | 0 |

The #9 LIC store is not built and is not subtracted. Cost goes from $301.77 to $135.89 at qty 10
(−$165.88) and from $243.63 to $122.90 at qty 100 (−$120.73).

The XM125 module idea from round 1 is withdrawn from this study. Its certification status and fit were
not verified.

## 11. What Stefan gives up

| Removal | Give-up (one sentence) |
|---|---|
| R_S domain + #8 logic (rows 1–2) | A unit with an internal soft fault can draw ~11–12 VA until it is repaired, and at Sun Peaks that may trip the shared ZSR fuse for every zone. |
| Hardware VA ceiling | The 3.25 VA ceiling becomes a firmware limit plus a resistor-set backlight cap, valid in normal operation only. |
| UI store (row 13) | Guaranteed brightness falls to 170 cd/m² (typical ~267), and at the worst corner sessions longer than ~13–18 s dim to nearly off. |
| Hold-up (row 3) | Dips longer than 5–86 ms reboot the unit, and there is no guaranteed state write or last-gasp message. |
| PF and AC-present chains (rows 6–7) | Nothing beyond the hold-up loss: outputs drop with the rail. |
| External ADC and old sense (rows 8–9) | There is no pickup-voltage reading, no "confirmed off" proof, no R-terminal sense, and accuracy is a few percent instead of 1 %. |
| Master switch (row 10) | A shorted W1 or Y1 switch keeps calling until repaired; the thermostat alarms and refuses the opposing call, but cannot open it. |
| Window watchdog (row 4) | A watchdog kicked too fast by a runaway loop is not caught; the plain timeout still is. |
| Body detect (row 12) | The device no longer knows it was pulled off the plate (it simply loses power). |
| Variants (row 15) | If the S31 slips, the MCU choice is re-planned rather than switched. |

## 12. requirements.md changes (draft for the lead) (finding 7)

This is a study section, not an edit to requirements.md.

**Functional 5:** unchanged; it already says WebSocket. Delete only the Functional 7 phrase "One HA
last-gasp event is then **attempted** on the already-open session …". Keep "HA detects the loss through
availability timeout", with ntfy from HA or a heartbeat observer.

**Functional 7, AC-loss paragraph:** replace from "On loss of 24 VAC" to "never from the loss" with:

> On loss of 24 VAC the bulk capacitor carries the board for a few to about 90 ms. The rail then falls
> and every output turns off without firmware: the switch drivers lose supply and the drive pulldowns
> hold them off through reset. There is no energy store; settings and timers are written to flash when
> they change, and Home Assistant detects the loss through its availability timeout. **Dip without
> reset:** firmware samples V_bus and treats any missing or low half-cycle as a possible Y1 dropout,
> because the condenser contactor may have released. **Y1 restart:** compressor minimum-off is counted
> from the latest plausible dropout: boot, a detected dip, the end of an outside Y1 feed, or recovery
> of trustworthy sense. It is never counted from boot alone when a later dropout is plausible.
> Guaranteed operation at ≥ 17.5 VAC.

Delete the 15 F hold-up, the ≥ 25 % reserve, the 1.0 s W1/G ride-through, the ≤ 2.0 s AC-present
bound and the ≤ 2.6 s backup bound.

**Functional 7, design draw:** the shed order becomes "Wi-Fi power save, screen dim, screen off".

**Functional 7, ceiling:** replace "Hard ceiling (hardware) … carried by the store" with:

> **Ceiling (normal operation): ≤ 3.25 VA steady with the backlight at its hardware maximum (the
> TPS61169 current-set resistor) and every other load at maximum; firmware keeps any 200 ms window
> ≤ 3.25 VA from 1 s after power-up; ≤ 17 VA in the first second.** Bursts above 2.0 VA are paid back
> under the average. An internal fault may exceed the ceiling: the fuse clears hard shorts, and a soft
> fault (up to ~12 VA) is alerted, not prevented.

**Functional 7, consequences:** replace with:

> Guaranteed full brightness is 170 cd/m² (typical ~267). At the worst line corner a session longer than
> about 13–18 s from idle dims, possibly to nearly off.

Delete the store recharge, the random 0–60 s start and "hold-up cell ready in about 20 min".

**Functional 10:**
- Delete "plus a solid-state R-feed master switch".
- Delete "pickup ≥ 3.6 V peak (power-architecture envelope E1–E3)" and "A terminal is reported off only
  when …". Keep the 47 kΩ / bleed-resistor text as an installer note.
- Replace the sense sentences with:

  > W1, Y1, G and C have voltage sense referenced to C for the commissioning wiring check (load present /
  > open) and stuck-call detection (commanded off but fed). Sense does not report pickup voltage or
  > confirm off.

**Safety, interlock:** replace from "A shorted output switch …" with:

> A shorted output switch is detected by terminal sense within about 1 s and alarmed (device, HA, ntfy);
> firmware then refuses the opposing call. The thermostat cannot de-energise a shorted switch; the
> equipment's own controls remain the protection.

**Safety, defined off:** "…firmware hang (the hardware watchdog resets the MCU; drive pulldowns and
driver undervoltage hold all outputs off through reset)."

**Interface contract J2:** 9 → 7 pins removes only DET_A/DET_B (pins 1 and 9). The spare adapter pins
S1/S2 (J1-6/7) stay for the v2 furnace adapter.

**Site facts, Sun Peaks:** 5 thermostats are installed, but the sizing uses 6 (12 VA at 2.0 VA, 4 VA
left of 16 VA). I propose keeping 6-unit sizing; the lead decides. Add as an open item: one faulted
unit (~12 VA) plus four healthy units exceeds 16 VA. The ZSR fuse response is a site-acceptance test.

## 13. Open items and assumptions

1. **Flag for Stefan:** the LED cap gives 170 cd/m² guaranteed (−32 %). See §4.1 options.
2. **Flag for Stefan:** soft-fault draw of ~11–12 VA, and the ZSR106 aggregate (§5.6). The T 0.16 A fuse
   option is for the lead.
3. Efficiency floors (buck 0.75, boost 0.78) and panel luminance linearity are [E]. Bench data would
   move every brightness number.
4. TPSI3050 I_VDDP has no published maximum (1.5 × typ used).
5. SM15T56CAY and MB2S lifecycle are not confirmed. The L1 33 µH ≥ 2 A MPN and the EN divider values
   are open at schematic.
6. R_S surface temperature at 2.5 W continuous in the enclosure, and limited-power-source status, need
   qualified review.
7. S31 v0.6 is a preliminary datasheet: pad defaults, ADC range/channels, TX current and bootloader
   time to the first WDI kick (≤ 0.9 s) all need re-checking at the final revision.
8. TPS3828-33 trip as low as 2.86 V is below the module's 3.0 V minimum (§7 known gap).
9. Sense leakage at high temperature is unverified, and SMAJ48CA I_R is to be verified.
10. LM5164 TX droop is a hand estimate; confirm with WEBENCH/SIMPLIS.
11. Mechanical: J2 9 → 7 pins; the C90/BT1 slots and staking go away. The C_BULK part is unchanged.
    Needs hw-mechanical.
12. UX: the burst/dim behaviour and 170 cd/m² guaranteed need hw-ux sign-off against the 225 cd/m² floor.

## 14. Evidence

- Model: `hardware/power/simplify.py` → `hardware/power/simplify.out.md`. Run on builder.mi in
  `python:3.12-slim` (`elec-simplify-model`).
- Roll-up: `hardware/power/simplify_bom.py` with `docs/studies/simplify-bom.csv` and
  `simplify-baseline.csv` → `hardware/power/simplify_bom.out.md` (`elec-simplify-bom`).
- SHA-256 values are in the #17 comment for this revision.
- These are simulations and arithmetic, not measurements.

## Appendix A. U1 / H1 (not proposed; for reference only)

- **U1, KISS EDLC store:**
  - parts: BQ25173 charger with ISET setting the line draw, 60 F HV1840-2R7606-R, TPS61021A boost into
    the TPS61169 input, all in the maker reference circuits; about 14 parts plus staking.
  - The power path is **not identified**: whether the boost and the line path can share the backlight
    input without an OR circuit is unchecked.
  - Runtimes are conditional on that. Usable energy is about 0.5 × 60 × (2.6² − 1.0²) × 0.8 ≈ 138 J.
    At the worst corner the store would supply about the backlight's full 0.42 W at the cap, so roughly
    5 min at 170 cd/m² [E].
- **H1, small hold-up:** TPS61094 + 1–5 F, maker reference, about 9 parts. It gives ride-through of
  seconds and a guaranteed state write. Runtimes are conditional on cell selection.
