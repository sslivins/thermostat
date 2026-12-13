# Radar study: Acconeer A121 (CR-3 v0.9) vs Texas Instruments

Issue #8, CR-3. Paper study only: no purchases, no contract change. The
baseline remains the applied **contract v0.9-draft** (`hw/cr3-radar`
733e0c9, `docs/cr3-radar.md` rev 7). This study was asked for by Stefan
(13 Dec): a proper A121 vs TI head-to-head, and a check for a newer TI
low-power 60 GHz part. He prefers TI as a company; the decision below is on
merit.

- Calculations: `docs/studies/radar_ti_calc.py` →
  `radar_ti_calc.out.md` (run on builder.mi, `python:3.12-slim`, Python
  3.12.16). Section numbers "calc §n" refer to that output.
- Tags: **[C]** cited (source listed in §12), **[E]** estimate,
  **[A]** assumption, **[verify]** to confirm before any decision that
  depends on it. All TI sources were accessed 2026-12-13.

## 0. Answer

1. **No newer TI low-power 60 GHz radar exists** beyond the IWRL6432
   family. The newest variant is the **IWRL6432W** (wafer-scale package,
   Dec 2024), which needs PCB antennas. The **IWRL6432AOP** is still the
   best TI fit and is what TI itself recommends for thermostats (STDA018,
   Nov 2025). The **xWRL1432** is 76–81 GHz, not 60 GHz. The **IWRL6844**
   is a higher-power 4T4R part, not a successor.
2. **Recommendation: keep the A121 for CR-3.** The IWRL6432AOP is the
   more capable sensor (3RX/2TX, angle of arrival, tracking, 15–20 m,
   single vendor, no Acconeer RSS). On this board it loses on:
   - **power path:** its chirp peak is **4× (typ) to 10× (max)** the
     A121 island's 0.311 W (calc §1);
   - **aperture:** its ±70° beam doesn't fit the W1F chin pocket (calc §5);
   - **cost:** about **+$7.27 per unit at qty 100** (calc §6);
   - **front/back:** its angle of arrival does not solve the hard
     requirement, P-RAD2 front/back isolation.
3. **Is TI's peak power a deal-breaker for power stealing?** Not by itself,
   but it is not free. Fed directly, it breaks v0.9's hardware-only bound
   (REST + radar peak 2.11–4.08 W against the 1.232 W set point). Fed
   through an **88 mA current limiter plus a local reservoir** (≈ 680 µF,
   main board), it fits the **same 0.311 W envelope** as the A121, so
   every line, first-second, AC-fail and L5 rule is unchanged. The price
   of that fix:
   - about $2–3 of parts and roughly 1 cm² of board;
   - a 1.8 V buck;
   - a firmware limit of **≤ 14 chirps per burst** (longer frames are
     split into bursts ≥ 3 ms apart).
   A wrong config only browns out the radar; it can't load the line.
4. **When TI would win:** if the product later wants tracking, zones or
   side-approach angle gating and can give the radar a larger window (or
   a d1 of ≈ 2.5 mm), and Stefan accepts the cost. §10 lists what would
   change in v0.9.

## 1. TI lineup and status (ti.com product pages, 2026-12-13)

| Part | Band | Status | What it is | Fit for us |
|---|---|---|---|---|
| **IWRL6432AOP** (IWRL6432BRQGAMYR / BRQAAMYR / BRQAAMY) | 57–63.5 GHz | **ACTIVE** | AoP, 3RX/2TX, M4F 160 MHz + HWA 1.2, 1 MB RAM, FCCSP AMY 101-ball 10.9 × 6.7 mm; datasheet SWRS323B (Apr 2024, rev Aug 2025) | **Best TI candidate** |
| IWRL6432 (BDQGAMFR) | 57–64 GHz | ACTIVE | Same die, FCCSP AMF 102-ball 6.45 × 6.45 mm, **external PCB antennas**; SWRS298B (Mar 2025) | Needs an RF antenna layout and an RF-grade outer layer [E] |
| **IWRL6432W** (newest 6432 variant) | 57–64 GHz | ACTIVE | WCSP YFF 111-ball 4.93 × 4.54 mm, same die and power, **no AoP**, needs PCB antennas; SWRS311 (Dec 2024) | Smallest, but antenna design risk |
| IWRL1432 / AWRL1432 | **76–81 GHz** | ACTIVE | Same family (TRM SWRU599) at 77 GHz | Wrong band. US indoor non-vehicular use of 76–81 GHz is not generally authorised [verify] |
| IWRL6843 / **IWRL6844** | 57–64 GHz | ACTIVE | 4RX/4TX, R5F + C66x DSP, FCCSP 9.1 × 9.1 mm 207-ball, PMIC (LP87524) | Higher power. Not a low-power successor |
| AWRL6432 / AWRL6844 | 57–64 GHz | ACTIVE | Automotive (AEC-Q100) variants | No benefit here |
| IWRL6432ALP, IWRL6834, IWRL1432AOP | — | product pages 404 | Not announced | — |

No 2025–2026 low-power 60 GHz announcement was found on ti.com. The
software page (MMWAVE-L-SDK 05.05.04.00, 29 Aug 2025) lists the
xWRL6432, IWRL6432AOP, IWRL6432W, xWRL1432 and xWRL6844 as the supported
low-power set [C].

## 2. Head-to-head summary

| Item | **A121 island (v0.9)** | **IWRL6432AOP island (TI)** | Better |
|---|---|---|---|
| Radar | 60 GHz pulsed coherent, 1TX/1RX, AiP | 57–63.5 GHz FMCW, 2TX/3RX, AoP | TI (capability) |
| Processor | STM32L431 companion running closed Acconeer RSS | On-chip M4F + HWA (MMWAVE-L-SDK) | TI (one chip) |
| Supply | 1.8 V LDO (TLV75518P) | 1.8 V-only BOM-optimised: **buck needed** (peak ≫ LDO) | A121 |
| Peak at VBUCK | **0.311 W** (88 mA) | **1.25 W typ / 3.22 W max** (calc §1) | A121 |
| DARK average at VBUCK | 17.18 mW (conservative frame bounds) | ≈ 9.8 mW [E] (4 Hz, 3RX, minor motion); TIDA-010967: 3–10 mW [C] | TI |
| AWAKE average | 2.96 mW | ≈ 3.0 mW [E] | tie |
| Tab heat (DARK) | 8.57 mW | ≈ 7.3 mW [E]; 13.4 mW in a heavy minor-motion schedule | tie / risk |
| Package | 5.5 × 5.2 × 0.88 mm | 10.9 × 6.7 mm, edge ≤ 0.3 mm from PCB edge | A121 |
| Beam | HPBW 53° (E) / 65° (H): fits the 14.46 mm pocket at d1 7.90 | Sold for ±70° FoV: clips at d1 7.90 (needs d1 ≈ 2.6 mm) | A121 |
| Angle of arrival | none | azimuth + elevation | TI |
| Front/back | back-path loss only | **same**: a planar array can't tell front from back | tie |
| Range | Long preset 5 m (≥ 7 m [E]) | 15 m (TIDA-010967), "up to 20 m" (DS) | TI |
| Still person | yes (inter-frame breathing band) | yes (minor-motion mode) | tie |
| Boot | STM32 internal flash | **external QSPI flash required** | A121 |
| Firmware | XM125 SDK + closed RSS → I²C target (FW-COMP) | SDK demo → custom I²C target app | tie |
| Licence | Acconeer RSS closed binary (Q-R2) | TI SDK: TI licence, use only with TI devices [verify]; download export-gated | TI (slightly) |
| Parts delta at qty 100 | — | **+$7.27/unit** [E] | A121 |
| Stock (snapshots) | Mouser 24,636 / Digi-Key 16,151 | Digi-Key 1,791 (12 Dec); ti.com out of stock, sample limit (13 Dec) | A121 |
| Certification | full §15.255 for our host (A121 grant doesn't cover it) | full §15.255 (no grant) | tie |
| Dev kit | XE125 ≈ $121 | IWRL6432AOPEVM $159.50; IWRL6432BOOST $170.50 (ti.com) | A121 |

## 3. Electrical

### 3.1 Rails (SWRS323B §7 ROC and power topologies) [C]

- VDD 1.2 V (1.14–1.26 V), 1.8 V analog (1.71–1.89 V), VIOIN 1.8 or
  3.3 V. VPP is NC in normal operation.
- **BOM-optimised:** one 1.8 V rail with 1.8 V IO (internal LDOs make
  1.2 V), or 3.3 V + 1.8 V.
- **Power-optimised:** external 1.2 V + 1.8 V (+3.3 V IO). It needs two
  regulators but cuts active power by about 25 %.
- The 1.8 V ripple limits are tight, e.g. 0.035 mVpp at 10 kHz and
  0.76 mVpp at 100 kHz. That calls for a buck with an LC post-filter
  close to the chip [E].
- Our island is already 1.8 V (TCA9803 ↔ V_SYS), so the **BOM-optimised
  1.8 V-IO** topology fits the v0.9 island. The **TLV75518P can't stay**:
  the typical active current alone is 1.064 W / 1.8 V ≈ 0.59 A, and the
  maximum peak is 1.45 A (Table 7-14). The TPS628502 (2 A, used in
  TIDA-010967 and TIDA-010254) is the natural replacement.

### 3.2 Peak current and duration (calc §1–§2)

| | Rails | At VBUCK (η 0.85 [E]) |
|---|---|---|
| Active 1TX3RX typ, BOM-optimised | 1.064 W | 1.252 W (369 mA) |
| Max peak, BOM-optimised (1.8 V 1450 mA) | 2.74 W | 3.22 W (951 mA) |
| Active typ, power-optimised | 0.803 W | 0.945 W |
| A121 island (v0.9) | — | 0.311 W (88 mA) |

**Duration.** The RF is on only while chirping. TI's PresenceDetect
config (TIDA-010967) has 8 chirps of ≈ 37 µs each, so ≈ 0.3 ms per
burst, then 80–120 mW processing for a few ms, then deep sleep
(0.48 mW). People tracking uses far longer bursts.

**Unlimited feed (calc §2).** Each of these breaks a v0.9 hardware-only
bound:

| v0.9 bound | A121 | TI typ | TI max |
|---|---|---|---|
| REST max + radar peak ≤ 1.232 W | 1.166 W | 2.107 W | 4.079 W |
| LMR38020 current at full coincident draw (2 A rated) | 1.146 A | 1.423 A | 2.005 A |
| AC-fail bulk decay power | 4.857 W | 6.03 W | 8.50 W |
| Radar exposure, normal / ACS stuck | 7.18 / 19.90 mJ | 28.9 / 80.1 mJ | 74.5 / 206 mJ |

The 200 ms window energy itself is small if the schedule behaves: 9–39 mW
window average for 8–128-chirp frames (calc §2). But v0.9 deliberately
proves the 3.25 VA cap, the first second and AC fail **without trusting
radar firmware**. With TI unlimited, that proof would have to rest on
the TI firmware and chirp config. A stuck chirp loop then draws
1.25 W+ continuously.

### 3.3 The fix: current-limited feed and local reservoir (calc §3) [E]

- **88 mA limiter** from VBUCK (sensed side of R90, as v0.9). This is the
  same 0.311 W envelope, so v0.9 §4.2–§4.5 hold unchanged. It is in fact
  a **harder** bound than v0.9's, because v0.9's 88 mA rests on a
  typical A121 figure (no max published) while a limiter enforces it.
- **Reservoir** after the limiter, swinging 3.30 → 2.90 V (TPS628502 VIN
  min 2.7 V); derating ×0.64 (tolerance and ageing [E]):

  | Chirps per burst | RF-on | C needed (typ peak) | C needed (max peak) | Nominal for the max peak |
  |---|---|---|---|---|
  | 8 | 0.32 ms | 244 µF | 749 µF | 1.17 mF |
  | 16 | 0.64 ms | 488 µF | 1.50 mF | 2.34 mF |
  | 64 | 2.56 ms | 1.95 mF | 5.99 mF | 9.36 mF |

- **Proposed:** 680 µF 6.3 V polymer on the main board (not the tab).
  - It covers **≤ 14 chirps per burst at the typical peak** (≤ 4 at the
    Table 7-14 maximum).
  - Longer frames are split into bursts ≥ 3 ms apart. Doppler and
    minor-motion processing across bursts must be checked in the SDK
    chain [verify].
  - If a config overruns, the reservoir sags to the buck UVLO and the
    radar browns out. That is a radar fault (FW-RADAR-EN bounded
    recovery), never a line event.
- **First charge** at enable: ≈ 25 ms at 88 mA. Hold NRESET until the
  reservoir and the 1.8 V rail are good. The datasheet requires NRESET
  after all rails are stable, so use a supervisor or the buck PG.
- **Unchanged by the fix:**
  - **L5:** the radar stays off in L5, because 88 mA ≫ the 10.4 mA margin.
  - **DU6:** 0 J.
  - **First second:** the hold-off is unchanged.
  - **Dropout:** the bound stays 15.01 VA, because the peak is the same.

### 3.4 Average power (calc §4)

| Schedule | TI at VBUCK | TI on the tab | A121 v0.9 |
|---|---|---|---|
| DS Table 7-13: major motion 1 Hz, 1TX1RX (cited) | 1.7 mW | 1.2 mW | — |
| DARK-equivalent: 4 Hz, 16 chirps, 3RX, 8 ms processing [E] | **9.8 mW** | **7.3 mW** | 17.18 mW (tab 8.57) |
| DARK heavy: 4 Hz, 32 chirps, 15 ms processing [E] | 17.9 mW | **13.4 mW (> 10)** | — |
| AWAKE: 1 Hz, 16 chirps [E] | 3.0 mW | 2.2 mW | 2.96 mW |

- **Cross-check:** TIDA-010967 measures 3–10 mW system average with the
  same 4 Hz 3RX minor-motion config [C].
- The A121 figure is a deliberately conservative frame bound. Both fit
  the 366 mW dark headroom easily.
- **Tab heat** is the binding item for TI. The whole chip (and flash)
  sits on the tab, with nothing off-tab to move. The 10 mW cap holds for
  the DARK-equivalent schedule; a heavier minor-motion schedule breaks it.
  If TI were picked, FW-RADAR-AVG would need a tab-power rule (§10).

## 4. Integration

- **Package and tab fit.** The tab is x +25 … +37 (12 mm) by y −39.8 …
  −50.3 (10.5 mm).
  - Lay the AoP 10.9 mm along x and 6.7 mm along y, with its edge
    ≤ 0.3 mm from the tab tip edge (SWRS323B §7.13 note: the AoP edge
    must be close to the PCB edge to avoid surface-wave pattern ripple)
    [C]. That leaves ≈ 3.5 mm of y on the front face and 0.55 mm each
    side in x.
  - **Tab-back parts ≤ 0.6 mm:**
    - the 40 MHz crystal (2016, ≤ 0.6 mm [verify]);
    - 0402 decaps: TI asks for 4.7 µF and three 10 µF + 2.2 µF pairs
      (SWRS323B decoupling recommendations) [C];
    - the QSPI flash, which needs a 0.55 mm USON (MX25U1633F class
      [verify package height]). A WSON 6 × 5 doesn't fit.
  - Placement is tight but plausible [E]. It needs a layout trial before
    any claim.
- **AoP vs a PCB antenna.** The AoP removes the antenna design: no RF
  laminate, no antenna simulation. The IWRL6432/6432W need patch arrays
  on an RF outer layer; TI's BOOST boards use a high-frequency laminate
  [verify]. That means a 4-layer hybrid stackup cost and real antenna
  risk on our first board, so they are not recommended.
- **Chin tab or behind the display.** Behind the display is still
  rejected (LCD reflector, metal frame, ITO), as in v0.9 §2.1. The TI
  part stays on the tab.
- **Radome.**
  - W1F (flush 1.48 mm PC, λg/2 at ≈ 60 GHz, εr 2.9) follows the same
    rule TI gives in SWRA705 §2.3 (wall = n·λ/2 in the material) [C].
  - Over TI's sweep (up to 57–63.5 GHz) the window detunes at the band
    edges. Presence configs use about 2 GHz near 60 GHz [E].
  - **The aperture is the problem.** TI's AoP is sold for ±70° (az and
    el; TIDA-010967 Table 1-1) [C]. At d1 7.90 mm that cone is 43 mm
    high against the 14.46 mm pocket (calc §5). Clipping the elevation
    beam adds multipath and corrupts angle estimates near the edges, and
    SWRA705 §4 notes angle error growing with off-boresight radome path.
  - To keep the angle features, d1 would drop to ≈ 2.6 mm, i.e. the tab
    rises ≈ 5 mm toward the window (a board-level change), or the pocket
    grows.
  - The element pattern is in SWRS323B Fig. 7-9/7-10 (plots, not
    extracted) [verify actual HPBW].
- **Absorber** (MISC31): needed exactly as for the A121.

## 5. Processing, interface, firmware and licence

- **No STM32.** The M4F (160 MHz, 1 MB RAM) runs the MMWAVE-L-SDK
  presence or tracking chain. U111 and the 24 MHz crystal go; a 40 MHz
  crystal and a QSPI flash come in.
- **Interface to the S31:** the pin count is unchanged (0 spare GPIO
  either way):
  - I²C target on the shared bus. SWRS323B lists I²C target mode at
    100/400 kbps, but SDA/SCL are **not fail-safe**, so **TCA9803 stays**
    [C];
  - RADAR_WAKE from a TI GPIO through U114 to 74HC165 bit 7;
  - RADAR_EN (GPIO56) through the same U115/U116/U117 chain, now
    enabling the limiter and buck.
  - TI's demos use **UART at 1.25 Mbaud** with a text CLI config. An I²C
    register-map target is custom work.
- **Boot and flash:**
  - The ROM boots only from QSPI serial flash in functional mode
    (SWRU622A §2.7). With no flash, it waits for an SPI/UART download.
  - Tested parts include MX25U1633F (1.8 V), MX25R1635F (wide-voltage),
    W25Q16 and IS25LP080D (SPRACH9G Table 3-2) [C].
  - The RBL has fallback images at 0x0/0x80000/0x100000/0x180000, and
    there is an optional SBL (SWRU622A §2.7.1, §3) [C].
  - Factory programming goes over UART-B at 115200 with SOP pins set to
    flashing mode, so we need test pads: UART-B RX/TX, SOP0/1, NRESET,
    1.8 V, GND.
  - **Field update:** the ROM has no I²C path. Updating over our I²C
    needs a custom SBL or an in-application flash writer, using the RBL
    fallback images for recovery. That is weaker than v0.9's STM32 ROM
    I²C bootloader [E]; a service UART is the backstop.
- **Firmware complexity:** comparable [E].
  - The A121 path is FW-COMP: XM125 SDK reference app plus RSS, ported to
    an I²C register map.
  - The TI path ports the motion_and_presence_detection demo to an I²C
    target. It also has to manage low-power mode, factory calibration
    (`factoryCalibCfg` stores to flash), config limits (§3.3 burst rule)
    and the wake decision.
  - TI's chain is more configurable but has more knobs to get wrong.
- **Licence and toolchain:**
  - MMWAVE-L-SDK downloads are behind a TI login with **export approval**
    (ECCN 5A991F on the chip [C]). Its licence is TI's (use only with TI
    devices); some components are source, some are binary (FECSS
    firmware/patches) [verify manifest].
  - Acconeer's RSS is a closed binary under Acconeer's licence (Q-R2,
    open).
  - Neither is open source, so both force a "fetch the vendor SDK" CI
    step with credentials. TI's is slightly more open (more source) but
    more gated (export approval). Toolchain: TI Arm Clang / CCS /
    SysConfig vs GCC for STM32.

## 6. Function

- **3RX/2TX angle of arrival.**
  - **Side approach: yes, it helps.** Azimuth plus TI's group tracker
    (Radar Toolbox people tracking, up to 5 people per STDA018) can
    require a track heading toward the device within ±30° before a WAKE.
    That rejects walk-pasts that the A121's range-rate filter would
    accept. This is a real UX gain.
  - **Front/back: no.** A planar array on the tab sees a target behind
    the wall at the mirror angle with the same phase differences, so AoA
    can't separate front from back. TI's documents make no front/back
    claim. Front/back still rests on back-path loss (ground, absorber,
    wall), so **P-RAD2's 27.1 / 36.9 dB limits apply unchanged** and are
    no easier. TI's higher EIRP (17 dBm, single TX [C]) raises front and
    rear returns alike.
- **Range and stationary presence.**
  - TI: 15 m (TIDA-010967), "up to 20 m" (DS), and minor-motion
    detection with ≈ 0.08 m/s velocity resolution [C].
  - A121: Long preset 5 m, breathing-band inter-frame score.
  - For home/away with through-wall counted, both are enough for a
    thermostat room. TI is better in a large open-plan space.
- **Demos.**
  - TI: motion_and_presence_detection, people tracking/counting, video
    doorbell, and STDA018's thermostat note (presence, screen wake, zone
    control).
  - Acconeer: smart presence reference app (zones, wake-up/nominal
    presets).
  - Both match our two outputs. TI adds tracks and zones.

## 7. BOM, stock and lifecycle (calc §6)

| | qty 1 | qty 10 | qty 100 |
|---|---|---|---|
| TI island − A121 island (parts + extended-part fees [E]) | +8.46 | +8.12 | **+7.27** |
| CR-3 v0.9 delta vs a171309 (frozen estimator) [C] | +27.61 | +6.21 | +6.35 |
| **CR-3 delta if TI** [E] | +36.07 | +14.33 | **+13.62** |

- The **brief's "+$6.21 at qty 100" is v0.9's qty-10 figure**; the qty-100
  delta is **+$6.35** (cr3-radar.md §5).
- **Prices:**
  - IWRL6432BRQGAMYR: $20.44 at qty 1, $18.53 at qty 100 (Digi-Key
    snapshot 2026-12-12, `study/radar` fa07e48). The qty-10 price is
    taken as the qty-1 price [E]. ti.com shows no price, out of stock and
    a sample limit (2026-12-13).
  - Support parts (flash, 40 MHz crystal, buck + L, limiter, reservoir,
    decaps, supervisor) are **estimates [E]**. Distributor sites timed
    out from this session.
  - TI removes the A121 $9.70, STM32L431 $4.21, TLV75518P $0.29 and the
    24 MHz crystal $0.38. It adds back about $3.2 of support parts.
- **Stock and lifecycle:**
  - Both parts are ACTIVE.
  - A121 stock is deep (Mouser 24,636 / Digi-Key 16,151).
  - IWRL6432AOP stock is thinner (Digi-Key 1,791), and TI direct showed
    out of stock. **[verify]** on the day of any order.
  - The TI part is single-source (TI), as the A121 is (Acconeer).

## 8. Certification

- **No modular path either way.** The A121 has a limited modular grant
  (FCC ID 2AQ6KA1201 / IC 24388-A121) for Acconeer's tested
  configuration; it does not cover our chip-down host (v0.9 §6). TI
  publishes no grant for the IWRL6432AOP. Each path needs a full host
  authorisation under §15.255 plus ISED, through **gate H-RAD-REG**
  (qualified determination first).
- TI-specific points:
  - the chirp band (57–63.5 GHz) must be configured inside what the
    determination permits;
  - TX back-off (0–26 dB) is available to meet EIRP limits (SWRS323B §7.9,
    SWRA820) [C] [verify against the current §15.255 limits];
  - export classification ECCN 5A991F on the chip.
- Both add a 60 GHz intentional radiator co-located with the S31's
  2.4 GHz radios; the same co-location assessment applies.

## 9. Schedule and risk

| | A121 | TI |
|---|---|---|
| Kit | XE125 ≈ $121 (Q-R1, held) | IWRL6432AOPEVM **$159.50**; IWRL6432BOOST $170.50 (ti.com, USD assumed [verify]) |
| Tools | Exploration Tool (Python), XM125 SDK | Radar Toolbox, Low-power Visualizer, mmWave Sensing Estimator, SysConfig, CCS, UniFlash |
| Community | smaller; Acconeer forum | large TI E2E mmWave forum, many reference designs (TIDA-010967 2-layer AoP; TIDA-010254 battery) |
| New hardware risk | small part, LDO, existing v0.9 analysis | new buck + LC filter, limiter + reservoir, QSPI flash, tight tab layout, aperture/d1 rework |
| Firmware risk | RSS port, closed library | SDK port to I²C target, burst rule, custom field-update path |
| v0.9 re-review scope | none | §1.2 circuit, §2 placement/radome, §4.1/§4.2 power, §5 BOM, §7 FW, §8 bench |

TI is a strong company to depend on, and its tooling and community are
larger. That counts, but it doesn't offset the power-path, aperture and
cost changes on this enclosure.

## 10. If TI were picked: what changes in v0.9

**Pins:** none. GPIO56 RADAR_EN and 74HC165 bit 7 RADAR_WAKE stay, and
I²C 0x52 stays (TI app as an I²C target; address free per v0.9).

**Circuit (§1.2):**
- **U110:** A121 → IWRL6432BRQGAMYR (AoP) on the tab front, at the tab
  tip edge (≤ 0.3 mm).
- **Deleted:** U111 STM32L431 and Y110 24 MHz.
- **Added on the tab back:**
  - Y110' 40 MHz;
  - U118 QSPI flash (SPRACH9 list, ≤ 0.6 mm package);
  - the TI decoupling set.
- **U112:** TLV75518P → TPS628502 1.8 V buck with an LC post-filter.
- **Added on the main board:**
  - an 88 mA current limiter, fed from VBUCK on the sensed side of R90;
  - a ≈ 680 µF reservoir;
  - an NRESET supervisor (or buck PG).
- **Unchanged:** U113 TCA9803 (TI I²C is not fail-safe), U114, U115
  hold-off, U116 AND3 and U117 latch. EN_LDO becomes EN_LIM/EN_BUCK.
- **Test pads:** SWD pads → UART-B, SOP0/1, NRESET, 1.8 V. The
  back-powering service note still applies.

**Power (§4):**
- **§4.1:** the schedule table is replaced by TI frames (DARK ≈ 9.8 mW,
  AWAKE ≈ 3.0 mW at VBUCK [E]).
- **§4.2:** the 88 mA becomes the **limiter setting**. REST + 0.311 W =
  1.166 W ≤ 1.232 W is unchanged, and the t_loop ≤ 19 ms rule is
  unchanged.
- **§4.3–§4.5:** unchanged (same envelope). Add the reservoir first
  charge (≈ 25 ms at 88 mA) inside the hold-off sequence.
- **§4.4:** L5 off rule and DU6 0 J unchanged.

**Holds and firmware (§7):**
- FW-COMP becomes FW-TI. New rules:
  - **≤ 14 chirps per burst** and burst period ≥ 3 ms;
  - a tab-power cap on the schedule (≤ 10 mW).
- FW-RADAR-UPD needs a new update/recovery design (custom SBL over I²C
  plus fallback images).
- The 0.20 s ACK deadline needs checking: QSPI boot ≈ 8 ms + reservoir
  ≈ 25 ms + app init [E].
- FW-RADAR-AVG reads the TI duty.

**Mechanical (§2):**
- The tab layout changes.
- To use angle of arrival, d1 drops from 7.90 to ≈ 2.6 mm (tab raised
  ≈ 5 mm or the pocket enlarged).
- Otherwise accept the clipped elevation beam and use the TI as a
  range/Doppler sensor with azimuth only near boresight.
- The W1F thickness and absorber stay.

**Cost:** CR-3 delta ≈ **+$13.62 at qty 100** (+$7.27 over v0.9) [E].
Rerun the frozen estimator if TI is chosen.

**Bench:** in P-RAD1–P-RAD4 the "88 mA peak" becomes "limiter trips at
88 mA ±x %; reservoir never back-feeds". P-RAD2 is unchanged.

## 11. Open questions

| ID | Question | Owner |
|---|---|---|
| Q-TI1 | Keep the A121 (this study's recommendation), or switch to IWRL6432AOP and accept §10's changes and ≈ +$7.27/unit? | Stefan, via the lead |
| Q-TI2 | If a bench kit is approved: XE125 only (v0.9 plan), or also an IWRL6432AOPEVM ($159.50) for a side-by-side through the W1F coupon? Nothing has been bought. | Stefan |
| Q-TI3 | MMWAVE-L-SDK licence manifest and export-approval impact on open-source CI [verify] | hw-firmware |
| Q-TI4 | Current prices and stock for IWRL6432BRQGAMYR and the support parts (all [E] except the chip snapshot) | electronics, at any order |
| Q-TI5 | AoP element HPBW from SWRS323B Fig. 7-9/7-10 (and whether a narrower-elevation config is possible) | electronics, if TI is pursued |

## 12. Sources (accessed 2026-12-13 unless stated)

- TI **SWRS323B** IWRL6432AOP datasheet (Apr 2024, rev Aug 2025):
  - §7 ROC and power topologies;
  - Tables 7-11/7-12 (active, processing, idle and deep-sleep power);
  - Table 7-13 (major motion 1 Hz, 1.2 mW);
  - Table 7-14 (peak current per rail);
  - §7.9 (TX back-off);
  - §7.12 (RθJA 36.9 °C/W);
  - §7.13 (AoP edge note, patterns);
  - decoupling recommendations, I²C target (not fail-safe), boot (SOP
    modes, QSPI).
  - https://www.ti.com/lit/gpn/IWRL6432AOP
- TI SWRS298B IWRL6432 datasheet (Mar 2025); SWRS311 IWRL6432W datasheet
  (Dec 2024); IWRL1432 and IWRL6844 datasheets and product pages.
- ti.com product pages IWRL6432AOP, IWRL6432, IWRL6432W, IWRL1432,
  AWRL1432, AWRL6432, IWRL6844, AWRL6844. Part detail
  IWRL6432BRQGAMYR: ACTIVE, out of stock, ECCN 5A991F.
- TI **TIDUFE0A** TIDA-010967 Low-Power Two-Layer mmWave Radar Reference
  Design (Jun 2025, rev Oct 2025):
  - Table 1-1 (3–10 mW, ±70°, 15 m);
  - Table 2-1 (300 mA at 5 V);
  - the PresenceDetect cfg;
  - Table 3-2 (0.38 / 0.95 mW duty-cycled).
- TI TIDUF51 TIDA-010254 battery-powered mmWave radar (Nov 2023):
  Table 2-1 rails, Table 3-3.
- TI **STDA018** mmWave Radar Benefits in Thermostats (Nov 2025).
- TI SWRA754 xWRL6432 power-optimisation techniques; SWRA705 radome
  design guide (§2.3, §2.4, §4); SWRA820 TX back-off (AoP); **SWRU622A**
  bootloader flow and warm reset (Sep 2024); **SPRACH9G** flash variants
  (Dec 2024); SWRU620 and SWRU596 EVM user guides.
- ti.com tool pages:
  - MMWAVE-L-SDK 05.05.04.00 (29 Aug 2025; export-approval download);
  - IWRL6432AOPEVM ($159.50);
  - IWRL6432BOOST ($170.50).
- Baseline:
  - `docs/cr3-radar.md` rev 7 and `hardware/power/cr3_radar.py` at
    733e0c9 (A121 DS v1.8 values, budgets, costs);
  - `docs/studies/radar-feasibility.md` at fa07e48 (distributor
    snapshots 2026-12-12).
