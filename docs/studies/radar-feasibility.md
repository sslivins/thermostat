# Study: mmWave radar presence/approach sensing vs PIR

Issue #7. Curiosity study, **paper only**. It changes nothing in the Gate 2a baseline, BOM or interface contract.

| | |
|---|---|
| Author | hw-electronics (claude-opus-5.5) |
| Date | 2026-12-12 (all sources and prices accessed this date) |
| Budget baseline | `origin/hw/g2a-parts` @ f62f5a9: interface-contract v0.8l, energy-buffer v0.6, parts-selection §14.7 / §18.1 / §18.10 / §29 |
| Mechanical baseline | `origin/mech/g2a-concept` @ e10d554, mechanical-concept §14.2 (chin, PIR) |
| Calculations | [`radar_calc.py`](radar_calc.py), stdlib Python, run on builder.mi in `python:3.12-slim`. Output: [`radar_calc.out.md`](radar_calc.out.md) |
| Evidence type | Datasheet figures, aggregator price snapshots and calculations. **No bench measurement.** Every radome, false-trigger and coexistence figure is a prediction. |

Tags used below:
- **[E]** is an estimate or engineering judgement.
- **[verify]** is a fact not confirmed from a primary source in this study.
- **C** in the script comments means a figure cited from a datasheet.

## Summary

1. **Not for the v1 baseline.** The power budget is not the blocker. Acconeer's A121 needs only 0.2–19 mW at the rail, and the budget absorbs that if the radar is off while the screen is awake. The blockers are integration:
   - The §14.7 pin map has **0 spare GPIO**.
   - Acconeer publishes no RSS build for the ESP32-S31.
   - The chin's 10.5 mm inner height doesn't take the XM125 module (15 mm).
   - The black FR-PC front at 60 GHz is uncharacterised.
   - It adds a 60 GHz certification item.
2. **Best candidate:** Acconeer **A121**, a 60 GHz pulsed-coherent radar with antenna in package. It is the only candidate that meets all three needs:
   - it detects a stationary person;
   - it measures range with mm resolution, so it can do a 1–2 m approach gate;
   - it averages ≤ 20 mW in its presence modes.

   The Infineon BGT60LTR11AIP is cheaper and low-power, but it is Doppler-only: it can't see a still person and has no range. The TI IWRL6432 has the right features, but it needs three rails and full certification, and its ≈ 2 W chirp peaks don't suit a power-stealing supply. The 5 V modules (C1001, MR60BHA2, LD2410/LD2450) each draw 0.46–0.71 W, more than the 0.377 W REST headroom.
3. **Mode:** add the radar to the PIR; don't replace it.
   - The PIR (6 µA) stays the always-on trigger.
   - A PIR event wakes the A121 in a short-range smart-presence preset.
   - The screen wakes only when the radar sees someone at ≤ 1.5 m.
   - That costs about **1 mW average** (mode c), and the radar is only on while the screen is dark.
   - Optional: dark-time stationary presence for occupancy at **0.2–0.6 mW** (mode b).
4. **Added BOM:** about **$11–15 at qty 100 [E]** for an on-board A121, LDO, crystal and (if needed) a small companion MCU. The XM125 module costs $22.22 at qty 100 but doesn't fit the chin.
5. **Cheaper "wake when close" alternative:** an ST **VL53L4CD** time-of-flight sensor ($3.30 at 100). It needs an IR-transmissive window, which a carbon-black PC front isn't, and its cone is narrow (18°).
6. **Bench evaluation, if wanted:** Acconeer **XE125** ($121.09), plus printed FR-PC coupons. Nothing has been bought.

## Budget limits used

These figures are from the Gate 2a documents and are computed in `radar_calc.out.md`. W means VBUCK rail watts, the quantity the L1 throttle caps.

| Limit | Value | Source |
|---|---|---|
| Line cap | ≤ 3.25 VA in a sliding 200 ms window, from 1 s after power-up; modelled 3.176 VA | contract §11b; parts-selection §18.10 |
| L1 set point | 1.30 W (contingency 1.232 W) | §18.1 |
| REST, dark / awake / awake + recharge | 0.357 / 0.679 / 0.855 W | energy-buffer §4 |
| REST headroom | 1.30 − 0.855 = **0.445 W**; at contingency **0.377 W** | derived |
| Design point A (awake session) | 310 s at 1.30 W with **+1.6 J** margin, i.e. **5.2 mW** of extra awake load | energy-buffer §5 |
| First-second envelope | 16 VA cap vs 15.84 VA modelled: **0.16 VA (1 %)** margin ≈ 64 mW rail [E] | §18.10 |
| L5 degraded no-shed margin | 3.6 % of 289 mA = **10.4 mA** extra peak | FW-L5-RADIO / DU3 |
| Pins | **Spare GPIO: 0** | §14.7 |

Throttle behaviour (§18.1): the throttle caps total VBUCK current and starves only the UI branch (backlight and store charger). So a radar load that stays inside the REST headroom never raises line VA. It takes power from the branch instead, so while awake the store drains faster.

## Market precedent (added 2026-12-14)

From Google's Nest specifications page (support.google.com/googlenest/answer/9230098, re-read 2026-12-14):
- **Nest Learning Thermostat gen 4** lists "Soli sensor for Motion Sense" and **no PIR**. Power: 20–30 VAC, **4 VA startup and 2 VA standby**, with a built-in rechargeable lithium battery. Google says it works without a C wire in all but about 1 % of cases.
- **Nest Thermostat (2020)** lists **both** "Proximity (passive infrared sensor)" and "Soli sensor for Motion Sense". It is a shipped example of the PIR + radar combination this study recommends. It uses 2 × AAA backup cells, and some systems require a C wire or the Power Connector.
- **Nest Thermostat E and gen 3** use proximity and motion sensors only.
- **ecobee Smart Thermostat Premium** product page (re-read 2026-12-14): "Radar technology … for improved occupancy sensing and security". The lead also relayed that the Enhanced model has radar; that page wasn't re-read here.
- Google support answer 9251212, relayed by the lead and not re-read here: weak no-C power can disable motion sensing and Wi-Fi. This is consistent with gating the radar off in L5 degraded sessions here.

How that compares with this design:
- Gen 4's 2 VA standby and 4 VA startup sit beside this design's 3.25 VA window cap and 16 VA first second. Gen 4 has a lithium cell where this design has a supercap.
- Gen 4 shows that a Soli-class radar fits a no-C power-stealing budget. It doesn't show that the radar is always on; Google doesn't publish its duty cycle.

## Q1 Candidates

Current is at the part's own supply unless stated. Prices are authorised-distributor figures from Octopart or findchips aggregator snapshots taken 2026-12-12; Digi-Key's own site returned 403, so treat all prices as snapshots.

| Part | Type | Presence-mode average | Peak | Interface | Antenna | Size | Range / still person | Price @10 / @100 | Availability |
|---|---|---|---|---|---|---|---|---|---|
| **Acconeer A121** (A121-001-T&R) | 60 GHz pulsed coherent (PCR), 1.8 V | Measured on XM125 (A121 + STM32L431, includes MCU): presence Medium (0.3–2.5 m, 12 Hz) 5.3 mA; smart presence Short (0.06–1 m) 3.2 mA nominal / 0.4 mA wake-up; LP Wakeup 0.72 / 0.064 mA; distance detector 0.33 mW at 1 Hz. Hibernate 11 µA chip, 17.7 µA module | ≈ 78 mA in MEASURE (A121 DS v1.8) | SPI + INT + ENABLE; needs a 24 MHz crystal and the host RSS library | **AiP** | 5.5 × 5.2 × 0.88 mm | Detectors to several m (Medium preset 2.5 m, Long 5 m); **still person yes** (intra- and inter-frame breathing / micro-motion) | Mouser $11.66 / $9.70; Digi-Key $13.21 / $10.39 | Mouser 24,636; Digi-Key 16,151 |
| Acconeer **XM125** module | A121 + STM32L431CBY6 | As above | ≈ 88 mA [E] | **I²C** (presence and distance apps run on the module), UART, plus WAKE_UP and MCU_INT | AiP | 18.6 × 15 mm | As above | Mouser $26.66 / $22.22 | Mouser 1,344 |
| **Infineon BGT60LTR11AIP** | 60 GHz Doppler, 61.0–61.5 GHz, 1.5 V | 2.3 / 3.4 / 5.6 / 10.3 mW at pulse 5 µs per 2000 / 1000 / 500 / 250 µs (DS V2.61) | 128 mA pulse | Autonomous GPIO (target detect, direction) or SPI | AiP | 6.7 × 3.3 × 0.56 mm | Up to 7 m autonomous; **motion only, no range, no still person** | Mouser $8.65 / $7.44; Newark $8.85 / $6.32 | Mouser 5,050 |
| Infineon BGT60TR13C | 60 GHz FMCW | Active 201 mA typ; deep sleep 0.12 mA (DS V2.4.9) | ≈ 200 mA+ | SPI; raw ADC data to the host | AiP | 6.5 × 5.0 × 0.9 mm | FMCW range plus still person with host DSP | Newark $15.31 / $12.04 | **EOL**; successor below |
| Infineon BGT60UTR11AIP | 60 GHz FMCW (successor) | Not evaluated | – | SPI | AiP | VF2BGA-28 | – | Newark $10.73 / $9.69 (0 stock); CAD 12.94 / 10.15 in a separate snapshot [unverified] | **Conflicting** authorised stock |
| **TI IWRL6432AOP** (IWRL6432BRQGAMYR) | 57–63.5 GHz FMCW with on-chip M4 and HWA | 1.2 mW at 1 Hz, presence major motion (SWRS323B); minor motion (still person) is not in the DS, ≈ 10 mW [E]; deep sleep 0.66 mW | 1.2 V 1.1 A, 1.8 V 270 mA, 3.3 V 90 mA (≈ 2 W) | SPI / UART / CAN-FD | **AOP** | 10.9 × 6.7 mm | ≈ 10 m+; still person yes (minor-motion mode) | Digi-Key $20.44 / $18.53 | Digi-Key 1,791 |
| TI IWRL6432 (non-AOP, BDQGAMFR) | Same, external antenna | Same | Same | Same | No (PCB antenna) | FCCSP-102 | Same | Mouser $16.45 / $14.75 | Mouser 559 |
| TI IWR6843AOP (IWR6843ARQGALPR) | 60–64 GHz FMCW, 4 RX / 3 TX | **1.19–1.75 W** average (SWRS237C) | ≈ 5 W | SPI / UART / CAN | AOP | 15 × 15 mm | 10 m+; still person yes | Mouser $39.60 / $35.73 | Mouser 1,003 |
| DFRobot C1001 (SEN0623) | 61–61.5 GHz module | ≤ 100 mA at 5 V | – | UART + IO | Module | ≈ 30 × 30 mm [verify] | 11 m; presence, sleep, fall | Mouser $29.00; Newark CAD 44.13 | Mouser 329 |
| Seeed MR60BHA2 kit | 60 GHz module + XIAO ESP32-C6 + BH1750 | 0.5 W standby / 0.8 W active (kit) | 5 V / 1 A supply | Wi-Fi / UART | Module | Kit | Static presence 6 m | $26.90 (Seeed direct; no authorised distributor listing found) | Seeed |
| Hi-Link HLK-LD2410(C) | 24 GHz FMCW module | 79 mA at 5 V (listing) | – | UART + OUT pin | Module (patch) | 22 × 16 mm | 5 m, ±60°; still person yes | LCSC $4.44 / $3.35 (authorised status unverified) | LCSC 554 |
| Hi-Link HLK-LD2450 | 24 GHz tracking | 120 mA at 5 V (listing) | – | UART | Module | 15 × 44 mm | 6 m, ±60°; moving targets only | UnikeyIC $4.83 / $4.70 (non-authorised) | – |

Notes:
- The XM125 averages are at its 1.8 V supply. The calculations pass the same current through an LDO from the 3.3–3.5 V rail, which is conservative.
- Range figures are the vendors'. Real range behind the front wall is untested.

## Q2 Power fit

Method, all in `radar_calc.py`:
- **Rail power.** LDO-fed parts: rail W = I × 3.50 V (VBUCK; the TPS61094 passes through). 5 V modules: rail W = I × 5 V / 0.85 [E]. TI parts: rail W = P / 0.85 [E].
- **Mode (c), PIR-triggered.** 30 PIR events per hour × 10 s of approach ranging gives an 8.3 % duty [E], plus the hibernate floor.
- **Line VA.** Above the REST headroom, the excess load adds to line VA at k ≈ 3.25 / 1.30 = 2.5 VA per rail W [E].

The table compresses the output. **A** means the radar fits design point A's 5.2 mW awake budget if left running while the screen is awake.

| Candidate | (a) continuous | (b) ~1 Hz | (c) PIR-triggered | A? (a / b / c) | Within REST headroom 0.377 W? | Peak at V_SYS |
|---|---|---|---|---|---|---|
| A121, XM125-class, presence Medium | 18.6 mW | 0.64 mW (distance detector) | 0.99 mW (Short preset) | no / ok / ok | yes | ≈ 88 mA |
| A121, LP Wakeup preset | 2.5 mW | 0.22 mW | 0.27 mW | ok / ok / ok | yes | ≈ 88 mA |
| BGT60LTR11AIP | 13.1 mW | 5.4 mW (lowest listed duty) | 2.0 mW | no / no / ok | yes | 128 mA |
| IWRL6432AOP | ≈ 11.8 mW [E] | 1.4 mW | 1.7 mW | no / ok / ok | yes | ≈ 0.7 A at VBUCK [E] |
| IWR6843AOP | 1.40 W | 1.40 W | 0.12 W | no | **no** (+2.6 VA → 5.7 VA) | ≈ 1.8 A [E] |
| C1001 (5 V) | 0.59 W | 0.59 W | 0.59 W while on | no | **no** (+0.53 VA → 3.70 VA) | ≈ 180 mA |
| MR60BHA2 kit | 0.59 W | – | 0.94 W while on | no | **no** (+0.53 VA → 3.70 VA) | ≈ 0.5 A |
| LD2410 | 0.46 W | 0.46 W | 0.46 W while on | no | **no** (+0.22 VA → 3.40 VA) | ≈ 140 mA |
| LD2450 | 0.71 W | 0.71 W | 0.71 W while on | no | **no** (+0.82 VA → 4.00 VA) | ≈ 210 mA |

### Worked example: A121 in presence Medium, continuous (mode a)

- **Rail power:** 5.3 mA × 3.50 V = 18.6 mW.
- **Line VA, awake + recharge:** REST 0.855 W + 0.019 W = 0.874 W, which is below the 1.232 W contingency set point. The line therefore stays at the modelled 3.176 VA (≤ 3.25 VA), and the throttle doesn't act.
- **Design point A:** 18.6 mW × 310 s = 5.8 J, against a +1.6 J margin. **A fails by about 4.2 J** if the radar runs while awake. In the dark there is 1.30 − 0.357 − 0.578 (charger) = 0.366 W of headroom, so the radar is free.
- **Policy:** the radar runs **only while the screen is dark** and is off while awake. That is sensible anyway, because touch and the screen timeout handle an awake user. This policy makes all three modes fit for the A121, the LTR11 and the IWRL6432.

### Mode by mode

- **(a) Continuous.** A121, LTR11 and IWRL6432 fit the line cap in every state. They fit design point A only if gated off while awake; the exception is the A121 LP Wakeup preset at 2.5 mW, which fits even when awake. The 5 V modules don't fit. Their 0.46–0.71 W exceeds the 0.377 W headroom when awake + recharging, and the 3.25 VA cap is a **200 ms sliding window**, so the overrun can't be averaged away. While dark they would fit only by consuming nearly all of the store-charger allowance.
- **(b) Duty-cycled at about 1 Hz.** A121 0.2–0.6 mW and IWRL6432 1.4 mW: both fit everywhere, including awake. The LTR11's lowest listed duty, 5.4 mW, is right at the A budget. The 5 V modules can't usefully duty-cycle, because they boot and settle over seconds [E].
- **(c) PIR-triggered.** Gives approach distance at about 1 mW average for the A121, about 2 mW for the LTR11 and 1.7 mW for the IWRL6432, plus the PIR's 6 µA. For the 200 ms window, what counts is the **on-state** power, not the hourly average. The A121 on-state is 11 mW (Short nominal), well inside the headroom.

### Peak current, buffer and first-second envelope

- **First second.** The margin is 0.16 VA (1 %), worth about 64 mW of rail [E]. An enabled A121 (19 mW) would fit, but the rule is that the radar's enable is **pulled down at reset** and firmware turns it on ≥ 1 s after power-up or return. The envelope is then untouched, just like the panel and RGB.
- **L5 degraded session.** Every candidate's peak (≥ 40 mA, including the ToF and VCNL alternatives) exceeds the 10.4 mA no-shed margin. Under FW-L5-RADIO the radar must be **off for the whole degraded session**. Scheduling bursts between radio blocks is possible, but not worth the coupling.
- **Hold-up (AC fail).** The A121's 78–88 mA bursts are short (ms) [E]. The radar must still be **off on RUN_ON_AC** deassertion, so the 60 F store only feeds what the hold-up was sized for.
- **IWRL6432.** Its ≈ 2 W chirp peaks (≈ 0.7 A at VBUCK [E]) are a real problem:
  - they need a 3-rail PMIC and local bulk capacitance;
  - whether the buck and throttle current limit tolerate them is unverified.
  
  This is the main electrical reason it ranks below the A121.

## Q3 Function

| Need | PIR (EKMB1207112) | A121 | BGT60LTR11AIP | VL53L4CD ToF |
|---|---|---|---|---|
| Person sitting still | No (needs ΔT motion) | **Yes**: breathing and micro-motion, inter-frame presence; vendor-demonstrated, not tested here | No (Doppler) | Only if they sit in the narrow cone |
| Approach distance, wake at 1–2 m | No (5 m, any motion in a 90° cone) | **Yes**: range gate, smart-presence zones | No range; signal strength only | Yes, but in an 18° cone (≈ 0.5 m diameter at 1.5 m) |
| HVAC airflow | Susceptible: warm plume, sun patches | Air itself is invisible to it; flapping curtains, plants and papers in the gate are visible | Same as A121 | Immune |
| Ceiling fan | Weak, mostly thermal | **Strong Doppler target.** A fan 1–1.5 m above the thermostat may fall inside a 2.5 m gate; gate to ≤ 1.5 m and/or reject periodic signatures [E] | Strong, and no range to reject it | Immune unless in the cone |
| Pets | Detected | Detected; distance doesn't separate a cat on the counter | Detected | Detected if in the cone |
| People behind the wall | No | **Yes, attenuated.** A stud wall (2 × 12.7 mm gypsum) costs about 10–26 dB two-way [E]; a person in the next room 0.3–1 m behind the wall can land inside a 1.5 m gate if the back lobe isn't suppressed | Yes, no range | No |
| Wall vibration (furnace, doors) | No | Possible: moving the sensor relative to static clutter looks like motion [E] | Possible | No |

What this means for function:
- **Approach-to-wake** at ≤ 1.5 m is the strong case for radar, and it matches what Stefan sees on the Nest gen 4.
- **Stationary occupancy** is the second case. Its value is limited because a hallway thermostat usually isn't within 2.5 m of seated people.

False triggers need these mitigations:
1. A short gate, ≤ 1.5 m.
2. Approach confirmation: decreasing range over N frames.
3. A ground plane and absorber behind the AiP, to kill the back lobe into the wall [E].
4. A bench test with a fan, a pet stand-in, and a person behind a drywall panel.

## Q4 Integration

### Radar through the black PC front (60 GHz)

Single-slab transmission at normal incidence, from the script. PC εr 2.7–3.0 and tanδ 0.005–0.03 are **[E]**; the 0.03 case stands in for FR additive and carbon-black loss.

| Wall | One-way loss at 60.5 GHz | Worst case, 58–63 GHz | Comment |
|---|---|---|---|
| **1.2 mm** (current `front_t`) | 0.38–0.70 dB | ≤ 0.79 dB | ≈ 0.4 λ in the material, between the λ/4 reflection peak (≈ 0.74 mm) and λ/2. Loss is small, but the **reflection is not minimised** |
| **λ/2 ≈ 1.43–1.51 mm** | 0.08–0.49 dB | ≤ 0.52 dB | Recommended local window thickness |
| λ ≈ 2.9–3.0 mm | 0.15–1.1 dB | ≤ 1.06 dB | Narrower band, more loss |

**Loss is not the issue** with a 1.2 mm wall: 1–1.4 dB two-way. The issue is **reflection**. Energy bounced straight back into the receive antenna raises the close-range floor and varies with gap and temperature. Acconeer's HW integration guideline v1.9 §3.7 measures the least variation with a 1.6 mm ABS radome and the most with 0.7 mm.

Proposed radome window [E], subject to coupon tests. This is mechanical's call and is not a baseline change.
- A local flat pad in the chin, **1.45–1.50 mm thick** (λ/2 for εr 2.8–3.0), about 15 × 15 mm, made by a 0.3 mm inner boss on the 1.2 mm wall.
- Sensor-to-inner-face gap **d1 ≈ 2.48 mm** (λ0/2). If the wall stays at 1.2 mm, use m·λ0/4 ± 0.5 mm with m odd (1.24 / 3.72 mm).
- No paint, metallic ink, labels or texture changes over the window.
- FDM voids lower εr. 5–10 % voids move λ/2 from 1.48 to 1.51–1.55 mm, a tolerance the 58–63 GHz band absorbs.
- **The real unknowns** are the FR package and the carbon-black loading of Bambu PC FR and SABIC EXL9330S at 60 GHz. Carbon black can make tanδ far worse than 0.03. A coupon measurement through the XE125 is the first bench step.

### Placement

- **Behind the screen: no.** The LCD's backlight reflector, metal frame and ITO block 60 GHz [E]. The Nest gen 4's front is presumably designed as a radome, but no teardown exists to confirm it.
- **Chin: yes, with constraints.**
  - The chin is 19.4 mm visible, with a P35 inner height of **10.5 mm**.
  - A bare A121 (5.5 × 5.2 mm) on the main PCB fits beside the PIR (tab at x +30, B17), in the 40 mm centre sensor chamber.
  - **The XM125 (18.6 × 15 mm) doesn't fit** 10.5 mm. It is bench-only.
  - Keep the A121 ≥ 10 mm from the PIR lens [E]. Orient the beam forward; Acconeer's AiP lobe is roughly ±40° [verify the pattern].
  - The PIR's 90° cone and the radar's narrower beam overlap at 1–2 m in front, which is all the approach gate needs.

### Coexistence with the S31's 2.4 GHz radios: low risk

- 60 GHz is far out of band for 2.4 GHz; neither side's front end responds to the other.
- The top-band antenna keepout is about 80 mm from the chin.
- Residual risks:
  - harmonics of the A121's 24 MHz crystal (the 100th lands at 2.4 GHz and is very weak [E]);
  - supply ripple from the 78 mA bursts on V_SYS, which local decoupling and an LDO handle.
- Certification still has to assess **co-location**: simultaneous TX of the A121 and the S31 radios.

### CPU / DSP and pins

| Option | Processing | Host pins | Comment |
|---|---|---|---|
| Bare A121 hosted on the S31 | Acconeer RSS library (closed source) on the S31: ≈ 10–12 kB RAM, 79–94 kB flash; presence processing is light for a 320 MHz core [E] | SPI (shared SPI3 plus a new CS), INT, ENABLE: **3 new pins, none spare** | **Acconeer's ESP32 SDK covers ESP32, -C3 and -S3, not the S31.** The C3 build is RISC-V; whether it links for the S31 is unverified. Ask Acconeer |
| A121 + companion MCU (the XM125 design: STM32L431) | All on the MCU | I²C on the shared bus (GPIO 20/21, 100 kHz; a few bytes per frame), MCU_INT on a spare 74HC165 bit (polled), WAKE_UP needs **1 output** | Avoids the S31 port. The I²C address against SHT45 / OPT3001 / FT5426G needs checking [verify the XM125 address options]. Adds about $3–4 [E] |
| BGT60LTR11AIP autonomous | On chip | 2 GPIO outputs plus enable | Simplest, but motion-only |
| IWRL6432 | On-chip M4 + HWA | SPI or UART plus enable / host IRQ | Three supply rails; full certification |

The firmware power policy needs **one output** for enable or WAKE_UP; there are 0 spare GPIO today. That makes a radar a pin-map revision (I/O expander or a freed pin), so it isn't a drop-in.

### Certification

- **FCC §15.255** (eCFR, current text, fetched 2026-12-12). Field-disturbance sensors default to −10 dBm conducted / 10 dBm EIRP. Exceptions:
  - 57–61.56 GHz at ≤ 20 dBm with ≥ 16.5 ms off per 33 ms;
  - 57–64 GHz at ≤ 14 dBm with ≥ 25.5 ms off per 33 ms;
  - **61.0–61.5 GHz narrowband up to 40 dBm average.** This is where Soli (Nest gen 4, FCC ID A4R-GJQ8U at 61.25 GHz), the BGT60LTR11AIP and the C1001 sit.
  - §15.255(c)(3): pulsed sensors (≤ 6 ns pulses, ≤ 10 % duty, 13 dBm average EIRP). This is the A121.
- **A121:** FCC limited single modular approval **2AQ6KA1201** under §15.255(c)(3); ISED **24388-A121** (A121 DS v1.8). The host must:
  - follow Acconeer's layout conditions and labelling;
  - verify spurious emissions;
  - assess co-location with the S31.

  Far cheaper than a full grant.
- **IWRL6432 / BGT60 chips:** no modular approval was found in this study [verify], so a full §15.255 grant plus ISED certification would be needed.
- **ISED (Sun Peaks):** RSS-210, 57–71 GHz annex [verify the annex and issue], plus RSS-Gen. The A121's IC number covers the radio under the same host conditions.
- 24 GHz modules (LD2410/LD2450) fall under §15.249 / RSS-210; their own grants are unverified.

## Q5 "Wake when close" alternatives

| Part | Average power | Range / FoV | Black-front effect | Price @10 / @100 |
|---|---|---|---|---|
| **ST VL53L4CD** (DS13812 r8) | ULP mode 55 µA ≈ 0.19 mW (AN5870); ranging 22–24 mA, 40 mA peak; PIR-triggered ≈ 7 mW [E] | 0–1.2 m (1.3 m); **18°** | **Carbon-black PC is opaque at 940 nm.** Needs a separate IR-transmissive window (IR-pass ink on PMMA or glass) and crosstalk calibration with the real cover and gap | Mouser $3.57 / $3.30 (14,769 stock) |
| ST VL53L1X (DS12385 r8) | 0.9 mW at 1 Hz with a 20 ms budget and no target (1.4 mW with a target); ranging 16–18 mA | Up to 4 m (1.36 m short mode); 27° | Same window and calibration need | Newark $6.82 / $5.65; Arrow $4.35 / $4.23 |
| ST VL53L4CX (DS13805 r6) | Ranging 19–21 mA, 40 mA peak | To 6 m; 18° | Same | Mouser $3.77 / $3.30 (10,015) |
| **Vishay VCNL4040** (84274 r2.0) | 300 µA + LED average (100 mA / 320 ≈ 0.31 mA): ≈ 2 mW; shutdown 0.2 µA; LED peak up to 200 mA | **0–200 mm**: hand approach only, not 1–2 m | Same IR window, plus an optical barrier between LED and PD | Newark $1.69 / $1.30 (3,128) |

ToF verdict:
- The cheapest real "wake at about 1 m" option, at 1–7 mW.
- Its narrow cone means someone walking past at an angle won't wake it. That may be a feature.
- It needs a second window in the black front, unlike radar.
- The VCNL4040 is a phone-style "hand near" sensor. It could double as the ALS, but it doesn't meet "wake within 1–2 m".

## Q6 Recommendation

| Item | Recommendation |
|---|---|
| v1 viability | **Not for v1.** Power fits with the dark-only policy, but the pin map has 0 spare, the chin height excludes modules, there is no S31 RSS build, the PC front at 60 GHz is untested, and there's a certification item. Revisit as a v1.x / v2 option. |
| Best candidate | **Acconeer A121** on the main board in the chin, with a small companion MCU running Acconeer's I²C presence app. The S31-hosted RSS is an alternative if Acconeer confirms support. |
| Mode | **PIR-triggered approach gate (c):** PIR → A121 smart presence Short (0.06–1 m) or a custom 0.3–1.5 m gate → wake the screen. Optional **(b)** stationary presence at about 1 Hz while dark. Off while awake, off in L5-degraded sessions, off on AC fail, held off for the first second. |
| Replace or add | **Add to the PIR.** The PIR is the 6 µA always-on trigger with 5 m reach. Replacing it with the A121 LP Wakeup preset (2.5 mW continuous) is possible on power, but its range is unpublished [verify]. |
| Added BOM [E] | Qty 100: A121 $9.70 + 1.8 V LDO ≈ $0.15 + 24 MHz crystal ≈ $0.30 + passives ≈ $0.20 ≈ **$10.4** hosted on the S31; **≈ $13–15** with a companion MCU; plus a possible I/O expander ≈ $0.5. The XM125 module ($22.22) is bench-only. |
| Main risks | (1) 0 spare GPIO; (2) no ESP32-S31 RSS build; (3) black FR-PC / carbon-black loss at 60 GHz, and a 1.2 mm wall that isn't λ/2; (4) false triggers through drywall, from ceiling fans and pets, and from wall vibration; (5) co-location in the host certification; (6) closed-source RSS and long-term supply from a single small vendor (Acconeer); (7) every figure here is a datasheet or vendor number — nothing is measured. |
| Bench evaluation (not purchased) | **Acconeer XE125** (XM125 on a carrier, works with Acconeer Exploration Tool): **$121.09**, Mouser 293 / Digi-Key 529 in stock. Optional: XE121 $153.75 (A121 + XC120 for raw-data work); Infineon DEMOBGT60LTR11AIPTOBO1 $128.57 (Newark, 15) for a motion-only comparison; TI IWRL6432AOPEVM $199.38 (Arrow) only if FMCW is wanted. Coupons: 1.2 / 1.5 / 3.0 mm flats in Bambu PC FR black, and EXL9330S if a moulded plaque is available. |

### Bench plan (for when Stefan approves hardware)

Run with the XE125 behind coupons, measured on a power analyser:

1. **Radome.** Envelope amplitude and direct leakage at 0–0.3 m with no coupon vs. 1.2 / 1.5 / 3.0 mm coupons. Gap sweep d1 = 1–6 mm.
2. **Approach gate.** Walk-up trials at 0°, 30° and 60°. Wake distance repeatability for a 1.5 m gate, with 20 trials per angle.
3. **Stationary.** A seated or standing still person at 0.5 / 1 / 2 m: detection rate over 5 min.
4. **False triggers.**
   - A ceiling fan at 1–2.5 m.
   - A floor fan blowing a curtain.
   - A pet or a pet-sized moving target.
   - A person 0.3 / 1 m behind a 2 × 12.7 mm gypsum stud-wall panel, with the sensor mounted on the panel.
   - A furnace-like vibration source on the panel.
5. **Power.** XM125 module current in the Short, Medium and LP Wakeup presets at 1–2 Hz, compared with Table 6 of the smart-presence guide.
6. **Coexistence.** An S31 dev board with Wi-Fi TX at 5 cm and at 80 mm: check radar noise floor and Wi-Fi throughput (informal; not a certification test).

Stop condition: if 1.5 mm black FR-PC adds more than 3 dB two-way loss, or leakage masks targets inside 0.3 m, the black front needs a different window material before any design work.

## Sources (accessed 2026-12-12)

Acconeer:
- A121 datasheet v1.8 (2025-02-03): power states, FCC 2AQ6KA1201, ISED 24388-A121.
- XM125 datasheet v1.2: Table 4 power and pinout.
- XM126 datasheet v1.5.
- A121 Presence Detector and A121 Smart Presence reference application, a121-v1.14.0: presets in Table §2, power in Table 6, memory in Table 5.
- A121 ESP32 porting guide a121-v1.14.0: supported targets ESP32, C3 and S3.
- Hardware integration guideline v1.9 (2025-10-02) §3.7: radome.

Infineon:
- BGT60LTR11AIP datasheet V2.61.
- BGT60TR13C datasheet V2.4.9 (2023-11-21).

TI:
- IWRL6432 SWRS298B (rev. March 2025).
- IWRL6432AOP SWRS323B (rev. August 2025): power table §7, package 10.9 × 6.7 mm.
- IWR6843AOP SWRS237C (rev. June 2025).
- IWR6843 SWRS219F.

ST:
- VL53L1X DS12385 Rev 8 (Aug 2024).
- VL53L4CD DS13812 Rev 8 (Jul 2024).
- VL53L4CX DS13805 Rev 6 (Jul 2024).
- AN5870 (VL53L4CD ultra-low-power).

Vishay:
- VCNL4040 Doc 84274 Rev 2.0 (2026-01-20).

Modules (vendor pages; not datasheets of record):
- DFRobot SEN0623 (C1001) wiki.
- Seeed MR60BHA2 wiki.
- Hi-Link LD2410 / LD2450 listings.

Regulation:
- 47 CFR §15.255 via the eCFR renderer API (current text).
- FCC ID A4R-GJQ8U (Nest Learning Thermostat gen 4, 61.25 GHz).

Prices and stock:
- Octopart search and findchips snapshots, 2026-12-12; Digi-Key and Mouser direct sites were not reachable.
- TI inventory API `ti.com/storeservices/cart/opninventory` (stock only).

Project:
- `origin/hw/g2a-parts` @ f62f5a9: interface-contract v0.8l, energy-buffer v0.6, parts-selection.
- `origin/mech/g2a-concept` @ e10d554: mechanical-concept.
