# Radar study: Acconeer A121 (CR-3 v0.9) vs Texas Instruments

Issue #8, CR-3. Paper study only: no purchases, no contract change.

- **Baseline:** the applied **contract v0.9-draft** (`hw/cr3-radar`, branch
  base 733e0c9, `docs/cr3-radar.md` rev 7). `hw/cr3-radar` has since moved
  to 9ed824f (radome fallbacks, absorber Q-R12, ABS-T not fitted). None of
  the numbers cited here changed. ABS-T is not an H-CR3-ISO closure path in
  v0.9, so this study does not offer it as a fallback.
- **Why:** Stefan asked (13 Dec) for a proper A121 vs TI head-to-head and a
  check for a newer TI low-power 60 GHz part. He prefers TI as a company;
  the decision here is on merit.
- **Revision 2** answers review #8 7679087307 (six findings). **Revision 3**
  answers review #8 7679300760 (four labelling and precision findings). Both
  change tables are in §14.
- **Calculations:** `docs/studies/radar_ti_calc.py` →
  `radar_ti_calc.out.md`, run on builder.mi (`python:3.12-slim`, Python
  3.12.16). "Calc §n" means that output.
- **Tags:**
  - **[C]** cited (source in §13);
  - **[D]** derived from cited inputs by the arithmetic in the calc;
  - **[E]** estimate; **[A]** assumption;
  - **[verify]** confirm before any decision that depends on it.

  Results built on [D]/[E] inputs are **sensitivities, not bounds**. TI
  sources were accessed 2026-12-13.

## 0. Answer

1. **Newer TI parts.** There are two, and neither replaces the
   IWRL6432AOP for this board today.
   - **IWRL6322AOP** (silicon, **PREVIEW**). Advance-information datasheet
     SLVSOI7 (Nov 2026); pre-production orderable XI6322RQGCAQER.
     - 57–64 GHz, 2TX/2RX antenna-on-package, 5.4 × 7.5 mm.
     - Configurable "smart front end": a locked application core with a
       built-in presence/motion algorithm.
     - SPI/UART/GPIO host interface.
     - **No electrical or power data published yet**, so its peak current
       and power are **unknown**. Nothing in this study's power analysis
       applies to it.
     - It is the first TI part close to the A121 in size. It is a watch
       item (Q-TI6), not a candidate.
   - **IWRL6432WMOD** (certified **module**, ACTIVE, Dec 2025). It is built
     on the IWRL6432W die, so it is not a silicon successor. Screened in
     §9: it does not fit the chin, and its FCC modular grant does not cover
     this host as-is.
   - Not low-power successors (§1):
     - IWRL6844: 4TX/4RX, on MMWAVE-L-SDK 6;
     - AWRL6888: **PREVIEW**, 8TX/8RX automotive in-cabin part, on
       MMWAVE-L-SDK 6.
2. **Recommendation: keep the A121 for CR-3.** It is a reasonable choice for
   this enclosure. This study does **not** show that TI has no viable route,
   and it does not prove the A121's bench performance.
   - **Why the A121 stays:** the analysed TI route (IWRL6432AOP chip-down)
     cannot be fed directly under the v0.9 budget. It would need a
     current-limited feed with a local reservoir, which is **unproven**
     (§3.3).
     - No catalogue limiter found has a DC limit ≤ 88 mA at its maximum.
     - The best corner found (TPS2553, 100 mA DC max) is below the line set
       point **as a DC sensitivity only**, and it is over the v0.9 radar
       envelope and the P-RAD4 exposure limits even at DC.
     - Startup, dynamic input power and exposure are unproven for the
       actual path.
     - v0.9's power proofs, ACK key and bench rows would all change.

     This conclusion covers only the IWRL6432AOP route; other TI parts
     (notably the IWRL6322AOP) are not analysed.
   - **Other differences:**
     - the parts-and-fees subtotal is about **+$7.63 at qty 100** [E] (§7);
     - TI stock is thinner;
     - the aperture is a moderate penalty that depends on placement, not a
       decisive one (§4.5);
     - the average-power winner is **open** (§3.4).
3. **Is TI's peak power a deal-breaker for power stealing (IWRL6432AOP)?**
   - **Unlimited feed: yes.** The nominal active profile alone, 1.252 W at
     VBUCK [D/E: the cited 1.064 W ÷ an estimated buck efficiency of 0.85],
     exceeds v0.9's 0.377 W radar allowance. That doesn't depend on the
     efficiency estimate: even a lossless buck gives 1.064 W, 2.8× the
     allowance. No worst case is needed to show this (calc §2).
   - **Limited feed: not shown either way.** It might work, but it is
     unproven until the items in §3.3 are closed.
4. **When TI would win:**
   - the product later wants tracking or zones, and Stefan accepts the cost
     and a power-path redesign; or
   - the IWRL6322AOP reaches production with a peak power and interface
     that fit v0.9.

   §11 lists what would change in v0.9.

## 1. TI lineup and status (ti.com, 2026-12-13)

**Silicon**

| Part | Band | Status | What it is | Fit for us |
|---|---|---|---|---|
| **IWRL6432AOP** (IWRL6432BRQGAMYR / BRQAAMYR / BRQAAMY) | 57–63.5 GHz | ACTIVE | AoP, 3RX/2TX, M4F 160 MHz + HWA, FCCSP AMY 101-ball 10.9 × 6.7 mm; SWRS323B | **Best TI chip-down candidate** (§2–§8) |
| IWRL6432 (BDQGAMFR) | 57–64 GHz | ACTIVE | Same die, 6.45 × 6.45 mm, **external PCB antennas**; SWRS298B | Needs an RF antenna layout and an RF-grade outer layer [E] |
| IWRL6432W | 57–64 GHz | ACTIVE | Same die, WCSP 4.93 × 4.54 mm, **no AoP**; SWRS311 (Dec 2024) | Antenna design risk. It is the die inside the WMOD |
| **IWRL6322AOP** (XI6322RQGCAQER, pre-production) | 57–64 GHz | **PREVIEW** (Advance Info SLVSOI7, Nov 2026) | 2RX/2TX AoP, FCCSP AQE 57-ball 5.4 × 7.5 mm, configurable smart front end (locked core), on-chip presence algorithm, SPI/UART/GPIO, 1.8/3.3 V IO, deep sleep. The packaging table also lists **XI6311RQGCAQER** (1RX/1TX by TI's nomenclature [E]) | **Watch.** No power, peak, pattern or I²C data. ti.com preview price $9.18 (1–99) / $7.49 (100–249) [C] |
| IWRL1432 / AWRL1432 | **76–81 GHz** | ACTIVE | xWRL6432 family at 77 GHz | Wrong band for this use [verify] |
| IWRL6843 | 57–64 GHz | ACTIVE | **3TX/4RX** high-performance part | Higher power. Not a low-power successor |
| IWRL6844 / AWRL6844 | 57–64 GHz | ACTIVE | **4TX/4RX** | Higher power. On SDK 6 |
| AWRL6888 | 57–64 GHz | **PREVIEW** | **8TX/8RX** automotive in-cabin part, on SDK 6 | No benefit here |
| AWRL6432 | 57–64 GHz | ACTIVE | Automotive (AEC-Q100) variant | No benefit here |

**Module**

| Part | Status | What it is | Fit for us |
|---|---|---|---|
| **IWRL6432WMOD** (IWRL6432BAFCLIMBBR; pre-production XI6432BAFCLIMBBR) | ACTIVE, NEW | Certified module on the IWRL6432W die: patch antennas (3RX/2TX), TPS628502 buck, QSPI flash, 40 MHz crystal; 31 × 15.5 × 3.8 mm; 3.3 V; SPI + GPIO; FCC modular grant 2AXJSIWRL6432BAFCLI; SWRS350B | Screened in §9: does not fit the chin; grant conditions not met as-is |

**SDK split [C]**

- MMWAVE-L-SDK 05.05.04.00 (29 Aug 2025) covers the xWRL6432,
  IWRL6432AOP, IWRL6432W and xWRL1432.
- **MMWAVE-L-SDK-6** 06.01.03.04 (14 Oct 2026) covers the IWRL6844 and
  AWRL6888. SDK 5 does not list the IWRL6844.
- The WMOD's host side uses **MMWAVE-UDFP-APPSW** 01.01.00.05 (Jul 2026,
  mmWaveULink library).
- IWRL6322AOP SDK support is not yet published [verify].

Revision 1 wrongly put the IWRL6843 and IWRL6844 in one 4RX/4TX row, put
the IWRL6844 on SDK 5, and said there was no 2025–26 low-power part.

## 2. Head-to-head summary (A121 vs IWRL6432AOP chip-down)

| Item | **A121 island (v0.9)** | **IWRL6432AOP island** | Better |
|---|---|---|---|
| Radar | 60 GHz pulsed coherent, 1TX/1RX, AiP | FMCW, 2TX/3RX, AoP | TI (capability) |
| Processor | STM32L431 + closed Acconeer RSS | On-chip M4F + HWA (MMWAVE-L-SDK) | TI (one chip) |
| Supply | 1.8 V LDO (TLV75518P) | 1.8 V buck (TPS628502) + limited feed | A121 |
| Peak at VBUCK | 0.311 W (88 mA, built on an A121 typical) | S-nom **1.252 W** [D/E, buck η estimate]; S-pk 3.07 W, S-pk-hi 3.22 W (scenarios) | A121 |
| Peak containment | none needed | limiter + reservoir: **unproven** (§3.3) | A121 |
| DARK average at VBUCK | 17.18 mW (conservative frame bound) | 10.2 / 18.4 mW for profiles E1 / E2 [E]; not shown to meet the same detection requirements | **open** |
| AWAKE average | 2.96 mW | 3.5 mW (E3) [E] | open |
| Tab heat (DARK) | 8.57 mW | 7.3 / 13.4 mW (E1 / E2) [E] | open |
| Package | 5.5 × 5.2 × 0.88 mm | 10.9 × 6.7 mm, edge ≤ 0.3 mm from a PCB edge | A121 |
| Aperture (same method; geometric whole-footprint clearance, each side at its own worst corner) | y 24/24°, x 30/30° | y 23/23°, x 21/36° (short-edge placement) or y 12/32°, x 29/29° (long-edge) | A121 (moderate) |
| Angle of arrival | none | azimuth + elevation | TI |
| Front/back | P-RAD2 limits | P-RAD2 limits, not inferred equal | — (bench) |
| Range | Long preset 5 m (≥ 7 m [E]) | 15 m (TIDA-010967), "up to 20 m" (DS) | TI |
| Still person | yes (breathing band) | yes (minor-motion mode) | tie |
| Boot | STM32 internal flash | **external QSPI flash required** | A121 |
| Licence | Acconeer RSS closed binary | TI licence, export-gated download [verify] | TI (slightly) |
| Parts-and-fees subtotal, qty 100 | — | **+$7.63** [E] | A121 |
| Stock (snapshots) | Mouser 24,636 / Digi-Key 16,151 | Digi-Key 1,791 (12 Dec); ti.com out of stock, sample limit | A121 |
| Certification | full host §15.255 + ISED | full host §15.255 + ISED | tie |
| Dev kit | XE125 ≈ $121 | IWRL6432AOPEVM $159.50; BOOST $170.50 | A121 |

## 3. Electrical

### 3.1 Rails (SWRS323B §7 ROC and power topologies) [C]

- **Rails:**
  - VDD 1.2 V (1.14–1.26 V);
  - 1.8 V analog (1.71–1.89 V);
  - VIOIN 1.8 or 3.3 V.
- **BOM-optimised:** a single 1.8 V rail with 1.8 V IO.
- **Power-optimised:** external 1.2 V + 1.8 V, which cuts active power by
  about 25 %.
- **Ripple:** the 1.8 V ripple limits are tight (0.035 mVpp at 10 kHz,
  0.76 mVpp at 100 kHz). That calls for a buck with an LC post-filter
  [E].
- **Topology for our island:** our island is already 1.8 V, so the
  BOM-optimised 1.8 V-IO topology fits. The TLV75518P can't stay, because
  Table 7-14 gives a 1.45 A peak on the 1.8 V rail. The TPS628502 is the
  replacement.

### 3.2 Peak power (calc §1–§2)

**Cited inputs [C].** These are separate from the scenarios below.

| Quantity | Value | Source | Meaning |
|---|---|---|---|
| Active power 1TX3RX, BOM-opt 1.8 V IO | 1.064 W | Table 7-12 (1.8 V IO topologies; Table 7-11 is the 3.3 V IO table) | typical, **nominal active profile** (not a maximum) |
| Active power, power-opt 1.8 V IO | 0.803 W | Table 7-12 | typical, nominal profile |
| Peak current, 1.8 V rail, BOM-opt | 1.45 A | Table 7-14 | at typical rail voltage |
| TIDA-010967 input | 300 mA at 5 V | TIDUFE0A Table 2-1 | a **source requirement** for a different topology (LDO, USB); not a bound on the chip |

**Derived scenarios [D/E].** The buck efficiency η = 0.85 is an estimate;
calc §1 also shows η 0.80 and 0.90.

| Scenario | Rails | At VBUCK | × A121 0.311 W |
|---|---|---|---|
| S-nom (BOM-opt) | 1.064 W | 1.252 W | 4.0× |
| S-pk: 1.45 A × 1.80 V | 2.61 W | 3.07 W | 9.9× |
| S-pk-hi: 1.45 A × 1.89 V | 2.74 W | 3.22 W | 10.4× |

**The deciding fact needs no worst case.** S-nom alone (1.252 W [D/E]) is
above v0.9's radar allowance of 1.232 − 0.855 = 0.377 W, so an unlimited
feed of the IWRL6432AOP is rejected. The 1.252 W depends on the η 0.85
estimate, but the conclusion doesn't: at η 1.0 it is 1.064 W, still 2.8×
the allowance.

The other rows in calc §2 are **sensitivities**:

| Check (unlimited feed) | S-nom | S-pk-hi | v0.9 limit |
|---|---|---|---|
| LMR38020 current at full coincident draw | 1.42 A | 2.01 A | 2 A rated |
| AC-fail bulk decay power | 6.03 W | 8.50 W | 4.857 W |
| Radar exposure (normal / stuck) | 28.9 / 80.1 mJ | 74.5 / 206 mJ | 7.18 / 19.90 mJ |

**Duration.** TI's PresenceDetect config has 8 chirps of about 37 µs, so
about 0.3 ms of RF, then processing (0.120 W typ, a few ms), then deep
sleep. With a well-behaved schedule the 200 ms window average is
9–39 mW [E]. That figure rests on TI firmware, whereas v0.9 proves the
line cap without trusting radar firmware.

### 3.3 Current-limited feed with a local reservoir: **unproven** (calc §3)

Revision 1 proposed an "88 mA limiter plus 680 µF". Review found six
problems with it:

- the TPS22948 is a fixed ~240 mA part;
- a nominal limit setting is not a worst-case cap;
- the reservoir energy was computed with I × VBUCK;
- the 3 ms burst spacing ignored recharge time;
- the 8-chirp reference burst doesn't fit at the maximum profile;
- the reservoir is an energy source after disable.

All six are accepted, and the fix is now marked **unproven**.

**Topology examined.** VBUCK (sensed side of R90) → limiter → reverse block
→ reservoir C_R → TPS628502 (EN gated) → IWRL6432AOP.

**DC limiter corners (datasheet DC output current limit, min/typ/max over
temperature) [C].** The line-side columns are **DC sensitivities**, not a
line-side pass. They don't bound:
- enable/inrush transients or the limiter's response time;
- charging of any input-side capacitance;
- dynamic input power during enable and burst transitions.

| Limiter (DC limit) | DC min / typ / max | DC line power at max | REST + that, DC (vs 1.232 W) | DC exposure normal / stuck (vs 7.18 / 19.90 mJ) |
|---|---|---|---|---|
| TPS2553, ILIM tied to IN | 50 / 75 / 100 mA | 0.353 W | 1.208 W, below **at DC only** | 8.16 / 22.61 mJ **over** |
| TPS2553, RILIM 210 kΩ | 110 / 130 / 150 mA | 0.530 W | 1.385 W over | over |
| TPS22948 (fixed) | 130 / 240 / 350 mA | 1.237 W | 2.092 W over | over |

- **No catalogue limiter found has a DC limit ≤ 88 mA at its maximum.**
- The best corner (TPS2553 with ILIM tied to IN) has a caveat: that row is
  outside TI's recommended 15–232 kΩ range [verify with TI]. As a DC
  sensitivity it sits 24 mW below the line set point. That is **not** a
  line-side pass.
- Even at DC it does **not** keep the 0.311 W envelope or the P-RAD4
  exposure limits. So §4.5 (Q-R9 bulk headroom), the dropout bound and
  P-RAD4 would all need re-proof, including transients.
- **Startup, dynamic input power and exposure for the actual path are
  unproven.**

**Net energy and recharge.** Power into the reservoir node, worst case, is
50 mA × 2.90 V = 145 mW. Processing draws 141 mW at that node, so the
reservoir barely recharges (+4 mW) while the chip processes. Recharge
happens in idle (123 mW net).

| Burst | Scenario | C_R needed (ideal-diode block, derated ×0.64) | C_R with a Schottky block | Min period (burst + 8 ms proc + recharge) |
|---|---|---|---|---|
| 8 chirps | S-nom | 446 µF | 1.44 mF | 10.9 ms |
| 8 chirps | S-pk-hi | 1.24 mF | 3.99 mF | 16.1 ms |
| 16 chirps | S-nom | 893 µF | 2.87 mF | 14.1 ms |
| 16 chirps | S-pk-hi | 2.48 mF | 7.99 mF | 24.4 ms |

- **680 µF covers ≤ 12 chirps** at S-nom and **≤ 4** at S-pk / S-pk-hi.
  The 8-chirp reference burst does not fit at S-pk-hi.
- **A 4 Hz frame (250 ms) has room** for one 16-chirp burst plus recharge,
  but only with C_R ≥ 893 µF (S-nom) or ≥ 2.5 mF (S-pk-hi).
- **Split bursts** need period ≥ burst + processing + recharge, and it is
  not shown that the SDK detection chain accepts them [verify].

**Startup.**
- The precharge starts **after** the U115 hold-off: 44.9 ms at 50 mA
  (29.9 ms typ), then QSPI boot (~8 ms [E]) and app init.
- CR3-ACK-S (5.00 s = hold-off max 4.75 s + 0.20 s ready [A] + one poll)
  has no room for that, so the key would grow by ≥ 53 ms [E].
- **Inrush at enable is not bounded by this study.** The 50–100 mA figure
  is a DC limit. The limiter's transient into an empty reservoir and the
  line-side input power during enable are unproven.

**Shutdown and reset.**
- A charged 680 µF holds 3.70 mJ, of which 1.58 mJ is usable down to a
  2.5 V buck UVLO [E]. That is about 11 ms of processing after the
  limiter turns off.
- P-RAD4 needs the island < 0.1 V within 1 ms of enable low. So the buck EN
  must sit on the U117-gated signal, and the 1.8 V island (~50 µF [E])
  needs a ≤ 6.9 Ω discharge: a TPS628502 output-discharge option [verify]
  or a FET.

**Line-side vs island energy.**
- After disable or AC loss, **line-side** energy is bounded by the limiter
  at DC only; its transient contribution is unproven.
- The energy the radar can still use is the limiter feed **plus** up to
  3.70 mJ from C_R.
- So P-RAD4's "island energy across R117" splits into two rows: a
  line-side energy limit, and an island-off timing limit (buck EN +
  discharge).

**Reverse feed.**
- When VBUCK collapses, C_R back-feeds VBUCK through the TPS2553 until its
  reverse comparator trips (95–190 mV, then 3–7 ms to turn off) [C]. That
  changes the VBUCK decay P-BUF5 measures.
- The fix is a separate ideal-diode block (≤ 1 µs [E]), or a Q-R9 re-run
  that includes the back-feed.
- A Schottky block costs ~0.35 V of headroom and 3.2× the capacitance.

**Unchanged:**
- **L5:** the radar stays off (50 mA ≫ the 10.4 mA margin).
- **DU6:** 0 J.
- **First second:** the hold-off is unchanged.

**What would prove it:**
- a limiter whose DC maximum holds the chosen envelope;
- its transient behaviour (enable/inrush, response time, input-side
  capacitance, dynamic input power) bounded;
- §4.2/§4.5/dropout re-proof at that maximum, transients included;
- C_R sized at the limiter minimum for the chosen burst;
- a schedule the SDK accepts;
- a revised ACK key;
- gated buck plus island discharge;
- reverse blocking;
- new P-RAD4/P-BUF5 rows;
- then bench evidence.

None of this exists today.

### 3.4 Average power: profile estimates; winner open (calc §4)

| Schedule | TI at VBUCK | TI on the tab | A121 v0.9 |
|---|---|---|---|
| Cited point: DS Table 7-13, major motion 1 Hz, 1TX1RX [C] | 2.2 mW | 1.2 mW | — |
| Profile E1: 4 Hz, 16 chirps 3RX, 8 ms processing [E] | 10.2 mW | 7.3 mW | 17.18 mW (tab 8.57) |
| Profile E2: 4 Hz, 32 chirps, 15 ms processing [E] | 18.4 mW | **13.4 mW (> 10)** | — |
| Profile E3 (awake): 1 Hz, 16 chirps [E] | 3.5 mW | 2.2 mW | 2.96 mW |

- **These are profile estimates.** Neither E1 nor E2 is shown to meet the
  CR-3 detection requirements (through-wall home/away, 0.4–1.5 m approach
  wake) that the A121 v0.9 schedule is sized for.
- **Revision 1's cross-check is withdrawn.** TIDUFE0A's 3–10 mW covers only
  its own test environment and config, and its §3.4.3 measurement is a
  PIR-gated doorbell workload.
- **The power and tab-heat winner is open** until a TI schedule that meets
  the same requirements is supported by evidence (Q-TI7).
- Both sensors fit the 366 mW dark headroom easily. The limiter path adds
  about 0.5 mW of static draw [E].

## 4. Integration

### 4.1 Package and tab fit
- **Tab:** x +25 … +37 (12 mm), y −39.8 … −50.3 (10.5 mm).
- **AoP placement:** the AoP is 10.9 × 6.7 mm, and one package edge must be
  ≤ 0.3 mm from a PCB edge (SWRS323B §7.13 note, to avoid surface-wave
  ripple) [C]. Which tab edge is free sets the placement:
  - **short edge at a tab side edge:** centred in y, array ≈ 1.4 mm off in x;
  - **long edge at the tab tip:** array ≈ 1.7 mm low in y.
- **Tab-back parts ≤ 0.6 mm:**
  - the 40 MHz crystal;
  - TI's decoupling set;
  - the QSPI flash in a ≤ 0.55 mm USON [verify].

  Plausible, but it needs a layout trial [E].

### 4.2 AoP vs PCB antennas
The AoP removes antenna design. The IWRL6432 and IWRL6432W need patch
arrays on an RF outer layer, which means a hybrid stackup and real antenna
risk. Not recommended.

### 4.3 Location
Behind the display is still rejected (LCD reflector, metal frame, ITO),
as in v0.9 §2.1.

### 4.4 Radome
- W1F (flush 1.48 mm PC) follows TI's λ/2 rule in SWRA705 §2.3 [C].
- Presence configs use about 2 GHz near 60 GHz [E].
- Window loss and angle error at the TI frequencies need the W1F coupon
  [verify].

### 4.5 Aperture, like-for-like (calc §5)
**Method.** Both sensors go through the same check:
- the cr3_radar.py §6 finite-footprint −3 dB cone;
- the same window (contract minimum 15.5 × 13.3 mm, plus the 14.46 mm
  pocket);
- the same d1 stack-up tolerances (±0.35 mechanical, ±0.13 bow, package
  height);
- the same ±0.2 mm placement tolerance [E].

The common metric is the **geometric whole-footprint clearance** per side:
the largest angle at which the whole footprint has an unobstructed line of
sight through the window. The ±0.2 mm placement error is applied against
**each side independently** (each side at its own worst corner), not as one
signed corner. Revision 2 used one corner for both sides, which wrongly made
the centred A121 asymmetric (24/26°).

**Geometric clearance is not RF gain.** Beyond the clear angle, only some
rays from part of the footprint clip at the window edge. That doesn't mean
the signal lies outside the HPBW, and staying inside the clear angle doesn't
guarantee gain. RF gain at an angle is set by the antenna pattern (HPBW)
together with the radome and edge diffraction, and must be measured.

**Inputs:**
- **A121:** HPBW 53/64° (E-plane, vertical) [C]. Footprint 5.2 × 5.5 mm,
  the package, as in v0.9.
- **IWRL6432AOP:** the radiating extent is 5.97 × 5.88 mm, from the Fig.
  7-11 dimensions [D]. The one-way element HPBW is ≈ 60–90° in elevation
  and ≈ 75–95° in azimuth, read by eye from Fig. 7-9/7-10 at 57–63 GHz
  [E]. That is a beam width, **not** TI's ±70° detection FoV, which
  revision 1 wrongly used.
- **Angles [A]:**
  - azimuth ±45° is a **scenario** for the P-RAD2 T2 oblique trajectory.
    P-RAD2 specifies a trajectory, not a fixed angle; the fixture sets the
    real one;
  - elevation −34° to +18° at 0.4 m (device 1.52 m, torso 1.25 m,
    head 1.65 m), and −10° at 1.5 m.

**Results** (geometric clearance at d1 max, each side at its own worst
corner):

| | d1 range | HPBW y (RF) | Cone y at d1 max, HPBW max | Clip vs 13.3 / 14.46 mm | Clearance y (down / up) | Clearance x (side A / B) |
|---|---|---|---|---|---|---|
| A121, centred | 7.34–8.43 mm | 53/64° | 16.0 mm | 1.57 / 0.99 mm | 24° / 24° | 30° / 30° |
| AoP, short edge at tab side | 7.14–8.30 mm [E height] | 60/90° [E] | 22.5 mm | 4.79 / 4.21 mm | 23° / 23° | 21° / 36° |
| AoP, long edge at tab tip | 7.14–8.30 mm | 60/90° [E] | 22.5 mm | 6.49 / 5.91 mm | 12° / 32° | 29° / 29° |

- **Neither sensor** has the 45° azimuth scenario or the −34° near-field
  elevation inside its whole-footprint clear angle. So partial clipping is
  possible there for both; what that does to RF gain is a measurement
  question.
- **TI vs A121:**
  - TI's wider element puts more of its −3 dB cone on the window edge (clip
    column);
  - in the short-edge placement TI matches the A121 in y but loses ≈ 9° on
    one x side;
  - the long-edge placement loses ≈ 12° on the down side.

  That is a **moderate, placement-dependent geometric penalty** and a bench
  question, not a deciding reason. Revision 1's "d1 must drop to 2.6 mm" is
  withdrawn.
- **Verification:** loss, angle accuracy and front/back at these angles
  need W1F coupon and assembly measurements (P-RAD1/P-RAD2) for either
  sensor.

### 4.6 Absorber
MISC31 is needed exactly as for the A121.

## 5. Processing, interface, firmware and licence

- **No STM32.** The M4F runs the MMWAVE-L-SDK chain. U111 and the 24 MHz
  crystal go; a 40 MHz crystal and a QSPI flash come in.
- **Interface to the S31:** no new pins.
  - I²C target on the shared bus. SWRS323B lists I²C target mode, but
    SDA/SCL are **not fail-safe**, so the TCA9803 stays [C].
  - RADAR_WAKE to 74HC165 bit 7.
  - RADAR_EN (GPIO56) through U115/U116/U117, now gating the limiter and
    buck.
  - TI's demos use UART with a text CLI. An I²C register-map target is
    custom work.
- **Boot and flash:**
  - The ROM boots only from QSPI flash in functional mode (SWRU622A §2.7)
    [C].
  - Factory programming is over UART-B with the SOP pins, so we need test
    pads.
  - Field update has no ROM I²C path. It needs a custom SBL or an
    in-application writer with the RBL fallback images, which is weaker
    than the STM32 ROM I²C bootloader [E].
- **Firmware complexity:** comparable [E]. TI has more knobs: low-power
  mode, factory calibration, the burst/recharge rule of §3.3, and the wake
  decision.
- **Licence:**
  - MMWAVE-L-SDK is a TI licence with an export-gated download (ECCN
    5A991F) [C]; source/binary split [verify].
  - Acconeer RSS is a closed binary (Q-R2).
  - Either way CI needs a credentialed vendor-SDK fetch.
- **The WMOD and IWRL6322AOP have no I²C host interface** (SPI/UART/GPIO
  only). That costs pins or a bridge on our board (§9).

## 6. Function

- **3RX/2TX angle of arrival:**
  - **Side approach: a hypothesis, not a result.** Azimuth plus TI's group
    tracker could require a track heading toward the device before a WAKE.
    That *might* reject walk-pasts the A121's range-rate filter accepts.
    It needs the §4.5 aperture (x geometric clearance 21–36° by side), the W1F
    angle error and a P-RAD2-style trial to show it.
  - **Front/back:** angle of arrival does not separate a target behind the
    wall from its mirror in front. Front/back for either sensor rests on
    back-path loss (ground, absorber, wall) through the actual assembly.
    No equal margin is inferred from planar-array symmetry.
    **P-RAD2's 27.1 / 36.9 dB limits apply unchanged** and must be measured
    for whichever sensor is fitted.
- **Range and stationary presence:**
  - TI: 15 m (TIDA-010967), minor-motion detection [C].
  - A121: Long preset 5 m, breathing-band score.
  - Both suit a thermostat room; TI is better in a large open-plan space.
- **Demos:**
  - TI: motion_and_presence_detection, people tracking, and STDA018's
    thermostat note.
  - Acconeer: smart presence reference app.

## 7. Cost: parts-and-fees subtotals (calc §7)

| Island parts + extended-part fees vs the A121 island [E] | qty 1 | qty 10 | qty 100 |
|---|---|---|---|
| IWRL6432AOP chip-down (incl. limiter, ideal diode, reservoir, discharge FET) | +12.01 | +9.15 | **+7.63** |
| IWRL6432WMOD (incl. 3.3 V converter, limiter path, I²C-to-SPI bridge, buffer) | +2.46 | +5.57 | +4.98 |

- **These are subtotals, not CR-3 totals.** The CR-3 v0.9 delta (+$6.35 at
  qty 100; +$6.21 is the qty-10 figure) comes from the frozen estimator
  (`hardware/bom/tools/bom_totals.py`) on a different basis (PCB,
  assembly, fees). Revision 1's mixed "+$13.62" is withdrawn. A TI CR-3
  total needs that estimator run.
- **The WMOD subtotal excludes** the larger window and chin rework, and
  any regulatory work (§9).
- **Chip-only line, qty 100:**
  - AoP $18.53 (Digi-Key snapshot) vs the four removed parts
    (A121 + STM32 + LDO + 24 MHz crystal, $14.58): **+$3.95**;
  - vs the three without the crystal ($14.20): +$4.33 (the reviewer's
    figure);
  - at ti.com list ($25.43 at 100–249): +$10.85.
- **Support parts are [E]**; distributor sites timed out.
- **Stock:**
  - IWRL6432AOP: Digi-Key 1,791; ti.com out of stock with a sample limit.
  - WMOD: ti.com out of stock with a sample limit.
  - A121: deep.
  - All are ACTIVE and single-source.

## 8. Certification (bare-chip designs)

- **Scope:** this compares the **two chip-down designs**, A121 vs
  IWRL6432AOP. Neither has a grant that covers our host.
  - The A121's limited modular grant (FCC ID 2AQ6KA1201 / IC 24388-A121) is
    for Acconeer's tested configuration (v0.9 §6).
  - TI publishes no grant for the bare AoP.

  Each needs a full host authorisation under §15.255 plus ISED, through
  **gate H-RAD-REG** (qualified determination first).
- **TI points:**
  - the chirp band must sit inside the determined limits;
  - TX back-off of 0–26 dB is available (SWRS323B §7.9) [C];
  - ECCN 5A991F.
- **Both** add a 60 GHz radiator co-located with the S31's 2.4 GHz radios.
- The WMOD's modular grant is a different path, treated in §9.

## 9. IWRL6432WMOD screen (calc §6; SWRS350B, SBAA802)

| Item | WMOD | Our constraint | Result |
|---|---|---|---|
| Size | 31 × 15.5 × 3.8 mm max | tab 12 × 10.5, tab-back ≤ 0.6; pocket 14.46 high; aperture ≥ 15.5 × 13.3 | **Doesn't fit** the tab or the pocket. Needs its own chin location and a larger window (mechanical rework) |
| Supply | 3.3 V, ROC 3.135–3.465 V | VBUCK 3.391–3.533 V | VBUCK max is over the ROC, and an LDO would need ≤ 91 mV dropout at ~1 A, so it needs its own 3.3 V converter [E] |
| Peak | VCC 1000 mA + VIO 90 mA max (Table 5-2) | 0.377 W allowance | 3.60–3.78 W [D]: the same unproven limiter/reservoir problem as §3.3 |
| Average (Table 5-1, typ, indoor; these are **averages**) | 4 m 1 Hz 8.70 mW; 11 m 4 Hz 36.1 mW; 15 m 5 Hz 54.5 mW | DARK headroom 366 mW (average) | Fits the **average DARK headroom only**. The hardware-only peak bound is not met (Peak row). Heat near the chin sensor needs a check [E] |
| Interface | SPI (host is controller, mmWaveULink) + SPI_BUSY + WAKE_UP + nRESET + PRESENCE; IO non-fail-safe except nRESET | S31: 0 spare GPIO, one 74HC165 bit | **Autonomous mode:** one fixed config → one binary output, but we need two (home/away + wake). **Secondary mode:** ≥ 8 signals → I²C-to-SPI bridge + GPIO [E] and isolation |
| Firmware | TI presence firmware in on-module flash; mode fixed at load | — | No companion MCU; mmWaveULink port to ESP-IDF [E] |
| FCC | single-modular grant **2AXJSIWRL6432BAFCLI**; label "Contains FCC ID"; MPE 20 cm; "must not be collocated or operate with any other antenna or transmitter" (§7.1, §7.3) | wall thermostat used at < 20 cm; S31 has 2.4 GHz radios | **Grant conditions not met as-is.** The host still needs a TCB/lab determination (permissive change or new filing) [verify]. A module grant is not approval of this host |
| ISED | **not listed** (FCC, ETSI/CE, MIC only) | Sun Peaks is in Canada | Separate ISED certification needed [verify] |
| RF | EIRP 19 dBm max; 4.4 dBi; FoV ±60°; 15 m at boresight | — | §5.7 lists 57.1–59.3 GHz, but the product page says 57–61.5 GHz [verify] |
| Price / stock | $18.24 (1–99), $15.93 (100–249), $10.99 (1k); out of stock, sample limit; BP-IWRL6432WMOD EVM $163.90 in stock | — | — |

**Result.** The module is a real TI route for products that can host it.
Here it needs:
- chin and window rework;
- a 3.3 V rail;
- the unproven peak-power containment;
- ≥ 8 host signals (or a bridge) for two outputs;
- a host regulatory determination despite the grant.

It is not better than the AoP chip-down for CR-3. If the enclosure ever
grows a ≥ 32 × 17 mm radar window, re-screen it.

## 10. Schedule and risk

| | A121 | TI (AoP chip-down) |
|---|---|---|
| Kit | XE125 ≈ $121 (Q-R1, held) | IWRL6432AOPEVM $159.50; IWRL6432BOOST $170.50; BP-IWRL6432WMOD $163.90 |
| Tools | Exploration Tool, XM125 SDK | Radar Toolbox, visualisers, SysConfig, CCS, UniFlash |
| Community | smaller | large TI E2E mmWave forum, many reference designs |
| New hardware risk | small part, LDO, existing v0.9 analysis | buck + LC filter, **unproven** limiter/reservoir, QSPI flash, tab layout |
| Firmware risk | RSS port, closed library | SDK port to an I²C target, burst/recharge rule, custom update path |
| v0.9 re-review scope | none | §1.2, §2, §4.1–§4.5, §5, §7, §8 (P-RAD4, P-BUF5) |

## 11. If TI (AoP) were picked: what changes in v0.9

**Pins:** none. GPIO56, 74HC165 bit 7 and I²C 0x52 stay.

**Circuit (§1.2):**
- **U110:** A121 → IWRL6432BRQGAMYR, with one edge ≤ 0.3 mm from a free
  tab edge.
- **Deleted:** U111 and Y110.
- **Added on the tab:**
  - a 40 MHz crystal;
  - a QSPI flash;
  - TI decoupling.
- **U112:** → TPS628502 with an LC filter, EN on the U117-gated signal,
  plus an island discharge.
- **Added on the main board:**
  - a toleranced limiter (best found: TPS2553, 50–100 mA DC limit,
    [verify] mode; transient behaviour unproven);
  - an ideal-diode reverse block;
  - C_R sized for the chosen burst;
  - an NRESET supervisor.
- **Unchanged:** TCA9803, U114, U115, U116 and U117.

**Power (§4):**
- The radar envelope would be at least the DC figure **I_max × VBUCK max
  = 0.353 W** (not 0.311 W); transients are not bounded.
- Re-prove §4.2 (1.208 ≤ 1.232 W is a DC sensitivity, 24 mW, not a pass),
  §4.5 (exposure 8.16 / 22.61 mJ at DC, Q-R9 headroom) and the dropout
  bound, with startup and dynamic input power included.
- §4.1 schedules are replaced by TI profiles that meet the detection
  requirements.
- L5 off and DU6 0 J are unchanged.

**Holds and firmware (§7):**
- CR3-ACK-S grows by ≥ 53 ms.
- New rules:
  - burst ≤ the C_R limit;
  - period ≥ burst + processing + recharge;
  - a tab-power cap.
- FW-RADAR-UPD needs a new update/recovery design.

**Bench (§8):**
- **P-RAD4:** a line-side energy limit at the limiter; island < 0.1 V
  ≤ 1 ms with C_R charged; reservoir energy after disable.
- **P-BUF5:** no back-feed into VBUCK during collapse.
- **P-RAD2:** limits unchanged, measured for the TI part.

**Mechanical (§2):** the tab layout changes, and the placement choice sets
the geometric clearances in §4.5. The W1F and absorber stay.

**Cost:** parts-and-fees subtotal ≈ +$7.63 at qty 100 [E]. A CR-3 total
needs the frozen estimator run.

## 12. Open questions

| ID | Question | Owner |
|---|---|---|
| Q-TI1 | Keep the A121 (recommended), or fund a TI route and accept §11 plus the unproven power path? | Stefan, via the lead |
| Q-TI2 | If a bench kit is approved: XE125 only, or also an IWRL6432AOPEVM ($159.50) for a W1F-coupon side-by-side? Nothing has been bought. | Stefan |
| Q-TI3 | MMWAVE-L-SDK licence manifest and export-gating impact on open-source CI [verify] | hw-firmware |
| Q-TI4 | Current prices and stock for the TI chip, module and support parts (all [E] except the cited snapshots) | electronics, at any order |
| Q-TI5 | TI confirmation that TPS2553 "ILIM tied to IN" (50–100 mA DC) is a supported mode, plus its transient/inrush behaviour; any limiter with DC max ≤ 88 mA | electronics, if TI is pursued |
| Q-TI6 | IWRL6322AOP: re-screen when production data publishes power, peak current, patterns and the I²C/SPI interface | electronics, watch |
| Q-TI7 | A TI schedule that meets the CR-3 detection requirements, with evidence, to settle average power and tab heat | electronics + firmware, if TI is pursued |
| Q-TI8 | WMOD: ISED status and the band discrepancy (57.1–59.3 vs 57–61.5 GHz) | electronics, if the module route reopens |

## 13. Sources (accessed 2026-12-13 unless stated)

**TI radar parts**
- **SWRS323B** IWRL6432AOP datasheet (Apr 2024, rev Aug 2025): §7.4 ROC;
  Tables 7-11/7-12/7-13/7-14; §7.9; §7.13 Fig. 7-9/7-10 (patterns, read
  by eye); §7.14 Fig. 7-11 (antenna positions).
  https://www.ti.com/lit/gpn/IWRL6432AOP
- **SWRS350B** IWRL6432WMOD datasheet (Dec 2025, rev Sep 2026): §5
  ROC/Table 5-1/5-2/§5.7/§5.11; §6.3; §7 (Table 7-1, §7.1, §7.3); §8.2.
  https://www.ti.com/lit/gpn/IWRL6432WMOD
- **SBAA802** IWRL6432WMOD application brief (Apr 2026).
- **SLVSOI7** IWRL6322AOP advance information (Nov 2026).
  https://www.ti.com/lit/gpn/IWRL6322AOP
- SWRS298B IWRL6432; SWRS311 IWRL6432W.
- ti.com product and part pages:
  - IWRL6432AOP, IWRL6432W, IWRL6432WMOD (part IWRL6432BAFCLIMBBR);
  - IWRL6322AOP (PREVIEW);
  - IWRL6843, IWRL6844, AWRL6888;
  - IWRL1432/AWRL1432/AWRL6432/AWRL6844.

  Prices come from each page's tiered price list.
- ti.com tool pages:
  - MMWAVE-L-SDK 05.05.04.00, MMWAVE-L-SDK-6 06.01.03.04,
    MMWAVE-UDFP-APPSW 01.01.00.05;
  - IWRL6432AOPEVM, IWRL6432BOOST, BP-IWRL6432WMOD ($163.90).

**TI limiters**
- **SLVS841G** TPS2552/TPS2553 (rev Oct 2026): Electrical
  Characteristics (IOS rows, reverse-voltage comparator), §8.x RILIM
  equations.
- **SLVSEZ7A** TPS22948 (Oct 2019): ILIM 130/240/350 mA.
- SLVS TPS2559 (consulted; its current range is too high for this use).

**TI reference designs and notes**
- **TIDUFE0A** TIDA-010967 (Jun 2025, rev Oct 2025): Table 1-1, Table 2-1,
  §3.4.3 (scope noted in §3.4).
- TIDUF51 TIDA-010254.
- STDA018 (thermostats).
- SWRA705 (radome), SWRA820, SWRA754, SWRU622A, SPRACH9G.

**Baseline**
- `docs/cr3-radar.md` rev 7 and `hardware/power/cr3_radar.py` at 733e0c9
  (checked against 9ed824f).
- `docs/studies/radar-feasibility.md` at fa07e48 (distributor snapshots
  2026-12-12).

## 14. Review change tables

### Revision 2: review #8 7679087307

| # | Finding | Resolution |
|---|---|---|
| 1 | WMOD missing; silicon vs module; 68xx lineup and SDK split | §0, §1 split into silicon and module. WMOD screened in §9 (size, grant conditions, ISED gap, power, interface, price, stock). §8 scoped to the two bare-chip designs. IWRL6843 is 3TX/4RX and IWRL6844 is 4TX/4RX; the IWRL6844 and AWRL6888 are on SDK 6. Also found: IWRL6322AOP (PREVIEW) |
| 2 | Peak labels | §3.2 and calc §1 list the cited inputs separately from the derived scenarios S-nom / S-pk / S-pk-hi. The other rows are labelled sensitivities. TIDA 5 V/300 mA is labelled a source requirement. S-nom alone is enough to reject an unlimited feed |
| 3 | 88 mA limiter and reservoir | Marked **unproven** (§3.3, calc §3). Toleranced limiter corners; reservoir energy at I_min × V_res; recharge with processing; period ≥ burst + processing + recharge; max-profile chirp limit; precharge after the hold-off and the ACK impact; post-disable energy and the island discharge; line-side vs island energy; reverse feed; P-RAD4/P-BUF5 changes |
| 4 | Aperture | §4.5, calc §5: the same method, window, tolerances and metric (clear half-angle; HPBW, not FoV) for both sensors. Finite footprints, placement offsets and required angles included. Verification left to P-RAD1/P-RAD2. Front/back not inferred |
| 5 | DARK power | §3.4: profile estimates; the TIDUFE0A cross-check is withdrawn; winner open (Q-TI7). Walk-past rejection is a hypothesis (§6) |
| 6 | Cost | §7: parts-and-fees subtotals only; the mixed +$13.62 is dropped; chip-only line at +$3.95 / +$4.33 / +$10.85 by basis |

### Revision 3: review #8 7679300760

| # | Finding | Resolution |
|---|---|---|
| 1 | AWRL6888 status; scope of the containment conclusion | §0 and §1: AWRL6888 is **PREVIEW, 8TX/8RX**. §0: the containment conclusion is limited to the analysed IWRL6432AOP route under the v0.9 budget; the IWRL6322AOP peak is stated as unknown |
| 2 | DC limiter read as a line guarantee | §0, §3.3, §11, Q-TI5 and calc §3: limiter figures are labelled **DC output current limits**, and their rows are DC sensitivities, not a line-side pass. Inrush is not bounded. Startup, dynamic input power and exposure are stated as unproven for the actual path. §9 / calc §6: the WMOD Table 5-1 figures are labelled averages that fit the **average DARK headroom only**, and the peak bound is not met |
| 3 | Nominal power tags | §3.2 and calc §1: both 1.8 V IO active values are cited to **Table 7-12** (7-11 is the 3.3 V IO table). 1.252 W is tagged [D/E] because it depends on the η 0.85 estimate, with the η-independent check (1.064 W at η 1.0 is 2.8× the allowance) |
| 4 | Aperture corner | Calc §5 and §4.5: the ± placement error is applied to each side at its own worst corner, so the A121 is 24°/24° y and 30°/30° x; TI is 23°/23° and 21°/36° (short-edge placement) or 12°/32° and 29°/29° (long-edge). Geometric whole-footprint clearance is kept separate from RF gain; the 45° azimuth is labelled a scenario, since P-RAD2 specifies a trajectory, not a fixed angle |
