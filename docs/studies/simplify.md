# Simplification study (issue #17)

Status: **plan_review**. This is a calculation and research study only. Nothing here has been built or
measured. No KiCad files were changed. Evidence tags: **[S]** datasheet, **[C]** an earlier project
calculation (cited), **[M]** this study's model (`hardware/power/simplify.py`, output
`hardware/power/simplify.out.md`, run on builder.mi), **[E]** estimate.

## 1. Short answer

- The design can drop from about **550 placed parts** today (pinned bom-v0 option E plus the #8 rev 11f
  additions) to about **163**, or **170** if the S31 runs short of pins and needs a GPIO expander and an
  external ADC. The #9 LIC store would have added roughly another 180. The target was ≤ 250.
- The parts cost falls from about **$302 to about $135 per unit at qty 10** (about −$167), and from
  about $244 to about $115 at qty 100. There are also about 85 fewer unique parts, which saves about
  $25 per unit at qty 10 in JLC extended-part fees [E].
- The simple front end is fuse, bridge, TVS, a 10 Ω resistor, 220 µF and a 100 V buck (LM5169PDDAR). It
  meets the 17 VA first-second limit with margin and needs no overvoltage cutoff and no counting/SAG
  logic. The 3.25 VA ceiling becomes firmware plus a hardware brightness cap set by one resistor,
  instead of a hardware RMS monitor.
- **No UI store (recommended).** The line alone supports:
  - 73 cd/m² continuous at the worst corner, 140 cd/m² at a typical 24 VAC line;
  - full brightness (250–270 cd/m²) for about 13 s from idle;
  - full brightness for up to 35–47 % of all hours on average.

  A normal interaction (wake, read, change the setpoint) is always at full brightness. Only a long
  session dims, to 73–140 cd/m² after about 13 s.
- **No hold-up (recommended).** Settings are saved when they change, and the compressor waits 5 min
  after every boot. A power cut turns every output off within about 0.1–0.2 s, because the switches
  lose their own supply.

## 2. The philosophy applied

From #17: hardware protects only against **fire, shock and equipment damage**, using standard parts. Those
parts are a fuse, a TVS, a qualified cell with its maker's protection IC, a standard charger and a
hardware W1/Y1 interlock. A hardware watchdog resets the MCU and drops all outputs. Firmware owns the VA
budget, recharge, sense checks and alerts. There is no custom logic for double faults or nuisance single
faults.

The KISS rule (Stefan, 2026-12-15) also applies: where an IC does the job, use it with the maker's
reference circuit. Discrete parts stay only where no IC exists or the IC is clearly worse, with a
one-line reason. Lifecycle (EOL/NRND) blocks a part. Stock level does not.

## 3. Block inventory and trade-off

"Parts" counts placed parts including passives. Today's counts come from bom-v0 (hw/cr3-radar), with the
MISC rows spread over their blocks [E], plus the rev 11f additions from cr3-va-fault-plan §R11f (116 added
parts vs the pinned base) [C].

| # | Block today | Parts now → proposed | Protects against | Likelihood | Consequence if removed | Cheap standard alternative |
|---|---|---|---|---|---|---|
| 1 | R_S 8.2 Ω AC05, crowbar Q95 + bridge D22–D25 + R_CB, TCO1, RMS protection domain (MISC10) | ~31 → 1 | A partial internal short drawing more than 3.25 VA for many seconds without blowing the fuse | Low: needs a part failure | A faulted unit can draw up to about 6 VA until repaired (§5.4). The fuse still clears hard shorts. | One 10 Ω pulse-rated resistor; the buck's own current limit bounds the draw |
| 2 | #8 rev 11 VA-fault and OV logic: count/SAG/CONF (U169–U178), OV cutoff (U171, U181, Q162–Q165), Z152 shunt, reference, followers | ~116 → 0 | Line surges above the 80 V buck rating; VA-limit enforcement under fault | Surge: rare; fault: low | None for surges: a 100 V buck sits above the TVS clamp | LM5169PDDAR 100 V buck + SMBJ48CA TVS |
| 3 | Hold-up: TPS61094, L2, 15 F BT1, cell OV comparator U7, Q_CELL Q1 | ~15 → 0 | A lost state write and a missed last-gasp on power loss; ride-through of dips up to 1 s | Power cuts: often | Dips over ~0.1 s reboot the unit; no guaranteed HA last gasp | Save on change; 5-min compressor wait at boot; HA availability timeout |
| 4 | Supervisors and window watchdog U3, U4, U5, U6 (V_DRV switch), U79 | ~13 → 4 | A hung MCU leaving a call on | Low, but it matters | — (kept, simpler) | TPS3828-33DBVR supervisor + watchdog; GPIO pulldowns drop the outputs |
| 5 | Latch and gate logic: 7 × 1G74, 6 × 1G08, 10 × 1G11, 4 × 1G04, 3 × 1G32, U78, U27 + decaps/pulls | ~81 → 7 | Many sequencing and double-fault cases (ARM, GAP, LL_SHED, RUN_ON_AC …) | Very low | Only the W1/Y1 interlock is a fire/damage item, and it is kept | 2 × SN74LVC1G97 set as A·¬B + 3 pulldowns |
| 6 | PF backup chain U97, U98, D20/21, U101, MISC9 | ~22 → 0 | The AC-present detector failing, so calls stay on > 2.0 s after AC loss | Very low | None: with no hold-up, the board dies within ~0.2 s of AC loss | Physics: no stored energy |
| 7 | AC-present comparators and hold timer (U12, U13) | ~8 → 0 | Late output-off after AC loss | — | As row 6 | Firmware reads V_bus on the MCU ADC for "Y off at once" |
| 8 | External ADC chain REF3125, ADS7953, 2 × OPA4388, MISC3 precision dividers | ~35 → 0 (or 3) | Measurement accuracy for single-fault proofs | — | Sense accuracy drops from ~1 % to ~5–10 %; on/off detection does not need more | The S31's own SAR ADC; ADS7038 (8-ch) only if S31 channels run short |
| 9 | Terminal sense: 30 × 5 MΩ strings, 6 taps, 6 caps, 10 high-ohm R (R, C, W1, Y1, G, V_bus) | ~52 → 18 | Wiring check, stuck-on/off detection, 8 µA no-call limit under a single shorted resistor | — | No sense on R and C (not load terminals); still meets 8 µA with one shorted resistor | 2 × 12 MΩ + bottom R + cap per load terminal, one shared bias |
| 10 | R-feed master switch (4th TPSI3050, 2 FETs, CDIV/VDDP, D6) | ~10 → 0 | A shorted W1 or Y1 switch | Low (MOSFET short) | A shorted output keeps calling until repaired; the equipment's own limits still protect it | Alarm from terminal sense; the furnace high-limit and the compressor's own controls |
| 11 | Status shift registers 2 × 74HC165 + passives | ~4 → 0 | GPIO shortage | — | None | Direct GPIO, or a TCA6416A if pins run short |
| 12 | Body-detect U38, D18/D19, R47/R48, 2 J2 detect pins | ~7 → 0 | Body pulled off the plate while live | — | None: pulling the body removes its power | — |
| 13 | #6 UI store (R90, INA186, 2 × OPA388, Q90/Q90B, TPS2553, BQ25173, TPS61021A, L90, 2 × TLV7011, 60 F C90, C91, MISC7) | ~31 → 0 | Long full-brightness sessions under 2.0 VA | — | Long sessions dim after ~13 s (§4) | Optional KISS store, §6 |
| 14 | #9 LIC store (study/store-upsize round 10i, C′-F) | ~180+ → 0 | As row 13, for 15 min | — | As row 13 | As row 13 |
| 15 | Variants a–d (P4+C6, S3, S3+EVE, QSPI) | design load only | Supply risk on the S31 | — | One MCU path; if the S31 slips, re-plan | S31 option E only |
| 16 | Radar hold-off U115 + divider, U116 enable AND, U117 latch | ~7 → 0 | Radar island powering on before the main rail is valid | Very low | None: the LDO enable comes from a GPIO with a pulldown | GPIO + pulldown |
| 17 | VEML7700 DNP second footprint | 1 → 0 | Stock risk on OPT3001 | — | None (stock no longer a criterion) | — |
| 18 | LMR38020FSDDAR 80 V buck | ~10 → 10 | — | — | Swapped, not removed | LM5169PDDAR (§5) |

## 4. "No UI store": what the line alone gives the screen

Proposed front end: bridge, 10 Ω, 220 µF, LM5169 [M §A–C]. "Worst" is the corner that gives the least
rail power for a given VA: 33 VAC, a stiff 0.5 Ω transformer, C +20 %, η 0.80. "Typical" is 24 VAC,
2 Ω, η 0.85. Loads come from cr3-va-fault-plan §3.5 [C]:

- awake without backlight, 0.679 W;
- worst Wi-Fi TX averaged, +0.176 W;
- backlight, 2.34 mW per cd/m² at the rail;
- idle dark, 0.25 W [E].

| Screen state | Line VA, typical | Line VA, worst | Share of all hours it can run (worst) |
|---|---|---|---|
| Dark (radar watching) | 0.61 | 0.71 | 100 % |
| Awake, backlight off | 1.42 | 1.65 | 100 % |
| 40 cd/m² | 1.59 | 1.84 | 100 % |
| 100 cd/m² | 1.84 | 2.13 | 87 % |
| 150 cd/m² | 2.04 | 2.36 | 69 % |
| 250 cd/m² | 2.45 | 2.81 | 47 % |
| 250 cd/m² + worst TX | 2.75 | 3.15 | 37 % |
| 270 cd/m² + worst TX (hardware cap) | 2.83 | 3.24 | 35 % |

| Budget | Worst | Typical |
|---|---|---|
| Continuous brightness at 2.0 VA | **73 cd/m²** | **140 cd/m²** |
| Burst brightness at 3.25 VA (worst TX) | 272 cd/m² | 371 cd/m² |
| Burst length from idle before the 30 s VA² average reaches 2.0 VA | **12.8 s** | 13.2 s |

**Proposed screen behaviour (for hw-ux):**

1. The radar sees an approach and the screen wakes at full brightness: 250 cd/m², the UX target. That is
   above the 225 floor.
2. Full brightness holds for about 13 s from idle. That covers a normal look-and-adjust.
3. If the session continues, firmware ramps the brightness down over about 2 s to whatever the running
   average allows: 73 cd/m² worst, 140 typical.
4. The screen goes dark after the normal no-touch timeout. The average then recovers. After about 30–60 s
   dark, a new 13 s full-brightness burst is available.
5. Averaged over a day, the screen could be at full brightness 35–47 % of the time. Real use is far less.

**Hardware brightness cap.** The TPS61169 current-set resistor limits the LED current to the 270 cd/m²
level. Even with firmware stuck at 100 %, the unit then stays at or below 3.24 VA at the worst corner
with worst TX [M §C]. That replaces "hard ceiling in hardware" with a ceiling set by part values. One
caveat: the cap only holds in normal operation. Internal faults are bounded by the buck current limit,
as described in §5.4.

What Stefan gives up: a 15 min session no longer holds 225–265 cd/m². After about 13 s it dims to
73–140 cd/m².

## 5. Front end and the 100 V buck

### 5.1 Topology

```
R ─ F1 T0.25 A ─ R_IN 10 Ω (pulse, ≥ 2 W) ─┬─ bridge (4 × STPS3150U) ─┬─ C_BULK 220 µF 100 V ─ LM5169PDDAR ─ 3.45 V
C ───────────────────────────────────────── ┘     D5 SMBJ48CA across bus ┘    (+ C_IN 0.22 µF 250 V)
```

The parts are F1, R_IN, 4 diodes, D5, C_BULK and C_IN: 9 parts, plus J1/J2.

### 5.2 Why a 100 V buck

The LMR38020 is rated 80 V, so the #8 design needed an overvoltage cutoff (U171, U181, Q162–Q165) to keep
surge energy away from it. It also needed count/SAG/CONF logic to manage the cutoff timing. The SMBJ48CA
clamps at 77.4 V at its rated pulse current [S, bom-v0 row D5]. A buck rated 100 V or more sits above that
clamp, so the cutoff and its timing logic go away entirely.

| Buck | V_IN range | I_out | Average current limit (max) [S] | Lifecycle | Light-load mode | Verdict |
|---|---|---|---|---|---|---|
| **LM5169PDDAR** (SNVSBS7B, Dec 2024) | 6–120 V | 0.65 A | peak 0.71/0.84/0.94 A, valley 0.569/0.672/0.775 A | Active | auto (PFM, < 10 µA IQ) | **Primary**: lowest fault draw |
| LM5164DDAR (SNVSAU4D, Feb 2026) | 6–100 V | 1.0 A | peak 1.25/1.5/1.75 A, valley 0.95/1.2/1.4 A | Active | DEM only | Fallback if the S31 TX peak needs more than ~0.6 A |
| LM5168 | 6–120 V | 0.3 A | peak 0.42 A typ | Active | auto | Too small |
| LMR38020 (today) | 4.2–80 V | 2 A | — | — | FPWM/PFM | Needs the OV cutoff |

FPWM is no longer needed. It existed only to make the cutoff timing deterministic. PFM is better at idle.

Both parts are a standard maker reference circuit: IC, inductor, BST cap, R_ON, 2 FB resistors, 2 output
caps and an EN/UVLO divider, about 10 parts.

**Open item:** the LM5169's worst-case average limit (about 0.64 A minimum) must cover the S31 Wi-Fi TX
peak plus the backlight. I estimate about 0.65 A [E], which is marginal. Check it against the S31
datasheet's TX current at schematic. If it is short, use the LM5164 and accept the higher fault draw in
§5.4.

### 5.3 Series resistor and inrush [M §A, §D]

| Front end (220 µF) | Rail W at 2.0 VA, worst | Rail W at 3.25 VA, worst | First 1 s VA (33 VAC, crest switch-on) |
|---|---|---|---|
| bridge, no R | 0.59 | 1.06 | 14.4 |
| bridge + 4.7 Ω | 0.77 | 1.36 | 7.3 |
| **bridge + 10 Ω** | **0.85** | **1.49** | **5.6** |
| half wave (GND = C) | 0.45 | 0.80 | — |

- The 10 Ω resistor raises the power factor. It is worth about +0.25 W of rail power at 2.0 VA, which is
  about 110 cd/m².
- Half wave would make terminal sense trivially referenced to C. But it costs about 0.4 W at 2.0 VA, so
  it is rejected.
- 100 µF and 220 µF give the same VA. 220 µF is chosen for last-gasp time (§7). It is smaller than
  today's 330 µF part, so it fits the existing height zone.
- 50 Hz gives the same result [M §F].
- The first second is ≤ 5.6 VA against the 17 VA limit. No inrush limiter is needed.

### 5.4 What bounds a fault now [M §H]

| Fault | Draw | What ends it |
|---|---|---|
| Bridge, TVS or bulk short | 1.83 A rms, 7.3 × fuse rating, 34 W in R_IN | F1 T0.25 A clears within ~0.1 s [S IEC 60127-2 time-lag at 7–10 × In; confirm with the Schurter curve]. R_IN must be pulse-rated for that. |
| Soft fault downstream of an LM5169 (rail held at its current limit) | 5.8–6.3 VA; R_IN 0.6 W (24 VAC) to 1.4 W (17.5 VAC) | Nothing in hardware. Firmware sees the VA (V_bus ripple) and the rail, then alerts. R_IN rated ≥ 2 W continuous survives it. |
| The same with an LM5164 | 10.7–12.9 VA; R_IN up to 6.6 W | The fuse at 1.3–3.3 × In clears only at the low-line corners. **This is why the LM5169 is primary.** |

At Mercer Island, a faulted unit drawing ~6 VA is a nuisance only. At Sun Peaks, 6 VA on a shared 20 VA
transformer, with five healthy units at about 2 VA (10 VA) plus the ZSR106's own load, could overload it.
Whether the ZSR106's own fuse would trip, and drop all zones, is unknown (its fuse rating is not
published). HA's offline and cold alerts cover this, and the external low-limit backs up freeze
protection.

A qualified reviewer should confirm that the fuse-limited input qualifies as a limited-power source
under the applicable standard (UL 1310 / IEC 62368-1 PS1/PS2). I make no claim here [E].

What Stefan gives up: a hardware guarantee that a *faulted* unit stays under 3.25 VA. A broken unit may
draw ~6 VA until someone replaces it.

## 6. UI store options

| Option | Parts | Cost (qty 10) [E] | Full-brightness session | Protection layers |
|---|---|---|---|---|
| **U0 no store (recommended)** | 0 | 0 | ~13 s, then 73–140 cd/m² | none needed |
| U1 KISS EDLC: BQ25173 charger (from 3.45 V, ISET sets line draw, /CE from GPIO), 60 F HV1840-2R7606-R, TPS61021A boost into the TPS61169 input, maker reference circuits | ~14 + staking | ~$11 | 250 cd/m²: 5.6 min worst / 8.9 min typical; 150 cd/m²: 12.8 min / 97 min [M §G] | none beyond the maker ICs: an EDLC is not lithium |
| U2 #9 LIC store (HSH1840) | ~180 + ICs | ~$40–50 | 15 min (Must) | two-layer lithium-class protection |

U1 replaces the #6 throttle loop (INA186, 2 × OPA388, the Q90 pair, TPS2553, 2 × TLV7011) with a
fixed-current charger. The line draw is the charger's set current, a hardware value, plus the rest of the
board. It needs one schematic check: that the TPS61021A path and the line path can share the backlight
input without a custom OR circuit. If they can't, U1 grows by an ideal-diode IC.

What Stefan gives up with U0: long bright sessions (§4). With U1, he gets 5–9 min at 250 cd/m² for 14
parts and no lithium.

## 7. Hold-up options

| Option | Parts | What happens at a power cut |
|---|---|---|
| **H0 none (recommended)** | 0 | The bulk cap gives 85 ms (17.5 VAC) to 174 ms (24 VAC) at 0.4 W [M §E]. Every output turns off as the TPSI3050s lose supply. Firmware sees V_bus fall and drops Y at once. A last-gasp MQTT message is best effort only. HA notices through availability timeout. |
| H1 small last-gasp hold-up: TPS61094 + 1–5 F cell, maker reference | ~9 | Ride-through of seconds; a guaranteed last gasp |
| H2 today's 15 F | ~15 | As specified now |

With H0, firmware does three things:

- writes settings to flash when they change;
- after **every** boot, waits the 5 min compressor minimum-off before Y1 (heat and fan may start at once);
- runs schedules from NTP time once Wi-Fi is up. Until then, it holds the last setpoint.

What Stefan gives up: ride-through of short dips (> ~0.1 s now reboots). After any blink, cooling waits
5 min, and HA gets no guaranteed "power lost" message.

## 8. Outputs, interlock, watchdog and sense

- **Outputs:** 3 × TPSI3050DWZR (W1, Y1, G), Active. Each uses the TI back-to-back FET AC-switch
  reference: IC, 2 × CSD19538Q3A, CDIV1, CDIV2, C_VDDP, R_PXFR, VDD bypass and a SMAJ48CA across the
  output, about 9 parts per channel and 27 in total. Keep the G-S zener and ACS diodes only if the TI
  reference shows them (check at schematic).
- **Interlock:** 2 × SN74LVC1G97 configured as A·¬B. W1_EN = W ∧ ¬Y and Y1_EN = Y ∧ ¬W, so if both are
  driven, both are off. Discrete logic stays here because no off-the-shelf IC implements a 2-channel
  mutual lockout; the 1G97 is already the smallest standard part.
- **Output defaults:** 10 k pulldowns on W, Y and G. The S31 GPIOs are inputs at reset, so a reset turns
  every output off without a V_DRV switch.
- **Watchdog:** TPS3828-33DBVR (Active; the DBVT variants are obsolete or NRND). It is a 3.3 V
  supervisor plus 1.6 s watchdog, with open-drain /RESET into S31 EN. It needs a decap and a pullup, and
  the S31's EN RC is kept: 4 parts. Firmware rules:
  - kick only from the control-loop task, never from a timer interrupt;
  - drive WDI push-pull at all times (a floating WDI disables the TPS382x watchdog; check at schematic).

  The TPS3430 window watchdog stays a drop-in alternative if the reviewer wants a window check.
- **Terminal sense (W1, Y1, G):** each channel is two 12 MΩ 1206 in series, a 470 k bottom resistor to a
  shared 1.65 V bias (2 R + 1 C), and 1 nF. It feeds the S31 ADC, sampled at about 2 kHz over one cycle.
  - The signal stays within 0.73–2.57 V at 33 VAC.
  - No-call leakage is ≤ 1.4 µA rms, or 2.8 µA rms with one resistor shorted. Both are under the 8 µA
    limit.
  - V_bus gets 2 R + C.
  - Accuracy is about 5–10 %, enough for on/off and the 3.6 V pickup threshold.
  - Discrete parts stay here because a high-voltage divider is just resistors. No IC does it better.

## 9. Proposed architecture: part count

| Block | Main parts (MPN, lifecycle) | Placed parts |
|---|---|---|
| Plate and connector | J1 WAGO 2601-3107, J2 7 × Mill-Max spring pins | 8 |
| Front end | F1 0034.3111, R_IN 10 Ω pulse ≥ 2 W (MPN at schematic), 4 × STPS3150U, SMBJ48CA, 220 µF 100 V, 0.22 µF 250 V | 9 |
| Buck | LM5169PDDAR (Active) + maker reference | 10 |
| Watchdog | TPS3828-33DBVR (Active) | 4 |
| Interlock and defaults | 2 × SN74LVC1G97 + 2 decaps + 3 pulldowns | 7 |
| Outputs | 3 × TPSI3050DWZR (Active) + 6 × CSD19538Q3A + passives + 3 × SMAJ48CA | 27 |
| Terminal sense | 3 channels × 4 + bias 3 + V_bus 3 | 18 |
| Sensors and button | SHT45, OPT3001, SW1, I2C pullups, decaps | 7 |
| Backlight | TPS61169DCKR (Active) + L, D, caps, R_SET (hardware cap) | 8 |
| MCU, display and antenna | S31-WROOM-1U-N16R16V, DS1, J3, J4, ANT1, 5 × 33 Ω arrays, EN RC, decaps, CTP pulls | 25 |
| Radar island | A121, STM32L431, TLV75518, TCA9803, 1T45, crystal, ~21 passives (absorber not counted) | 28 |
| Board ID and spare decoupling | | 12 |
| **Total** | | **163** |
| If S31 pins run short | TCA6416A + 3; ADS7038 + 2 | +7 → **170** |
| Option U1 store | | +14 |
| Option H1 hold-up | | +9 |

The radar could shrink further to an Acconeer XM125 module (A121 + STM32L431 on one pre-certified
module). The mechanical fit on the chin tab needs hw-mechanical first, so I have not counted it.

## 10. Cost delta (rough)

| | Parts, qty 10 | Parts, qty 100 |
|---|---|---|
| Today, option E pinned base [C bom_totals on bom-v0] | $238.62 | $203.29 |
| + #8 rev 11f [C §R11f] | +$63.15 | +$40.34 |
| **Today total** | **≈ $302** | **≈ $244** |
| + #9 LIC store (not yet costed in a BOM) [E] | +$40–50 | +$30–40 |
| **Proposed (§9, hand roll-up) [E]** | **≈ $135** | **≈ $115** |
| **Delta** | **≈ −$167 (−55 %)** | **≈ −$129** |

- The display ($45.88), the TPSI3050s and FETs ($20), the radar (~$17), J1/J2 (~$17), the S31 ($7) and
  the antenna ($7) are about 85 % of the proposed cost. They don't change.
- Assembly: about 132 → 45 unique parts, roughly −$25 per unit at qty 10 in extended-part fees. There are
  also about 60 % fewer joints [E].

## 11. requirements.md changes each removal needs

| Removal | Section | Change |
|---|---|---|
| 1, 2, 18: R_S domain, VA-fault logic, 100 V buck | Functional 7, "Hard ceiling (hardware)" | "**Ceiling: ≤ 3.25 VA in any 200 ms window from 1 s after power-up, in normal operation, set by firmware and by a hardware LED-current maximum; ≤ 17 VA in the first second.** An internal fault may exceed it; the fuse clears hard shorts, and other faults are alerted." |
| 3: hold-up | Functional 7, AC-loss paragraph | Replace the 15 F guarantee with: "On loss of 24 VAC all outputs turn off within 0.2 s because the drivers lose supply. Y is dropped at once by firmware. Settings persist on change. The last gasp is best effort. After every boot, Y1 waits the compressor minimum-off." Delete the AC-present detector, the 2.0 s/2.6 s bounds and the 1.0 s ride-through. |
| 3: hold-up | Functional 7, consequences | Delete "hold-up cell ready in about 20 min" and the load-shed steps "slower hold-up charging" and "backlight onto the store / slower store charging". |
| 13, 14: UI store | Functional 7, design draw | Shed order becomes "screen dim, then Wi-Fi power save, then screen off". Replace "Bursts above 2.0 VA are carried by the store" with "Bursts above 2.0 VA are paid back under the 30 s average." Replace "a continuous screen session may dim a little short of 15 min" with "after about 13 s of full brightness, a continuing session dims to the level the average allows (73 cd/m² worst, 140 typical)". |
| 10: master switch | Functional 10 and Safety interlock | Delete "plus a solid-state R-feed master switch" and "firmware or the watchdog opens the **required** R-feed master switch … cycled by the master with the W1 timers". New text: "A shorted output switch is detected by terminal sense within about 1 s and alarmed (device, HA, ntfy). The equipment's own limits remain the protection." |
| 9: sense | Functional 10 | "Each load terminal (W1, Y1, G) has voltage sense." R and C are not sensed; the wiring check infers them from power present. |
| 4, 5: watchdog and logic | Safety, outputs off | Unchanged in intent. Add "outputs default off through pulldowns while the MCU is in reset". |
| 9: no-call | Safety | Unchanged (8 µA), now met with one shorted sense resistor as well. |
| 15: variants | parts-selection / interface contract | S31 option E only; variants a–d archived. |

## 12. Assumptions and open items

1. **S31 GPIO and ADC count** are not verified. The expander and ADS7038 options are carried for that
   (+7 parts).
2. **S31 TX peak current vs the LM5169 0.64 A minimum average limit.** If it is short, use the LM5164,
   where a faulted unit draws ~11–13 VA.
3. **Model inputs:**
   - diode drop 0.40 V + 0.12 Ω, buck η 0.80–0.85 and idle 0.25 W are [E];
   - the loads are [C] from §3.5;
   - the VA model is a time-domain rectifier simulation, not a measurement.
4. The **ZSR106 fuse** rating and how it reacts to a ~6 VA faulted unit are unknown.
5. The **limited-power-source status** of the fused input needs a qualified reviewer. No safety claim is
   made from this study.
6. The **R_IN part** (10 Ω, pulse-rated for ~34 W for ~0.1 s, ≥ 2 W continuous) is to be selected at
   schematic. Candidates are a 2 W MELF or two 2512 pulse resistors in series.
7. The **TPSI3050 reference** passive set and the TPS382x WDI-float behaviour are to be confirmed at
   schematic.
8. **Mechanical:** J2 goes from 9 to 7 pins, C_BULK gets smaller, and the C90/BT1 slots and staking go
   away. Needs hw-mechanical.
9. **UX:** the 13 s burst and dim-to-73/140 behaviour needs hw-ux sign-off against the 225 cd/m² floor.
