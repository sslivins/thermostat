# radar_ti_calc.py output (revision 3)

A121 (applied v0.9) vs TI. C = cited, D = derived from cited inputs, E = estimate, A = assumption. Rows built on D/E inputs are sensitivities, not bounds.

## 1. TI peak power: cited inputs, then derived scenarios

**Cited inputs (C, SWRS323B):**

| Quantity | Value | Source | What it is |
|---|---|---|---|
| Active power 1TX3RX, BOM-opt 1.8 V IO | 1.064 W | Table 7-12 (1.8 V IO topologies; Table 7-11 is the 3.3 V IO table) | typical, nominal active profile (not a max) |
| Active power 1TX3RX, power-opt 1.8 V IO | 0.803 W | Table 7-12 | typical, nominal active profile |
| Peak current, 1.8 V rail, BOM-opt | 1450 mA | Table 7-14 | peak current at typical rail voltage |
| 1.8 V rail range | 1.71–1.89 V | §7.4 ROC | |
| TIDA-010967 input | 300 mA at 5 V | TIDUFE0A Table 2-1 | a source requirement for a different topology (LDO, USB); not a bound on the chip |

**Derived scenarios (D/E; η is an estimate):**

| Scenario | At the rails | At VBUCK, η 0.80 / **0.85** / 0.90 | × A121 0.311 W (η 0.85) |
|---|---|---|---|
| S-nom: nominal active profile (BOM-opt) | 1.064 W | 1.330 / **1.252** / 1.182 W | 4.0× |
| S-nom: nominal active profile (power-opt) | 0.803 W | 1.004 / **0.945** / 0.892 W | 3.0× |
| S-pk: 1.45 A × 1.80 V | 2.610 W | 3.262 / **3.071** / 2.900 W | 9.9× |
| S-pk-hi: 1.45 A × 1.89 V (ROC max) | 2.740 W | 3.426 / **3.224** / 3.045 W | 10.4× |

The A121 island 0.311 W is 88 mA × 3.533 V, itself built on a typical A121 figure (cr3-radar.md §4.2).

## 2. Unlimited TI feed: sensitivities against the v0.9 hardware-only bounds

Deciding fact: the **nominal** scenario alone, 1.252 W [D/E: cited 1.064 W ÷ estimated buck η 0.85], exceeds the v0.9 radar allowance (set point 1.232 − REST max 0.855 = 0.377 W). The conclusion does not depend on the η estimate: even a lossless buck (η 1.0) puts 1.064 W at VBUCK, 2.8× the allowance. No worst case is needed to reject an unlimited feed of the IWRL6432AOP.

| Check | A121 (v0.9) | S-nom | S-pk | S-pk-hi | v0.9 limit |
|---|---|---|---|---|---|
| REST max + radar | 1.166 W | 2.107 W | 3.926 W | 4.079 W | ≤ 1.232 W |
| LMR38020 output current at full coincident draw (VBUCK min) | 1.146 A | 1.423 A | 1.960 A | 2.005 A | ≤ 2.0 A rated |
| Bulk decay power in the AC-fail model (η 0.80) | 4.857 W | 6.034 W | 8.307 W | 8.499 W | v0.9 used 4.857 W |
| Radar exposure normal / ACS stuck (power × window) | 7.2 / 19.9 mJ | 28.9 / 80.1 mJ | 70.9 / 196.5 mJ | 74.5 / 206.3 mJ | ≤ 7.18 / 19.90 mJ |

Window energy with a well-behaved schedule (S-nom, one frame per 200 ms window, 10 ms processing [E]):

| Burst | RF-on | Window average | vs 0.311 W |
|---|---|---|---|
| 8 chirps | 0.32 ms | 9.1 mW | below |
| 16 chirps | 0.64 ms | 11.1 mW | below |
| 32 chirps | 1.28 ms | 15.1 mW | below |
| 64 chirps | 2.56 ms | 23.1 mW | below |
| 128 chirps | 5.12 ms | 39.1 mW | below |

That average rests on TI firmware and the chirp config; v0.9 proves the line cap without trusting radar firmware.

## 3. Current-limited feed + local reservoir (candidate topology; verdict: unproven)

Topology examined: VBUCK (sensed side of R90) → current limiter → reverse block → reservoir C_R → TPS628502 1.8 V buck (EN gated) → IWRL6432AOP. Every limiter value below is the datasheet **DC output current limit** (min/typ/max over temperature). The line-side columns are therefore **DC sensitivities**, not a line-side pass: they do not bound enable/inrush transients, the limiter's response time, input-side capacitance charging, or dynamic input power. Startup, dynamic input power and exposure for the actual path are unproven.

**3a. DC limiter corners → line side (DC max) and reservoir side (DC min): sensitivities**

| Limiter (DC output current limit) | DC I min / typ / max | DC line power at I max × VBUCK max | REST + that, DC (vs 1.232 W) | DC exposure normal / stuck (vs 7.18 / 19.90 mJ) | Reservoir input at I min × 2.90 V | Source |
|---|---|---|---|---|---|---|
| TPS2553 ILIM tied to IN | 50 / 75 / 100 mA | 0.353 W | 1.208 W below (DC only) | 8.16 / 22.61 mJ OVER | 0.145 W | C SLVS841G Electrical Characteristics (row 'ILIM shorted to IN'; outside the 15–232 kΩ recommendation [verify with TI]) |
| TPS2553 RILIM 210 kΩ | 110 / 130 / 150 mA | 0.530 W | 1.385 W OVER | 12.24 / 33.92 mJ OVER | 0.319 W | C SLVS841G Electrical Characteristics |
| TPS22948 (fixed) | 130 / 240 / 350 mA | 1.237 W | 2.092 W OVER | 28.56 / 79.14 mJ OVER | 0.377 W | C SLVSEZ7A ILIM, −40…125 °C |

No catalogue limiter found has a DC limit ≤ 88 mA at its maximum. The best corner found (TPS2553, ILIM to IN) is below the line set point **as a DC sensitivity only**; it is over the v0.9 0.311 W envelope and the P-RAD4 exposure limits even at DC, so §4.5 (Q-R9 bulk headroom) and the dropout bound would need re-proof, and the transient behaviour is not analysed.

**3b. Net energy at the reservoir node** (limiter min 50 mA × 2.9 V = 145 mW in; the earlier draft wrongly used I × VBUCK). Usable ½(V_hi² − V_lo²): 1.240 J/F at 3.3 V (ideal diode), 0.385 J/F at 3.03 V (Schottky); derating ×0.64.

- Processing (141 mW at the reservoir) vs feed 145 mW: net +3.8 mW. The reservoir barely recharges while the chip processes; recharge happens in idle/deep sleep.
- Idle (21.9 mW): net recharge rate 123 mW.

| Burst | Scenario | Burst deficit | C_R needed (ideal diode, derated) | C_R needed (Schottky) | Min burst period: burst + 8 ms proc + recharge |
|---|---|---|---|---|---|
| 4 chirps (0.16 ms) | S-nom | 0.177 mJ | 223 µF | 718 µF | 9.3 ms |
| 4 chirps (0.16 ms) | S-pk-hi | 0.493 mJ | 621 µF | 1997 µF | 11.9 ms |
| 8 chirps (0.32 ms) | S-nom | 0.354 mJ | 446 µF | 1436 µF | 10.9 ms |
| 8 chirps (0.32 ms) | S-pk-hi | 0.985 mJ | 1242 µF | 3994 µF | 16.1 ms |
| 14 chirps (0.56 ms) | S-nom | 0.620 mJ | 781 µF | 2512 µF | 13.3 ms |
| 14 chirps (0.56 ms) | S-pk-hi | 1.724 mJ | 2173 µF | 6990 µF | 22.3 ms |
| 16 chirps (0.64 ms) | S-nom | 0.708 mJ | 893 µF | 2871 µF | 14.1 ms |
| 16 chirps (0.64 ms) | S-pk-hi | 1.971 mJ | 2483 µF | 7988 µF | 24.4 ms |
| 32 chirps (1.28 ms) | S-nom | 1.417 mJ | 1785 µF | 5743 µF | 20.5 ms |
| 32 chirps (1.28 ms) | S-pk-hi | 3.941 mJ | 4966 µF | 15977 µF | 41.0 ms |

- 680 µF (ideal-diode block), S-nom: ≤ **12 chirps** per burst.
- 680 µF (ideal-diode block), S-pk: ≤ **4 chirps** per burst.
- 680 µF (ideal-diode block), S-pk-hi: ≤ **4 chirps** per burst.
- The 8-chirp TI PresenceDetect reference burst at S-pk-hi needs 1242 µF (ideal diode) or 3994 µF (Schottky); 680 µF does not cover it.
- Schedule check, DARK 4 Hz (250 ms frame), 16 chirps, S-nom: minimum period 14.1 ms ≤ 250 ms if the 16 chirps run as one burst with C_R ≥ 893 µF. With 680 µF the burst must be split; each sub-burst then needs its own recharge period (period ≥ burst + processing + recharge, not the 3 ms of the earlier draft). Whether the SDK detection chain tolerates split bursts is not shown [verify].

**3c. Startup, shutdown, reverse feed**

- Precharge starts after the U115 hold-off releases: 680 µF to 3.3 V at I min 50 mA = **44.9 ms** (typ 29.9 ms). Then QSPI boot ≈ 8 ms [E] and app init. CR3-ACK-S 5.00 s = hold-off max 4.75 s + 0.20 s ready [A] + one poll has no room: the ACK key would grow by ≥ 0.053 s [E].
- Inrush at enable is **not bounded** by this study. The 50–100 mA figure is a DC limit; the limiter's transient response into an empty reservoir, any capacitance on its input side, and the line-side input power during enable and burst transitions are unproven and would need datasheet transient data and a bench measurement.
- Stored energy after disable: ½CV² = 3.70 mJ; 1.58 mJ usable down to a 2.5 V buck UVLO [E]. That could run the radar in processing for 11 ms after the limiter turns off.
- P-RAD4 needs the island < 0.1 V within 1 ms of enable low. The buck EN must be on the gated signal (U117 path), and the 1.8 V island (≈ 50 µF decoupling [E]) needs a discharge ≤ 6.9 Ω (TPS628502 output-discharge option [verify] or a FET). Otherwise the reservoir keeps the radar alive after the limiter is off.
- Line side vs island side: after disable or AC loss, line-side energy is bounded by the limiter (3a). Energy the radar can still use comes from the limiter **plus** up to 3.70 mJ in C_R. P-RAD4's 'island energy across R117' must be split into a line-side limit (limiter) and an island-off timing limit (buck EN + discharge).
- Reverse feed: when VBUCK collapses, a charged C_R back-feeds VBUCK through the TPS2553 until its reverse comparator trips (VOUT − VIN 95–190 mV, then 3–7 ms to turn off; C SLVS841G Electrical Characteristics). That alters the VBUCK decay that P-BUF5 measures (up to 3.70 mJ). A separate ideal-diode block (≤ 1 µs [E]) is needed, or Q-R9 re-run with the back-feed.

**Verdict: unproven** for the analysed IWRL6432AOP route under the v0.9 budget. Startup (inrush), dynamic input power and exposure for the actual path are unproven; the DC rows in 3a are sensitivities only. A real topology needs: a limiter whose DC max holds the chosen envelope (none found at 88 mA) and whose transient behaviour is bounded, re-proof of §4.2/§4.5/dropout at that max, a reservoir sized for the chosen burst at the limiter min, a schedule with period ≥ burst + processing + recharge that the SDK chain accepts, a revised ACK key, gated buck + island discharge, reverse blocking, and new P-RAD4/P-BUF5 rows. None of it is bench evidence.

## 4. Average power: profile estimates

| Schedule | Chip avg | Tab (chip + flash) | At VBUCK (buck η 0.75 + static) | Limit | A121 v0.9 |
|---|---|---|---|---|---|
| Cited point: DS Table 7-13 major motion, 1 Hz, 1TX1RX, 10 chirps (C, 3.3 V power-opt) | 1.20 mW | 1.22 mW | 2.15 mW | tab 10 mW | 17.18 mW (tab 8.57) |
| Profile E1: 4 Hz, 16 chirps 3RX, 8 ms processing [E] | 7.27 mW | 7.29 mW | 10.24 mW | tab 10 mW | 17.18 mW (tab 8.57) |
| Profile E2: 4 Hz, 32 chirps 3RX, 15 ms processing [E] | 13.35 mW | 13.37 mW | 18.36 mW | tab 10 mW | 17.18 mW (tab 8.57) |
| Profile E3 (awake): 1 Hz, 16 chirps 3RX, 8 ms processing [E] | 2.18 mW | 2.19 mW | 3.46 mW | awake 5.2 mW | 2.96 mW |

These are profile estimates, not a like-for-like comparison: neither E1 nor E2 is shown to meet the CR-3 detection requirements (through-wall home/away, 0.4–1.5 m approach wake) that the A121 v0.9 schedule is sized for.
TIDUFE0A's 3–10 mW (Table 1-1) is a system figure for its own test environment and config, and its §3.4.3 measurement is a PIR-gated doorbell workload; it is not credited as a cross-check here.
Main-board static draw rises to ≈ 0.53 mW [E] with the limiter path.

## 5. Aperture: one method for both sensors

Method: cr3_radar.py §6 (finite radiating footprint + −3 dB cone at the window inner face), plus the geometric whole-footprint clearance per side: θ_side = atan((W/2 ∓ Δ − tol − F/2) / d1 max), the largest angle at which the whole footprint still has a line of sight through the window. The ± placement tolerance is applied against each side independently (each side at its own worst corner), not as one signed corner. Window: contract minimum clear aperture 15.5 (x) × 13.3 (y) mm and the 14.46 mm pocket inside height, centred (+31, −45.1).

Angles [A]: azimuth ±45° is a **scenario** for the P-RAD2 T2 oblique trajectory (the fixture sets the real angle); elevation −34° (torso at 0.4 m, device at 1.52 m, torso 1.25 m) to +18° (head 1.65 m at 0.4 m); at 1.5 m −10°.

| Sensor | Placement | d1 min / nom / max | HPBW y typ / max (RF, half-angle typ) | Cone y extent at d1 max (HPBW max) | Clip vs 13.3 / 14.46 (worst side) | Geometric clearance y, down / up (13.3 mm), each side at its own worst corner | Geometric clearance x, side A / side B (15.5 mm), each at its own worst corner | Req. el −/+ | Az scenario |
|---|---|---|---|---|---|---|---|---|---|
| A121 | centred (Δ 0.00, 0.00 ± 0.2 per side) | 7.34 / 7.90 / 8.43 mm | 53° / 64° (±26.5°) | 16.0 mm | 1.57 / 0.99 mm | 24° / 24° | 30° / 30° | −34° / +18° | ±45° [A] |
| IWRL6432AOP | short edge at a tab side edge (Δ 1.40, 0.00 ± 0.2 per side) | 7.14 / 7.72 / 8.30 mm | 60° / 90° (±30.0°) | 22.5 mm | 4.79 / 4.21 mm | 23° / 23° | 21° / 36° | −34° / +18° | ±45° [A] |
| IWRL6432AOP | long edge at the tab tip (y −50.3) (Δ 0.00, 1.70 ± 0.2 per side) | 7.14 / 7.72 / 8.30 mm | 60° / 90° (±30.0°) | 22.5 mm | 6.49 / 5.91 mm | 12° / 32° | 29° / 29° | −34° / +18° | ±45° [A] |

- A121: C A121 DS v1.8 (HPBW; one-way vs two-way definition [verify]; package used as footprint, as v0.9).
- IWRL6432AOP: footprint D from Fig. 7-11 dims; HPBW E read by eye from Fig. 7-9/7-10 (57–63 GHz, one-way, RX and TX); package height E [verify].
- **Geometric clearance is not RF gain.** The clear half-angle is the largest angle at which the whole footprint has an unobstructed line of sight through the window. Beyond it, only some rays from part of the footprint clip at the window edge; it does not mean the signal lies outside the HPBW, and inside it does not guarantee gain. RF gain at any angle is set by the antenna pattern (HPBW column) together with the radome and edge diffraction, and must be measured.
- Neither sensor has the 45° azimuth scenario or the −34° near-field elevation inside its whole-footprint clear angle, so partial clipping is possible there for both. The 45° line of sight is a scenario [A]: P-RAD2 specifies an oblique trajectory, not a fixed angle, unless the fixture establishes one. Loss, angle accuracy and front/back at those angles need the W1F coupon and assembly measurements (P-RAD1/P-RAD2) for whichever sensor is used.
- The earlier draft compared TI's ±70° detection FoV with the A121 HPBW and treated the A121 as a point source; both errors are withdrawn. Read from the plots, the TI one-way element HPBW (≈ 60–90° [E]) is wider than the A121's (53/64° C), so more of its −3 dB cone meets the window edge (clip column). On geometric clearance, each side at its own worst corner: the centred A121 is symmetric (24°/24° y, 30°/30° x); the TI short-edge placement matches it in y but loses ≈ 9° on one x side; the long-edge placement loses ≈ 12° on the down side. That is a moderate, placement-dependent geometric penalty and a bench question, not a deciding reason.

## 6. IWRL6432WMOD screen (certified module; SWRS350B Dec 2025 rev Sep 2026)

| Item | WMOD | Our constraint | Result |
|---|---|---|---|
| Size | 31.0 × 15.5 × 3.8 mm max (C §9) | tab 12 × 10.5 mm, tab-back ≤ 0.6 mm; pocket 14.46 mm high, aperture ≥ 15.5 × 13.3 | does not fit the tab or the pocket; needs its own chin location and a larger window [mechanical] |
| Supply | VCC/VIO 3.135–3.465 V (C §5 ROC) | VBUCK 3.391–3.533 V | VBUCK max exceeds 3.465 V; an LDO would need ≤ 91 mV dropout at ~1 A: needs its own 3.3 V converter [E] |
| Peak | VCC 1000 mA + VIO 90 mA max (C Table 5-2) | island allowance 0.377 W | 3.60 W at 3.3 V, 3.78 W at 3.465 V (D): same limiter/reservoir problem as §3, unproven |
| Average | 4 m 1 Hz 8.70 mW; 11 m 4 Hz 36.10 mW; 15 m 5 Hz 54.46 mW (C Table 5-1, typ, 25 °C, indoor) | DARK headroom 366 mW (average); heat source near the chin sensor | these typical **averages** fit the average DARK headroom only; the hardware-only peak bound is not met (Peak row); the 11 m 4 Hz profile is 2.1× the A121 DARK bound and its heat location needs a thermal check [E] |
| Host interface | SPI (host is controller, mmWaveULink) + SPI_BUSY + WAKE_UP + nRESET + PRESENCE; all IO except nRESET non-fail-safe (C §5.11, §6.3.1) | S31 has 0 spare GPIO; one 74HC165 bit (RADAR_WAKE) | Autonomous mode: 1 GPIO (PRESENCE) + reset, one fixed config → one output only; we need two (home/away, wake). Secondary mode: ≥ 8 signals → needs an I²C-to-SPI bridge + GPIO [E] and isolation on non-fail-safe IO |
| Firmware | TI pre-programmed presence firmware; mode fixed at load (C §6.3.1.2, §6.3.2) | — | no companion MCU; host library port to ESP-IDF [E] |
| FCC | single-modular grant, FCC ID 2AXJSIWRL6432BAFCLI; MPE statement 20 cm; 'must not be collocated or operate with any other antenna or transmitter' (C §7.1) | wall thermostat touched at < 20 cm; S31 has 2.4 GHz radios | grant conditions not met as-is → host needs a TCB/lab determination (permissive change or new filing) [verify] |
| ISED (Canada) | none listed (C Table 7-1: FCC, ETSI/CE, MIC) | Sun Peaks site is in Canada | separate ISED certification needed [verify] |
| RF | EIRP 19 dBm max (FCC); antenna 4.4 dBi typ; FoV ±60°; 15 m boresight, 7–9 m at ±60° (C §5.7, §8.2); band 57.1–59.3 GHz in §5.7 vs 57–61.5 GHz on the product page | — | band statement inconsistent [verify] |
| Price / stock (ti.com 2026-12-13) | IWRL6432BAFCLIMBBR $18.24 (1–99), $15.93 (100–249), $12.29 (250–999), $10.99 (1k); ACTIVE, out of stock, sample limit | — | BP-IWRL6432WMOD EVM $163.90, in stock |

Screen result: the module removes RF layout and most §15.255 test effort for its own grant conditions, but on this host it does not fit the chin, needs a new 3.3 V rail, carries the same peak-power problem, needs ≥ 8 host signals for two outputs, and its FCC grant conditions (20 cm, no collocation) and missing ISED listing mean the host still needs a regulatory determination.

## 7. Island parts-and-fees subtotals (not CR-3 totals)

**7a. IWRL6432AOP island**

| Part | qty 1 | qty 10 | qty 100 | Source |
|---|---|---|---|---|
| − A121-001-T&R | −15.66 | −11.66 | −9.70 | C (cr3 §5) |
| − STM32L431CBU6 | −6.37 | −5.16 | −4.21 | C (cr3 §5) |
| − TLV75518P LDO | −0.45 | −0.35 | −0.29 | C 0.29@100; 1/10 E |
| − 24 MHz crystal (Y110) | −0.55 | −0.45 | −0.38 | C 0.381@100; 1/10 E |
| + IWRL6432BRQGAMYR (AoP) | +20.44 | +20.44 | +18.53 | C Digi-Key 2026-12-12 (fa07e48); qty 10 = qty 1 [E] |
| + QSPI flash 16 Mbit 1.8 V (SPRACH9 list) | +0.60 | +0.50 | +0.40 | E |
| + 40 MHz crystal 2016 | +0.55 | +0.45 | +0.35 | E |
| + TPS628502 1.8 V buck + inductor | +1.30 | +1.05 | +0.85 | E |
| + TPS2553 limiter + resistor | +0.80 | +0.65 | +0.50 | E |
| + Ideal-diode reverse block (LM66100 class) | +0.45 | +0.35 | +0.25 | E |
| + 680 µF 6.3 V polymer reservoir | +1.10 | +0.90 | +0.70 | E |
| + Island discharge FET | +0.10 | +0.08 | +0.05 | E |
| + Extra decoupling | +0.30 | +0.25 | +0.15 | E |
| + 1.8 V supervisor for NRESET | +0.40 | +0.30 | +0.25 | E |
| Extended-part fees, +6 unique × $3/order [E] | +9.00 | +1.80 | +0.18 | E |
| **Parts-and-fees subtotal vs the A121 island** | **+12.01** | **+9.15** | **+7.63** | not the frozen estimator |

**7b. IWRL6432WMOD**

| Part | qty 1 | qty 10 | qty 100 | Source |
|---|---|---|---|---|
| − A121-001-T&R | −15.66 | −11.66 | −9.70 | C (cr3 §5) |
| − STM32L431CBU6 | −6.37 | −5.16 | −4.21 | C (cr3 §5) |
| − TLV75518P LDO | −0.45 | −0.35 | −0.29 | C 0.29@100; 1/10 E |
| − 24 MHz crystal (Y110) | −0.55 | −0.45 | −0.38 | C 0.381@100; 1/10 E |
| + IWRL6432BAFCLIMBBR (WMOD) | +18.24 | +18.24 | +15.93 | C ti.com 2026-12-13 |
| + 3.3 V converter for the module (buck-boost class) + L | +1.60 | +1.30 | +1.05 | E |
| + Limiter + ideal diode + reservoir (as AoP) | +2.35 | +1.90 | +1.45 | E |
| + I²C-to-SPI bridge with GPIO (SC18IS606 class) | +1.50 | +1.20 | +0.95 | E |
| + Isolation buffer for non-fail-safe SPI/GPIO | +0.30 | +0.25 | +0.15 | E |
| Extended-part fees, +1 unique × $3/order [E] | +1.50 | +0.30 | +0.03 | E |
| **Parts-and-fees subtotal vs the A121 island** | **+2.46** | **+5.57** | **+4.98** | not the frozen estimator |

- Chip-only line, qty 100: AoP $18.53 vs the four removed parts $14.58 = **+3.95**; vs the three without Y110 $14.20 = +4.33. At ti.com's list ($25.43 at 100–249, 2026-12-13) the AoP line is +10.85.
- These subtotals are not comparable with the CR-3 delta (+$6.35 at qty 100, frozen estimator `hardware/bom/tools/bom_totals.py`, which includes PCB, assembly and fees on a different basis). A TI CR-3 total needs the same estimator run.
